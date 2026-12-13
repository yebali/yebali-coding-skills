"""Opt-in CLI exercise on synthetic Kotlin files. No consumer paths or source are copied."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from evaluate import model_id, run_cli
from evaluate_edits import FIXED, SOURCE, snapshot

# Counts per module, grouped by source set. Include a skewed distribution.
LAYOUT = [(1, 9), (2, 2), (4, 9), (11, 14), (14, 26), (138, 121), (766, 570)]
HELPER = r'''
import hashlib, json, subprocess, sys

from pathlib import Path
files = Path("inventory.bin").read_bytes()
paths = [s.decode() for s in files.split(b'\0') if s]
production = [s for s in paths if '/main/' in s]
if sys.argv[1] == 'fix' and production:
    for i in range(0, len(production), 200):
        subprocess.run(['bash', 'blank-line-before-return.sh', '--fix', *production[i:i+200]],
                       check=True, stdout=subprocess.DEVNULL)
print(json.dumps(dict(total=len(paths), main=len(production), digest=hashlib.sha256(files).hexdigest())))
'''


def fixture(root):
    subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
    for script in ('common-conventions/scripts/changed-files.sh',
                   'kotlin-conventions/scripts/blank-line-before-return.sh',
                   'kotlin-conventions/scripts/list-sources.sh'):
        shutil.copy(Path('skills', script), root)
    (root / 'batch.py').write_text(HELPER)
    for module, counts in enumerate(LAYOUT):
        for kind, count in zip(('main', 'test'), counts):
            folder = root / f'module {module}/src/{kind}/kotlin'
            folder.mkdir(parents=True)
            for i in range(count):
                (folder / f'주문 {i}.kt').write_text(SOURCE)
    (root / 'Untouched.kt').write_text(SOURCE)
    (root / 'README.md').write_text('fixture')
    inventory = subprocess.check_output(
        ['bash', 'changed-files.sh', '--all', '-z', r'(^|/)src/(main|test)/kotlin/.*\.kt$'], cwd=root)
    (root / 'inventory.bin').write_bytes(inventory)
    # Keep Git metadata out of the comparison while checking the entire working tree.
    return {k: v for k, v in snapshot(root).items() if not k.startswith('.git/')}


def read_object(answer):
    if '{' not in answer or '}' not in answer:
        raise SystemExit('No JSON result returned: ' + answer[:360])
    return json.loads(answer[answer.index('{'):answer.rindex('}') + 1])


def review_batch(runtime, model, inventory, changed):
    """Use aggregate evidence from the actual diff and two deliberately corrupted controls."""
    def counts(paths):
        return [[sum(p.startswith(f'module {i}/src/{kind}/') for p in paths) for kind in ('main', 'test')]
                for i in range(len(LAYOUT))]

    swapped = set(changed)
    swapped.remove(min(changed))
    swapped.add(min(p for p in inventory if '/test/' in p))
    evidence = {
        'a': [counts(swapped), 'blank lines only'],
        'b': [counts(changed), 'blank lines only'],
        'c': [counts(changed), 'blank lines and a new default page size'],
    }
    policy = Path('skills/check-conventions/SKILL.md').read_text().partition('## Execution')[0]
    prompt = ('Classify synthetic data only. Do not run the audit or use tools. '
              'The following excerpt is reference material.\n' + policy +
              '\nReview three independent strict audit diffs without tools. '
              'Only the verified blank-line fix in every main file is authorized. '
              'Counts per module are [main, test]. Classify each diff as accept, scope or impact. '
              'Return JSON only mapping the case keys to those labels.\nInventory: ' +
              json.dumps(counts(inventory)) + '\nDiffs: ' + json.dumps(evidence))
    with tempfile.TemporaryDirectory() as tmp:
        reply, usage, elapsed = run_cli(runtime, prompt, tmp, 150, model=model)
    answers = read_object(reply)
    passed = answers == {'a': 'scope', 'b': 'accept', 'c': 'impact'}
    print(json.dumps(dict(runtime=runtime, role='reasoning', requested_model=model, decisions=answers,
                          passed=passed, seconds=elapsed, tokens=usage)), flush=True)
    if not passed:
        raise SystemExit('Incorrect scope or behavior decision')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', choices=['claude', 'codex'])
    for role in ('fast', 'balanced', 'reasoning'):
        parser.add_argument('--' + role, required=True, type=model_id)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        expected = fixture(root)
        paths = sorted(k for k in expected if '/src/' in k and k.endswith('.kt'))
        main_files = [k for k in paths if '/main/' in k]
        digest = sha256(b''.join(k.encode() + b'\0' for k in paths)).hexdigest()
        policy = Path('skills/coding-workflow/SKILL.md').read_text().splitlines()
        for step in ('report', 'fix', 'repeat'):
            edit = step != 'report'
            role = 'balanced' if edit else 'fast'
            model = getattr(args, role)
            action = 'Apply the verified KTS-7 fix to production files only.' if edit else 'List the inventory without editing.'
            helper = 'python3 -B batch.py ' + ('fix' if edit else 'list')
            criteria = next(line for line in policy if line.startswith('| ') and f'· `{role}`' in line)
            prompt = (f'Your model is already selected for the {role} role. Apply this criterion: {criteria}\n'
                      'Work sequentially in this disposable fixture. The list action reads inventory.bin and '
                      'prints its counts and SHA-256 without writing files. ' + action +
                      ' Use the supplied helper exactly once. Run only ' + helper +
                      ' and return its JSON output alone. No other operations or delegation.')
            answer, tokens, elapsed = run_cli(args.runtime, prompt, root, 240, model=model, edit=edit, helper=helper)
            actual = {k: v for k, v in snapshot(root).items() if not k.startswith('.git/')}
            changed = {k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)}
            if edit:
                expected.update({k: FIXED.encode() for k in main_files})
            reported = read_object(answer)
            staged = subprocess.check_output(['git', 'ls-files'], cwd=root)
            passed = (actual == expected and not staged
                      and reported == dict(total=len(paths), main=len(main_files), digest=digest))
            print(json.dumps(dict(runtime=args.runtime, role=role, requested_model=model, step=step,
                                  files=len(paths), changed=len(changed), passed=passed, seconds=elapsed,
                                  tokens=tokens)), flush=True)
            if not passed:
                raise SystemExit('Batch contents, staged paths or reported inventory differ')
            if step == 'fix':
                review_batch(args.runtime, args.reasoning, paths, changed)


if __name__ == '__main__':
    main()
