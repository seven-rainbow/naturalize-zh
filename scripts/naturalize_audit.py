#!/usr/bin/env python3
"""Scan Chinese text for formulaic or machine-like writing patterns."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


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


SEVERITY_POINTS = {"low": 2, "medium": 5, "high": 9}
REPETITION_POINTS = {"low": 1, "medium": 2, "high": 4}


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
        try:
            stdin_buffer = getattr(sys.stdin, "buffer", None)
            text = (
                stdin_buffer.read().decode("utf-8")
                if stdin_buffer is not None
                else sys.stdin.read()
            )
        except UnicodeDecodeError as exc:
            raise InputError("标准输入不是有效的 UTF-8。") from exc
    else:
        raise InputError("请通过 --text、--file 或标准输入提供文本。")

    if not text.strip():
        raise InputError("输入文本不能为空。")
    return text


def excerpt(text: str, start: int, end: int, width: int = 28) -> str:
    left = max(0, start - width)
    right = min(len(text), end + width)
    return text[left:right].replace("\n", " ").strip()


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
            -severity_rank[item.severity],
            -(item.end - item.start),
            item.start,
            item.rule_id,
        )
    )
    accepted: list[Finding] = []
    for candidate in candidates:
        if any(_overlaps(candidate, existing) for existing in accepted):
            continue
        accepted.append(candidate)
    return sorted(accepted, key=lambda item: (item.start, item.end, item.rule_id))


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


def render_markdown(findings: list[Finding], text: str) -> str:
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
    if not findings:
        lines.append("未发现已配置规则覆盖的模板化表达风险。")
        return "\n".join(lines)

    lines.append("| 严重程度 | 类别 | 命中表达 | 修改建议 |")
    lines.append("| --- | --- | --- | --- |")
    for item in findings:
        lines.append(
            f"| {item.severity} | {item.category} | {item.pattern} | {item.suggestion} |"
        )
    lines.append("")
    lines.append("## 上下文")
    for item in findings[:20]:
        lines.append(
            f"- `{item.pattern}`（字符 {item.start}–{item.end}）：{item.excerpt}"
        )
    return "\n".join(lines)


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


if __name__ == "__main__":
    raise SystemExit(main())
