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


SEVERITY_POINTS = {"low": 3, "medium": 7, "high": 12}


def read_input(args: argparse.Namespace) -> str:
    if args.text:
        return args.text
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    if not sys.stdin.isatty():
        return sys.stdin.read()
    raise SystemExit("Provide --text, --file, or stdin input.")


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


def score(findings: list[Finding], text: str) -> int:
    penalty = sum(SEVERITY_POINTS[item.severity] for item in findings)
    length_factor = max(1, len(text) // 600)
    adjusted = penalty // length_factor
    return max(0, min(100, 100 - adjusted))


def render_markdown(findings: list[Finding], text: str) -> str:
    naturalness = score(findings, text)
    lines = [f"# Naturalize Audit", "", f"Estimated naturalness score: {naturalness}/100", ""]
    if not findings:
        lines.append("No high-signal machine-tone patterns found.")
        return "\n".join(lines)

    lines.append("| Severity | Category | Pattern | Suggestion |")
    lines.append("| --- | --- | --- | --- |")
    for item in findings:
        lines.append(
            f"| {item.severity} | {item.category} | {item.pattern} | {item.suggestion} |"
        )
    lines.append("")
    lines.append("## Excerpts")
    for item in findings[:20]:
        lines.append(f"- `{item.pattern}`: {item.excerpt}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", help="Text to scan.")
    parser.add_argument("--file", help="UTF-8 text file to scan.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args()

    text = read_input(args)
    findings = scan(text)
    naturalness = score(findings, text)

    if args.format == "json":
        print(
            json.dumps(
                {
                    "score": naturalness,
                    "finding_count": len(findings),
                    "findings": [asdict(item) for item in findings],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(render_markdown(findings, text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
