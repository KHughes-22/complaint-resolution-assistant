"""Summarize new model-call log events, never saved conversation history."""
import argparse
from collections import defaultdict
import json
from pathlib import Path


def summarize(paths, conversation_id=None):
    totals = defaultdict(lambda: dict(calls=0, failed_calls=0, known_input_tokens=0,
                                      known_output_tokens=0, missing_input_counts=0, missing_output_counts=0))
    for path in paths:
        with path.open(encoding='utf-8') as file:
            for line in file:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue  # A process may still be appending its last line.
                if event.get('event') not in {'model.completed', 'model.failed'}:
                    continue
                if conversation_id and event.get('conversation_id') != conversation_id:
                    continue
                row = totals[(event['agent'], event['model'])]
                row['calls'] += 1
                row['failed_calls'] += event['event'] == 'model.failed'
                for direction in ['input', 'output']:
                    value = event.get(direction + '_tokens')
                    if type(value) is int and value >= 0:
                        row['known_' + direction + '_tokens'] += value
                    else:
                        row['missing_' + direction + '_counts'] += 1
    return [dict(agent=agent, model=model, **row) for (agent, model), row in sorted(totals.items())]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--log-directory', type=Path, default=Path('logs'))
    parser.add_argument('--conversation-id')
    args = parser.parse_args()
    files = sorted(args.log_directory.glob('*.jsonl*'))
    print(json.dumps(summarize(files, args.conversation_id), indent=2))


if __name__ == '__main__':
    main()
