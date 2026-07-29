from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import naturalize_audit


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
SCRIPT = ROOT / "scripts" / "naturalize_audit.py"


class ScanTests(unittest.TestCase):
    def test_clean_context_does_not_flag_single_transition_or_key_role(self) -> None:
        text = (FIXTURES / "clean.txt").read_text(encoding="utf-8")
        rule_ids = {item.rule_id for item in naturalize_audit.scan(text)}
        self.assertNotIn("transition-chain", rule_ids)
        self.assertNotIn("inflated-importance", rule_ids)

    def test_formulaic_text_flags_repeated_transitions_and_high_signal_phrases(
        self,
    ) -> None:
        text = (FIXTURES / "formulaic.txt").read_text(encoding="utf-8")
        rule_ids = {item.rule_id for item in naturalize_audit.scan(text)}
        self.assertIn("transition-chain", rule_ids)
        self.assertIn("bureaucratic-cliche", rule_ids)
        self.assertIn("marketing-cliche", rule_ids)

    def test_findings_include_stable_id_and_offsets(self) -> None:
        text = "团队高度重视这项工作。"
        finding = naturalize_audit.scan(text)[0]
        self.assertEqual("bureaucratic-cliche", finding.rule_id)
        self.assertEqual("高度重视", text[finding.start:finding.end])
        self.assertGreater(finding.end, finding.start)

    def test_overlapping_matches_are_not_counted_twice(self) -> None:
        findings = naturalize_audit.scan("项目需要持续深化协作。")
        spans = [(item.start, item.end) for item in findings]
        self.assertEqual(len(spans), len(set(spans)))
