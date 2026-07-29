# Template-Expression Risk Score

The audit script reports an inverse risk score from 0 to 100. A higher score means only that the built-in rules found less template-like wording.

The score combines:

- Base risk from finding severity.
- Density risk from findings relative to non-whitespace text length.
- Repetition risk from repeated findings under the same rule.

All three components are bounded so one rule cannot reduce the score without limit. Context-dependent rules require repeated matches before they produce findings.

## Interpretation

- `90–100`: few or no configured risks.
- `70–89`: some expressions deserve review.
- `40–69`: repeated or dense template patterns.
- `0–39`: extensive configured patterns; manual review recommended.

Use the bands for triage and version comparison, not as calibrated probabilities.

## What the Score Does Not Measure

The score does not measure:

- Factual accuracy.
- Overall writing quality.
- Authorship or whether AI generated the text.
- Grammar, argument quality, originality, or audience fit outside the configured rules.

A score of `100` means “no configured rule matched,” not “perfect writing.” A lower score is a prompt for editorial review, not a verdict.

## Comparing Versions

When comparing two versions:

1. Confirm both preserve the same factual content.
2. Compare finding categories and excerpts, not only the total score.
3. Prefer the version that fits the audience and purpose, even if scores are close.
4. Do not improve a score by deleting necessary technical, legal, academic, or policy wording.
