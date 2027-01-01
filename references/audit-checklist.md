# 人工复核清单（评审/研究者可直接使用）

给评审或想独立复核审查结果的研究者：拿到一份 result.json + verification_report.json
后，按以下顺序核对（每项 1–2 分钟）。

## 1. 机械层（verification_report.json 应已覆盖）
- [ ] verdict 为 PASS（errors=0）
- [ ] 每条 finding 的 quote 能在论文原文 Ctrl+F 命中（逐字）
- [ ] 六类 facet（fact_check/citation_support/method_fit/stat_report/argument_chain/norm_consistency）各有一条结论
- [ ] summary 计数与 findings 实际条数一致
- [ ] severity 无全部同档；critical 数量与"动摇主结论"的表述相称

## 2. 正确性抽查（建议抽 3 条）
- [ ] 每条抽中的 finding：回原文核对其 evidence 引用的对方位置确实存在
- [ ] 该问题是否属于：有意对照 / 已标注假设 / 转述他人观点？（若是 → 误报）
- [ ] 修订建议是否可直接执行（补什么证据 / 改哪句 / 降哪个结论）

## 3. 覆盖与诚实度
- [ ] coverage.source_complete 与 truncation_note 是否与材料实际一致
- [ ] unchecked_items / needs_review 是否如实（有 OCR 失败、截断时应出现）
- [ ] passed_checks 是否覆盖六类中"未发现问题"的类目

## 4. 增益判断（对照基础 Agent）
- [ ] 本清单第 2 项中基础 Agent 常见误报（对照/假设/转述）是否被本结果避开
- [ ] 定位是否到句级（而非仅章节名）
- [ ] 修订优先序是否可用（uncertainty_notes 末段）

任何一项不过 → 该 finding 存疑，整卷可信度按抽查比例折算。
