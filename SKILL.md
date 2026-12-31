---
name: claim-evidence-audit
description: >
  论文逻辑与论证审查 Skill（Argument & Cross-Section Consistency Audit）。
  对科研论文/科研文稿执行"主张抽取 → 证据比对 → 推理链核查 → 跨章节一致性 →
  可解释严重度分级 → 可执行修订建议"的六类审查流水线，产出逐条带原文定位、
  原文摘录、判断依据和修订建议的结构化 result.json，并附自动引文核对报告。
  Use when the task asks to audit, review, or check a paper or manuscript for
  argument quality, claim–evidence alignment, reasoning gaps, cross-section
  consistency, or 论文审查/论证审查/论文质量审查/一致性问题.
license: MIT
metadata:
  version: "1.0.0"
  language: ["zh", "en"]
  scope: "logical & argumentative audit of scientific texts (not copyediting, not plagiarism, not reference-format checking, not statistics recomputation)"
---

# 论文逻辑与论证审查（claim-evidence-audit）

你将执行一轮**可交付、可复核**的论文论证审查。你的产出不是读后感，而是一份
**逐条问题清单**：每条问题都有原文精确位置、原文摘录、判断依据、严重度、
影响说明和**可直接落到具体句子**的修订建议。

## 0. 铁律（先读这个）

1. **只报真实存在的问题。** 每条问题必须能回到原文某一句话。禁止报"本文结构完整、
   论证较为充分"这类无法核对的判断。
2. **定位到句，不到章节。** 每条问题必须附 ≤40 字的原文逐字摘录（quote），
   评审要能拿摘录去原文 Ctrl+F 直接命中。
3. **不误读。** 以下情况**不是**缺陷，禁止上报：
   - 作者有意设置的对照组、阳性/阴性对照、占位假设；
   - 作者明确标注为"假设情形 / speculation / limitation / future work"的内容；
   - 转述、引用他人观点（"X et al. showed..."），除非作者把它当自己的结论卖；
   - 写作风格、润色空间、参考文献格式细节。
4. **不凭空补齐。** 材料缺失、无法判断的条目归入 `needs_review`（待复核），
   未检查的部分如实写入 `unchecked_items`。**截断就是截断，不要宣称完成了全文审查。**
5. **区分四类定性：** `fact_error`（事实错误）、`insufficient_evidence`（证据不足）、
   `norm_issue`（规范/一致性问题）、`suggestion`（建议性意见）。
6. **先保存再完善。** 尽早写出部分但真实的 result.json，再逐步增补。
   运行预算有限（64 次模型请求 / 900 秒），不要在装饰性工作上花预算。

## 1. 输入识别与状态检查（Stage 0）

按顺序执行：

1. 读 `/input/task.md`（任务要求）和 `/input/case.json`（案例定义）。
2. 从 case.json 或任务说明中定位**科研材料**的实体文件（PDF / 纯文本 / 其他）。
   **读真实文件内容，不要凭文件名或领域标签假设内容。**
3. 若是 PDF：用平台提供的 pdf 文本工具提取全文；同时记录**提取是否完整**
   （总字符数、页数、是否有扫描版空文本）。提取失败或文本过短时：
   - 尝试 OCR 工具；仍失败则将 `status` 设为 `"partial"`，
     `unchecked_items` 写明"全文无法提取"，并输出你能确认的部分。
4. 从 case.json 中读取 `output_contract`（若存在）。result.json 必须包含
   contract 要求的**每一个字段**以及 `case_id`。contract 字段与本 Skill 的
   默认 schema 冲突时，以 contract 为准，本 Skill 的字段作为补充。
5. 在 `/app/work/` 下落盘中间产物（结构索引、主张清单、核查记录），
   在 `/app/output/` 下产出最终 `result.json`。

## 2. 全文结构索引（Stage 1）

通读全文一次，产出章节索引（写入 `/app/work/structure.json`）：

- 每个章节：标题、起止位置（用"段落序号"或"行号"定位，**同时记录能唯一定位的原句**）；
- 明确列出：摘要、引言（含承诺要解决的问题）、方法、结果、讨论/结论、局限；
- 统计全文总字符数；若材料被截断，记录最后可读位置。
- **完整性自检：** 若有任何章节缺失或正文被截断，先在 result.json 写入
  `coverage.source_complete=false` 和 `unchecked_items`，再继续审查。

## 3. 主张清单（Stage 2）

从摘要、引言、结果、讨论中抽取作者的核心主张，写入 `/app/work/claims.json`。
每条主张记录：

```json
{
  "id": "C1",
  "quote": "≤40 字原文摘录",
  "location": {"section": "Abstract", "paragraph": 1},
  "kind": "author_claim | cited_view | hypothesis | control_setup",
  "strength": "strong | qualified | speculative",
  "limits": "作者自己给出的限定条件，没有则写 none"
}
```

- `author_claim`：作者自己的结论性主张（"我们证明了/表明…"）。
- `cited_view`：转述他人观点（"先前研究显示…"）。
- `hypothesis`：明确标注的假设/推测情形。
- `control_setup`：有意设置的对照或示例。
- 强度词分级：prove/demonstrate/unambiguous=strong；suggest/indicate=qualified；
  may/might/speculate/speculative=speculative。
- 主张数量以实际为准（通常 3–10 条核心主张），不要为凑数拆分。

## 4. 六类逐项核查（Stage 3）

对每条主张和全文执行六类检查。**六类都要给出明确的检查结论**
（发现 N 条问题 / 未发现 / 无法检查及原因），写入 result.json 的
`facet_results`，即使该类没有问题也要出现——这是完整性的硬要求。

| # | 检查类 | 查什么 | 常见问题形态 |
|---|--------|--------|--------------|
| 1 | fact_check 事实核验 | 正文内部可复核的事实一致性 | 数值前后不一致；同一量两处口径不同；方法描述与领域常识相悖 |
| 2 | citation_support 引用支持 | 引文是否支撑所引位置的表述 | "结论超出所引文献"；引用他人工作为自己的方法背书但语义不符 |
| 3 | method_fit 方法设计 | 方法能否回答研究问题 | 研究问题要求因果，设计只支持相关；方法缺关键对照；样本量/设置不足以支撑结论 |
| 4 | stat_report 统计报告 | 统计口径与结论方向是否一致（只查报告逻辑，不重算数据） | 正文宣称显著改善但给出的指标不支持；效应方向与结论相反；缺不确定性报告却下强结论 |
| 5 | argument_chain 论证链 | 前提到结论是否有跳跃 | 隐含假设未说明；替代解释未排除；相关表述滑向因果表述；以特例推广到一般 |
| 6 | norm_consistency 学术规范与一致性 | 承诺-交付、口径、图表-正文对应 | 引言承诺的问题结果章未交付；摘要与正文结论强度不一致；图表数字与正文描述不符；术语/口径前后更换 |

**跨章节一致性矩阵（重点，单独执行）：**
把 Stage 2 的主张清单按"摘要 ↔ 引言承诺 ↔ 方法交付 ↔ 结果证据 ↔ 讨论结论"
逐条对齐。每个断点（某主张在下游章节找不到对应支撑、或强度发生变化）都是一条
`cross_section` 类问题。这是本 Skill 相对基础 Agent 的核心增量，务必逐条做完，
不允许抽查。

## 5. 严重度分级（Stage 4）

对每条问题按两级判据打分（见 `references/severity-rubric.md` 完整判据）：

- **critical**：影响主结论的正确性或成立性（主结论超出证据、方法回答不了研究问题、
  关键数据前后矛盾）。
- **major**：影响某一具体结论或章节的可靠性，需要实质性补证或改写。
- **minor**：局部表述/口径问题，不影响结论成立，修改成本小。
- **info**：建议性意见，纯增强性质。

每条问题必须写出一句话分级依据（"影响主结论 X / 仅影响局部表述 Y"），
**禁止全部标同一档**。

## 6. 修订建议（Stage 5）

每条问题的 `revision` 必须满足三选一并写全：

1. **补证据**：说清需要补什么实验/数据/引用（具体到"补 X 条件的对照"）；
2. **改句子**：给出原文句和改写后的句子（降强度、加限定、改因果为相关表述）；
3. **降结论**：指出哪个结论要降级，降到什么表述。

禁止出现"建议补充论证""建议加强逻辑"这类不可执行的句子。

## 7. 输出：result.json

写入 `/app/output/result.json`（同时保留一份 `/app/work/result_draft.json` 增量草稿）。
默认 schema（若 case.json 的 output_contract 另有定义，以 contract 为准并保留本结构作补充字段）：

```json
{
  "case_id": "<来自 case.json>",
  "status": "complete | partial | failed",
  "coverage": {
    "source_complete": true,
    "source_chars": 0,
    "sections_indexed": ["Abstract", "1 Introduction"],
    "sections_unchecked": [],
    "truncation_note": "无截断 / 截断于何处"
  },
  "facet_results": [
    {"facet": "fact_check", "findings": 2, "conclusion": "发现2条，见F001/F002"}
  ],
  "claims": ["Stage 2 的主张清单，原样内嵌"],
  "findings": [
    {
      "id": "F001",
      "category": "insufficient_evidence",
      "type": "overclaim | citation_mismatch | method_gap | stat_direction | logic_jump | cross_section | norm | fact_error | suggestion",
      "severity": "critical",
      "location": {"section": "5 Discussion", "paragraph": 2, "sentence_index": 3},
      "quote": "≤40 字原文逐字摘录",
      "evidence": "判断依据：对照哪条主张/哪段原文/哪个数字（含对方 location）",
      "impact": "该问题如何影响主结论或该章节可靠性",
      "revision": {"action": "soften_claim | add_evidence | rewrite_sentence | fix_consistency", "target_quote": "要改的原句", "suggested_rewrite": "改后的句子或要补的具体证据"},
      "status": "confirmed | needs_review"
    }
  ],
  "passed_checks": ["检查过且未发现问题的关键项，逐条列出"],
  "needs_review": ["无法确认的条目及原因"],
  "unchecked_items": ["未检查的部分及原因"],
  "uncertainty_notes": ["判断中的不确定性与假设"],
  "summary": {"total_findings": 0, "by_severity": {"critical": 0, "major": 0, "minor": 0, "info": 0}}
}
```

字段纪律：
- `quote` 必须是原文的**逐字**子串（换行/空白差异会被脚本自动归一化后核对）。
- 每条 finding 的 `evidence` 引用对方位置（主张 id 或另一处 location）。
- `passed_checks` 与 `findings` 同等重要：评审据此判断你真的查过六类。

## 8. 自动复核（强制最后一步）

运行本 Skill 自带脚本对 result.json 做机械校验：

```bash
python /skills/weekly-skill/scripts/verify_audit.py \
  --result /app/output/result.json \
  --source /app/work/paper_text.txt \
  --out /app/output/verification_report.json
```

脚本核对：schema 完整性、quote 是否为原文子串、severity/category 枚举、
六类 facet 是否全覆盖、修订建议是否可执行（不含空泛建议词）。
若脚本报告 FAIL，逐条修复后重跑，直到 PASS（或在 result.json 的
`uncertainty_notes` 中如实说明无法修复项）。`verification_report.json`
是评审独立复核的证据，**必须随 result.json 一起交付**。

## 9. 参考文件

- `references/workflow.md` —— 全流程操作手册与预算分配
- `references/checks.md` —— 六类检查项的判定细则与正反例
- `references/severity-rubric.md` —— 严重度分级完整判据
- `references/output-schema.md` —— result.json 字段规范
- `references/example-output.md` —— 最小调用示例（**示意输出，非正式案例结果**）
- `scripts/verify_audit.py` —— 自动复核脚本（Python ≥3.8，仅标准库）

## 10. 异常处置

| 情况 | 处置 |
|------|------|
| PDF 提取失败/扫描版无文本 | 尝试 OCR；仍失败 → status=partial，unchecked_items 写明原因，不编造内容 |
| 材料超长截断 | 记录截断点，已查部分照常交付，source_complete=false，跨章节检查限定在已读范围内并注明 |
| 引用文献全文不可获取 | 引用支持类只判断"引文表述与其在正文中的使用是否自洽"，无法外核时标 needs_review，不凭印象判错 |
| 章节缺失 | 承诺-交付类检查在缺失方向标 needs_review，不假设作者没做 |
| case.json 无 output_contract | 使用本 Skill 默认 schema |
| 时间/请求预算不足 | 立即写出已确认部分的 partial result.json + 运行校验脚本，再继续增补 |
