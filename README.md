# claim-evidence-audit · 论文逻辑与论证审查 Skill (v2.0)

对科研论文执行**主张抽取 → 证据比对 → 推理链核查 → 跨章节一致性 →
可解释严重度分级 → 可执行修订建议**的结构化审查，产出逐条带原文逐字定位、
判断依据和修订建议的 `result.json`，并用自带脚本机械复核每一条摘录。

为 [Playground 挑战 challenge-16d4414d（论文论证与章节一致性审查 Skill）](https://play.bohrium.com/challenge/challenge-16d4414d) 创作。

## 快速开始

1. 把本目录作为 Skill 安装（或复制 `SKILL.md` + `references/` + `scripts/`）。
2. 给 Agent 输入论文（PDF/文本）并说"审查这篇论文的论证"。
3. Agent 按 `SKILL.md` 的 Stage 0–8 执行，输出 `result.json` 与
   `verification_report.json`。

本地复跑复核脚本：

```bash
python scripts/verify_audit.py --result result.json --source paper_text.txt --out verification_report.json
```

## 目录

| 文件 | 说明 |
|------|------|
| `SKILL.md` | Skill 本体（十段操作规程 + 铁律 + 异常处置） |
| `references/workflow.md` | 全流程手册、预算分配、落盘节奏 |
| `references/checks.md` | 六类检查判定细则、正反例、跨章节矩阵、防误读清单 |
| `references/severity-rubric.md` | 严重度四级判据 |
| `references/output-schema.md` | result.json 字段规范 |
| `references/example-output.md` | 最小调用示例（自造文本，示意输出） |
| `scripts/extract_structure.py` | 确定性结构提取：章节/段落/句子索引（仅标准库） |
| `scripts/verify_audit.py` | 自动复核脚本：schema/摘录子串/结构一致性/空话拦截（仅标准库） |
| `SUBMISSION.md` | 挑战提交说明（好任务/好作品/好效果） |

## 设计原则

- **可核验**：每条问题附 ≤40 字逐字摘录，脚本核对是否为原文子串。
- **不误读**：区分作者主张/引用观点/假设情形/对照设置，防误读清单兜底。
- **不夸大**：截断如实申报，未查项进 `unchecked_items`，无法确认标 `needs_review`。
- **可执行**：修订建议三选一——补什么证据、改哪句话、降哪个结论，空话会被脚本拦截。

## 许可

MIT
