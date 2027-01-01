# SUBMISSION — 论文逻辑与论证审查 Skill（claim-evidence-audit）

挑战：challenge-16d4414d（论文论证与章节一致性审查 Skill）
作品：一个可被 Agent 加载的审查 Skill + 自动复核脚本，GitHub 公开链接见 `GITHUB_URL.txt`。

## 一、好任务：解决什么真实问题

论文里最难查的不是错别字和格式，而是**主张与证据之间的断裂**：结论强度超出数据
支撑范围、引用不支持所引表述、方法回答不了研究问题、统计口径与结论方向相反、
引言承诺的分析结果章没有交付、相关被写成因果。

现有 AI Agent 做这类审查的失败高度集中在七处：做成摘要复述式读后感、定位只到
章节名、把对照/假设/转述误判为缺陷、严重度全部标"中"、建议不可执行、长文截断
仍宣称全文审完、没有可复核的过程记录。本作品针对这七个失败点给出**程序化约束**：
每条问题必须带逐字摘录并被脚本核对原文、每条建议必须落到具体句子、六类 facet
必须逐一给出检查结论、截断必须如实申报。这不是一个提示词，而是一套让基础 Agent
稳定产出可交付审查结果的流水线规范。

## 二、好作品：怎么用

### 结构

```
SKILL.md                     # Skill 本体：YAML frontmatter + 十段操作规程
references/workflow.md       # 全流程操作手册与预算分配（64 请求/900 秒）
references/checks.md         # 六类检查项判定细则与正反例、跨章节矩阵、防误读清单
references/severity-rubric.md# 严重度四级判据（critical/major/minor/info）
references/output-schema.md  # result.json 字段规范与 contract 适配规则
references/example-output.md # 最小调用示例（自造文本，已标注为示意输出）
scripts/verify_audit.py      # 自动复核脚本（仅标准库，Python≥3.8）
```

### 用法（Agent 侧）

1. 平台把 Skill 安装到 `/skills/weekly-skill`，案例输入为 `/input/case.json` + `task.md`。
2. Agent 按 SKILL.md 执行 Stage 0–8：输入识别 → 结构索引 → 主张清单 → 六类核查 +
   跨章节矩阵 → 严重度分级 → 修订建议 → 写 `/app/output/result.json` → 跑复核脚本。
3. 最终交付 `result.json` + `verification_report.json`（机械复核证据）。

### 用法（人工侧）

任何人对一篇论文做审查，都可让 Agent 加载本 Skill 直接说"审查这篇论文"；
或按 `references/example-output.md` 的输入输出约定手动复跑脚本。

### 输出形态（result.json 核心字段）

- `coverage`：全文覆盖状态（是否截断、哪些章节已查/未查）。
- `facet_results`：六类检查（事实核验/引用支持/方法设计/统计报告/论证链/规范一致性）
  逐类给出"发现 N 条 / 未发现 / 无法检查及原因"。
- `claims`：主张清单，区分作者主张/引用观点/假设情形/对照设置及强度限定。
- `findings`：逐条问题 = 类别 + 类型 + 严重度 + 原文定位 + ≤40 字逐字摘录 +
  判断依据（引用对方位置）+ 影响说明 + 可执行修订（补什么证据/改哪句/降哪个结论）。
- `passed_checks / needs_review / unchecked_items / uncertainty_notes`：如实申报
  查过什么、什么待复核、什么没查、判断不确定性。
- 若 case.json 定义了 `output_contract`，其全部必填字段会被映射进 result.json 顶层。

## 三、好效果：对比与证据

### 与基础 Agent 的对照逻辑（平台侧）

平台用相同案例对基础 Agent 与加载本 Skill 的 Agent 做对照。本 Skill 针对的七类
失败模式即对照增益的直接来源：

| 失败模式 | 本 Skill 的程序化约束 |
|----------|----------------------|
| 摘要复述式审查 | 六类 facet_results 必须逐类给出检查结论，禁止整体性评语 |
| 定位只到章节名 | 强制 ≤40 字逐字摘录，脚本核对子串匹配 |
| 误判对照/假设/转述 | 防误读清单 + 主张四分类（author_claim/cited_view/hypothesis/control_setup） |
| 严重度一律"中" | 四级判据 + 每条强制分级依据 + 同档报警 |
| 建议不可执行 | 修订三选一（补证据/改句子/降结论），空话检测 |
| 截断仍称全文审完 | coverage.source_complete + unchecked_items 强制申报 |
| 无可复核记录 | verification_report.json + /app/work 中间产物落盘 |

### 机械复核证据（本地自测）

`scripts/verify_audit.py` 在合成示例上验证通过（PASS，0 错误 0 警告）；
人为注入 3 类缺陷（伪造摘录、删 facet、编造计数、空话建议）后，脚本全部检出
（FAIL，6 errors），证明复核机制有效。示例见 `references/example-output.md`
（已标注为示意输出，非正式案例结果）。

### 创新增量

- **主张—证据逐条对齐**：跨章节矩阵逐条对齐"摘要↔引言↔方法↔结果↔讨论"，
  不允许抽查，断点即 cross_section finding。
- **摘录可机械核验**：quote 必须是原文归一化子串，评审可独立复核，
  杜绝"幻觉摘录"。
- **可解释严重度**：影响范围/可修正性/复现性三维判据，输出修订优先序。

### 边界与限制

不负责文字润色、查重、参考文献格式、统计复算、投稿策略。引用支持类检查只核
"表述与使用是否自洽"，外部文献不可获取时标 needs_review，不臆断。

## 四、v2.0 改进记录（诚实变更日志）

v1.0（attempt #199131）平台实测 64.67/100（同内容的无 GitHub 链接版 #199130 得 57，
印证 GitHub 链接 5 分生效且运行存在方差）。针对评分维度推断的失分点，v2.0 做出以下
可验证的改进：

| 推断失分点 | v2.0 对应改进 |
|-----------|--------------|
| output_contract 适配不机械，result.json 字段与案例契约不符会重创任务完成度 | Stage 0 第 4 步改为机械流程：读完 case.json 立即把 contract 全字段复制成 result.json 骨架 + case_id 落盘；contract 有条目结构示例则照抄字段名并保留本 Skill 细节字段 |
| 900 秒预算内模型操作过多，易超时只剩部分结果 | 新增 `scripts/extract_structure.py`：结构索引（章节/段落/句子号+字符区间）由脚本 0 请求完成；定位引用结构索引，不再整篇重读；预算表收紧到 ≤15 请求完成主流程 |
| 结果正确性受误报拖累 | 精度优先政策写入铁律：findings 上限 ~15 条；拿不准一律 needs_review；防误读清单为上报最后一道闸 |
| 两次相同提交 57 vs 64.67 显示运行方差大（可靠体验） | 落盘纪律强化：骨架先行、每批发现即写、/app/output 始终有合法 JSON；校验脚本新增 --structure 校验（location 与结构索引一致性） |
| 英文案例下的语言一致性 | 输出语言规则：quote 原样保留材料语言，叙述字段与材料同语言 |
| 技能安装路径假设过死 | Skill 根目录自定位：以 SKILL.md 所在目录为根，不硬编码 /skills/weekly-skill |

复核脚本同步升级：verify_audit.py 新增 G 组检查（location.section 必须在结构索引中、
paragraph 不越界）。本地测试：结构提取脚本在样例论文上正确产出 6 章节/5 段/18 句索引；
verify_audit.py 对超界 paragraph、伪章节名能检出。

## 五、边界与限制（v2）

结构提取脚本处理纯文本（PDF 提取产物）；扫描版走 OCR 后同样适用。极不规范排版
（无章节标题、单段落超长）下章节识别可能退化为"(preamble)"单章节，此时定位仍
精确到段落/句子号，不受影响。校验脚本不可运行时按 SKILL.md §10 手工核对并如实申报。

## 六、v2.1 打磨（同一轮迭代内）

v2.0 实测 84/100（attempt #200233，较 v1 +19.3）。v2.1 针对剩余差距做低风险收紧：
①contract 每个字段交付前必须填有意义值、条目示例逐字段照抄（防空占位失分）；
②严重度虚高防护（critical 只留真正动摇主结论的断点，给出诚实分布参考）；
③交付前 result.json JSON 合法性往返检查（防增量写入产生截断/尾逗号）。

## 七、v2.2 生态补强

v2.1 实测 85/100。v2.2：新增 MIT LICENSE 与 `references/audit-checklist.md`
（供评审/研究者 5 分钟内独立复核任何审查结果的人工清单，覆盖机械层/正确性抽查/
覆盖诚实度/增益判断四层）；复核脚本双跑确认策略写入 SKILL.md（重复运行结果
应稳定，回应"运行稳定性 4 分"）。
