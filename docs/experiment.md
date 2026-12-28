# 项目 3 实验设计 v1（预注册）

> 日期：2026-12-28 ｜ 任务 #34（第 1/2 天）
> 冻结基线：`data/requirements.jsonl`（commit 800ab45）、prompt v1、规则 v0（`src/rules.py`）、`docs/scoring.md` v2.1、`temperature=0.2`。
> 跑数据期间不改 prompt / 词表 / 权重 / `SIM_THRESHOLD`；要改就开 v2，旧数据全量重跑。

## 1. 要回答的 4 个问题

| 编号 | 问题 | 用什么指标 |
|---|---|---|
| RQ1 | AI 比人工快多少（把人工复核也算进去）？ | 人工提效比 |
| RQ2 | AI 覆盖得更全，还是漏得更多？ | 场景覆盖率、漏测率 |
| RQ3 | AI 的用例能不能直接用？3 轮之间稳不稳？ | 规则有效率、人工可采纳率、输出一致性 |
| RQ4 | 去重阈值 0.85 该怎么定？ | 查重误报 / 漏报（FP / FN） |

## 2. 样本

| 项 | 定稿 | 为什么 |
|---|---|---|
| 主样本 | REQ-A-001（simple，9 场景）、REQ-B-001（medium，9）、REQ-C-001（complex，9） | scope §7「simple / medium / complex 各 1」；三条都是 9 个 scenario_tags，覆盖率分母一致 |
| 扩展样本 | REQ-A-002（simple，10 场景） | 数据里多出的第 2 条 simple；不进主对比（没有人工基线），只在「AI 换一条简单需求还稳吗」时补看；12/26 pilot 的 20 条含它 |
| 每需求条数 | N = 5 条 / 组 / 轮 | 与 12/26 pilot 同预算；人写 5 条约 10–15 分钟 / 需求 |
| 输入 | 需求正文 + scenario_tags 清单 | 人和 AI 拿同一份输入（人工写时只许看这两个，不看缺口表 / AI 结果） |
| 轮次 | 3 轮 | scope §7「每组 3 次，取均值 + 方差」 |

## 3. 分组

| 组 | 做什么 | 不许看 | 计时口径 |
|---|---|---|---|
| 基线组 H（人工） | 从零写 N=5 条结构化用例（前置 / 步骤 / 预期 / 场景标签）到 `human-r{r}.txt` | AI 结果、历史用例、缺口表 | 从开始读需求到写完 5 条并自查完；含思考，不含休息 |
| 实验组 E（AI） | prompt v1 × deepseek-chat × temperature 0.2 × N=5，跑 3 轮；规则 v0 打分；再人工盲评 | 生成时不给人工基线；盲评时不给规则分和规则判定 | 生成：脚本实测 wall-clock；复核：只读用例 + 填判定 + 写一句理由，计时填 `review_minutes` |

- **基线写作顺序**（抵消学习 / 疲劳）：R1 A→B→C，R2 B→C→A，R3 C→A→B；同一需求每轮都重写，**不许复制上一轮**；中途不查 AI 用例。
- **人工复核**：AI 3 轮全部用例（正常 45 条）全量盲评；判定 ∈ {可直接采用, 修改后采用, 弃用}，附一句理由；**只判定，不重写用例**。
- **单轮提效比** = 人工单轮耗时 ÷（AI 单轮 3 个需求生成秒数之和 + 该轮人工复核分钟）。

## 4. 记录字段

| 位置 | 字段 |
|---|---|
| 人工基线输入 `reports/experiment/human-r{r}.txt` | 小节头 `## REQ-A-001 9.5 min`（需求 + 分钟数）；每条一行四列（前置 / 步骤 / 预期 / 场景标签），用半角竖线分隔（标签用「、」；内容里不要出现半角竖线） |
| 用例行 `human-r{r}.jsonl` / `ai-r{r}.jsonl` | `case_id`（`H-R1-REQ-A-001-01` / `AI-R1-REQ-A-001-01`）、`req_id`、`group`（human/ai）、`run`、`precondition`、`steps`、`expected`、`scenario_tags`、`prompt_version`（AI=v1，人工=null）、`scores` / `total` / `verdict` / `dedupe_hit` / `reasons`（同一套规则 v0） |
| 人工复核 `ai-r{r}-reviewed.jsonl` | 在 AI 行上追加 `human_verdict`、`human_reason` |
| 时间 | `human-time.jsonl`（run, req_id, minutes, cases）、`ai-time.jsonl`（run, req_id, gen_seconds, cases, rejects）、`review-time.jsonl`（run, minutes, cases） |
| 拒收 | `ai-rejects.jsonl`（run, req_id, case_id, why）；**不静默丢** |

## 5. 指标定义（Day 60 只按这里算）

| 指标 | 公式 | 口径 / 边界 |
|---|---|---|
| 规则有效率 | （可直接采用 + 修改后采用）÷ 解析成功条数 | parser 拒收的不进分母，**拒收率 = 拒收 ÷ 请求数** 单列；某需求某轮解析成功 0 条 → 该轮该需求覆盖率记 0，有效率按实际条数 |
| 人工可采纳率 | 人工判「可直接 / 修改后」÷ 人工复核条数 | 只对 AI 组；与规则口径的一致性单列「规则 vs 人工一致率」 |
| 场景覆盖率 | 该轮该需求覆盖到的 scenario_tags 去重数 ÷ 需求 scenario_tags 总数 | 被弃用、查重命中的用例也计入覆盖（与 12/26 口径一致）；每组每轮各算，3 轮报均值 ± 样本标准差 |
| 漏测率（AI 相对人工，主口径） | 人工 3 轮并集覆盖到、AI 3 轮并集没覆盖到的场景数 ÷ 人工 3 轮并集覆盖的场景数 | 用「3 轮并集」比能力；另报两组的需求级漏测率 = 1 − 3 轮并集覆盖率 |
| 人工提效比（主口径 = 端到端） | 人工单轮耗时 ÷（AI 单轮生成分钟 + 该轮人工复核分钟） | 每轮 1 个比值，3 轮报均值 ± 样本标准差；另附「纯生成提效比」只作参考（不含复核） |
| 输出一致性 | 同一需求 3 轮覆盖场景集合两两 Jaccard 均值（3 对）；另报规则有效率的样本标准差 | 1 = 3 轮覆盖完全一样；Jaccard = 交集大小 ÷ 并集大小 |
| 规则 vs 人工一致率 | 规则 verdict 与人工 verdict 相同的条数 ÷ 复核条数 | 9 条校准 6/9（CASE-B-002 / B-003 / EXTRA-002 不一致）；AI 45 条复核再算 |

- 均值 / 方差一律 `statistics.mean` / `statistics.stdev`（**样本标准差，n−1**）；每个需求 3 个值，组级再对 3 轮取均值 ± sd。
- 20 条 pilot 的 A-001 56% 等数字**不混进**正式 3 轮；正式数据只用 `reports/experiment/`。

## 6. 相似度阈值实验（误判统计）

- 标注对：`review/calibration-cases.json` 同 req 两两配对 = **10 对**；手写判「查重命中」= 重复 **2 对**（CASE-B-001↔CASE-B-002、CASE-B-001↔CASE-B-003），其余 8 对 = 不重复。
- 方法：2-gram / 3-gram / 字集合 Jaccard（复用 `similarity_lab.py`）。
- 阈值网格：0.10–0.90，步长 0.05；判定 `similarity > t` 为重复（与 scoring.md 的 `> 0.85` 一致）。
- 统计：TP / FP / FN / TN；误判数 = FP+FN；误报率 = FP ÷ (FP+TN)；漏报率 = FN ÷ (FN+TP)；recall。
- 选阈值规则：误判数最小 → 并列取 FP 少 → 再并列取阈值更高（更保守）。
- 结论约束：**正例只有 2 个 → 只做初筛，不改 `SIM_THRESHOLD=0.85`**；要改先扩标注（正例 ≥ 8）或换特征（场景标签 + 操作对象 + 操作类型）。
- 影响预览（不算准确率）：12/26 pilot 20 条的同 req **40 对**，无标签，只看候选阈值会多标多少对。

## 7. 偏差与局限（Day 60 写报告必须抄进去）

- **基线作者今早已看过 AI 覆盖率缺口表**（知道 AI 漏了哪些场景）→ 人工基线会被「AI 漏了什么」引导。写作时只开需求正文 + scenario_tags；报告里必须把这条写成 limitation。
- 同一人写 + 同一人复核：基线 3 轮有学习效应（轮换顺序只能缓解）；没有第二位评审，不存在 inter-rater 一致性。
- 样本小：3 需求 × 5 条 × 3 轮；AI 输出随机（temperature=0.2）；结论只对这批需求 / 这个 prompt 有效。
- 人工复核不是盲于组别（知道是 AI），但**盲于规则分**；用于规则校验，不能当金标准。
- 阈值标注集只有 2 个正例；AI 用例对的分数没有标签，只能看影响、不能算准确率。
- **偏差记录**（跑的过程中发生就填）：（示例）基线仅完成 R1 / R2，缺 R3；AI 某轮某需求拒收 N 条。

## 8. 复现与交接

- 冻结：开工 HEAD（实测 800ab45）、prompt v1、规则 v0、`SIM_THRESHOLD=0.85`、`temperature=0.2`、N=5、主样本 3 条。
- 原始输出 / 规则分 / 人工判定 / 时间全部落盘 `reports/experiment/`；12/26 pilot 保留，不混进正式 3 轮。
- Day 60 只读这些文件算指标 + 画图，**不再重新生成**（除非明确开 v2 并全量重跑）。
- 命令：`python src/experiment.py baseline|ai|sheet|review`、`python src/threshold_lab.py`。
