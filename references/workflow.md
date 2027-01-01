# 全流程操作手册与预算分配（v2.0）

## 预算背景

平台执行预算：64 次模型请求、900 秒、每次响应 16384 tokens（含推理）。
一次案例运行 = 一次审查。v2 的核心变化：**结构索引与结果校验由脚本完成**，
模型预算集中花在语义判断上。

| 阶段 | 占用 | 要点 |
|------|------|------|
| Stage 0 输入识别 + 契约骨架 | ≤3 请求 | 读齐 task.md + case.json；**先写 result.json 骨架** |
| Stage 1 结构提取 | 0 请求 | `scripts/extract_structure.py` 一次成型 |
| Stage 2 主张清单 | ≤2 请求 | 逐段精读摘要/引言/结果/讨论 |
| Stage 3 六类核查+矩阵 | ≤8 请求 | 每请求处理 1–2 类 facet，输出即 JSON 片段 |
| Stage 4/5 分级与建议 | 0 额外 | 随发现即时标注 |
| Stage 7 复核修复 | ≤2 请求 | 脚本校验 + 修复 |
| 缓冲 | 其余 | 应对长文/异常 |

## v2 关键纪律

### 1. 契约骨架先行（最高优先级）

读完 case.json 的第一件事：把 `output_contract` 的每个字段复制成
`/app/output/result.json` 顶层骨架 + `"case_id"` 原值，**立即落盘**。
- contract 字段含义不明 → 按字面名建键、空值占位，后续填。
- contract 对问题条目有结构示例 → 照抄字段名，本 Skill 的
  quote/severity/revision 等细节字段并入每条，不丢弃。
- 无 contract → 用 SKILL.md §7 默认 schema。
- **任何时候 /app/output/result.json 都必须是合法 JSON**。

### 2. 落盘节奏

- 契约骨架 → 立即写
- claims 完成 → 写
- 每完成 1–2 类 facet → 追加 findings 写
- 全部完成 → 跑 `scripts/verify_audit.py` → 修复 → 终版

### 3. 定位纪律

定位一律来自 `structure.json` 的段落号/句子号；quote 从
`paper_text.txt` 原文复制粘贴，不凭记忆默写。需要上下文时按
structure.json 的区间**只取相关段**，不整篇重读。

### 4. 精度优先

- findings 上限 ~15 条；质量重于数量。
- 拿不准 → `needs_review`，不进 findings。
- 上报前过防误读清单（checks.md 末节）。

## 长文处理

- 全文 >8 万字符仍必须全覆盖：按 structure.json 分块推进，每块过一遍
  Stage 2–3 检查项，进度记录进 `coverage.sections_indexed`，未读块进
  `sections_unchecked`。
- 跨章节矩阵在全部已读块完成后执行一次全局对齐。

## 文本提取链

PDF → 平台 pdf-text-tool → `/app/work/source_text.txt` →
`extract_structure.py` → `paper_text.txt` + `structure.json`。
提取过短（<500 字符）→ 脚本退出码 2 → 改走 OCR 工具 → 重跑。
