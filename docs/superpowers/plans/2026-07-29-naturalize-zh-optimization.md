# Naturalize ZH Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Improve the `naturalize-zh` skill workflow, replace keyword-only audit scoring with context-aware template-risk analysis, and add deterministic regression tests.

**Architecture:** Keep the repository as one installable skill. Refactor the standard-library audit script around immutable rule definitions, structured findings, overlap removal, threshold-based contextual rules, and a three-part risk score; then align the skill instructions, references, UI metadata, and README with that behavior.

**Tech Stack:** Python 3.10+ standard library (`argparse`, `dataclasses`, `json`, `pathlib`, `re`, `unittest`), Markdown, YAML

## Global Constraints

- Keep the repository installable by copying it to `~/.codex/skills/naturalize-zh`.
- Do not add `.codex-plugin/plugin.json`, Hooks, MCP servers, Apps, network calls, or runtime dependencies.
- Keep the `light`, `standard`, and `deep` rewrite modes.
- Keep the CLI inputs `--text`, `--file`, and stdin, plus Markdown and JSON output.
- Keep the JSON top-level fields `score`, `finding_count`, and `findings`; new fields must be additive.
- Treat `score` as an inverse template-expression risk score, not overall writing quality or AI probability.
- Keep the audit script diagnostic-only; it must not rewrite text.
- Default skill responses to the rewritten text only; add diagnosis or change notes only when requested.
- Preserve facts, numbers, dates, qualifiers, terminology, causality, and uncertainty during rewriting.

---

## File Structure

- Modify `scripts/naturalize_audit.py`: own rule definitions, matching, overlap removal, scoring, rendering, input validation, and CLI behavior.
- Create `tests/__init__.py`: make the test directory importable for standard-library discovery.
- Create `tests/fixtures/clean.txt`: representative natural prose with legitimate transitions and technical wording.
- Create `tests/fixtures/formulaic.txt`: repeated marketing, bureaucratic, and transition patterns.
- Create `tests/test_naturalize_audit.py`: unit and CLI regression tests using `unittest`.
- Modify `SKILL.md`: define the context-first rewrite workflow, fact check, resource routing, and output contract.
- Modify `references/patterns-zh.md`: separate high-signal and context-dependent patterns and document false-positive boundaries.
- Modify `references/rewrite-playbook.md`: provide operational tactics by depth and scenario.
- Modify `references/scoring.md`: document the audit score semantics and interpretation.
- Modify `agents/openai.yaml`: keep UI metadata aligned with the updated default behavior.
- Modify `README.md`: update examples, audit semantics, compatibility, and verification instructions.

## Interfaces Used Across Tasks

`scripts/naturalize_audit.py` will expose these stable Python interfaces:

```python
@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    severity: str
    pattern: re.Pattern[str]
    suggestion: str
    min_occurrences: int = 1


@dataclass(frozen=True)
class Finding:
    rule_id: str
    category: str
    severity: str
    pattern: str
    excerpt: str
    suggestion: str
    start: int
    end: int


@dataclass(frozen=True)
class ScoreBreakdown:
    base_risk: int
    density_risk: int
    repetition_risk: int
    total_risk: int


def scan(text: str) -> list[Finding]: ...
def score_breakdown(findings: list[Finding], text: str) -> ScoreBreakdown: ...
def score(findings: list[Finding], text: str) -> int: ...
def render_markdown(findings: list[Finding], text: str) -> str: ...
def render_json(findings: list[Finding], text: str) -> str: ...
def read_input(args: argparse.Namespace) -> str: ...
def build_parser() -> argparse.ArgumentParser: ...
def main(argv: list[str] | None = None) -> int: ...
```

These names and field names must remain consistent in every task.

---

### Task 1: Context-Aware Rule Matching

**Files:**
- Modify: `scripts/naturalize_audit.py`
- Create: `tests/__init__.py`
- Create: `tests/fixtures/clean.txt`
- Create: `tests/fixtures/formulaic.txt`
- Create: `tests/test_naturalize_audit.py`

**Interfaces:**
- Consumes: existing `scan(text: str) -> list[Finding]` behavior.
- Produces: `Rule`, the expanded immutable `Finding`, `RULES`, and overlap-safe `scan(text)`.

- [ ] **Step 1: Add representative fixtures**

Create `tests/fixtures/clean.txt` with natural text that includes one legitimate transition and one precise importance statement:

```text
首先确认输入文件的编码。这个检查在迁移过程中起关键作用，因为编码错误会直接导致字段解析失败。确认无误后，再运行导入命令。
```

Create `tests/fixtures/formulaic.txt` with repeated contextual patterns and high-signal clichés:

```text
首先，我们要高度重视协同机制。其次，要持续深化多维度赋能。此外，还要扎实推进方案落地见效。最后，通过打造闭环助力增长，开启发展新篇章。
```

- [ ] **Step 2: Write failing matching tests**

Create `tests/test_naturalize_audit.py` with imports and focused assertions:

```python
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

    def test_formulaic_text_flags_repeated_transitions_and_high_signal_phrases(self) -> None:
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
```

- [ ] **Step 3: Run the matching tests and verify failure**

Run:

```powershell
python -m unittest tests.test_naturalize_audit.ScanTests -v
```

Expected: FAIL because the current `Finding` has no `rule_id`, `start`, or `end`, and a single `关键作用`/`首先` match is still emitted.

- [ ] **Step 4: Introduce immutable rules and findings**

Replace tuple-based `PATTERNS` with compiled `Rule` instances. Use `min_occurrences=2` for contextual rules and `1` for high-signal rules:

```python
@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    severity: str
    pattern: re.Pattern[str]
    suggestion: str
    min_occurrences: int = 1


@dataclass(frozen=True)
class Finding:
    rule_id: str
    category: str
    severity: str
    pattern: str
    excerpt: str
    suggestion: str
    start: int
    end: int


RULES = (
    Rule(
        "inflated-importance",
        "inflated_importance",
        "medium",
        re.compile(r"至关重要|不可或缺|具有重要意义|关键作用|深远影响"),
        "说明具体影响；如果上下文已经给出后果，可保留必要的强调。",
        min_occurrences=2,
    ),
    Rule(
        "vague-expansion",
        "vague_expansion",
        "medium",
        re.compile(r"全方位|多维度|深层次|系统性|持续赋能|全面提升"),
        "说明具体范围，无法说明时删去空泛修饰。",
    ),
    Rule(
        "generic-outcome",
        "generic_outcome",
        "medium",
        re.compile(r"提升效率|优化体验|促进发展|实现价值|推动创新|增强竞争力"),
        "在原文有依据时，说明谁受益以及发生了什么变化。",
    ),
    Rule(
        "marketing-cliche",
        "marketing_cliche",
        "high",
        re.compile(r"重塑|赋能|打造闭环|助力增长|激发潜能|开启新篇章|焕新升级"),
        "用具体收益或已有证据替代宣传口号。",
    ),
    Rule(
        "bureaucratic-cliche",
        "bureaucratic_cliche",
        "high",
        re.compile(r"高度重视|扎实推进|持续深化|切实加强|形成合力|落地见效"),
        "尽量写明负责人、动作和结果。",
    ),
    Rule(
        "generic-opening",
        "generic_opening",
        "low",
        re.compile(r"随着.{0,12}发展|在当今.{0,12}中|毋庸置疑|众所周知"),
        "删去铺垫，直接进入正文。",
    ),
    Rule(
        "generic-conclusion",
        "generic_conclusion",
        "medium",
        re.compile(r"总之|综上所述|在未来的发展中|展望未来"),
        "改成具体结论，或删除没有新增信息的收尾。",
    ),
    Rule(
        "parallel-cadence",
        "parallel_cadence",
        "medium",
        re.compile(r"一方面.{0,80}另一方面|不仅.{0,80}还|既.{0,80}又"),
        "减少连续对称句式，并按真实逻辑组织句子。",
        min_occurrences=2,
    ),
    Rule(
        "transition-chain",
        "transition_chain",
        "low",
        re.compile(r"首先|其次|此外|最后|与此同时"),
        "只保留真正帮助读者理解逻辑的转折词。",
        min_occurrences=2,
    ),
)
```

- [ ] **Step 5: Implement threshold filtering and overlap removal**

Add a private overlap helper and replace `scan`:

```python
def _overlaps(left: Finding, right: Finding) -> bool:
    return left.start < right.end and right.start < left.end


def scan(text: str) -> list[Finding]:
    candidates: list[Finding] = []
    for rule in RULES:
        matches = list(rule.pattern.finditer(text))
        if len(matches) < rule.min_occurrences:
            continue
        for match in matches:
            candidates.append(
                Finding(
                    rule_id=rule.rule_id,
                    category=rule.category,
                    severity=rule.severity,
                    pattern=match.group(0),
                    excerpt=excerpt(text, match.start(), match.end()),
                    suggestion=rule.suggestion,
                    start=match.start(),
                    end=match.end(),
                )
            )

    severity_rank = {"low": 1, "medium": 2, "high": 3}
    candidates.sort(
        key=lambda item: (
            item.start,
            -severity_rank[item.severity],
            -(item.end - item.start),
            item.rule_id,
        )
    )
    accepted: list[Finding] = []
    for candidate in candidates:
        if any(_overlaps(candidate, existing) for existing in accepted):
            continue
        accepted.append(candidate)
    return sorted(accepted, key=lambda item: (item.start, item.end, item.rule_id))
```

- [ ] **Step 6: Run matching tests**

Run:

```powershell
python -m unittest tests.test_naturalize_audit.ScanTests -v
```

Expected: all four `ScanTests` pass.

- [ ] **Step 7: Commit context-aware matching**

```powershell
git add scripts/naturalize_audit.py tests
git commit -m "feat: make audit matching context aware"
```

---

### Task 2: Density and Repetition Risk Scoring

**Files:**
- Modify: `scripts/naturalize_audit.py`
- Modify: `tests/test_naturalize_audit.py`

**Interfaces:**
- Consumes: `Finding` and `scan(text)` from Task 1.
- Produces: `ScoreBreakdown`, `score_breakdown`, compatible `score`, `render_json`, and updated `render_markdown`.

- [ ] **Step 1: Add failing scoring and rendering tests**

Append:

```python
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
```

- [ ] **Step 2: Run scoring tests and verify failure**

Run:

```powershell
python -m unittest tests.test_naturalize_audit.ScoreTests -v
```

Expected: FAIL because `ScoreBreakdown` and `render_json` do not exist and Markdown still labels the value as estimated naturalness.

- [ ] **Step 3: Implement the three-part risk calculation**

Use explicit bounded components:

```python
@dataclass(frozen=True)
class ScoreBreakdown:
    base_risk: int
    density_risk: int
    repetition_risk: int
    total_risk: int


SEVERITY_POINTS = {"low": 2, "medium": 5, "high": 9}
REPETITION_POINTS = {"low": 1, "medium": 2, "high": 4}


def _effective_length(text: str) -> int:
    return max(1, len(re.sub(r"\s+", "", text)))


def score_breakdown(findings: list[Finding], text: str) -> ScoreBreakdown:
    base_risk = min(
        55,
        sum(SEVERITY_POINTS[item.severity] for item in findings),
    )
    matches_per_100_chars = len(findings) * 100 / _effective_length(text)
    density_risk = min(20, round(matches_per_100_chars * 2))

    counts: dict[str, int] = {}
    severity_by_rule: dict[str, str] = {}
    for item in findings:
        counts[item.rule_id] = counts.get(item.rule_id, 0) + 1
        severity_by_rule[item.rule_id] = item.severity
    repetition_risk = min(
        25,
        sum(
            max(0, count - 1) * REPETITION_POINTS[severity_by_rule[rule_id]]
            for rule_id, count in counts.items()
        ),
    )
    total_risk = min(100, base_risk + density_risk + repetition_risk)
    return ScoreBreakdown(
        base_risk=base_risk,
        density_risk=density_risk,
        repetition_risk=repetition_risk,
        total_risk=total_risk,
    )


def score(findings: list[Finding], text: str) -> int:
    return 100 - score_breakdown(findings, text).total_risk
```

- [ ] **Step 4: Add stable JSON and Chinese Markdown renderers**

Implement additive JSON output:

```python
def render_json(findings: list[Finding], text: str) -> str:
    breakdown = score_breakdown(findings, text)
    return json.dumps(
        {
            "score": 100 - breakdown.total_risk,
            "finding_count": len(findings),
            "score_breakdown": asdict(breakdown),
            "findings": [asdict(item) for item in findings],
        },
        ensure_ascii=False,
        indent=2,
    )
```

Update `render_markdown` to begin with:

```python
breakdown = score_breakdown(findings, text)
inverse_score = 100 - breakdown.total_risk
lines = [
    "# 中文表达审计",
    "",
    f"模板化表达风险反向分：{inverse_score}/100",
    "",
    "> 分数越高，仅表示已识别的模板化表达风险越低；"
    "它不是整体写作质量评分，也不是 AI 生成概率。",
    "",
]
```

Use Chinese table headers `严重程度`、`类别`、`命中表达`、`修改建议`, and retain excerpts with character offsets.

- [ ] **Step 5: Route CLI JSON through `render_json`**

Replace the inline `json.dumps` branch in `main` with:

```python
if args.format == "json":
    print(render_json(findings, text))
else:
    print(render_markdown(findings, text))
```

- [ ] **Step 6: Run all scoring and matching tests**

Run:

```powershell
python -m unittest tests.test_naturalize_audit -v
```

Expected: all `ScanTests` and `ScoreTests` pass.

- [ ] **Step 7: Commit risk scoring**

```powershell
git add scripts/naturalize_audit.py tests/test_naturalize_audit.py
git commit -m "feat: score template expression risk"
```

---

### Task 3: Predictable CLI Inputs and Errors

**Files:**
- Modify: `scripts/naturalize_audit.py`
- Modify: `tests/test_naturalize_audit.py`

**Interfaces:**
- Consumes: renderers from Task 2.
- Produces: `InputError`, `build_parser`, validated `read_input`, and testable `main(argv=None)`.

- [ ] **Step 1: Add failing CLI tests**

Append:

```python
class CliTests(unittest.TestCase):
    def run_cli(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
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
```

- [ ] **Step 2: Run CLI tests and verify failure**

Run:

```powershell
python -m unittest tests.test_naturalize_audit.CliTests -v
```

Expected: FAIL on mutual exclusion, empty input, clean file errors, and the testable `main` signature.

- [ ] **Step 3: Add parser and input validation**

Implement:

```python
class InputError(ValueError):
    pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--text", help="要扫描的文本。")
    sources.add_argument("--file", help="要扫描的 UTF-8 文本文件。")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    return parser


def read_input(args: argparse.Namespace) -> str:
    if args.text is not None:
        text = args.text
    elif args.file is not None:
        try:
            text = Path(args.file).read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"文件不是有效的 UTF-8：{args.file}") from exc
        except OSError as exc:
            raise InputError(f"无法读取文件：{args.file}") from exc
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        raise InputError("请通过 --text、--file 或标准输入提供文本。")

    if not text.strip():
        raise InputError("输入文本不能为空。")
    return text
```

- [ ] **Step 4: Make `main` return clean exit codes**

Replace `main` with:

```python
def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        text = read_input(args)
    except InputError as exc:
        parser.error(str(exc))

    findings = scan(text)
    output = (
        render_json(findings, text)
        if args.format == "json"
        else render_markdown(findings, text)
    )
    print(output)
    return 0
```

Keep:

```python
if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Run the complete test suite**

Run:

```powershell
python -m unittest discover -s tests -v
```

Expected: all tests pass, including subprocess exit codes and UTF-8 error handling.

- [ ] **Step 6: Commit CLI behavior**

```powershell
git add scripts/naturalize_audit.py tests/test_naturalize_audit.py
git commit -m "fix: make audit CLI errors predictable"
```

---

### Task 4: Skill Workflow and Reference Alignment

**Files:**
- Modify: `SKILL.md`
- Modify: `references/patterns-zh.md`
- Modify: `references/rewrite-playbook.md`
- Modify: `references/scoring.md`
- Modify: `agents/openai.yaml`

**Interfaces:**
- Consumes: rule categories and score semantics implemented in Tasks 1–3.
- Produces: a concise context-first workflow and references that match actual audit behavior.

- [ ] **Step 1: Rewrite `SKILL.md` around the five-step workflow**

Keep frontmatter limited to `name` and `description`. Update the description so explicit triggers include rewriting, polishing, diagnosing machine-like Chinese, comparing versions, and scoring template-expression risk.

Use this body structure:

```markdown
# Naturalize Chinese Text

Improve Chinese prose without inventing facts or flattening necessary technical language.

## Workflow

1. Infer purpose, audience, channel, and tone from the request and source. If context is missing, use clear, restrained general written Chinese.
2. Select `light`, `standard`, or `deep`; default to `standard`.
3. Diagnose patterns in context. Treat matches as editing clues, not proof that text is AI-generated.
4. Rewrite in this order: remove empty framing, restore concrete actors and actions, repair logic, then adjust rhythm and wording.
5. Compare against the source and verify facts, numbers, dates, qualifiers, proper nouns, terminology, causality, and uncertainty.

## Safety Boundaries

- Do not add facts, evidence, citations, examples, personal experience, data, organizations, results, or credentials.
- Do not strengthen conclusions beyond the source.
- Do not remove necessary qualifications or replace exact terms with inaccurate colloquial wording.
- Do not promise AI-detector evasion or describe the audit score as AI probability.

## Output

Return only the rewritten text by default.

When the user asks for diagnosis, scoring, comparison, or an explanation, include only the requested analysis. When the user explicitly asks for only the final text, add no heading or commentary.

## Resource Routing

- Read `references/patterns-zh.md` for diagnosis, false-positive boundaries, or change explanations.
- Read `references/rewrite-playbook.md` for rewrite depth and scenario-specific decisions.
- Read `references/scoring.md` for evaluation, scoring, or version comparison.
- Run `scripts/naturalize_audit.py` on longer text or when the user requests deterministic pattern scanning.
```

- [ ] **Step 2: Separate pattern evidence from false-positive boundaries**

Revise `references/patterns-zh.md` to contain:

- High-signal patterns matching the five high-signal rule families in `RULES`.
- Context-dependent patterns for `inflated-importance`, `parallel-cadence`, and `transition-chain`.
- A “Do not flag mechanically” section covering legitimate formal language, precise technical consequences, quotations, required policy wording, and an isolated transition.
- Chinese before/after examples where the revision does not add unsupported specifics.

Explicitly state that the audit script cannot understand every context and its findings require editorial judgment.

- [ ] **Step 3: Make the rewrite playbook operational**

Revise `references/rewrite-playbook.md` so each depth defines:

- Allowed structural changes.
- Required preservation checks.
- Conditions for choosing that depth.
- One short Chinese example.

For business, technical, academic, self-media, résumé/application, and marketing writing, list what to preserve, what to change first, and what not to invent.

- [ ] **Step 4: Align the scoring reference with implementation**

Replace the general 100-point naturalness rubric in `references/scoring.md` with:

```markdown
# Template-Expression Risk Score

The script reports an inverse risk score from 0 to 100. A higher score means only that the built-in rules found less template-like wording.

The score combines:

- Base risk from finding severity.
- Density risk from findings relative to non-whitespace text length.
- Repetition risk from repeated findings under the same rule.

It does not measure factual accuracy, overall writing quality, authorship, or AI probability. A score of 100 means “no configured rule matched,” not “perfect writing.”
```

Document broad interpretation bands without claiming calibrated probabilities:

- `90–100`: few or no configured risks.
- `70–89`: some expressions deserve review.
- `40–69`: repeated or dense template patterns.
- `0–39`: extensive configured patterns; manual review recommended.

- [ ] **Step 5: Align UI metadata**

Keep `display_name` and `short_description`. Change `default_prompt` to reflect the new default output:

```yaml
interface:
  display_name: "Naturalize ZH"
  short_description: "中文文本自然化与机器腔审校"
  default_prompt: "Use $naturalize-zh to rewrite this Chinese text naturally, preserve every factual claim, and return only the rewritten text."

policy:
  allow_implicit_invocation: true
```

- [ ] **Step 6: Validate skill structure**

Run the official validator from the installed `skill-creator` skill:

```powershell
python "$env:USERPROFILE\.codex\skills\.system\skill-creator\scripts\quick_validate.py" .
```

Expected: validator reports the skill as valid.

- [ ] **Step 7: Scan documentation for contradictory claims**

Run:

```powershell
rg -n "AI.*概率|AI.*检测|自然度评分|默认输出|主要调整|保留/不确定" SKILL.md references agents
```

Expected: no claim calls the audit score an AI probability or overall naturalness score; no remaining default output block requires adjustment notes.

- [ ] **Step 8: Commit skill and reference changes**

```powershell
git add SKILL.md references agents/openai.yaml
git commit -m "docs: sharpen naturalize-zh workflow"
```

---

### Task 5: README, Full Validation, and Final Review

**Files:**
- Modify: `README.md`
- Verify: `SKILL.md`
- Verify: `scripts/naturalize_audit.py`
- Verify: `tests/test_naturalize_audit.py`

**Interfaces:**
- Consumes: final CLI behavior, score semantics, and skill output contract.
- Produces: accurate user onboarding and a fully validated repository.

- [ ] **Step 1: Update README behavior and examples**

Make these exact content changes:

- Keep both installation methods and the current directory overview.
- Change the basic example to say the default result contains only rewritten text.
- Explain that diagnosis and modification notes are opt-in.
- Keep examples for `light`, `standard`, and `deep`.
- Replace “估算自然度评分” with “模板化表达风险反向分”.
- State that a high score is not proof of human authorship, factual correctness, or overall quality.
- Add `python -m unittest discover -s tests -v` under a development verification section.
- Keep the explicit warning against invented facts and AI-detector bypass claims.

- [ ] **Step 2: Run the audit against both fixtures**

Run:

```powershell
python scripts/naturalize_audit.py --file tests/fixtures/clean.txt --format json
python scripts/naturalize_audit.py --file tests/fixtures/formulaic.txt --format json
```

Expected:

- Both commands exit `0` and output valid JSON.
- `clean.txt` has no `transition-chain` or `inflated-importance` finding.
- `formulaic.txt` includes `transition-chain`, `bureaucratic-cliche`, and `marketing-cliche`.
- The formulaic fixture has a lower `score` than the clean fixture.

- [ ] **Step 3: Run all automated tests**

Run:

```powershell
python -m unittest discover -s tests -v
```

Expected: all tests pass.

- [ ] **Step 4: Run official skill validation**

Run:

```powershell
python "$env:USERPROFILE\.codex\skills\.system\skill-creator\scripts\quick_validate.py" .
```

Expected: validator reports the skill as valid.

- [ ] **Step 5: Run repository hygiene checks**

Run:

```powershell
git diff --check
rg -n "TB[D]|TO[DO]|implement[ ]later|fill[ ]in[ ]details" SKILL.md references scripts tests README.md
git status --short
```

Expected:

- `git diff --check` prints nothing.
- Placeholder scan prints nothing.
- `git status --short` lists only the intended README change before the final commit.

- [ ] **Step 6: Review the complete diff against the design**

Run:

```powershell
git diff HEAD~4 -- SKILL.md agents/openai.yaml references scripts tests README.md
```

Verify:

- Every finding has a stable rule ID and offsets.
- Context-dependent rules require repetition.
- Score components are bounded and documented.
- JSON compatibility fields remain present.
- CLI failures return code `2` without a traceback.
- Default skill output is rewritten text only.
- No runtime dependency or plugin manifest was added.

- [ ] **Step 7: Commit README and final alignment**

```powershell
git add README.md
git commit -m "docs: update naturalize-zh usage"
```

- [ ] **Step 8: Confirm clean final state**

Run:

```powershell
git status --short
git log -5 --oneline
```

Expected: working tree is clean and the five implementation commits appear above the design and plan commits.
