"""Validate the working tree against the last released skill and rule inventory."""
import argparse
from collections import Counter
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import unquote

ID = r'\b[A-Z]{2,}-[1-9]\d*\b'
ROW = re.compile(r'^\|\s*(' + ID + r')\s*\|', re.M)
LINK = re.compile(r'\]\(([^)\s]+)\)')
VERSION = re.compile(r'v(\d+)\.(\d+)\.(\d+)')


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def load(tag=None):
    names = (git('ls-tree', '-r', '--name-only', tag) if tag else
             git('ls-files', '--cached', '--others', '--exclude-standard'))
    files = {}
    for name in names.splitlines():
        if not tag and not Path(name).is_file():
            continue
        if name.endswith(('.md', '.sh')):
            files[name] = git('show', tag + ':' + name) if tag else Path(name).read_text()
        else:
            files[name] = ''
    return files


def headings(body):
    for title in re.findall(r'^#{1,6} (.+)$', body, re.M):
        yield re.sub(r'[^\w -]', '', title.lower()).replace(' ', '-')


def dependencies(owner):
    allowed = {owner, 'common-conventions'}
    if owner == 'spring-conventions':
        allowed.add('kotlin-conventions')
    return allowed


DETAIL = re.compile(r'^\*\*(' + ID + r')\*\* +\S', re.M)
RATIONALE = re.compile(r'^### (' + ID + r') [^\n]+\n+(?=[^#\s])', re.M)


def check_order(name, ids):
    last = {}
    for rule in ids:
        prefix, number = rule.split('-')
        if int(number) <= last.get(prefix, 0):
            yield f'{name} duplicate or out-of-order {rule}'
        last[prefix] = int(number)


def catalog(files):
    skills = set()
    rules = Counter()
    missing = set()
    for name, body in files.items():
        if re.fullmatch('skills/[^/]+/SKILL.md', name):
            skills.add(name.split('/')[1])
        if not re.fullmatch('skills/[^/]+/references/[^/]+.md', name):
            continue
        if '## 1. Hard Rules' not in body:
            continue
        table, *tail = re.split(r'^## ', body.split('## 1. Hard Rules', 1)[1], maxsplit=1, flags=re.M)
        folder = posixpath.dirname(name)
        index = files.get(f'{folder}/rationale.md', '')
        target = 'rationale/' + posixpath.basename(name)
        rationale = files.get(f'{folder}/{target}', '') if f']({target})' in index else index
        explained = set(RATIONALE.findall(rationale))
        detailed = set(DETAIL.findall(''.join(tail)))
        for row in table.splitlines():
            match = ROW.match(row)
            if not match:
                continue
            rule = match[1]
            rules[rule] += 1
            # Compact rules keep the full text and its source or rationale in the row.
            if '| Rule | Source |' in table or '| Rule | Why an agent needs it |' in table:
                columns = row.strip('|').split('|')
                if len(columns) >= 3 and all(c.strip() for c in columns[-2:]):
                    continue
            if rule not in explained:
                missing.add((rule, 'rationale'))
            if rule not in detailed:
                missing.add((rule, 'detail'))
    return skills, rules, missing


def check(files, baseline):
    skills, rules, missing = catalog(files)
    _, old, _ = catalog(baseline)
    errors = [f'{rule} missing {field}' for rule, field in sorted(missing)]
    errors.extend(f'duplicate ID {rule}' for rule, count in rules.items() if count > 1)
    prefixes = {rule.split('-')[0] for rule in set(old) | set(rules)}
    if 'SKILL.md' in files or not skills or not rules:
        errors.append('invalid root or empty inventory')
    anchors = {p: set(headings(s)) for p, s in files.items() if p.endswith('.md')}
    for name, body in files.items():
        if name in ('README.md', 'AGENTS.md'):
            owner = None
        elif name.startswith('skills/') and name.endswith(('.md', '.sh')):
            owner = name.split('/')[1]
            if owner not in skills:
                errors.append(f'{owner} missing SKILL.md')
            if name == f'skills/{owner}/SKILL.md':
                header = body.split('---', 2)
                if (len(header) != 3 or header[0] or f'name: {owner}' not in header[1].splitlines()
                        or not re.search(r'^description: [^<>\n]+$', header[1], re.M)
                        or re.search(r'^argument-hint:', header[1], re.M)):
                    errors.append(f'{name} invalid frontmatter')
                if owner.endswith('-conventions') and owner not in ('common-conventions', 'check-conventions'):
                    contract = body.partition('## Contract')[2]
                    for field in ['Applies when', 'Builds on', 'In-scope files', 'Code rules',
                                  'Test rules', 'Conventions audit', 'Lint', 'Build and test', 'Docs profile']:
                        if f'| {field} |' not in contract:
                            errors.append(f'{name} missing Contract field {field}')
                    parents = re.search(r'^\| Builds on \| (.*)', contract, re.M)
                    if parents and set(re.findall(r'`([\w-]+)`', parents[1])) != dependencies(owner) - {owner}:
                        errors.append(f'{name} invalid Builds on')
                    for ref in re.findall(r'`(references/[\w./-]+\.md)`', contract):
                        if f'skills/{owner}/{ref}' not in files:
                            errors.append(f'{name} missing {ref}')
            if re.search(r'\b(sonnet|haiku|opus|gpt-\d)|^\s*model\s*:', body, re.I | re.M):
                errors.append(f'{name} model-specific directive')
        else:
            continue
        for ref in sorted(set(re.findall(ID, body)) - set(rules)):
            if ref.split('-')[0] in prefixes:
                errors.append(f'{name} undefined {ref}')
        if name.endswith('/rationale.md') or '/references/rationale/' in name:
            errors.extend(check_order(name, RATIONALE.findall(body)))
        if '## 1. Hard Rules' in body:
            table = body.partition('## 1. Hard Rules')[2].split('\n## ')[0]
            errors.extend(check_order(name, ROW.findall(table)))
            errors.extend(check_order(name, DETAIL.findall(body)))
        if '## Rules most often broken' in body:
            frequent = body.partition('## Rules most often broken')[2].split('\n## ')[0]
            errors.extend(check_order(name, re.findall(r'^- \*\*(' + ID + ')', frequent, re.M)))
        if name.endswith('.sh'):
            continue
        for link in LINK.findall(re.sub(r'^```.*?^```', '', body, flags=re.M | re.S)):
            if re.match(r'\w+:|<', link):
                continue
            path, _, anchor = unquote(link).partition('#')
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
            if target not in files or (anchor and anchor not in anchors.get(target, set())):
                errors.append(f'{name} broken link {link}')
            if owner and target.startswith('skills/'):
                other = target.split('/')[1]
                if other not in dependencies(owner) and other.endswith('-conventions') and other != 'check-conventions':
                    errors.append(f'{name} illegal dependency on {other}')
    return errors


def minimum(tag, before, after):
    major, minor, patch = map(int, VERSION.fullmatch(tag).groups())
    a, b, _ = catalog(before)
    x, y, _ = catalog(after)
    if a - x or b.keys() - y.keys():
        return major + 1, 0, 0
    added = y.keys() - b.keys()
    # The approved patch exception covers only the PER-46 addition to v1.0.1.
    if tag == 'v1.0.1' and a == x and added == {'PER-46'}:
        return 1, 0, 2
    if x - a or added:
        return major, minor + 1, 0
    return major, minor, patch + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', help='previous release tag')
    parser.add_argument('--version', help='proposed vMAJOR.MINOR.PATCH')
    parser.add_argument('--release', action='store_true', help='also require the proposed README pin')
    args = parser.parse_args()
    if args.release and not args.version:
        parser.error('--release requires --version')
    start = 'HEAD^' if args.version and args.version in git('tag', '--points-at', 'HEAD').splitlines() else 'HEAD'
    base = args.base or git('describe', '--tags', '--abbrev=0', '--match', 'v[0-9]*', start)
    if not VERSION.fullmatch(base) or (args.version and not VERSION.fullmatch(args.version)):
        parser.error('expected vMAJOR.MINOR.PATCH')
    files, baseline = load(), load(base)
    errors = check(files, baseline)
    required = minimum(base, baseline, files)
    if args.version and tuple(map(int, VERSION.fullmatch(args.version).groups())) < required:
        errors.append(f'{args.version} too low')
    if args.release and f"yebali/yebali-coding-skills#{args.version}'" not in files['README.md']:
        errors.append('release version differs from README install pin')
    skills, rules, missing = catalog(files)
    print(f'{len(skills)} skills, {len(rules)} rules, {len(missing)} detail/rationale gaps')
    print(f"base {base}, minimum next version v{'.'.join(map(str, required))}")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
