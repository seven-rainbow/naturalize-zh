#!/usr/bin/env python3
"""Scan Chinese text for formulaic or machine-like writing patterns."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Finding:
    category: str
    severity: str
    pattern: str
    excerpt: str
    suggestion: str


PATTERNS = [
    (
        "inflated_importance",
        "medium",
        r"至关重要|不可或缺|具有重要意义|关键作用|深远影响",
        "Replace broad importance claims with a concrete consequence.",
    ),
    (
        "vague_expansion",
        "medium",
        r"全方位|多维度|深层次|系统性|持续赋能|全面提升",
        "Name the specific scope or remove the vague modifier.",
    ),
    (
        "generic_outcome",
        "medium",
        r"提升效率|优化体验|促进发展|实现价值|推动创新|增强竞争力",
        "Explain who benefits and what changes, if the source supports it.",
    ),
    (
        "marketing_cliche",
        "high",
        r"重塑|赋能|打造闭环|助力增长|激发潜能|开启新篇章|焕新升级",
        "Replace hype with plain benefit or evidence.",
    ),
    (
        "bureaucratic_cliche",
        "high",
        r"高度重视|扎实推进|持续深化|切实加强|形成合力|落地见效",
        "Use direct actions, owners, and outcomes where possible.",
    ),
    (
        "generic_opening",
        "low",
        r"随着.{0,12}发展|在当今.{0,12}中|毋庸置疑|众所周知",
        "Cut throat-clearing and start with the actual point.",
    ),
    (
        "generic_conclusion",
        "medium",
        r"总之|综上所述|在未来的发展中|展望未来",
        "Use a specific conclusion or remove the generic wrap-up.",
    ),
    (
        "parallel_cadence",
        "medium",
        r"一方面.{0,80}另一方面|不仅.{0,80}还|既.{0,80}又",
        "Break repeated balanced structures and vary sentence rhythm.",
    ),
    (
        "transition_chain",
        "low",
        r"首先|其次|此外|最后|与此同时",
        "Use only transitions that clarify logic.",
    ),
]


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


def scan(text: str) -> list[Finding]:
    findings: list[Finding] = []
    for category, severity, pattern, suggestion in PATTERNS:
        for match in re.finditer(pattern, text):
            findings.append(
                Finding(
                    category=category,
                    severity=severity,
                    pattern=match.group(0),
                    excerpt=excerpt(text, match.start(), match.end()),
                    suggestion=suggestion,
                )
            )
    return findings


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
