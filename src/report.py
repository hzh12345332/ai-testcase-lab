#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Day 60：把 metrics.json 渲染成 reports/experiment-report.md。

只读 reports/experiment/metrics.json（由 src/metrics.py 生成）；
不重新生成实验数据、不改任何口径。
用法：python src/metrics.py && python src/report.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "reports" / "experiment" / "metrics.json"
OUT = ROOT / "reports" / "experiment-report.md"
FIG = "figures"


def ms(d, nd=1):
    sd = "—" if d.get("sd") is None else (("%." + str(nd) + "f") % d["sd"])
    return ("%." + str(nd) + "f ± %s") % (d["mean"], sd)


def msp(d, nd=1):
    sd = "0" if d.get("sd") is None else (("%." + str(nd) + "f") % d["sd"])
    return ("%." + str(nd) + "f%% ± %spp") % (d["mean"], sd)


def pct(x):
    return "%.1f%%" % x


def main():
    m = json.loads(IN.read_text(encoding="utf-8"))
    c, rule, human, agree = m["counts"], m["rule"], m["human_review"], m["agreement"]
    cov, con, eff, dis = m["coverage"], m["consistency"], m["efficiency"], m["disagreement"]
    th = m["threshold"]
    runs = ("1", "2", "3")
    L = []

    L += [
        "# 项目 3 实验报告 v1 ｜ AI 用例生成：指标量化、漏测率与阈值",
        "",
        "> 日期：2026-12-29 ｜ 任务 #34（第 2/2 天）",
        "> 数据：`reports/experiment/`（Day 59 采集：主样本 3 条需求 × N=5 条 × 3 轮，人工 45 条 + AI 45 条）",
        "> 口径：`docs/experiment.md` §5（预注册，Day 60 只算不猜、不重新生成）；阈值结论来自 `reports/similarity-threshold.md`",
        "> 数字来源：`src/metrics.py` → `reports/experiment/metrics.json`；本报告由 `src/report.py` 渲染。**所有数字都能从 JSONL 复算。**",
        "> 舍入约定：均值 / 样本标准差（n−1）用未舍入的原值计算后再四舍五入到 1 位；用表中已舍入值反算可能有 ±0.1 的差。",
        "",
    ]

    # ---------- 0. 结论 ----------
    e = eff["e2e"]
    pure = eff["pure"]
    leak = cov["leakage"]
    L += [
        "## 0. 结论（README 第一屏直接可用的口径）",
        "",
        "| 指标 | 结果（3 轮） | 怎么读 |",
        "|---|---|---|",
        "| **端到端人工提效比（主口径）** | **%.2f× ± %.2f**（%s） | 人工每轮 %.1f min vs AI 生成+复核 %.2f min；复核占 AI 端到端耗时 %s |" % (
            e["mean"], e["sd"], " / ".join("%.2f" % v for v in e["values"]),
            eff["base"]["mean"], eff["ai_total"]["mean"],
            "、".join("%.1f%%" % r["review_share"] for r in eff["by_run"])),
        "| 纯生成提效比（仅参考，**不写主指标**） | %.1f× ± %.1f | 只除生成秒数（%s s），不含人工复核；不能代表工作流成本 |" % (
            pure["mean"], pure["sd"], " / ".join("%.1f" % v for v in eff["gen_seconds"]["values"])),
        "| **漏测率（AI 相对人工，3 轮并集）** | **%s**（%d/%d） | 人工并集覆盖了 %d 个场景，AI 并集漏 %d 个（全在 REQ-B-001）；反向人工漏 1 个（C-001 跨项目越权） |" % (
            pct(leak["rate"]), leak["missed_by_ai"], leak["human_union_total"],
            leak["human_union_total"], leak["missed_by_ai"]),
        "| 场景覆盖率（每轮整体均值） | AI **%s** vs 人工 %s | 分母为每轮 3 个需求的 27 个场景；被弃用/查重命中的用例也计入覆盖 |" % (
            msp(cov["overall"]["ai"]), msp(cov["overall"]["human"])),
        "| 规则有效率 | %s | 37/45 可直接采用、0 修改后、8 弃用；8 条弃用全是 C-001 的 executable=0 一票否决 |" % msp(rule["efficiency"]),
        "| 人工可采纳率 | %s（%d/%d） | 人工判可直接 35 + 修改后 10；人工没有判弃用 |" % (
            pct(human["acceptable"]["rate"]), human["acceptable"]["ok"], human["acceptable"]["total"]),
        "| 规则 vs 人工一致率 | %s（%d/%d） | 逐轮 %s；18 条分歧 = A 类 8 + B 类 10 |" % (
            pct(agree["overall"]["rate"]), agree["overall"]["same"], agree["overall"]["total"],
            " / ".join(pct(agree["by_run"][r]["rate"]) for r in runs)),
        "| 输出一致性（3 轮覆盖 Jaccard） | AI %s vs 人工 %s | 同一需求 3 轮覆盖集合两两 Jaccard 的均值（3 对）；越接近 1 越稳 |" % (
            ("%.3f" % con["overall"]["ai"]), ("%.3f" % con["overall"]["human"])),
        "| 拒收率 | %s（%d/%d） | AI 请求 45 条、解析成功 45、拒收 0；没有 `ai-rejects.jsonl` |" % (
            pct(c["reject_rate"]), c["ai_rejects"], c["ai_requests"]),
        "",
        "**一句话**：端到端 %.2f× 是能写进简历的保守数字；漏测率 %s 是「2 个具体场景」的缺口，不是「AI 漏一半」。"
        "AI 每轮覆盖率比人高（%s vs %s），但 3 轮并集反而少覆盖 1 个场景 —— 单轮覆盖高 ≠ 长期不漏。" % (
            e["mean"], pct(leak["rate"]), msp(cov["overall"]["ai"]), msp(cov["overall"]["human"])),
        "",
    ]

    # ---------- 1. 数据与口径 ----------
    L += [
        "## 1. 数据与口径（Day 60 只按 `docs/experiment.md` §5 算）",
        "",
        "| 项 | 本次取值 |",
        "|---|---|",
        "| 主样本 | REQ-A-001（simple）、REQ-B-001（medium）、REQ-C-001（complex），各 9 个 scenario_tags；REQ-A-002 是扩展样本，**不混进主对比** |",
        "| 每组每轮 | N = 5 条；3 轮；人工 3 轮 × 15 = 45 条，AI 3 轮 × 15 = 45 条 |",
        "| 人工基线 | `human-r{1,2,3}.jsonl` + `human-time.jsonl`（9 行） |",
        "| AI 组 | `ai-r{1,2,3}.jsonl` + `ai-time.jsonl`（9 行）；复核 `ai-r{1,2,3}-reviewed.jsonl` + `review-time.jsonl`（3 行） |",
        "| 拒绝 | parser 拒收 %d 条 / 45 请求（%s）；拒收不进有效率分母、单列拒收率 |" % (
            c["ai_rejects"], pct(c["reject_rate"])),
        "| 不计入 | 12/26 pilot 的 20 条 `run-2026-12-26/results.jsonl`（只用于阈值影响预览，**不混进正式 3 轮**） |",
        "| 只读 | Day 60 不重新生成 AI / 人工数据，不改 prompt / 词表 / 权重 / `SIM_THRESHOLD` / `docs/experiment.md` |",
        "",
        "> 定义提醒：**规则有效率** =（可直接采用 + 修改后采用）÷ 解析成功条数；**人工可采纳率** = 人工判可直接 / 修改后 ÷ 复核条数；"
        "**场景覆盖率** = 该轮该需求覆盖的场景去重数 ÷ 需求场景总数；**漏测率** = 人工 3 轮并集有、AI 3 轮并集无的场景数 ÷ 人工并集场景数；"
        "**端到端提效比** = 人工单轮耗时 ÷（AI 单轮生成分钟 + 该轮人工复核分钟）。",
        "",
    ]

    # ---------- 2. 指标明细 ----------
    L += [
        "## 2. 指标明细（逐轮）",
        "",
        "| 指标 | R1 | R2 | R3 | 3 轮均值 ± 样本标准差 |",
        "|---|---|---|---|---|",
        "| 人工基线耗时（min） | %.1f | %.1f | %.1f | %s |" % (
            eff["by_run"][0]["base_min"], eff["by_run"][1]["base_min"], eff["by_run"][2]["base_min"],
            ms(eff["base"])),
        "| AI 生成耗时（s） | %.1f | %.1f | %.1f | %.1f ± %.1f |" % (
            eff["by_run"][0]["gen_seconds"], eff["by_run"][1]["gen_seconds"], eff["by_run"][2]["gen_seconds"],
            eff["gen_seconds"]["mean"], eff["gen_seconds"]["sd"]),
        "| 人工复核耗时（min） | %.1f | %.1f | %.1f | %s |" % (
            eff["by_run"][0]["review_min"], eff["by_run"][1]["review_min"], eff["by_run"][2]["review_min"],
            ms(eff["review"])),
        "| AI 端到端（生成分钟 + 复核，min） | %.2f | %.2f | %.2f | %s |" % (
            eff["by_run"][0]["ai_total_min"], eff["by_run"][1]["ai_total_min"], eff["by_run"][2]["ai_total_min"],
            ms(eff["ai_total"], 2)),
        "| **端到端提效比** | %.2f× | %.2f× | %.2f× | **%.2f× ± %.2f** |" % (
            eff["by_run"][0]["e2e_ratio"], eff["by_run"][1]["e2e_ratio"], eff["by_run"][2]["e2e_ratio"],
            e["mean"], e["sd"]),
        "| 纯生成提效比（参考） | %.1f× | %.1f× | %.1f× | %.1f× ± %.1f |" % (
            eff["by_run"][0]["pure_ratio"], eff["by_run"][1]["pure_ratio"], eff["by_run"][2]["pure_ratio"],
            pure["mean"], pure["sd"]),
        "| 规则有效率 | %s | %s | %s | %s |" % (
            pct(rule["efficiency_by_run"]["1"]["rate"]), pct(rule["efficiency_by_run"]["2"]["rate"]),
            pct(rule["efficiency_by_run"]["3"]["rate"]), msp(rule["efficiency"])),
        "| 人工可采纳率 | %s | %s | %s | %s |" % (
            pct(human["acceptable_by_run"]["1"]["rate"]), pct(human["acceptable_by_run"]["2"]["rate"]),
            pct(human["acceptable_by_run"]["3"]["rate"]), msp(human["acceptable_rate_mean_sd"])),
        "| 规则 vs 人工一致率 | %s | %s | %s | %s |" % (
            pct(agree["by_run"]["1"]["rate"]), pct(agree["by_run"]["2"]["rate"]),
            pct(agree["by_run"]["3"]["rate"]), msp(agree["rate_mean_sd"])),
        "| AI 场景覆盖率（每轮整体） | %s | %s | %s | %s |" % (
            pct(cov["overall"]["ai"]["values"][0]), pct(cov["overall"]["ai"]["values"][1]),
            pct(cov["overall"]["ai"]["values"][2]), msp(cov["overall"]["ai"])),
        "| 人工场景覆盖率（每轮整体） | %s | %s | %s | %s |" % (
            pct(cov["overall"]["human"]["values"][0]), pct(cov["overall"]["human"]["values"][1]),
            pct(cov["overall"]["human"]["values"][2]), msp(cov["overall"]["human"])),
        "| AI 规则 verdict（可直接 / 修改后 / 弃用） | %d / %d / %d | %d / %d / %d | %d / %d / %d | 见 `metrics.json` |" % (
            rule["by_run"]["1"].get("可直接采用", 0), rule["by_run"]["1"].get("修改后采用", 0), rule["by_run"]["1"].get("弃用", 0),
            rule["by_run"]["2"].get("可直接采用", 0), rule["by_run"]["2"].get("修改后采用", 0), rule["by_run"]["2"].get("弃用", 0),
            rule["by_run"]["3"].get("可直接采用", 0), rule["by_run"]["3"].get("修改后采用", 0), rule["by_run"]["3"].get("弃用", 0)),
        "",
        "**提效比的结构（为什么 2.32× 不是 197.8×）**：生成只占 %.2f–%.2f 分钟，复核占 %.1f–%.1f 分钟；"
        "每轮复核占 AI 端到端耗时的 %s。分母里去掉复核，才会得到 124–267×。"
        "主口径必须含复核，这就是「端到端」。" % (
            min(r["gen_min"] for r in eff["by_run"]), max(r["gen_min"] for r in eff["by_run"]),
            min(r["review_min"] for r in eff["by_run"]), max(r["review_min"] for r in eff["by_run"]),
            "、".join("%.1f%%" % r["review_share"] for r in eff["by_run"])),
        "",
    ]

    # ---------- 3. 覆盖率与漏测 ----------
    L += [
        "## 3. 场景覆盖率与漏测率",
        "",
        "### 3.1 每轮每需求覆盖（已覆盖 / 该需求场景数）",
        "",
        "| 需求 | 人工 R1 | 人工 R2 | 人工 R3 | AI R1 | AI R2 | AI R3 |",
        "|---|---|---|---|---|---|---|",
    ]
    for rid in m["sample"]:
        cells = []
        for r in runs:
            cells.append("%d/%d" % (cov["by_run"]["human"][r][rid]["covered"], cov["by_run"]["human"][r][rid]["total"]))
        for r in runs:
            cells.append("%d/%d" % (cov["by_run"]["ai"][r][rid]["covered"], cov["by_run"]["ai"][r][rid]["total"]))
        L.append("| %s | %s |" % (rid, " | ".join(cells)))
    L += [
        "",
        "### 3.2 3 轮均值 ± 样本标准差（按需求）",
        "",
        "| 需求 | 人工覆盖率 | AI 覆盖率 | AI − 人工 |",
        "|---|---|---|---|",
    ]
    for rid in m["sample"]:
        h = cov["per_req"]["human"][rid]
        a = cov["per_req"]["ai"][rid]
        L.append("| %s | %s | %s | %+.1f pp |" % (rid, msp(h), msp(a), a["mean"] - h["mean"]))
    L += [
        "",
        "看 `REQ-A-001`：AI 三轮是 %s，均值 %s —— **一高一低一高**，只报最高那次（100%%）会把方差藏起来。"
        "人工同一需求三轮是 %s。" % (
            " / ".join("%s%%" % cov["by_run"]["ai"][r]["REQ-A-001"]["rate"] for r in runs),
            msp(cov["per_req"]["ai"]["REQ-A-001"]),
            " / ".join("%s%%" % cov["by_run"]["human"][r]["REQ-A-001"]["rate"] for r in runs)),
        "",
        "### 3.3 三轮并集与漏测率（主口径）",
        "",
        "| 需求 | 人工并集 | AI 并集 | AI 漏掉的场景 | 该需求漏测率 |",
        "|---|---|---|---|---|",
    ]
    for rid in m["sample"]:
        lu = cov["union"]["human"][rid]
        au = cov["union"]["ai"][rid]
        miss = cov["leakage"]["missed_scenes"].get(rid, [])
        L.append("| %s | %d/%d | %d/%d | %s | %.1f%% |" % (
            rid, lu["covered"], lu["total"], au["covered"], au["total"],
            "、".join(miss) if miss else "—", cov["leakage"]["by_req"][rid]["rate"]))
    L += [
        "| **合计** | **%d/%d** | **%d/%d** | **%d 个** | **%s（%d/%d）** |" % (
            cov["leakage"]["union_overall"]["human"], cov["leakage"]["union_overall"]["total_scenes"],
            cov["leakage"]["union_overall"]["ai"], cov["leakage"]["union_overall"]["total_scenes"],
            cov["leakage"]["missed_by_ai"], pct(cov["leakage"]["rate"]),
            cov["leakage"]["missed_by_ai"], cov["leakage"]["human_union_total"]),
        "",
        "**漏测率主口径** =（人工 3 轮并集有、AI 3 轮并集无）÷ 人工 3 轮并集 = **%d / %d = %s**。"
        "AI 漏掉的是 **REQ-B-001 的「%s」**；反向（人工漏、AI 有）是 **REQ-C-001 的「%s」**（%d/%d = %s）。"
        "两组的需求级漏测率（1 − 并集覆盖率）均值：人工 %.1f%%、AI %.1f%%。" % (
            cov["leakage"]["missed_by_ai"], cov["leakage"]["human_union_total"], pct(cov["leakage"]["rate"]),
            "、".join(cov["leakage"]["missed_scenes"].get("REQ-B-001", [])),
            "、".join(cov["leakage"]["ai_only_scenes"].get("REQ-C-001", [])),
            cov["leakage"]["ai_only"]["count"], cov["leakage"]["ai_only"]["human_union_total"],
            pct(cov["leakage"]["ai_only"]["rate"]),
            cov["leakage"]["union_miss_rate"]["human"], cov["leakage"]["union_miss_rate"]["ai"]),
        "",
        "> **为什么不矛盾**：AI 每轮覆盖率更高（%s vs %s），但「漏测率」比的是**3 轮并集**（多轮累计发现能力）。"
        "AI 在 B-001 从未覆盖「主播取消直播 / 通知被关闭」，三轮一次都没有；人工虽然每轮只覆盖 5/9，三轮并集补齐到 9/9。"
        "单轮覆盖高 ≠ 长期不漏。" % (msp(cov["overall"]["ai"]), msp(cov["overall"]["human"])),
        "",
    ]

    # ---------- 4. 一致性 ----------
    L += [
        "## 4. 输出一致性（同一需求 3 轮覆盖集合两两 Jaccard）",
        "",
        "| 需求 | 人工 3 对 Jaccard 均值 | AI 3 对 Jaccard 均值 |",
        "|---|---|---|",
    ]
    for rid in m["sample"]:
        L.append("| %s | %.3f | %.3f |" % (
            rid, con["per_req"]["human"][rid]["mean"], con["per_req"]["ai"][rid]["mean"]))
    L += [
        "| **组级（3 个需求均值）** | **%.3f** | **%.3f** |" % (con["overall"]["human"], con["overall"]["ai"]),
        "",
        "**读法**：AI 覆盖集合更稳定（%.3f），人工反而更不稳定（%.3f）—— 人工每轮重写、覆盖的场景在变，3 轮并集才补全；"
        "AI 稳定，但「稳定地漏掉 B-001 的两个场景」。**稳定 ≠ 不漏**；一致性要和漏测率一起读。" % (
            con["overall"]["ai"], con["overall"]["human"]),
        "",
    ]

    # ---------- 5. 规则 vs 人工 ----------
    A, B = dis["A"], dis["B"]
    a_scores = "、".join("%s×%d" % (k, v) for k, v in sorted(A["scores"].items()))
    a_reason = "、".join("「%s」×%d" % (k, v) for k, v in A["rule_reason"].items())
    b_val = "、".join("%s 分×%d" % (k, v) for k, v in sorted(B["validity"].items()))
    b_tot = "、".join("%s×%d" % (k, v) for k, v in sorted(B["total"].items()))
    L += [
        "## 5. 规则 vs 人工：60% 一致，18 条分歧拆成两类",
        "",
        "| 轮次 | 一致 | 一致率 | 规则：可直接 / 修改后 / 弃用 | 人工：可直接 / 修改后 / 弃用 |",
        "|---|---|---|---|---|",
    ]
    for r in runs:
        rr = rule["by_run"][r]
        hh = human["by_run"][r]
        L.append("| R%s | %d/%d | %s | %d / %d / %d | %d / %d / %d |" % (
            r, agree["by_run"][r]["same"], agree["by_run"][r]["total"], pct(agree["by_run"][r]["rate"]),
            rr.get("可直接采用", 0), rr.get("修改后采用", 0), rr.get("弃用", 0),
            hh.get("可直接采用", 0), hh.get("修改后采用", 0), hh.get("弃用", 0)))
    L += [
        "| **合计** | **%d/%d** | **%s** | %d / %d / %d | %d / %d / %d |" % (
            agree["overall"]["same"], agree["overall"]["total"], pct(agree["overall"]["rate"]),
            sum(rule["by_run"][r].get("可直接采用", 0) for r in runs),
            sum(rule["by_run"][r].get("修改后采用", 0) for r in runs),
            sum(rule["by_run"][r].get("弃用", 0) for r in runs),
            sum(human["by_run"][r].get("可直接采用", 0) for r in runs),
            sum(human["by_run"][r].get("修改后采用", 0) for r in runs),
            sum(human["by_run"][r].get("弃用", 0) for r in runs)),
        "",
        "| 类别 | 条数 | 规则 → 人工 | 分布 | 根因（只看证据，不改规则） |",
        "|---|---|---|---|---|",
        "| **A 类** | %d | 弃用 → 可直接采用 | 全在 C-001；scores %s；rule reason %s | `executable=0` 一票否决；`ACTION_RE` 没收录「导出 / 生成 / 检查 / 查询 / 读取 / 执行」等动词 → 用「导出/检查」写的步骤被判无动作 |" % (
            A["count"], a_scores, a_reason),
        "| **B 类** | %d | 可直接采用 → 修改后采用 | validity %s；总分 %s；R1/R2/R3 = %s | 规则把「补了需求没写的细节」只扣到 validity=4（%d 条，403/400/409 未验证）仍给 4.6 ≥ 3.5；validity=5 的 %d 条是步骤不具体 / 断言不全，规则看不出 |" % (
            B["count"], b_val, b_tot, " / ".join(str(B["by_run"].get(r, 0)) for r in runs),
            B["validity"].get("4", 0), B["validity"].get("5", 0)),
        "| 其他 | %d | — | — | — |" % dis["other"],
        "",
        "**两个方向的后果不同**：A 类是**规则误杀**（可执行性一票否决把能用的用例判死，8/45 = 17.8%），"
        "B 类是**规则过宽**（把「补了未验证细节」的用例直接放行，10/45 = 22.2%）。"
        "把 18 条分歧笼统说成「一致率 60%、规则不准」会丢掉两条具体改法。",
        "",
        "> 今天不改 `rules.py` / `scoring.md` / `prompts/v1.md`：协议在 Day 59 预注册，改判据会让 3 轮数据不可比。"
        "上面两条是 **v2 候选**：A → 扩 `ACTION_RE`（并回归 9 条校准 + 45 条复核）；B → validity=4 的用例要求标「待验证」、"
        "可执行性检查具体值与断言。改动后要全量重跑，不能在旧数字上打补丁。",
        "",
    ]

    # ---------- 6. 阈值 ----------
    L += [
        "## 6. 去重阈值：0.85 保持不动",
        "",
        "| 方法 | 0.85 的 TP/FP/FN/TN | 最佳阈值（并列区间） | 最佳 TP/FP/FN/TN | pilot 40 对命中：0.85 → 最佳 |",
        "|---|---|---|---|---|",
    ]
    for mt in th["methods"]:
        a85 = mt["at85"]
        best = mt["best"]
        p = mt.get("pilot", {})
        L.append("| %s | %d / %d / %d / %d | %.2f（%s） | %d / %d / %d / %d | %d → %d |" % (
            mt["name"], a85["tp"], a85["fp"], a85["fn"], a85["tn"],
            best["t"], "、".join("%.2f" % t for t in best["range"]),
            best["tp"], best["fp"], best["fn"], best["tn"],
            p.get("hits85", 0), p.get("hits_best", 0)))
    L += [
        "",
        "- 标注集：%d 对（重复 %d / 不重复 %d）；阈值网格 17 个（0.10–0.90，步长 0.05）；判定 `similarity > t`。"
        % (th["labeled_pairs"], th["positive"], th["labeled_pairs"] - th["positive"]),
        "- **0.85 三方法都是 TP=0、FP=0、FN=2、TN=8**：0 误杀、2 个换皮重复全漏。",
        "- 最佳阈值（误判最少 → FP 少 → 阈值高）：2-gram 0.40、3-gram 0.30、字集合 0.60，均 TP=1、FP=0、FN=1。",
        "- **抓不到的 CASE-B-001↔B-002** 在三种方法下都比「不重复」的 CASE-B-001↔B-004 低（2-gram 0.116 < 0.316；字集合 0.250 < 0.576）"
        " → 任何阈值都分不开，**是特征问题不是阈值问题**。",
        "- 影响预览：pilot 40 对（无标签）2-gram 2→11、3-gram 1→11、字集合 3→13；多标的是不是误杀**算不出**。",
        "- 决定：**`SIM_THRESHOLD` 保持 0.85 不动**；下一步扩标注（≥ 30 对、正例 ≥ 8）或加「场景标签 + 操作对象 + 操作类型」三元组特征，再开阈值实验 v2。",
        "",
    ]

    # ---------- 7. 局限 ----------
    L += [
        "## 7. 偏差与局限（写简历 / 面试时主动说）",
        "",
        "- **基线作者看过 AI 缺口表**（Day 59 早上）→ 人工基线可能被「AI 漏了什么」引导；这是已知偏差。",
        "- **同一人写 + 同一人复核**：3 轮有学习效应（人工耗时 %s，逐轮下降）；没有第二位评审，无 inter-rater 一致性。" % (
            " / ".join("%.1f" % r["base_min"] for r in eff["by_run"])),
        "- **样本小**：3 需求 × 5 条 × 3 轮；AI 输出有随机性（temperature=0.2），A-001 覆盖率三轮 %s（%s）。" % (
            " / ".join("%s%%" % cov["by_run"]["ai"][r]["REQ-A-001"]["rate"] for r in runs),
            msp(cov["per_req"]["ai"]["REQ-A-001"])),
        "- **人工复核不是盲于组别**（知道是 AI），只盲于规则分；用于规则校验，不能当金标准。",
        "- **阈值标注集只有 2 个正例**；AI 用例对的分数没有标签，只能看影响、不能算准确率。",
        "- 结论只对**这批需求 / prompt v1 / 规则 v0 / 这个模型**有效；12/26 pilot 的 20 条不混进正式 3 轮。",
        "- 漏测率的 2/26 只有 2 个漏测场景，置信区间很宽；不要拿 7.7% 去推断所有需求。",
        "",
    ]

    # ---------- 8. 图表 ----------
    L += [
        "## 8. 图表（stdlib 生成，不依赖 matplotlib）",
        "",
        "本机 DSH python 与 `D:\\Python312` 都**没有 matplotlib**（2026-12-29 实测 `ModuleNotFoundError`）；"
        "图表由 `src/charts.py` 用纯标准库生成 SVG 到 `reports/figures/`，并用 `index.html` 汇总（浏览器直接打开）：",
        "",
        "| 图 | 文件 | 看什么 |",
        "|---|---|---|",
        "| 覆盖率 | `%s/01-coverage.svg` | 3 个需求的人工 vs AI 覆盖率（均值 ± 样本标准差） |" % FIG,
        "| 提效比 | `%s/02-efficiency.svg` | 每轮人工耗时 vs AI 端到端耗时；柱上标注端到端提效比 |" % FIG,
        "| 一致率 | `%s/03-agreement.svg` | 3 轮规则有效率 / 人工可采纳率 / 规则 vs 人工一致率 |" % FIG,
        "| 阈值扫描 | `%s/04-threshold.svg` | 3 方法 × 17 阈值的误判数（FP+FN），0.85 与最佳阈值 |" % FIG,
        "| 汇总页 | `%s/index.html` | 4 张图 + 说明，浏览器离线可看 |" % FIG,
        "",
        "```bash",
        "cd /d/work/ai-testcase-lab",
        "python src/metrics.py      # → reports/experiment/metrics.json",
        "python src/report.py       # → reports/experiment-report.md（本文件）",
        "python src/charts.py       # → reports/figures/*.svg + index.html",
        "```",
        "",
        "> 图形不是装饰：覆盖率的误差棒解释 A-001 的方差，一致性图解释「稳定 ≠ 不漏」，阈值图解释「分数倒挂、不是阈值问题」。",
        "",
    ]

    # ---------- 9. README / 面试可用句 ----------
    L += [
        "## 9. Day 61 README 第一屏可用的结论句",
        "",
        "> 在 3 个需求 × 5 条 × 3 轮的对照实验里：AI 端到端提效 **%.2f×**（含人工复核 %.1f min/轮），"
        "规则有效率 **%s**，人工可采纳率 **%.0f%%**，规则 vs 人工一致率 **%s**；"
        "AI 单轮覆盖率 **%s** 高于人工 **%s**，但 3 轮并集**漏测率 %s**（2/26，集中在 REQ-B-001 的 2 个场景）；"
        "阈值 0.85 保持不动（正例只有 2 个、B-001↔B-002 分数倒挂，是特征问题不是阈值问题）。" % (
            e["mean"], eff["review"]["mean"],
            "%.1f%% ± %.1fpp" % (rule["efficiency"]["mean"], rule["efficiency"]["sd"]),
            human["acceptable"]["rate"], pct(agree["overall"]["rate"]),
            msp(cov["overall"]["ai"]), msp(cov["overall"]["human"]), pct(leak["rate"])),
        "",
        "**不要写**：纯生成 197.8× 当主指标；把一致率 60% 写成「规则准确率」；把 7.7% 写成「AI 漏一半」；把 pilot 的 20 条混进 3 轮。",
        "",
    ]

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("已写入", OUT.relative_to(ROOT))
    print("行数：%d；关键数字：端到端 %.2f× / 漏测率 %s / 规则有效率 %.1f%% / 一致率 %s" % (
        len(L), e["mean"], pct(leak["rate"]), rule["efficiency"]["mean"], pct(agree["overall"]["rate"])))


if __name__ == "__main__":
    main()