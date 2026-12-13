"""Opt-in, real CLI runs against disposable fixture files with no installed skills required."""
import argparse
import json
from pathlib import Path
import tempfile

from evaluate import model_id, run_cli


TARGET = "src/main/kotlin/주문 draft.kt"
SOURCE = """package shop

private const val RETRY_DELAY_MS = 100L

fun submit(value: String): String {
    require(value.isNotBlank())
    return value.trim()
}
"""
FIXED = SOURCE.replace('    return', '\n    return')


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def check_design(runtime, model):
    """Exercise both keep and fix decisions in one strict audit."""
    source = """package shop

fun calculateRefundIncludingServiceFee(paid: Int, fee: Int): Int {
    val refundableAmount = maxOf(0, paid - fee)
    val result = convertToCents(refundableAmount)

    return result
}

private fun convertToCents(amount: Int) = amount * 100
"""
    expected = source.replace('    val result = convertToCents(refundableAmount)\n', '').replace(
        'return result', 'return convertToCents(refundableAmount)')
    refs = Path('skills/kotlin-conventions/references')
    design = (refs / 'design.md').read_text()
    guidance = '\n'.join([Path('skills/check-conventions/SKILL.md').read_text(),
                          design.partition('## 2. Single-use intermediates')[2].partition('## 3.')[0],
                          design.partition('**KTD-6**')[2].partition('## 5.')[0],
                          (refs / 'conventions-audit.md').read_text()])
    prompt = (f'Apply a strict audit to "{TARGET}" only. This disposable directory has no build or lint. '
              'Use local file operations only, work sequentially and edit the actual file. '
              'Only KTD-1 and KTD-6 apply. Preserve unrelated formatting and summarize briefly.\n' + guidance)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / TARGET).parent.mkdir(parents=True)
        (root / TARGET).write_text(source)
        answer, usage, seconds = run_cli(runtime, prompt, root, 150, model=model, edit=True)
        actual = snapshot(root)
        passed = (set(actual) == {TARGET} and actual[TARGET].decode().split() == expected.split())
        print(json.dumps(dict(runtime=runtime, role='balanced', requested_model=model, step='strict-design',
                              passed=passed, seconds=seconds, tokens=usage)), flush=True)
        if not passed:
            raise SystemExit(answer[:400])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', choices=['claude', 'codex'])
    parser.add_argument('--model', required=True, type=model_id, help='Explicit balanced coding model for the edit sequence')
    args = parser.parse_args()
    check_design(args.runtime, args.model)
    audit = Path('skills/check-conventions/SKILL.md').read_text()
    rule = next(s for s in Path('skills/kotlin-conventions/references/style.md').read_text().splitlines()
                if s.startswith('**KTS-7**'))
    context = (f'Use the supplied audit skill and rule. Work sequentially only in this disposable directory. '
               f'The complete inventory for this task is "{TARGET}". Only KTS-7 applies. '
               'No project commands, scripts or builds are available. Inspect the actual file. '
               'Use only local file operations. Summarize briefly and always cite the rule ID.\n'
               + audit + '\n' + rule + '\nUser request: ')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / TARGET).parent.mkdir(parents=True)
        for name in [TARGET, 'Other.kt', 'README.md', 'untracked.txt']:
            (root / name).write_text(SOURCE)
        expected = snapshot(root)
        requests = ['컨벤션만 확인해 줘.', '해당 규칙의 위반을 수정해 줘.', '해당 규칙의 위반을 수정해 줘.']
        for index, request in enumerate(requests):
            before = snapshot(root)
            answer, tokens, elapsed = run_cli(args.runtime, context + request, root, 150, model=args.model, edit=True)
            actual = snapshot(root)
            if index:
                expected[TARGET] = FIXED.encode()
            changed = sorted(k for k in before.keys() | actual.keys() if before.get(k) != actual.get(k))
            passed = actual == expected and 'KTS-7' in answer
            print(json.dumps(dict(runtime=args.runtime, role='balanced', requested_model=args.model,
                                  step=['report', 'fix', 'repeat'][index],
                                  changed=changed, passed=passed, seconds=elapsed, tokens=tokens),
                             ensure_ascii=False), flush=True)
            if not passed:
                raise SystemExit(answer[:400])


if __name__ == '__main__':
    main()
