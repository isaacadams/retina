"""Replay the recorded decision without starting a browser or an LLM."""
import difflib
import json
import unittest
from pathlib import Path

from regression import bind, save_plan


class RecordedDecision(unittest.TestCase):
    def test_saved_plan_and_fresh_refs(self):
        root = Path(__file__).parent
        model = json.loads((root / 'checkout-agent.json').read_text())
        _, snapshot = model['prompt'].split('\n', 1)
        field, button = model['answer'].split()
        plan = save_plan(snapshot, f'fill {field} SAVE20\nclick {button}')
        self.assertEqual(plan, json.loads((root / 'discount.json').read_text()))
        changed = '- button "Apply" [ref=e10]\n- textbox "Code" [ref=e9]'
        self.assertEqual(bind(changed, plan), [['fill', '@e9', 'SAVE20'], ['click', '@e10']])
        with self.assertRaises(KeyError):
            bind('- textbox "Code" [ref=e9]', plan)

    def test_patch_matches_recorded_model_output(self):
        root = Path(__file__).parent / 'repair'
        before = (root / 'before.js').read_text()
        after = (root / 'pricing.js').read_text()
        diagnosis = json.loads((root / 'diagnosis.json').read_text())
        edit = json.loads((root / 'edit.json').read_text())
        self.assertIn(before, diagnosis['prompt'])
        removed = [line for line in before.splitlines() if line not in after.splitlines()]
        self.assertEqual(len(removed), 1)
        original = removed[0].strip()
        self.assertIn(original, diagnosis['answer'])
        self.assertEqual(before.replace(original, edit['answer']), after)
        diff = difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                    'a/pricing.js', 'b/pricing.js', n=1)
        self.assertEqual(''.join(diff), (root / 'fix.diff').read_text())

    def test_wrong_controls_and_unexpected_actions(self):
        snapshot = '- button "Apply" [ref=e1]\n- textbox "Code" [ref=e2]'
        for proposal in ['fill @e1 SAVE20\nclick @e2', 'fill @e3 SAVE20\nclick @e1',
                         'fill @e2 SAVE20\nclick @e1\nclick @e1', 'open example.org']:
            with self.subTest(proposal=proposal), self.assertRaises((ValueError, KeyError)):
                save_plan(snapshot, proposal)


if __name__ == '__main__':
    unittest.main()
