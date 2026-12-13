"""Compare paired code samples in both orders. Votes indicate preferences, never reviewer rework."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from evaluate import model_id, run_cli


# Name the actual alternatives. Both can be valid under one guideline.
OPTIONS = {
    'KTD-1': ('inline', 'named'),
    'KTD-4': ('flat', 'deep'),
    'KTD-5': ('guard', 'nested'),
    'KTD-6': ('short', 'qualified'),
    'KTD-9': ('concrete', 'strategy'),
}


def samples():
    code = Path('scripts/fixtures/Readability.kt').read_text().partition('// Checks')[0]
    parts = re.split(r'^// (KTD-\d+)\n', code, flags=re.M)
    pairs = {}
    for rule, body in zip(parts[1::2], parts[2::2]):
        versions = re.split(r'(?=^class )', body.strip(), flags=re.M)[1:]
        if len(versions) != 2:
            raise ValueError(rule)
        pairs[rule] = [re.sub(r'^class \w+', 'class Example', v.strip()) for v in versions]
    return parts[0], pairs


def choice(rule, vote, reversed_order):
    if vote == 'tie':
        return vote
    first, second = OPTIONS[rule]
    return first if vote == ('B' if reversed_order else 'A') else second


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', choices=['claude', 'codex'])
    parser.add_argument('--model', required=True, type=model_id)
    args = parser.parse_args()
    setup, pairs = samples()
    for trial in range(2):
        cases = {}
        reverse = {}
        for i, (rule, options) in enumerate(pairs.items()):
            key = str(i + 1)
            reverse[key] = (trial + i) % 2
            cases[key] = dict(zip(('A', 'B'), options[::-1] if reverse[key] else options))
        prompt = ('Review these independent Kotlin pairs without tools. The business counts billable units '
                  'after a free allowance, and remaining units before a monthly renewal. There is one pricing policy. '
                  'Prefer the code easier to maintain under a change to the allowance or renewal period. '
                  'Consider domain clarity, branching and navigation. Return JSON only mapping each numeric '
                  'case key to "A", "B" or "tie".\n' + setup + json.dumps(cases))
        with tempfile.TemporaryDirectory() as tmp:
            reply, usage, seconds = run_cli(args.runtime, prompt, tmp, 150, model=args.model)
        votes = json.loads(reply[reply.index('{'):reply.rindex('}')+1])
        if set(votes) != set(cases) or not set(votes.values()) <= {'A', 'B', 'tie'}:
            raise ValueError('Invalid comparison')
        result = {rule: choice(rule, votes[k], reverse[k]) for k, rule in zip(cases, pairs)}
        print(json.dumps(dict(runtime=args.runtime, requested_model=args.model, trial=trial+1,
                              votes=result, seconds=seconds, tokens=usage)), flush=True)


if __name__ == '__main__':
    main()
