# 全流程操作手册与预算分配

## 预算背景

平台执行预算：64 次模型请求、900 秒、每次响应 16384 tokens（含推理）。
一次案例运行 = 一次审查。按以下比例分配，超支前先落盘：

| 阶段 | 占用 | 要点 |
|------|------|------|
| Stage 0 输入识别 | ~5% | 一次读齐 task.md + case.json，不要反复读 |
| Stage 1 结构索引 | ~10% | 边读边记章节位置，一次通读完成 |
| Stage 2 主张清单 | ~20% | 核心工作，逐段精读摘要/引言/结果/讨论 |
| Stage 3 六类核查+矩阵 | ~40% | 最重的一步；按 facet 分批推进，每完成一类落盘一次 |
| Stage 4/5 分级与建议 | ~15% | 随发现即时标注，不要攒到最后 |
| Stage 7/8 输出与校验 | ~10% | 先写 draft，跑校验脚本，修复，交付 |

## 落盘节奏（关键）

- 读完全文 → 写 `/app/work/structure.json` + `/app/work/paper_text.txt`（提取的纯文本，校验脚本要用）
- 主张清单完成 → 写 `/app/work/claims.json`
- 每完成一类 facet → 把 findings 追加进 `/app/work/result_draft.json`
- 首次有任何 findings → **立即**生成完整 result.json 到 `/app/output/`（哪怕 findings 只有几条，status=partial）
- 最终 → 跑 `scripts/verify_audit.py`，修复到 PASS

## 增量工作模式

1. 先把骨架写出来：result.json 全部必需字段就位，findings 数组可先空。
2. 每轮审查产出 2–5 条 finding 后同步写入并重跑校验。
3. 这样即使中途预算耗尽，/app/output 里也有可评分的真实部分结果。

## 长文处理

- 全文 >8 万字符时仍必须通读，不允许只读摘要和结论。
- 分段推进：按章节切 5–8 块，每块过一遍 Stage 2–3 的检查项，并在
  `coverage.sections_indexed` 中记录进度，未读块计入 `sections_unchecked`。
- 跨章节矩阵在全部已读块完成后执行一次全局对齐。

## 提取文本的用途

`/app/work/paper_text.txt` 是校验脚本的核对基准。写入时保留原始段落顺序，
在每章节标题行加 `[SECTION] 标题` 前缀，便于脚本与评审回溯位置。
