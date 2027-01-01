"""Measure actual model calls and tool attempts without copying their text."""
import json
from time import perf_counter

from langchain.agents.middleware import wrap_model_call, wrap_tool_call
from langchain_core.messages import AIMessage
from opentelemetry.trace import Status, StatusCode

from src.agent.observability.telemetry import configure_observability, get_tracer, log_event


def token_count(value):
    return value if type(value) is int and value >= 0 else None


def model_usage(message):
    """Prefer normalized LangChain counts; fall back to Ollama's reported metadata."""
    usage = message.usage_metadata or {}
    metadata = message.response_metadata or {}
    input_tokens = token_count(usage.get('input_tokens'))
    output_tokens = token_count(usage.get('output_tokens'))
    if input_tokens is None:
        input_tokens = token_count(metadata.get('prompt_eval_count'))
    if output_tokens is None:
        output_tokens = token_count(metadata.get('eval_count'))
    total = input_tokens + output_tokens if input_tokens is not None and output_tokens is not None else None
    return {'input_tokens': input_tokens, 'output_tokens': output_tokens, 'total_tokens': total}


def observe_model(agent_name):
    configure_observability()

    @wrap_model_call
    async def model_observation(request, handler):
        started = perf_counter()
        model_name = getattr(request.model, 'model', type(request.model).__name__)
        attributes = {'app.agent': agent_name, 'gen_ai.request.model': str(model_name)}
        with get_tracer().start_as_current_span(
            'model.' + agent_name, attributes=attributes,
            record_exception=False, set_status_on_exception=False,
        ) as span:
            try:
                response = await handler(request)
            except Exception as exc:
                span.set_status(Status(StatusCode.ERROR))
                span.set_attribute('error.type', type(exc).__name__)
                log_event('model.failed', agent=agent_name, model=str(model_name),
                          duration_ms=round((perf_counter() - started) * 1000, 2),
                          error_type=type(exc).__name__, input_tokens=None, output_tokens=None, total_tokens=None)
                raise
            messages = response.result if hasattr(response, 'result') else [response]
            message = next((item for item in reversed(messages) if isinstance(item, AIMessage)), None)
            usage = model_usage(message) if message is not None else dict(input_tokens=None, output_tokens=None, total_tokens=None)
            for field, value in usage.items():
                if value is not None:
                    span.set_attribute('gen_ai.usage.' + field, value)
            span.set_attribute('app.usage_complete', usage['total_tokens'] is not None)
            span.set_attribute('app.tool_call_count', len(message.tool_calls) if message is not None else 0)
            metadata = message.response_metadata if message is not None else {}
            timing = {}
            for field in ['load_duration', 'prompt_eval_duration', 'eval_duration']:
                value = metadata.get(field)
                if isinstance(value, (int, float)) and value >= 0:
                    timing[field + '_ms'] = value / 1_000_000
                    span.set_attribute('app.ollama.' + field + '_ms', value / 1_000_000)
            log_event('model.completed', agent=agent_name, model=str(model_name), **usage, **timing,
                      duration_ms=round((perf_counter() - started) * 1000, 2))
            return response

    return model_observation


def observe_tool(agent_name):
    configure_observability()

    @wrap_tool_call
    async def tool_observation(request, handler):
        name = request.tool_call['name']
        started = perf_counter()
        with get_tracer().start_as_current_span(
            'tool.' + name, attributes={'app.agent': agent_name, 'app.tool': name},
            record_exception=False, set_status_on_exception=False,
        ) as span:
            try:
                response = await handler(request)
            except Exception as exc:
                span.set_status(Status(StatusCode.ERROR))
                span.set_attribute('error.type', type(exc).__name__)
                log_event('tool.failed', agent=agent_name, tool=name, error_type=type(exc).__name__,
                          duration_ms=round((perf_counter() - started) * 1000, 2))
                raise
            outcome = getattr(response, 'status', 'success')
            # Read only a small outcome field; never log the full tool response.
            content = getattr(response, 'content', None)
            if isinstance(content, str):
                try:
                    data = json.loads(content)
                    value = data.get('status') if isinstance(data, dict) else None
                    if value in {'completed', 'no_change', 'not_executed', 'failed', 'unknown'}:
                        outcome = value
                    elif isinstance(data, dict) and data.get('errors'):
                        outcome = 'failed'
                except ValueError:
                    pass
            span.set_attribute('app.outcome', outcome)
            if outcome in {'error', 'failed', 'unknown'}:
                span.set_status(Status(StatusCode.ERROR))
            log_event('tool.finished', agent=agent_name, tool=name, outcome=outcome,
                      duration_ms=round((perf_counter() - started) * 1000, 2))
            return response

    return tool_observation
