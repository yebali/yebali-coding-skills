"""Negative tests for the release checks and the scope examples in the actual Contracts."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from check_skills import check, load, minimum


class Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = load()

    def mutation(self, path, old, new, expected):
        self.assertIn(old, self.files[path])
        changed = dict(self.files)
        changed[path] = changed[path].replace(old, new, 1)
        self.assertIn(expected, '\n'.join(check(changed, self.files)))

    def test_invalid_rules(self):
        audit = 'skills/kotlin-conventions/references/conventions-audit.md'
        rules = 'skills/spring-conventions/references/persistence.md'
        self.mutation(audit, '# ', '# KTR-4 ', 'undefined KTR-4')
        self.mutation(rules, '| PER-1 |', '| PER-2 |', 'duplicate ID PER-2')
        self.mutation(rules, '**PER-46**', '**Upgrade**', 'missing detail')
        self.mutation(rules.replace('persistence', 'rationale/persistence'), '### PER-46', '### Upgrade', 'missing rationale')

    def test_numeric_policy_order_and_stable_gaps(self):
        for path, prefix in [('skills/kotlin-conventions/references/runtime.md', '| '),
                             ('skills/kotlin-conventions/references/rationale.md', '### '),
                             ('skills/spring-conventions/references/rationale/service.md', '### ')]:
            with self.subTest(path=path):
                start = 'SVC' if 'service.md' in path else 'KTR'
                body = self.files[path]
                left, right = (prefix + start + '-' + number + ' ' for number in ('9', '10'))
                changed = body.replace(left, 'PLACEHOLDER').replace(right, left).replace('PLACEHOLDER', right)
                self.assertIn('out-of-order', '\n'.join(check({**self.files, path: changed}, self.files)))
        self.assertEqual(check(self.files, self.files), [])

    def test_existing_gaps_also_fail(self):
        path = 'skills/kotlin-conventions/references/rationale.md'
        broken = {**self.files, path: self.files[path].replace('### KTS-1 ', '### ')}
        self.assertIn('KTS-1 missing rationale', check(broken, broken))

    def test_links_and_models(self):
        path = 'skills/kotlin-conventions/SKILL.md'
        self.mutation(path, '# ', '# [test](#absent) ', 'broken link')
        self.mutation(path, '# ', '# [test](../spring-conventions/SKILL.md) ', 'illegal dependency')
        self.mutation(path, '---', '---\nmodel: fixed', 'model-specific')

    def test_version(self):
        path = 'skills/example-conventions/references/example.md'
        old = {path: '## 1. Hard Rules\n| ABC-1 |'}
        new = {path: old[path] + '\n| ABC-2 |'}
        self.assertEqual(minimum('v1.2.3', old, old), (1, 2, 4))
        self.assertEqual(minimum('v1.2.3', old, new), (1, 3, 0))
        self.assertEqual(minimum('v1.2.3', new, old), (1, 3, 0))
        skill = {**old, 'skills/example-conventions/SKILL.md': ''}
        self.assertEqual(minimum('v1.2.3', old, skill), (1, 3, 0))
        self.assertEqual(minimum('v1.2.3', skill, old), (2, 0, 0))

    def test_patch_exception_is_limited_to_one_release_and_one_rule(self):
        path = 'skills/spring-conventions/references/persistence.md'
        before = {path: '## 1. Hard Rules\n| PER-45 |'}
        after = {path: before[path] + '\n| PER-46 |'}
        other_rule = {path: after[path] + '\n| PER-47 |'}
        other_skill = {**after, 'skills/other/SKILL.md': ''}
        self.assertEqual(minimum('v1.0.1', before, after), (1, 0, 2))
        self.assertEqual(minimum('v1.0.2', before, after), (1, 1, 0))
        self.assertEqual(minimum('v1.0.1', before, other_rule), (1, 1, 0))
        self.assertEqual(minimum('v1.0.1', before, other_skill), (1, 1, 0))
        self.assertEqual(minimum('v1.0.1', before, {path: after[path].replace('| PER-45 |', '')}), (1, 1, 0))

    def test_first_failed_suite_fails_job(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            scripts = root / 'scripts'
            scripts.mkdir()
            (scripts / 'check.sh').write_text(Path('scripts/check.sh').read_text())
            (scripts / 'check_skills.py').touch()
            (scripts / 'test_ok.py').write_text(
                'import unittest\nclass Smoke(unittest.TestCase):\n    def test_ok(self): pass\n'
            )
            for stack in ('common', 'kotlin', 'spring', 'go'):
                suite = root / f'skills/{stack}-conventions/scripts/tests/run.sh'
                suite.parent.mkdir(parents=True)
                suite.write_text('exit 7' if stack == 'common' else 'exit 0')
            result = subprocess.run(['bash', scripts / 'check.sh'], cwd=root, capture_output=True)
            self.assertEqual(result.returncode, 7, result.stderr)

    def test_scope(self):
        common = Path('skills/common-conventions/scripts/changed-files.sh').resolve()
        kotlin = ['src/main/kotlin/Root.kt', 'app one/src/test/kotlin/주문 조회.kt']
        spring = ['src/main/resources/application.yml', 'app/src/main/resources/db/migration/V1__add.sql']
        with tempfile.TemporaryDirectory() as root:
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            for name in kotlin + spring + ['other.kt', 'src/main/resources/other.yml']:
                path = Path(root, name)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.touch()
            for stack, expected in [('kotlin', kotlin), ('spring', kotlin + spring)]:
                doc = self.files[f'skills/{stack}-conventions/SKILL.md']
                pattern = re.search(r"changed-files\.sh [^'\n]+ '([^']+)'", doc)[1]
                result = subprocess.check_output(['bash', common, '--all', '-z', pattern], cwd=root)
                self.assertCountEqual(result.decode().split('\0'), expected + [''])


if __name__ == '__main__':
    unittest.main()
