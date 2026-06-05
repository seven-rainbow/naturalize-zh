---
name: naturalize-zh
description: Chinese text naturalization and machine-tone editing. Use when Codex needs to rewrite Chinese text to sound more natural, human-edited, specific, and context-aware; reduce formulaic AI writing patterns, generic summaries, stiff transitions, marketing cliches, bureaucratic phrasing, or mechanical rhythm; preserve facts and intent; and avoid promising AI-detector bypasses.
---

# Naturalize Chinese Text

Use this skill to make Chinese text read like it was written or edited by a careful human. Improve naturalness, rhythm, specificity, and tone while preserving facts and intent.

Do not promise to bypass AI detectors. Do not invent facts, citations, personal experiences, data, examples, dates, organizations, results, or credentials. If the source text lacks detail, either keep the statement general or mark the gap.

## Workflow

1. Identify the text purpose, audience, channel, and expected tone.
2. Choose the rewrite depth:
   - `light`: remove obvious stiffness and filler while keeping structure.
   - `standard`: default; improve sentence rhythm, structure, and word choice.
   - `deep`: rebuild flow and phrasing while preserving all factual claims.
3. Scan for machine-tone patterns:
   - inflated importance claims, vague benefits, generic positive endings
   - repeated transitions, list-heavy rhythm, parallel slogans
   - stiff bureaucratic or marketing phrases
   - abstract nouns replacing concrete actions
   - unsupported specifics or suspiciously polished details
4. Rewrite by replacing generic claims with direct wording, varying sentence length, removing filler, and matching the user's context.
5. Verify factual preservation before responding.

## Output

Default response:

```markdown
改写后
...

主要调整
- ...

保留/不确定的信息
- ...
```

When the user asks for only the final text, output only the rewritten text.

When facts are uncertain, do not fill them in. Use wording such as `这里需要补充具体数据` only if the user asked for notes; otherwise keep the rewritten text neutral.

## Reference Use

- Read `references/patterns-zh.md` when diagnosing AI-like phrasing or explaining what changed.
- Read `references/rewrite-playbook.md` when choosing tone, rewrite depth, or scenario-specific tactics.
- Read `references/scoring.md` when the user asks for scoring, evaluation, comparison, or quality checks.
- Use `scripts/naturalize_audit.py` for deterministic scanning of longer text before rewriting.
