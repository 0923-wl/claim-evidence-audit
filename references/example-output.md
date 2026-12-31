# 最小调用示例

> **以下全部内容为示意输出（示例），用于说明接口与流程，非正式案例结果，不代表任何真实论文。**
> 示例材料为一段自造的 200 字伪摘要，仅用于演示 finding 的形态。

## 输入

`/input/case.json`（示意）：

```json
{"case_id": "demo-001", "material": "/input/material.txt", "output_contract": {"required_fields": ["case_id", "findings"]}}
```

`/input/material.txt`（示意，自造文本）：

```text
[SECTION] Abstract
本研究通过问卷调查了 200 名大学生，发现每天使用社交媒体时长与焦虑得分呈显著正相关（r=0.31）。据此我们证明，限制社交媒体使用能够显著降低大学生的焦虑水平。
[SECTION] Methods
本研究为横断面问卷设计，测量某一时点的使用时长与焦虑得分。
```

## 调用方式

Agent 加载本 Skill 后按 SKILL.md Stage 0–8 执行（无需额外参数）。

## 示意输出（result.json 节选）

```json
{
  "case_id": "demo-001",
  "status": "complete",
  "coverage": {"source_complete": true, "source_chars": 214,
    "sections_indexed": ["Abstract", "Methods"], "sections_unchecked": [], "truncation_note": "无截断"},
  "facet_results": [
    {"facet": "fact_check", "findings": 0, "conclusion": "未发现正文内部事实矛盾"},
    {"facet": "citation_support", "findings": 0, "conclusion": "无引用，无检查对象"},
    {"facet": "method_fit", "findings": 1, "conclusion": "见F001"},
    {"facet": "stat_report", "findings": 1, "conclusion": "见F002"},
    {"facet": "argument_chain", "findings": 1, "conclusion": "见F001"},
    {"facet": "norm_consistency", "findings": 1, "conclusion": "见F001（跨章节）"}
  ],
  "claims": [
    {"id": "C1", "quote": "限制社交媒体使用能够显著降低大学生的焦虑水平",
     "location": {"section": "Abstract", "paragraph": 1}, "kind": "author_claim",
     "strength": "strong", "limits": "none"}
  ],
  "findings": [
    {"id": "F001", "category": "insufficient_evidence", "type": "logic_jump",
     "severity": "critical",
     "location": {"section": "Abstract", "paragraph": 1, "sentence_index": 2},
     "quote": "据此我们证明，限制社交媒体使用能够显著降低大学生的焦虑水平",
     "evidence": "对照 C1 与 Methods：研究为横断面问卷设计（[SECTION] Methods 第1句），只能支持相关结论，不支持干预因果结论；同一断点亦构成 cross_section（承诺的因果结论无对应方法交付）",
     "impact": "动摇摘要主结论 C1 的成立性",
     "revision": {"action": "soften_claim",
       "target_quote": "据此我们证明，限制社交媒体使用能够显著降低大学生的焦虑水平",
       "suggested_rewrite": "据此我们观察到，社交媒体使用时长与焦虑水平呈正相关；其因果关系需通过干预实验进一步检验"},
     "status": "confirmed"},
    {"id": "F002", "category": "insufficient_evidence", "type": "stat_direction",
     "severity": "major",
     "location": {"section": "Abstract", "paragraph": 1, "sentence_index": 1},
     "quote": "发现每天使用社交媒体时长与焦虑得分呈显著正相关（r=0.31）",
     "evidence": "r=0.31 为弱相关（|r|<0.5），正文未给出 p 值、置信区间或样本外的任何不确定性说明，'显著'一词缺少报告支撑（不重算数据，仅核报告逻辑）",
     "impact": "削弱相关结论本身的可靠性表述",
     "revision": {"action": "add_evidence",
       "target_quote": "呈显著正相关（r=0.31）",
       "suggested_rewrite": "需补报 p 值与 95% CI（如 r=0.31, 95%CI [0.18,0.43], p<0.001），或对'显著'加限定说明"},
     "status": "confirmed"}
  ],
  "passed_checks": [
    "fact_check：摘要与正文中样本量一致（均无冲突数字）",
    "citation_support：无引用，无可检对象",
    "norm_consistency：章节结构完整，无图表引用"
  ],
  "needs_review": [],
  "unchecked_items": [],
  "uncertainty_notes": ["修订优先序：先改F001（主结论降级），再补F002的统计报告"],
  "summary": {"total_findings": 2,
    "by_severity": {"critical": 1, "major": 1, "minor": 0, "info": 0},
    "by_category": {"fact_error": 0, "insufficient_evidence": 2, "norm_issue": 0, "suggestion": 0}}
}
```

## 复核

```bash
python scripts/verify_audit.py --result demo_result.json --source demo_material.txt --out report.json
# 预期输出：PASS（quote 均为原文子串、schema 完整、六 facet 全覆盖）
```
