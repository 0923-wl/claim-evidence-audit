# result.json 字段规范

## 顶层字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| case_id | string | 是 | 从 case.json 原样复制 |
| status | enum | 是 | complete（全文审完）/ partial（有未查部分或预算中断）/ failed（无法产出有效结果） |
| coverage | object | 是 | 见下 |
| facet_results | array | 是 | 六类检查各一条，缺一不可 |
| claims | array | 是 | 主张清单（Stage 2 输出原样内嵌） |
| findings | array | 是 | 问题清单，可为空但字段必须存在 |
| passed_checks | array | 是 | 查过且无问题的关键项，逐条列出（≥6 条：每 facet 至少一条或说明） |
| needs_review | array | 是 | 待复核条目，附原因；无则空数组 |
| unchecked_items | array | 是 | 未检查部分及原因；无则空数组 |
| uncertainty_notes | array | 是 | 判断的不确定性、假设、修订优先序 |
| summary | object | 是 | 计数汇总 |

## coverage

```json
{"source_complete": true, "source_chars": 48213,
 "sections_indexed": ["Abstract", "1 Introduction", "..."],
 "sections_unchecked": [], "truncation_note": "无截断"}
```

## facet_results

```json
[{"facet": "fact_check", "findings": 2, "conclusion": "发现2条：F001/F002；另1项无法核验已入needs_review"}]
```

facet 枚举（固定六个）：
`fact_check` `citation_support` `method_fit` `stat_report` `argument_chain` `norm_consistency`

## findings 单条

| 字段 | 类型 | 约束 |
|------|------|------|
| id | string | F001, F002… 唯一 |
| category | enum | fact_error / insufficient_evidence / norm_issue / suggestion |
| type | enum | overclaim / citation_mismatch / method_gap / stat_direction / logic_jump / cross_section / norm / fact_error / suggestion |
| severity | enum | critical / major / minor / info |
| location | object | section, paragraph, sentence_index（均可用，至少给 section+quote） |
| quote | string | ≤40 字原文逐字子串（换行空白自动归一化） |
| evidence | string | 判断依据，须引用主张 id 或另一处 location |
| impact | string | 对主结论/章节可靠性的影响 |
| revision | object | action ∈ soften_claim/add_evidence/rewrite_sentence/fix_consistency；target_quote + suggested_rewrite 必填 |
| status | enum | confirmed / needs_review |

## category ↔ type 对应

- fact_error ← fact_error
- insufficient_evidence ← overclaim / method_gap / stat_direction / logic_jump
- norm_issue ← citation_mismatch / cross_section / norm
- suggestion ← suggestion

## summary

```json
{"total_findings": 12,
 "by_severity": {"critical": 2, "major": 5, "minor": 4, "info": 1},
 "by_category": {"fact_error": 1, "insufficient_evidence": 6, "norm_issue": 4, "suggestion": 1}}
```

## 与平台 output_contract 的关系

若 case.json 含 `output_contract`：contract 列出的每个字段都必须出现在
result.json 顶层且语义正确（值从本 schema 对应字段映射）。contract 与本 schema
同名字段冲突时，字段名与含义以 contract 为准。本 schema 的字段作为附加信息保留，
不要删除。
