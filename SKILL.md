---
name: naturalize-zh
description: Rewrite, polish, diagnose, compare, or score Chinese text for naturalness and template-expression risk. Use when Codex needs to make Chinese prose sound natural, specific, and context-aware; reduce formulaic AI-like phrasing, stiff transitions, marketing cliches, bureaucratic language, or mechanical rhythm; preserve facts and intent; or explain why a passage sounds machine-written without claiming AI-detector certainty.
---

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
