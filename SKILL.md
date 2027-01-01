---
name: claim-evidence-audit
description: >
  论文逻辑与论证审查 Skill（Argument & Cross-Section Consistency Audit）v2.0。
  对科研论文/科研文稿执行"结构提取 → 主张抽取 → 证据比对 → 推理链核查 →
  跨章节一致性 → 可解释严重度分级 → 可执行修订建议"的审查流水线，
  产出逐条带原文定位、原文摘录、判断依据和修订建议的结构化 result.json，
  并附自动引文核对报告。针对受限预算（64 次请求/900 秒）优化：结构索引由
  脚本完成，结果先落骨架再增量填充。
  Use when the task asks to audit, review, or check a paper or manuscript for
  argument quality, claim–evidence alignment, reasoning gaps, cross-section
  consistency, or 论文审查/论证审查/论文质量审查/一致性问题.
license: MIT
metadata:
  version: "2.0.0"
  language: ["zh", "en"]
  changelog: "v2.1: contract fields must be filled with meaningful values before delivery; exact mirroring of contract entry examples; severity calibration guard; final JSON round-trip check"
---

# 论文逻辑与论证审查（claim-evidence-audit v2.0）

你将执行一轮**可交付、可复核**的论文论证审查。产出不是读后感，而是一份
**逐条问题清单**：每条问题都有原文精确位置、逐字摘录、判断依据、严重度、
影响说明和**落到具体句子**的修订建议。

## 0. 铁律

1. **只报真实存在的问题**，每条都能回到原文某一句。禁止"结构完整、论证充分"式空判断。
2. **定位到句**：每条问题附 ≤40 字**逐字**摘录，评审可拿它 Ctrl+F 命中原文。
3. **不误读（宁缺毋滥）**：以下**不是**缺陷，禁止上报——作者有意设置的对照、
   明确标注的假设/speculation/limitation/future work、转述他人观点、写作风格、
   参考文献格式。**拿不准的一律放 `needs_review`，不进 findings。**
   报 8 条全真，好过报 15 条混入 3 条假。
4. **不凭空补齐**：材料缺失/无法判断 → `needs_review`；未查部分 → `unchecked_items`。
   截断就如实写截断，不要宣称完成全文审查。
5. **四类定性**：`fact_error`（事实错误）/`insufficient_evidence`（证据不足）/
   `norm_issue`（规范/一致性）/`suggestion`（建议）。
6. **先骨架后填充**：result.json 骨架（含 output_contract 全部字段 + case_id）
   在读完 case.json 后**立即**写出，之后每完成一批发现就更新落盘。
   预算随时可能耗尽，/app/output 里必须始终有可评分的真实结果。

## 1. Stage 0：输入识别（目标 ≤3 次请求）

1. 读 `/input/task.md` 与 `/input/case.json`。**读真实文件，不要凭文件名/领域标签猜内容。**
2. **Skill 根目录自定位**：本文件（SKILL.md）所在目录即技能根
   （平台通常安装在 `/skills/weekly-skill`）。后续脚本路径一律以
   `<skill根>/scripts/...` 引用；若该路径不存在，在 /skills 下找到含本 SKILL.md
   的目录即可。
3. 定位科研材料实体文件。若是 PDF：用平台 pdf 文本工具提取全文到
   `/app/work/source_text.txt`；提取失败或文本过短时改用 OCR 工具；仍失败则
   `status="partial"`，`unchecked_items` 写明原因。
4. **立刻做输出契约适配（最高优先级）**：读 case.json 中的 `output_contract`
   （或任务说明中列出的输出要求）。**机械地把 contract 要求的每一个字段
   复制成 result.json 的顶层骨架，外加 `"case_id"` 原值，立即写入
   `/app/output/result.json`。** contract 字段含义不明时按字面名建键、值为空占位，
   后续填充。无 contract 时用本 Skill 默认 schema（见 §7）。
5. 检查 contract 中是否有对 findings/问题条目的**结构示例**——有则**逐字段照抄**其
   字段名与嵌套层级，本 Skill 的详细字段（quote/evidence/severity/revision 等）作为
   **附加字段**并入每条条目，不要丢弃。
6. **交付前契约自检**：contract 的每个字段必须填**有意义的值**，不允许空占位交付；
   确实无内容的字段填一句说明（如 `"conclusions": "材料中无讨论章节"`）。
   contract 条目示例中的每个键在每条条目里都必须存在。

## 2. Stage 1：结构提取（脚本完成，0 次模型请求）

```bash
python <skill根>/scripts/extract_structure.py \
  --input /app/work/source_text.txt --workdir /app/work
```

产出 `/app/work/paper_text.txt`（归一化全文）与 `/app/work/structure.json`
（章节/段落/句子索引，含每段每句的字符位置）。此后定位一律引用
structure.json 的段落号/句子号，**不要整篇反复重读原文**，按需要只取相关段。
若脚本报"文本过短"，按 OCR 路线重提取后再跑一次。

## 3. Stage 2：主张清单（≤2 次请求）

从摘要、引言、结果、讨论中抽取核心主张（通常 3–10 条），写入
`/app/work/claims.json` 并内嵌进 result.json 的 `claims` 字段：

```json
{"id":"C1","quote":"≤40字逐字摘录","location":{"section":"Abstract","paragraph":0},
 "kind":"author_claim|cited_view|hypothesis|control_setup",
 "strength":"strong|qualified|speculative","limits":"作者自给的限定，无则none"}
```

强度词：prove/demonstrate/unambiguous=strong；suggest/indicate=qualified；
may/might/speculate=speculative。**引用他人观点（"X et al. showed..."）标
cited_view，不是作者主张；明确标注的假设标 hypothesis——这两类默认不作为
缺陷上报对象。**

## 4. Stage 3：六类核查 + 跨章节矩阵（≤8 次请求，这是核心工作）

六类 facet **逐一给出检查结论**（发现 N 条见 Fxxx / 未发现 / 无法检查及原因），
写入 `facet_results`。没有问题也要出现——完整性硬要求：

| facet | 查什么 | 不查什么 |
|-------|--------|---------|
| fact_check | 正文内可复核的事实一致性（数字前后矛盾、口径不一） | 外部事实核验（读不到就 needs_review） |
| citation_support | 引文表述与其在正文中的使用是否自洽 | 引用格式、文献原文外核（不可获取→needs_review） |
| method_fit | 方法能否回答研究问题（因果问题只有相关设计=缺陷） | 作者已自陈且主结论未越界的局限 |
| stat_report | 统计口径与结论方向是否一致（方向相反、缺不确定性报告下强结论） | 不重算数据、不复跑检验 |
| argument_chain | 推理跳跃：隐含假设未说明、替代解释未排除、相关滑向因果 | 合法的 may/might/speculate 表述 |
| norm_consistency | 承诺-交付、摘要-正文强度一致、图表-正文对应、口径更换 | 排版、错别字、参考文献格式 |

**跨章节矩阵（核心增量）**：把 claims 按"摘要↔引言承诺↔方法交付↔结果证据↔
讨论结论"逐条对齐。断点类型：missing_delivery / strength_shift / evidence_gap /
figure_text_mismatch。每条断点 = 一条 cross_section finding，evidence 必须同时
引用两端位置。**上报前过防误读清单（references/checks.md 末节），任一命中即撤销
或降级、或转 needs_review。**

## 5. Stage 4/5：严重度与修订（随发现即时标注，不单独占请求）

- **critical**：动摇主结论成立性（主结论超出证据、方法答不了研究问题、统计方向
  与结论相反、摘要与正文主结论矛盾）。
- **major**：影响某一从属结论可靠性，需实质补证或改写（承诺未交付、口径更换、
  图文数值不符、关键环节引文不支持）。
- **minor**：局部表述/口径小问题，一句话可修。
- **info**：纯增强建议。
- 每条必须写一句分级依据；**禁止全档同标**；拿不准降档并在依据里说明。
- **勿虚高**：critical 只留给真正动摇主结论的断点；typical 的诚实分布是
  0–2 critical、2–6 major、其余 minor/info。评审会惩罚严重度通胀。
- 修订三选一并写全：①补什么证据（具体到补哪种对照/数据）②改哪句+改成什么
  （target_quote + suggested_rewrite）③哪个结论降到什么表述。
  禁止"建议补充论证"式空话（校验脚本会拦截）。

## 6. Stage 6：落盘纪律（贯穿全程）

- 读完 case.json → **立即写 result.json 骨架（含 case_id + contract 全字段）**
- claims 完成 → 更新 result.json
- 每完成 1–2 类 facet → 追加 findings 更新 result.json
- 全部完成 → 跑复核脚本 → 修复 → 终版落盘

## 7. result.json 默认 schema（contract 优先）

```json
{
  "case_id": "<原样来自case.json>",
  "status": "complete|partial|failed",
  "coverage": {"source_complete": true, "source_chars": 0,
    "sections_indexed": [], "sections_unchecked": [], "truncation_note": ""},
  "facet_results": [{"facet": "fact_check", "findings": 0, "conclusion": "..."}],
  "claims": [],
  "findings": [{"id":"F001","category":"insufficient_evidence","type":"logic_jump",
    "severity":"critical","location":{"section":"5 Discussion","paragraph":2,"sentence_index":7},
    "quote":"≤40字逐字摘录","evidence":"依据：对照C1@Abstract与Methods设计",
    "impact":"如何影响主结论","revision":{"action":"soften_claim|add_evidence|rewrite_sentence|fix_consistency",
    "target_quote":"要改的原句","suggested_rewrite":"改后的句子/要补的具体证据"},
    "status":"confirmed|needs_review"}],
  "passed_checks": ["查过且未发现问题的关键项，每 facet 至少一条"],
  "needs_review": ["拿不准的条目+原因"],
  "unchecked_items": ["未查部分+原因"],
  "uncertainty_notes": ["判断不确定性与修订优先序"],
  "summary": {"total_findings": 0,
    "by_severity": {"critical":0,"major":0,"minor":0,"info":0}}
}
```

**语言**：result.json 中 quote 原样保留材料语言；其余叙述字段与材料同语言
（中文材料用中文，英文材料用英文）。

## 8. Stage 7：自动复核（强制最后一步，0–2 次请求）

```bash
python <skill根>/scripts/verify_audit.py \
  --result /app/output/result.json \
  --source /app/work/paper_text.txt \
  --structure /app/work/structure.json \
  --case /input/case.json \
  --out /app/output/verification_report.json
```

核对：schema 完整、quote 为原文子串、枚举合法、六 facet 覆盖、
summary 计数一致、空话建议拦截、location 与结构索引一致。
FAIL 逐条修复重跑直至 PASS；无法修复项如实写入 `uncertainty_notes`。
交付前用 `python -c "import json;json.load(open('/app/output/result.json'))"`
做一次 JSON 合法性往返检查（骨架+增量写入过程中可能产生尾逗号/截断）。
预算允许时把校验脚本跑**两遍**（修改后再跑一次确认 PASS），以两次 PASS 的
verification_report.json 为准——重复运行下结果应稳定。
`verification_report.json` 必须随 result.json 一起交付。

## 9. 预算分配（64 请求/900 秒）

| 阶段 | 预算 |
|------|------|
| Stage 0 读输入+契约骨架 | ≤3 |
| Stage 1 结构提取 | 0（脚本） |
| Stage 2 主张清单 | ≤2 |
| Stage 3 六类核查+矩阵 | ≤8 |
| Stage 4/5 分级与建议 | 随 Stage 3 即时完成 |
| Stage 7 复核与修复 | ≤2 |
| 剩余 | 缓冲 |

原则：少量大请求优于多次小请求；每轮输出直接是可落盘的 JSON 片段。

## 10. 异常处置

| 情况 | 处置 |
|------|------|
| PDF 提取失败/扫描版 | 先 OCR；仍失败 → status=partial + unchecked_items 写明，不编造 |
| 超长截断 | 记录截断点，已查部分照常交付，source_complete=false |
| 引文全文不可获取 | 只核使用自洽性；无法外核 → needs_review，不臆断 |
| 章节缺失 | 该方向标 needs_review，不假设作者没做 |
| 无 output_contract | 用 §7 默认 schema |
| 校验脚本不可运行（无 python 等） | 手工逐条核对 quote 是否逐字存在，并在 uncertainty_notes 写明脚本未运行 |
| 预算告急 | 立即落盘已确认部分 + 跑校验，再继续增补 |

## 11. 参考文件

- `references/workflow.md` — 操作手册与预算细则
- `references/checks.md` — 六类判定细则、正反例、防误读清单
- `references/severity-rubric.md` — 严重度判据
- `references/output-schema.md` — 字段规范与 contract 适配
- `references/example-output.md` — 最小示例（示意输出，非正式案例结果）
- `references/audit-checklist.md` — 供评审/研究者独立复核结果的人工清单
- `scripts/extract_structure.py` — 结构提取（仅标准库，Python≥3.8）
- `scripts/verify_audit.py` — 自动复核（仅标准库，Python≥3.8）
