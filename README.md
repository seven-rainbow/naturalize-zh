# naturalize-zh

`naturalize-zh` is a Codex skill for naturalizing Chinese text. It helps rewrite formulaic, stiff, or machine-like Chinese into clearer, more natural writing while preserving the original facts and intent.

## Features

- Rewrite Chinese text with a more natural human-edited rhythm.
- Reduce generic AI-style phrasing, repeated transitions, empty summaries, marketing cliches, and bureaucratic wording.
- Support light, standard, and deep rewrite modes.
- Keep factual claims, names, data, citations, and personal experiences unchanged unless the user provides new information.
- Provide an optional audit script for scanning common machine-tone patterns before rewriting.

This skill improves readability and naturalness. It does not guarantee bypassing AI detectors and should not be used to invent facts, citations, sources, or credentials.

## Install

Clone the repository:

```powershell
git clone https://github.com/seven-rainbow/naturalize-zh
```

Install it into your Codex skills directory:

```powershell
$skills = Join-Path $env:USERPROFILE ".codex\skills"
New-Item -ItemType Directory -Path $skills -Force
Copy-Item -Recurse -Force ".\naturalize-zh" $skills
```

After installation, restart Codex or start a new session so the skill can be discovered.

## Usage

Invoke the skill directly:

```text
Use $naturalize-zh to make this Chinese text more natural while preserving facts:
...
```

Typical requests:

```text
Use $naturalize-zh to remove the machine-like tone from this report.
```

```text
Use $naturalize-zh to lightly polish this paragraph. Only return the rewritten text.
```

```text
Use $naturalize-zh to rewrite this social post in a more natural Chinese style without adding facts.
```

## Rewrite Modes

- `light`: small edits for stiffness, filler, and obvious cliches.
- `standard`: default mode; improves rhythm, structure, and word choice.
- `deep`: rebuilds flow and phrasing while preserving factual claims.

If no mode is specified, the skill uses `standard`.

## Audit Script

The bundled script scans text for high-signal formulaic patterns.

```powershell
python scripts\naturalize_audit.py --text "随着时代的发展，人工智能发挥着至关重要的作用。"
```

Scan a file:

```powershell
python scripts\naturalize_audit.py --file input.md
```

Return JSON:

```powershell
python scripts\naturalize_audit.py --file input.md --format json
```

The script reports an estimated naturalness score, matched patterns, excerpts, and editing suggestions. It does not rewrite text automatically.

## Output

Default skill output:

```text
改写后
...

主要调整
- ...

保留/不确定的信息
- ...
```

When the user asks for only the final text, the skill returns only the rewritten text.
