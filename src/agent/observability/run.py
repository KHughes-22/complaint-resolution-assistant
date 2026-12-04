"""Start an existing module with tracing enabled before its imports."""
import argparse
import runpy
import sys

from src.observability.telemetry import configure_observability, log_event, shutdown_observability


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--service', required=True)
    parser.add_argument('--module', required=True)
    options, arguments = parser.parse_known_args()
    if arguments[:1] == ['--']:
        arguments = arguments[1:]
    configure_observability(options.service)
    sys.argv = [options.module] + arguments
    log_event('service.started')
    try:
        runpy.run_module(options.module, run_name='__main__', alter_sys=True)
    finally:
        log_event('service.stopped')
        shutdown_observability()


if __name__ == '__main__':
    main()
