"""One telemetry setup per process. JSONL events contain metadata, not record bodies."""
import atexit
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
from threading import Lock
from time import perf_counter
from uuid import uuid4

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import ALWAYS_ON, ParentBased
from opentelemetry.trace import Status, StatusCode

_context = ContextVar('observation_context', default=None)
_setup_lock = Lock()
_configured = False
_provider = None
_service_name = None
_logger = logging.getLogger('banking.telemetry')
_logger.propagate = False


class JsonFormatter(logging.Formatter):
    def format(self, record):
        span = trace.get_current_span().get_span_context()
        data = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'service': _service_name,
            'event': record.getMessage(),
            'trace_id': format(span.trace_id, '032x') if span.is_valid else None,
            'span_id': format(span.span_id, '016x') if span.is_valid else None,
        }
        data.update(_context.get() or {})
        data.update(getattr(record, 'fields', {}))
        return json.dumps(data, ensure_ascii=False)


class QuietFileHandler(RotatingFileHandler):
    def handleError(self, record):
        # A logging failure must not break the banking request or print its data.
        pass


def configure_observability(service_name='banking-agents'):
    """Configure once. The launcher calls this before importing its target module."""
    global _configured, _provider, _service_name
    with _setup_lock:
        if _configured:
            return
        _service_name = service_name
        provider = TracerProvider(
            resource=Resource.create({'service.name': service_name}),
            sampler=ParentBased(ALWAYS_ON),  # Capture every local request; honor incoming sampling.
        )
        if os.getenv('BANKING_TRACE_EXPORT', 'true').lower() == 'true':
            endpoint = os.getenv('OTEL_EXPORTER_OTLP_TRACES_ENDPOINT', 'http://127.0.0.1:4318/v1/traces')
            provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, timeout=2)))
        trace.set_tracer_provider(provider)
        _provider = provider
        HTTPXClientInstrumentor().instrument()
        FastAPIInstrumentor().instrument()
        _logger.setLevel(logging.INFO)
        try:
            root = Path(__file__).resolve().parents[2]
            log_directory = Path(os.getenv('BANKING_LOG_DIR', str(root / 'logs')))
            log_directory.mkdir(parents=True, exist_ok=True)
            handler = QuietFileHandler(
                log_directory / f'{service_name}-{os.getpid()}.jsonl',
                maxBytes=5_000_000, backupCount=3, encoding='utf-8',
            )
            handler.setFormatter(JsonFormatter())
            _logger.addHandler(handler)
        except OSError:
            _logger.addHandler(logging.NullHandler())
            logging.getLogger(__name__).warning('Telemetry file logging is unavailable.')
        _configured = True
        atexit.register(shutdown_observability)


def shutdown_observability():
    if _provider is not None:
        _provider.shutdown()


def get_tracer():
    return trace.get_tracer('banking.observability')


def log_event(event, **fields):
    """Call with selected metadata only, never raw prompts, payloads or exceptions."""
    _logger.info(event, extra={'fields': fields})


@contextmanager
def observe_workflow(operation, conversation_id):
    """One trace segment per request or resume, not one span held open for human input."""
    configure_observability()
    token = _context.set({'conversation_id': conversation_id, 'invocation_id': str(uuid4())})
    started = perf_counter()
    try:
        with get_tracer().start_as_current_span(
            'workflow.' + operation, record_exception=False, set_status_on_exception=False,
            attributes={'app.conversation_id': conversation_id},
        ) as span:
            outcome = 'completed'
            try:
                yield span
            except Exception as exc:
                outcome = 'failed'
                span.set_status(Status(StatusCode.ERROR))
                span.set_attribute('error.type', type(exc).__name__)
                log_event('workflow.failed', error_type=type(exc).__name__)
                raise
            finally:
                log_event('workflow.finished', operation=operation, outcome=outcome,
                          duration_ms=round((perf_counter() - started) * 1000, 2))
    finally:
        _context.reset(token)
