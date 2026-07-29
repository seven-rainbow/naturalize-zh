from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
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

    def test_overlap_keeps_stronger_more_useful_rule(self) -> None:
        findings = naturalize_audit.scan("平台持续赋能团队。")
        self.assertEqual(1, len(findings))
        self.assertEqual("marketing-cliche", findings[0].rule_id)
        self.assertEqual("赋能", findings[0].pattern)


class ScoreTests(unittest.TestCase):
    def test_score_stays_in_range(self) -> None:
        for text in ("普通文本。", "高度重视 " * 100):
            findings = naturalize_audit.scan(text)
            self.assertGreaterEqual(naturalize_audit.score(findings, text), 0)
            self.assertLessEqual(naturalize_audit.score(findings, text), 100)

    def test_repetition_lowers_score_more_than_one_high_signal_match(self) -> None:
        single = "团队高度重视项目。"
        repeated = "团队高度重视项目，并持续深化协作，扎实推进落实。"
        self.assertGreater(
            naturalize_audit.score(naturalize_audit.scan(single), single),
            naturalize_audit.score(naturalize_audit.scan(repeated), repeated),
        )

    def test_long_dense_text_is_not_rewarded_for_length(self) -> None:
        dense = ("团队高度重视并扎实推进，持续深化工作。") * 30
        padded = dense + ("普通说明文字。" * 30)
        dense_score = naturalize_audit.score(naturalize_audit.scan(dense), dense)
        padded_score = naturalize_audit.score(naturalize_audit.scan(padded), padded)
        self.assertLessEqual(dense_score, padded_score)
        self.assertLess(dense_score, 50)

    def test_json_keeps_compatible_fields_and_adds_breakdown(self) -> None:
        text = "团队高度重视这项工作。"
        payload = json.loads(
            naturalize_audit.render_json(naturalize_audit.scan(text), text)
        )
        self.assertIn("score", payload)
        self.assertIn("finding_count", payload)
        self.assertIn("findings", payload)
        self.assertIn("score_breakdown", payload)
        self.assertEqual("bureaucratic-cliche", payload["findings"][0]["rule_id"])
        self.assertEqual(2, payload["findings"][0]["start"])

    def test_markdown_explains_score_semantics_in_chinese(self) -> None:
        output = naturalize_audit.render_markdown([], "表达清楚。")
        self.assertIn("模板化表达风险", output)
        self.assertNotIn("Estimated naturalness", output)


class CliTests(unittest.TestCase):
    def run_cli(
        self, *args: str, stdin: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=stdin,
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=ROOT,
            check=False,
        )

    def test_text_json_output(self) -> None:
        result = self.run_cli("--text", "团队高度重视项目。", "--format", "json")
        self.assertEqual(0, result.returncode, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("score_breakdown", payload)

    def test_stdin_markdown_output(self) -> None:
        result = self.run_cli(stdin="表达清楚。")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("模板化表达风险反向分", result.stdout)

    def test_missing_input_source_has_distinct_error(self) -> None:
        args = naturalize_audit.build_parser().parse_args([])
        fake_stdin = mock.Mock()
        fake_stdin.isatty.return_value = True
        with mock.patch.object(naturalize_audit.sys, "stdin", fake_stdin):
            with self.assertRaisesRegex(
                naturalize_audit.InputError,
                "请通过 --text、--file 或标准输入提供文本",
            ):
                naturalize_audit.read_input(args)

    def test_text_and_file_are_mutually_exclusive(self) -> None:
        result = self.run_cli("--text", "文本", "--file", "input.txt")
        self.assertEqual(2, result.returncode)
        self.assertIn("not allowed with argument", result.stderr)

    def test_missing_file_is_a_clean_error(self) -> None:
        result = self.run_cli("--file", "missing-input.txt")
        self.assertEqual(2, result.returncode)
        self.assertIn("无法读取文件", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty_input_is_rejected(self) -> None:
        result = self.run_cli("--text", "   ")
        self.assertEqual(2, result.returncode)
        self.assertIn("输入文本不能为空", result.stderr)

    def test_invalid_utf8_is_a_clean_error(self) -> None:
        with tempfile.NamedTemporaryFile(dir=ROOT, suffix=".txt", delete=False) as handle:
            handle.write(b"\xff\xfe")
            path = Path(handle.name)
        try:
            result = self.run_cli("--file", str(path))
        finally:
            path.unlink(missing_ok=True)
        self.assertEqual(2, result.returncode)
        self.assertIn("不是有效的 UTF-8", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_utf8_from_redirected_stdin_is_a_clean_error(self) -> None:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT)],
            input=b"\xff\xfe",
            capture_output=True,
            cwd=ROOT,
            check=False,
        )
        stderr = result.stderr.decode("utf-8", errors="replace")
        self.assertEqual(2, result.returncode)
        self.assertIn("标准输入不是有效的 UTF-8", stderr)
        self.assertNotIn("Traceback", stderr)
