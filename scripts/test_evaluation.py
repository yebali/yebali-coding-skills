"""Exercise CLI selection without network access or installed agent tools."""
import json
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
from unittest.mock import patch

from evaluate import run_cli
from evaluate_batch import fixture
from evaluate_edits import FIXED, snapshot
from evaluate_readability import choice, samples


class ModelSelection(unittest.TestCase):
    def test_requires_explicit_model(self):
        for script in ('evaluate.py', 'evaluate_edits.py', 'evaluate_readability.py'):
            for args in ([], ['--model', ' '], ['--model', 'default'], ['--model', 'auto']):
                with self.subTest(script=script, args=args):
                    result = subprocess.run([sys.executable, '-B', 'scripts/' + script, 'codex', *args],
                                            text=True, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn('--model', result.stderr)

    @patch('evaluate.subprocess.run')
    def test_explicit_model_survives_both_modes(self, run):
        for runtime, output in [('claude', '{"result":"ok"}'),
                                ('codex', '{"item":{"type":"agent_message","text":"ok"}}')]:
            run.return_value = subprocess.CompletedProcess([], 0, output)
            for edit in (False, True):
                model = 'chosen-writer' if edit else 'chosen-reviewer'
                answer, _, _ = run_cli(runtime, 'task', '.', 5, model=model, edit=edit)
                command = run.call_args.args[0]
                self.assertEqual(command[0], runtime)
                self.assertEqual(command.count('--model'), 1)
                self.assertEqual(command[command.index('--model') + 1], model)
                self.assertEqual(answer, 'ok')

    @patch('evaluate.subprocess.run')
    def test_unavailable_model_never_retries_with_default(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, '', 'unavailable model')
        with self.assertRaisesRegex(RuntimeError, 'unavailable model'):
            run_cli('codex', 'task', '.', 5, model='unavailable')
        run.assert_called_once()


class Experiments(unittest.TestCase):
    @patch('evaluate_batch.LAYOUT', [(2, 1), (1, 2)])
    def test_helper_uses_frozen_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = fixture(root)
            late = root / 'module 0/src/main/kotlin/Late.kt'
            late.write_text('fun late() = 1')
            expected = snapshot(root)
            for action in ('list', 'fix', 'fix'):
                report = json.loads(subprocess.check_output([sys.executable, '-B', 'batch.py', action], cwd=root))
                self.assertEqual((report['total'], report['main']), (6, 3))
                if action == 'fix':
                    expected.update({k: FIXED.encode() for k in baseline if '/main/' in k})
                self.assertEqual(snapshot(root), expected)

    def test_readability_results_name_the_variant_in_both_orders(self):
        for rule, label in [('KTD-1', 'named'), ('KTD-6', 'qualified')]:
            self.assertEqual(choice(rule, 'B', False), label)
            self.assertEqual(choice(rule, 'A', True), label)
            self.assertEqual(choice(rule, 'tie', True), 'tie')

    def test_readability_pairs_are_blind(self):
        _, pairs = samples()
        self.assertEqual(set(pairs), {'KTD-1', 'KTD-4', 'KTD-5', 'KTD-6', 'KTD-9'})
        for first, second in pairs.values():
            self.assertNotEqual(first, second)
            self.assertTrue(all(v.startswith('class Example(') and 'KTD-' not in v for v in (first, second)))
