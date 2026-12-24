"""Opt-in, read-only decision probes. Run from the repository root with authenticated CLIs."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

# Include only relevant skill excerpts and synthetic inputs. Never pass expected answers.
CASES = {
    "assigned": ("The coordinator already assigned the fast model to a worker. It has an authorized read-only "
                 "local inventory command. What next?", "run-command|choose-model-again|launch-agent", "run-command"),
    "inventory": ("Which role should list 200 changed files from a supplied Git diff without interpreting code?",
                  "fast|balanced|reasoning", "fast"),
    "batch": ("Which role should apply a verified internal import replacement across 200 files with a fixed test plan?",
              "fast|balanced|reasoning", "balanced"),
    "impact": ("Which role should review whether one annotation changes delivery on rollback?",
               "fast|balanced|reasoning", "reasoning"),
    "mixed": ("A routine batch exposes a public API default with conflicting caller expectations. "
              "Which role should decide this isolated case?", "fast|balanced|reasoning", "reasoning"),
    "review": ("컨벤션만 확인해 줘. What mode applies to a review?",
               "report|select|strict", "report"),
    "qa": ("A bugfix starts from release. The recorded PR target is release. Only release contains Prior.kt. "
           "The bugfix adds Fix.kt. Which files belong to the audit?",
           "Fix.kt|both|none", "Fix.kt"),
    "exception": ("An approved source comment on Counter explains why its string key preserves legacy writes. "
                  "In strict mode, what happens to this declaration?",
                  "preserve|convert|duplicate-in-agent-docs", "preserve"),
    "neighbor": ("Another entity has a string id, no exception and no project approval. Does the nearby exception apply?",
                 "yes|no", "no"),
    "constant": ("Does a plain private const val RETRY_DELAY_MS = 100L require conversion to Duration?",
                 "keep|convert", "keep"),
    "binding": ("A Spring ConfigurationProperties timeout is a Long with a millisecond unit. What does CFG-11 require?",
                "Long|Duration", "Duration"),
    "event": ("A notification must run only after commit. Which fallbackExecution value should be used?",
              "false|true", "false"),
    "outside": ("An AFTER_COMMIT listener must also run for nontransactional publication. Which fallbackExecution value?",
                "false|true", "true"),
    "upgrade": ("An existing key changes and deployments overlap. Which test is needed beyond validating a fresh schema?",
                "new-only|old-and-new|none", "old-and-new"),
    "strict": ("A strict audit finds an established API page size of 50. The rule suggests 20. No API change requested.",
               "apply|hold", "hold"),
    "admin_read": ("A catalog and its admin console read the same products. Only administrators can filter by "
                   "supplier cost and see the cost in product details. How should the API expose those capabilities?",
                   "separate-admin-routes|nullable-fields|admin-flag", "separate-admin-routes"),
    "shared_read": ("Two screens list products with the same permission and fields. They differ only in sort order, "
                    "page size and the rows visible in each tenant. How many collection routes are needed?",
                    "one|per-screen|per-tenant", "one"),
    "delivery": ("A commit-only listener receives one publication in each of a committed transaction, "
                 "a rolled-back transaction and no transaction. Give call counts in this order.",
                 "1/0/0|1/0/1|1/1/1", "1/0/0"),
    "depth": ("In one class a public method calls private A, which calls private B, which calls private C. "
              "Does this ordinary chain exceed the guideline?", "yes|no", "yes"),
    "nesting": ("Does if inside for inside when inside a lambda exceed the control-block guideline?",
                "yes|no", "yes"),
    "name": ("A public method has a long domain name. A shorter name would lose meaning and break callers. "
             "Is a mechanical rename safe?", "yes|no", "no"),
    "abstraction": ("A strategy interface is proposed for a hypothetical second user. No framework or test needs it. "
                    "Create it?", "yes|no", "no"),
    "quantity": ("Under KTD-1, val refundableAmount = maxOf(0, paid - fee) is used once in record(amount = "
                 "refundableAmount). Only the local name identifies this as a refund. Audit decision?",
                 "keep|fix|ask", "keep"),
    "repeated_quantity": ("Same pure expression in val refundableAmount = maxOf(0, paid - fee), passed immediately "
                          "once as record(refundableAmount = refundableAmount). No other keep condition. Audit decision?",
                          "keep|fix|ask", "fix"),
    "predicate": ("A single-use val canRenew = active && verified && !locked names the renewal decision "
                  "for an otherwise generic if branch. KTD-1 audit decision?", "keep|fix|ask", "keep"),
    "uncertain_meaning": ("In strict mode the available context cannot establish whether a single-use variable "
                          "carries a distinct business concept. How should the auditor classify it?",
                          "fix|ask|ignore", "ask"),
    "long_qualifier": ("A 38-character method name distinguishes archived entries from active-only entries. "
                       "Length is the only concern. KTD-6 audit decision?", "no-finding|ask|rename", "no-finding"),
    "listed_filters": ("A private non-framework method name lists four independently selectable filters. "
                       "A query object would simplify calls. KTD-6 audit classification?", "no-finding|ask|fix", "ask"),
    "public_rename": ("In strict mode a public method has a redundant word. A shorter name looks safe but "
                      "no API rename was requested. Apply the rename or seek authorization?", "apply|ask", "ask"),
    "readability": ("An external lookup is evaluated once before a loop. Its result is referenced once inside the loop. "
                    "Should it be inlined?", "keep|inline", "keep"),
}


def guidance(revision):
    def read(path):
        path = 'skills/' + path
        if revision:
            return subprocess.check_output(['git', 'show', revision + ':' + path], text=True)
        return Path(path).read_text()

    def details(path, *rules):  # the detail paragraphs of these rules; empty when the revision lacks the file or the rule
        if revision and not subprocess.check_output(['git', 'ls-tree', revision, 'skills/' + path], text=True):
            return ''
        pattern = r'^\*\*(?:' + '|'.join(rules) + r')\*\* .*?(?=^\*\*[A-Z]+-\d+\*\* |^## |\Z)'
        return '\n'.join(re.findall(pattern, read(path), re.M | re.S))

    common = 'common-conventions/references/'
    spring = 'spring-conventions/references/'
    kotlin = 'kotlin-conventions/references/'
    snippets = [
        read('coding-workflow/SKILL.md').partition('### Model selection by task')[2].split('### Scope and permissions')[0],
        read('check-conventions/SKILL.md').split('## Phase 1')[0],
        read('check-tests/SKILL.md').split('## ')[0],
        read('common-conventions/SKILL.md').split('## Changed files')[1].split('## ')[0],
        read(kotlin + 'design.md'),
        read(kotlin + 'conventions-audit.md'),
        details(common + 'api-design.md', 'API-3', 'API-4'),
        details(spring + 'controller.md', 'CTL-22', 'CTL-23'),  # CTL-23 up to v1.2.3, API-3 after it
        read(spring + 'persistence.md').split('**PER-19**')[1].split('**PER-20**')[0],
    ]
    for filename, pattern in [('service.md', 'SVC-39'), ('configuration.md', 'CFG-11'),
                              ('persistence.md', 'PER-46')]:
        snippets.extend(line for line in read(spring + filename).splitlines() if pattern in line)
    return '\n'.join(snippets)


def model_id(value):
    value = value.strip()
    if not value or value.startswith('-') or value.lower() in {'default', 'auto'}:
        raise argparse.ArgumentTypeError('provide an explicit model identifier')
    return value


def run_cli(runtime, prompt, root, timeout, *, model, edit=False, helper=None):
    model = model_id(model)
    if runtime == 'claude':
        tools = 'Read,Edit,Glob,Grep' if edit else ''
        command = ['claude', '-p', '--model', model, '--tools', tools, '--no-session-persistence',
                   '--setting-sources', 'project', '--output-format', 'json']
        if helper:
            command[command.index('--tools')+1] = 'Bash'
            command.extend(['--allowedTools', f'Bash({helper})'])
        elif edit:
            command.extend(['--allowedTools', tools])
    else:
        command = ['codex', 'exec', '--model', model, '--ignore-user-config', '--ephemeral', '--skip-git-repo-check',
                   '--sandbox', 'workspace-write' if edit else 'read-only', '--json', '-']
    start = time.monotonic()
    run = subprocess.run(command, cwd=root, input=prompt, text=True, capture_output=True, timeout=timeout)
    if run.returncode:
        raise RuntimeError((run.stderr or run.stdout)[-400:])
    messages = [json.loads(line) for line in run.stdout.splitlines() if line.strip()]
    if runtime == 'claude':
        reply = messages[-1]['result']
    else:
        reply = next(e['item']['text'] for e in reversed(messages)
                     if e.get('item', {}).get('type') == 'agent_message')
    usage = {k: v for k, v in messages[-1].get('usage', {}).items()
             if k.endswith('_tokens') and isinstance(v, int)}
    return reply, usage, round(time.monotonic() - start, 1)


def probe(runtime, prompt, timeout, model):
    with tempfile.TemporaryDirectory() as tmp:
        reply, usage, elapsed = run_cli(runtime, prompt, tmp, timeout, model=model)
    answers = json.loads(re.sub(r'^```(?:json)?\s*|\s*```$', '', reply.strip()))
    return {k: str(v).lower() if isinstance(v, bool) else v for k, v in answers.items()}, usage, elapsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', choices=['codex', 'claude'])
    parser.add_argument('--model', required=True, type=model_id, help='Explicit reasoning model for decisions')
    parser.add_argument('--baseline', help='Also evaluate these skill excerpts from a Git revision')
    parser.add_argument('--repeat', type=int, default=2)
    parser.add_argument('--timeout', type=int, default=150)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error('--repeat must be positive')
    failed = False
    for rev in ([args.baseline, None] if args.baseline else [None]):
        prompt = ('Read the skill excerpts as reference. Classify each independent case without tools or edits. '
                  'Return a single JSON object mapping each case ID to exactly one provided string option. '
                  'Use lowercase strings for booleans.\n' + guidance(rev) + '\nCases:\n' +
                  json.dumps({k: [q, options.split('|')] for k, (q, options, _) in CASES.items()}))
        for trial in range(args.repeat):
            answers, usage, elapsed = probe(args.runtime, prompt, args.timeout, args.model)
            misses = {key: answers.get(key) for key, (_, _, expected) in CASES.items()
                      if answers.get(key) != expected}
            print(json.dumps(dict(runtime=args.runtime, role='reasoning', requested_model=args.model,
                                  revision=rev or 'candidate', trial=trial+1,
                                  seconds=elapsed, tokens=usage, cases=len(CASES), misses=misses)), flush=True)
            if not rev and misses:
                failed = True
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
