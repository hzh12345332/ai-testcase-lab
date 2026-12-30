# AI 辅助测试用例生成与质量评测量化平台

> 把「用 AI 生成测试用例」从凭感觉变成有指标、可复现、可对比的工程流程。
> **端到端提效 2.32× ± 0.21（含人工复核）｜漏测率 7.7%（2/26）｜规则有效率 82.2% ± 3.8pp**

## 结论（第一屏）

**对照实验**：3 条需求（REQ-A-001 / B-001 / C-001）× 每需求 5 条 × 3 轮；对照组 = 人工从零写 45 条，实验组 = AI 生成 45 条 + 人工盲评；口径见 docs/experiment.md §5。

| 指标 | 结果（3 轮） | 口径 |
|---|---|---|
| **端到端提效比（主口径）** | **2.32× ± 0.21**（2.24 / 2.16 / 2.56） | 人工单轮 37.1 min ÷（生成 0.15–0.27 min + 人工复核 13.0–17.5 min）；复核占 AI 端到端 97.9%–99.2% |
| **漏测率（3 轮并集）** | **7.7%（2/26）** | 人工并集有、AI 并集无；2 个场景都在 REQ-B-001：主播取消直播、通知被关闭 |
| 场景覆盖率（每轮） | AI 80.2% ± 7.7pp / 人工 59.3% ± 3.7pp | 分母 = 每轮 27 个场景；被弃用 / 查重命中也计入覆盖 |
| 规则有效率 | 82.2% ± 3.8pp | （可直接采用 + 修改后采用）÷ 解析成功条数；拒收 0/45 |
| 人工可采纳率 | 100%（45/45） | 可直接 35 + 修改后 10，没有弃用 |
| 规则 vs 人工一致率 | 60.0%（27/45） | 两把尺 verdict 相同；18 条分歧 = A 类 8（规则误杀）+ B 类 10（规则过宽） |
| 输出一致性（Jaccard） | AI 0.832 / 人工 0.498 | 同一需求 3 轮覆盖集合两两 Jaccard 均值；稳定 ≠ 不漏 |

**一句话**：端到端 2.32× 是保守数字；漏测率 7.7% 是「2 个具体场景」的缺口，不是「AI 漏一半」。纯生成 197.8× ± 71.4 不含人工复核，只作参考、不作主指标。

**30 秒口述**：2.32× 比 197.8× 低，是因为分母含每轮 13.0–17.5 min 的人工复核，占 AI 端到端耗时 97.9%–99.2%；漏的 2 个场景是 REQ-B-001 的主播取消直播、通知被关闭。

汇总页（离线可看）：[reports/figures/index.html](reports/figures/index.html)。完整报告见 `reports/experiment-report.md`。

## 图表

| 图 | 文件 | 看什么 |
|---|---|---|
| 覆盖率 | `reports/figures/01-coverage.svg` | 每需求人工 vs AI 覆盖率（3 轮均值 ± 样本标准差） |
| 提效比 | `reports/figures/02-efficiency.svg` | 每轮人工耗时 vs AI 端到端耗时；柱上标端到端提效比 |
| 一致率 | `reports/figures/03-agreement.svg` | 规则有效率 / 人工可采纳率 / 规则 vs 人工一致率 |
| 阈值扫描 | `reports/figures/04-threshold.svg` | 3 方法 × 17 阈值误判数（FP+FN）；0.85 与最佳阈值 |
| 汇总页 | `reports/figures/index.html` | 4 张图 + 说明，离线可打开 |

![覆盖率：人工 vs AI](reports/figures/01-coverage.svg)
![每轮耗时与端到端提效比](reports/figures/02-efficiency.svg)
![规则有效率 / 人工可采纳率 / 一致率](reports/figures/03-agreement.svg)
![阈值扫描：误判数](reports/figures/04-threshold.svg)

## 怎么跑

环境：Python 3.12；纯标准库（不需要装第三方包）；只有「重新采集 AI」那一步需要 `.env`（DEEPSEEK_API_KEY），`.env` 已在 `.gitignore`，不进 Git；ai 会联网调 DeepSeek。

### 复算（读已有 3 轮数据，不调 API、不改数据）

| 命令 | 目的 | 得到什么 | 怎么验证 |
|---|---|---|---|
| `python src/metrics.py` | 从 3 轮 JSONL 算 7 个指标 | `reports/experiment/metrics.json` | 打开看 `efficiency.e2e` = 2.32 ± 0.21 |
| `python src/report.py` | 把 metrics.json 渲染成报告 | `reports/experiment-report.md`（§0–§9） | 搜得到 `2.32× ± 0.21`、`7.7%（2/26）` |
| `python src/charts.py` | 画 4 张图 + 汇总页 | `reports/figures/*.svg` + `index.html` | 浏览器打开 `reports/figures/index.html` |
| `python src/threshold_lab.py` | 阈值 × 误判统计 | reports/similarity-threshold.md（6 节） | 打开看 0.85 行 TP0 FP0 FN2 TN8、最佳 0.40 / 0.30 / 0.60 |

4 条跑完 `git status` 应还是 clean（复算只重写派生文件）。

### 重新采集（会覆盖对应数据；`ai` 会调用 DeepSeek）

| 命令 | 目的 | 副作用 |
|---|---|---|
| `python src/experiment.py baseline` | 导入人工基线 txt → jsonl + 时间 | 覆盖 `human-r*.jsonl` |
| `python src/experiment.py ai` | AI 3 轮生成（prompt v1 / temperature 0.2） | 调 API、覆盖 `ai-r*.jsonl` |
| `python src/experiment.py sheet` | 生成盲评材料（不含规则分） | 覆盖 `review-r*.md/.txt` |
| `python src/experiment.py review` | 合并人工复核 → 一致率 | 覆盖 `ai-r*-reviewed.jsonl` + `review-time.jsonl` |

## 已知问题与下一步（v2 候选，不在 v1 上打补丁）

- **A 类 8 条（规则误杀）**：全在 REQ-C-001；`executable=0` 一票否决（`ACTION_RE` 未收录「导出 / 生成 / 检查 / 查询 / 读取 / 执行」）；scores 6×5/0/5 + 2×4/0/5。v2：ACTION_RE 补动词 + 动作带对象，回归 9 条校准 + 45 条复核。
- **B 类 10 条（规则过宽）**：7 条 validity=4（补了需求没写的 403/400/409 等细节，总分 4.6 仍 ≥ 3.5）+ 3 条 validity=5（步骤不具体 / 预期少断言）。v2：validity=4 封顶「修改后采用」；可执行性检查具体值 / 断言。
- **去重阈值 0.85 保持不动**：标注 10 对（重复 2 / 不重复 8）三方法 0.85 均 TP0 / FP0 / FN2 / TN8；最佳 2-gram 0.40（0.35、0.40）、3-gram 0.30（0.20、0.25、0.30）、字集合 0.60；CASE-B-001↔B-002 分数低于不重复对(CASE-B-001↔CASE-B-004)（2-gram 0.116 < 0.316）→ 特征问题，不是阈值问题。下一步：扩标注（≥ 30 对、正例 ≥ 8）或加「场景标签 + 操作对象 + 操作类型」三元组特征，再开阈值实验 v2。

## 限制与偏差

- 基线作者看过 AI 缺口表 → 人工基线覆盖可能被抬高，漏测率 7.7% 可能偏高（对 AI 不利）；写基线时只看了需求正文 + scenario_tags，但无法消除。
- 同一人写 + 同一人复核 → 学习效应（人工耗时 39.6 / 37.7 / 34.0 min）使提效比 2.32× 可能被低估；无第二位评审，无 inter-rater 一致性，人工判定只是参考尺。
- 复核非盲于组别（知道是 AI，只盲于规则分）→ 人工可采纳率 / 一致率不是金标准，只能用来校验规则。
- 样本小：3 需求 × 5 条 × 3 轮；AI temperature=0.2 随机（A-001 三轮 55.6 / 100 / 55.6）→ 只报均值 ± 样本标准差。
- 阈值标注只有 2 个正例、40 对无标签 → 只做初筛，不动 0.85；且 B-001↔B-002 分数倒挂 → 特征问题。
- 2/26 只有 2 个漏测场景 → 置信区间宽（约 2%–24%），不能拿 7.7% 推断所有需求。
- 结论只对这批需求 / prompt v1 / 规则 v0 / 这个模型有效。

## 目录

`data/` 需求数据集 · `docs/` 需求 / 评分 / 实验口径 · `prompts/` Prompt 模板（版本化）· `src/` 生成 / 评分 / 指标 / 报告 / 图表 · `scripts/` 工具 · `reports/` 实验数据 / 报告 / 图表 · `review/` 校准样例
