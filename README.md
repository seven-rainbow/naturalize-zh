# naturalize-zh

中文文本自然化 skill。它可以帮助你把 AI 生成、模板化、过度正式或机器腔明显的中文改写得更自然、更清楚、更像人工编辑后的文本。

适合用于：

- 编辑 AI 生成的文章、报告、邮件、摘要和文案。
- 减少空泛套话、机械转折、营销腔、公文腔和过度总结。
- 学习识别中文写作里的常见机器感表达。
- 在不新增事实的前提下，让文本更贴近目标读者和使用场景。

> 注意：本 skill 只用于提升文本质量和自然度，不承诺绕过 AI 检测器，也不会帮你编造数据、来源、经历、引用或研究结论。

## 快速安装

### 方法一：使用 Codex skills 安装目录

克隆仓库：

```powershell
git clone https://github.com/seven-rainbow/naturalize-zh
```

复制到 Codex skills 目录：

```powershell
$skills = Join-Path $env:USERPROFILE ".codex\skills"
New-Item -ItemType Directory -Path $skills -Force
Copy-Item -Recurse -Force ".\naturalize-zh" $skills
```

重启 Codex 或开启一个新会话后即可使用。

### 方法二：手动复制

1. 下载本仓库 ZIP，或使用 `git clone` 克隆到本地。
2. 将整个 `naturalize-zh` 文件夹复制到：

```text
Windows: %USERPROFILE%\.codex\skills\
macOS/Linux: ~/.codex/skills/
```

3. 确认目录结构类似：

```text
.codex/skills/naturalize-zh/
├── SKILL.md
├── README.md
├── agents/
├── references/
└── scripts/
```

## 验证安装

在新的 Codex 会话中输入：

```text
Use $naturalize-zh to make this Chinese text more natural:
随着时代的发展，这项技术在多个维度发挥着至关重要的作用。
```

如果安装成功，Codex 会按 `naturalize-zh` 的规则改写文本，并保留原始事实含义。

## 基础用法

### 直接改写文本

```text
Use $naturalize-zh to rewrite this Chinese paragraph in a more natural style:

[粘贴你的文本]
```

默认只返回改写后的文本，不附加标题、诊断或修改说明。

### 查看诊断或修改说明

```text
Use $naturalize-zh to diagnose the machine-like patterns in this paragraph, then rewrite it and briefly explain the changes:

[粘贴你的文本]
```

诊断、评分、版本对照和修改说明都需要明确提出；未提出时不会自动附加。

### 指定场景和语气

```text
Use $naturalize-zh to rewrite this for a business report. Keep it professional, concise, and factual:

[粘贴你的文本]
```

### 处理文件内容

```text
Use $naturalize-zh to naturalize the Chinese text in article.md. Do not add new facts.
```

## 改写模式

- `light`：轻度润色。保留原结构，只去掉明显套话、重复和生硬表达。
- `standard`：默认模式。调整句式、节奏和结构，让文本更自然。
- `deep`：深度重写。可以重组段落和表达顺序，但仍必须保留事实。

示例：

```text
Use $naturalize-zh in light mode to polish this email:
...
```

```text
Use $naturalize-zh in standard mode to rewrite this report clearly and concisely:
...
```

```text
Use $naturalize-zh in deep mode to rewrite this social post without adding facts:
...
```

## 使用场景示例

### 商务汇报

输入：

```text
项目团队高度重视本次升级工作，持续深化协同机制，切实推动方案落地见效。
```

输出方向：

```text
项目团队正在推进本次升级方案。
```

### 自媒体文案

输入：

```text
这款工具将重塑你的工作方式，带来无缝、直观且充满活力的使用体验。
```

输出方向：

```text
这款工具会改变你的工作方式，使用起来更直观。
```

### 学术或技术摘要

输入：

```text
本研究深入探讨了该方法在复杂场景中的关键作用，并为未来发展奠定了坚实基础。
```

输出方向：

```text
本研究分析了该方法在复杂场景中的应用效果，并讨论了后续改进方向。
```

## 可识别的问题类型

`naturalize-zh` 会重点检查这些中文写作问题：

- 空泛的重要性表达：`至关重要`、`不可或缺`、`具有重要意义`。
- 模糊收益：`提升效率`、`优化体验`、`促进发展`，但没有说明具体变化。
- 机械转折：连续使用 `首先`、`其次`、`此外`、`最后`。
- 营销腔：`赋能`、`重塑`、`开启新篇章`、`打造闭环`。
- 公文腔：`高度重视`、`扎实推进`、`切实加强`、`形成合力`。
- 过度对称句式：频繁使用 `不仅...还...`、`既...又...`。
- 可疑细节：原文没有依据，却出现具体数据、时间、来源或经历。

## 审计脚本

仓库内置 `scripts/naturalize_audit.py`，可以先扫描文本，再决定怎么改。

扫描一段文本：

```powershell
python scripts\naturalize_audit.py --text "随着时代的发展，人工智能发挥着至关重要的作用。"
```

扫描文件：

```powershell
python scripts\naturalize_audit.py --file input.md
```

输出 JSON：

```powershell
python scripts\naturalize_audit.py --file input.md --format json
```

脚本会输出：

- 模板化表达风险反向分。
- 命中的模板化表达及其位置。
- 规则标识、问题类别和严重程度。
- 基础风险、密度风险和重复风险分项。
- 简短修改建议。

分数范围为 `0–100`。分数越高，只表示内置规则发现的模板化表达越少；高分不能证明文本由人类创作，也不能证明事实正确或整体质量优秀。脚本只做扫描，不会自动改写文本。

## 文件说明

- `SKILL.md`：skill 的核心说明和使用流程。
- `agents/openai.yaml`：Codex UI 展示信息。
- `references/patterns-zh.md`：中文机器腔模式清单。
- `references/rewrite-playbook.md`：不同场景和改写深度的处理方法。
- `references/scoring.md`：模板化表达风险反向分说明。
- `scripts/naturalize_audit.py`：文本审计脚本。
- `tests/`：审计规则、评分和命令行行为的回归测试。

## 输出格式

默认只输出改写后的文本。只有在你明确要求诊断、评分、版本对照或修改说明时，Codex 才会附加相应分析。

## 开发验证

运行完整自动化测试：

```powershell
python -m unittest discover -s tests -v
```

## 使用原则

- 保留原文事实，不新增没有依据的信息。
- 不伪造引用、数据、案例、经历或身份。
- 不把专业术语改成不准确的口语。
- 不为了“更像人写”而删除必要的限定条件。
- 优先让文本清楚、具体、可信，而不是故意制造错误或混乱。
- 不承诺或协助绕过 AI 检测器。
