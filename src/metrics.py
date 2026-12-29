#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Day 60：按 docs/experiment.md §5 的口径，从已落盘的实验数据算全部指标。

只读（不重新生成任何 AI / 人工数据）：
  reports/experiment/human-r{1,2,3}.jsonl
  reports/experiment/ai-r{1,2,3}-reviewed.jsonl
  reports/experiment/{human,ai,review}-time.jsonl
  data/requirements.jsonl
  review/calibration-cases.json
  reports/run-2026-12-26/results.jsonl（阈值影响预览，无标签）
写：
  reports/experiment/metrics.json（机器可读；Day 61 README / 图表用）
用法：
  python src/metrics.py
"""
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from similarity_lab import METHODS
from threshold_lab import CURRENT, labeled_pairs, sweep

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "reports" / "experiment"
OUT = EXP / "metrics.json"
SAMPLE = ("REQ-A-001", "REQ-B-001", "REQ-C-001")
RUNS = (1, 2, 3)
ACCEPT = ("可直接采用", "修改后采用")
PILOT = ROOT / "reports" / "run-2026-12-26" / "results.jsonl"


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def ms(values, nd):
    """均值 ± 样本标准差（n-1）。n<2 时不报 sd。"""
    vals = [float(v) for v in values]
    return {"mean": round(st.mean(vals), nd),
            "sd": round(st.stdev(vals), nd) if len(vals) > 1 else None,
            "values": [round(v, nd) for v in values]}


def main():
    reqs = {r["id"]: r for r in read_jsonl(ROOT / "data" / "requirements.jsonl")}
    missing = [rid for rid in SAMPLE if rid not in reqs]
    if missing:
        raise SystemExit("缺需求：%s" % "、".join(missing))

    human = {run: read_jsonl(EXP / ("human-r%d.jsonl" % run)) for run in RUNS}
    ai = {run: read_jsonl(EXP / ("ai-r%d-reviewed.jsonl" % run)) for run in RUNS}
    htime = read_jsonl(EXP / "human-time.jsonl")
    atime = read_jsonl(EXP / "ai-time.jsonl")
    rtime = read_jsonl(EXP / "review-time.jsonl")
    for name, rows in (("human-r*.jsonl", [x for v in human.values() for x in v]),
                       ("ai-r*-reviewed.jsonl", [x for v in ai.values() for x in v])):
        if not rows:
            raise SystemExit("缺 %s —— 先确认 Day 59 的 reports/experiment/ 在" % name)

    # ---------- 1. 条数 / 拒收 ----------
    requests = sum(t["cases"] + t["rejects"] for t in atime)
    rejects = sum(t["rejects"] for t in atime)
    counts = {
        "human_per_run": {str(run): len(human[run]) for run in RUNS},
        "ai_per_run": {str(run): len(ai[run]) for run in RUNS},
        "ai_requests": requests,
        "ai_rejects": rejects,
        "reject_rate": round(rejects / requests * 100, 1) if requests else 0.0,
    }

    # ---------- 2. 规则 / 人工 verdict ----------
    rule_by_run, rule_eff, human_accept, agreement = {}, {}, {}, {}
    rule_ok_total = human_ok_total = same_total = case_total = 0
    rule_rates, human_rates, agree_rates = [], [], []
    verdict_pairs = Counter()
    for run in RUNS:
        rows = ai[run]
        rule_by_run[str(run)] = dict(Counter(r["verdict"] for r in rows))
        ok = sum(r["verdict"] in ACCEPT for r in rows)
        hok = sum(r["human_verdict"] in ACCEPT for r in rows)
        same = sum(r["verdict"] == r["human_verdict"] for r in rows)
        rule_eff[str(run)] = {"ok": ok, "total": len(rows), "rate": round(ok / len(rows) * 100, 1)}
        human_accept[str(run)] = {"ok": hok, "total": len(rows), "rate": round(hok / len(rows) * 100, 1)}
        agreement[str(run)] = {"same": same, "total": len(rows), "rate": round(same / len(rows) * 100, 1)}
        rule_rates.append(ok / len(rows) * 100)
        human_rates.append(hok / len(rows) * 100)
        agree_rates.append(same / len(rows) * 100)
        rule_ok_total += ok
        human_ok_total += hok
        same_total += same
        case_total += len(rows)
        verdict_pairs.update((r["verdict"], r["human_verdict"]) for r in rows)
    rule_stats = {
        "by_run": rule_by_run,
        "efficiency_by_run": rule_eff,
        "efficiency": ms(rule_rates, 1),
        "rejects": counts["ai_rejects"],
        "reject_rate": counts["reject_rate"],
    }
    human_stats = {
        "by_run": {str(run): dict(Counter(r["human_verdict"] for r in ai[run])) for run in RUNS},
        "acceptable_by_run": human_accept,
        "acceptable": {"ok": human_ok_total, "total": case_total,
                       "rate": round(human_ok_total / case_total * 100, 1)},
        "acceptable_rate_mean_sd": ms(human_rates, 1),
    }
    agree_stats = {
        "by_run": agreement,
        "overall": {"same": same_total, "total": case_total,
                    "rate": round(same_total / case_total * 100, 1)},
        "rate_mean_sd": ms(agree_rates, 1),
        "verdict_pairs": {"%s→%s" % k: v for k, v in verdict_pairs.items()},
    }

    # ---------- 3. 覆盖率 ----------
    def covered(rows, rid):
        return {t for r in rows if r["req_id"] == rid for t in r["scenario_tags"]}

    coverage = {"by_run": {}, "per_req": {}, "union": {}, "overall": {}}
    for group, data in (("human", human), ("ai", ai)):
        coverage["by_run"][group] = {}
        coverage["per_req"][group] = {}
        coverage["union"][group] = {}
        for run in RUNS:
            coverage["by_run"][group][str(run)] = {}
            for rid in SAMPLE:
                total = len(reqs[rid]["scenario_tags"])
                n = len(covered(data[run], rid))
                coverage["by_run"][group][str(run)][rid] = {
                    "covered": n, "total": total, "rate": round(n / total * 100, 1)}
        for rid in SAMPLE:
            total = len(reqs[rid]["scenario_tags"])
            vals = [coverage["by_run"][group][str(run)][rid]["covered"] / total * 100
                    for run in RUNS]
            coverage["per_req"][group][rid] = ms(vals, 1)
            union = set()
            for run in RUNS:
                union |= covered(data[run], rid)
            coverage["union"][group][rid] = {
                "covered": len(union), "total": total,
                "rate": round(len(union) / total * 100, 1)}
        # 每轮整体覆盖率（分母 = 3 个需求的场景总数）
        den = sum(len(reqs[rid]["scenario_tags"]) for rid in SAMPLE)
        run_rates = []
        for run in RUNS:
            num = sum(coverage["by_run"][group][str(run)][rid]["covered"] for rid in SAMPLE)
            run_rates.append(num / den * 100)
        coverage["overall"][group] = ms(run_rates, 1)

    # leaked = 人工并集有、AI 并集没有；反向也记（不能只报一个方向）
    leak_total = leak_den = 0
    leak_by_req, missed, ai_only = {}, {}, {}
    human_union_all, ai_union_all = set(), set()
    for rid in SAMPLE:
        hu, au = set(), set()
        for run in RUNS:
            hu |= covered(human[run], rid)
            au |= covered(ai[run], rid)
        human_union_all |= hu
        ai_union_all |= au
        missed[rid] = sorted(hu - au)
        ai_only[rid] = sorted(au - hu)
        leak_by_req[rid] = {
            "human_union": len(hu), "ai_union": len(au),
            "missed": len(hu - au),
            "rate": round(len(hu - au) / len(hu) * 100, 1) if hu else 0.0,
        }
        leak_total += len(hu - au)
        leak_den += len(hu)
    coverage["leakage"] = {
        "missed_by_ai": leak_total, "human_union_total": leak_den,
        "rate": round(leak_total / leak_den * 100, 1) if leak_den else 0.0,
        "by_req": leak_by_req,
        "missed_scenes": {rid: v for rid, v in missed.items() if v},
        "ai_only_scenes": {rid: v for rid, v in ai_only.items() if v},
        "ai_only": {"count": len(ai_union_all - human_union_all),
                    "human_union_total": len(ai_union_all),
                    "rate": round(len(ai_union_all - human_union_all) / len(ai_union_all) * 100, 1)
                    if ai_union_all else 0.0},
        "union_overall": {
            "human": len(human_union_all), "ai": len(ai_union_all),
            "total_scenes": sum(len(reqs[rid]["scenario_tags"]) for rid in SAMPLE)},
        "union_miss_rate": {
            "human": round(st.mean([1 - len(set().union(*[covered(human[run], rid) for run in RUNS]))
                                    / len(reqs[rid]["scenario_tags"]) for rid in SAMPLE]) * 100, 1),
            "ai": round(st.mean([1 - len(set().union(*[covered(ai[run], rid) for run in RUNS]))
                                 / len(reqs[rid]["scenario_tags"]) for rid in SAMPLE]) * 100, 1),
        },
    }

    # ---------- 4. 输出一致性：同一需求 3 轮覆盖集合两两 Jaccard ----------
    consistency = {"per_req": {}, "overall": {}}
    for group, data in (("human", human), ("ai", ai)):
        per = []
        consistency["per_req"][group] = {}
        for rid in SAMPLE:
            sets = [covered(data[run], rid) for run in RUNS]
            js = []
            for i in range(len(sets)):
                for j in range(i + 1, len(sets)):
                    a, b = sets[i], sets[j]
                    js.append(len(a & b) / len(a | b) if a | b else 0.0)
            consistency["per_req"][group][rid] = {
                "pairs": [round(v, 3) for v in js], "mean": round(st.mean(js), 3)}
            per.append(st.mean(js))
        consistency["overall"][group] = round(st.mean(per), 3)

    # ---------- 5. 提效比：gen_seconds ÷ 60 统一成分钟 ----------
    base_by_run, gen_min_by_run, review_by_run = {}, {}, {}
    for row in htime:
        base_by_run[str(row["run"])] = base_by_run.get(str(row["run"]), 0.0) + row["minutes"]
    for row in atime:
        gen_min_by_run[str(row["run"])] = gen_min_by_run.get(str(row["run"]), 0.0) + row["gen_seconds"] / 60
    for row in rtime:
        review_by_run[str(row["run"])] = review_by_run.get(str(row["run"]), 0.0) + row["minutes"]
    eff_rows, pure_vals, e2e_vals, base_vals, total_vals, gen_s_vals = [], [], [], [], [], []
    for run in RUNS:
        k = str(run)
        base = base_by_run[k]
        gen = gen_min_by_run[k]
        review = review_by_run[k]
        total = gen + review
        pure = base / gen if gen else 0.0
        e2e = base / total if total else 0.0
        eff_rows.append({"run": run, "base_min": round(base, 1),
                         "gen_seconds": round(gen * 60, 1), "gen_min": round(gen, 3),
                         "review_min": round(review, 1), "ai_total_min": round(total, 2),
                         "pure_ratio": round(pure, 1), "e2e_ratio": round(e2e, 2),
                         "review_share": round(review / total * 100, 1) if total else 0.0})
        pure_vals.append(pure)
        e2e_vals.append(e2e)
        base_vals.append(base)
        total_vals.append(total)
        gen_s_vals.append(gen * 60)
    efficiency = {
        "by_run": eff_rows,
        "unit": "人工分钟 ÷ (生成秒÷60 + 复核分钟)",
        "base": ms(base_vals, 1),
        "gen_seconds": ms(gen_s_vals, 1),
        "review": ms([review_by_run[str(r)] for r in RUNS], 1),
        "ai_total": ms(total_vals, 2),
        "pure": ms(pure_vals, 1),
        "e2e": ms(e2e_vals, 2),
    }

    # ---------- 6. 规则 vs 人工分歧分类 ----------
    rows_all = [r for run in RUNS for r in ai[run]]
    A = [r for r in rows_all if r["verdict"] == "弃用" and r["human_verdict"] == "可直接采用"]
    B = [r for r in rows_all if r["verdict"] == "可直接采用" and r["human_verdict"] == "修改后采用"]
    other = [r for r in rows_all
             if r["verdict"] != r["human_verdict"] and r not in A and r not in B]
    detail = []
    for r in rows_all:
        if r["verdict"] == r["human_verdict"]:
            continue
        detail.append({
            "run": r["run"], "case_id": r["case_id"], "req_id": r["req_id"],
            "rule": r["verdict"], "human": r["human_verdict"],
            "scores": r["scores"], "total": r["total"],
            "rule_reason": r["reasons"].get("executable", ""),
            "human_reason": r.get("human_reason", ""),
        })
    a_scores = Counter("%d/%d/%d" % (r["scores"]["validity"], r["scores"]["executable"], r["scores"]["coverage"]) for r in A)
    a_reasons = Counter(r["reasons"].get("executable", "") for r in A)
    a_req = Counter(r["req_id"] for r in A)
    b_validity = Counter(r["scores"]["validity"] for r in B)
    b_total = Counter(str(r["total"]) for r in B)
    b_req = Counter(r["req_id"] for r in B)
    b_run = Counter(r["run"] for r in B)
    disagreement = {
        "total": len(detail),
        "A": {
            "count": len(A), "rule": "弃用", "human": "可直接采用",
            "by_req": dict(a_req), "scores": dict(a_scores),
            "rule_reason": dict(a_reasons),
            "cases": [r["case_id"] for r in A],
        },
        "B": {
            "count": len(B), "rule": "可直接采用", "human": "修改后采用",
            "by_req": dict(b_req), "by_run": {str(k): v for k, v in sorted(b_run.items())},
            "validity": {str(k): v for k, v in sorted(b_validity.items())},
            "total": dict(b_total),
            "cases": [r["case_id"] for r in B],
        },
        "other": len(other),
        "rows": detail,
    }

    # ---------- 7. 阈值实验：复用 threshold_lab 的函数，只取图表要用的数 ----------
    cases = json.loads((ROOT / "review" / "calibration-cases.json").read_text(encoding="utf-8"))
    pairs = labeled_pairs(cases)
    pilot_pairs = []
    if PILOT.exists():
        by = defaultdict(list)
        for r in read_jsonl(PILOT):
            by[r["req_id"]].append(r)
        for group in by.values():
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    pilot_pairs.append((group[i], group[j]))
    threshold = {"labeled_pairs": len(pairs),
                 "positive": sum(1 for _, _, label in pairs if label),
                 "current": CURRENT, "methods": []}
    for name, fn in METHODS:
        rows = sweep(pairs, fn)
        best_err = min(r["m"]["errors"] for r in rows)
        best_rows = [r for r in rows if r["m"]["errors"] == best_err]
        best = min(best_rows, key=lambda r: (r["fp"], -r["t"]))
        at85 = next(r for r in rows if abs(r["t"] - CURRENT) < 1e-9)
        method = {
            "name": name,
            "at85": {k: at85[k] for k in ("tp", "fp", "fn", "tn")},
            "best": {"t": best["t"], "range": [r["t"] for r in best_rows],
                     "tp": best["tp"], "fp": best["fp"], "fn": best["fn"], "tn": best["tn"]},
            "sweep": [{"t": r["t"], "errors": r["m"]["errors"]} for r in rows],
        }
        if pilot_pairs:
            method["pilot"] = {
                "hits85": sum(1 for a, b in pilot_pairs if fn(a, b) > CURRENT),
                "hits_best": sum(1 for a, b in pilot_pairs if fn(a, b) > best["t"]),
            }
        threshold["methods"].append(method)
    threshold["pilot_pairs"] = len(pilot_pairs)

    metrics = {
        "generated_at": "2026-12-29",
        "source": "reports/experiment/（Day 59 采集，3 需求 × N=5 × 3 轮）",
        "sample": list(SAMPLE),
        "counts": counts,
        "rule": rule_stats,
        "human_review": human_stats,
        "agreement": agree_stats,
        "disagreement": disagreement,
        "coverage": coverage,
        "consistency": consistency,
        "efficiency": efficiency,
        "threshold": threshold,
    }
    OUT.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")

    # ---------- 控制台摘要 ----------
    print("=== Day 60 指标（读 reports/experiment/，不重新生成）===")
    print("条数：人工 %s / AI %s；AI 请求 %d、拒收 %d（%.1f%%）" % (
        counts["human_per_run"], counts["ai_per_run"], requests, rejects, counts["reject_rate"]))
    print("规则有效率：%s → 均值 %.1f%% ± %.1f" % (
        [rule_eff[str(r)]["rate"] for r in RUNS], rule_stats["efficiency"]["mean"], rule_stats["efficiency"]["sd"]))
    print("人工可采纳率：%s → %.1f%%" % (
        [human_accept[str(r)]["rate"] for r in RUNS], human_stats["acceptable"]["rate"]))
    print("规则 vs 人工一致率：%s → %.1f%%（%d/%d）" % (
        [agreement[str(r)]["rate"] for r in RUNS], agree_stats["overall"]["rate"],
        same_total, case_total))
    for group in ("human", "ai"):
        print("%s 覆盖率（每轮整体）：%s → 均值 %.1f%% ± %.1f" % (
            group, coverage["overall"][group]["values"],
            coverage["overall"][group]["mean"], coverage["overall"][group]["sd"]))
    print("漏测率（AI 3 轮并集漏人工并集）：%.1f%%（%d/%d）；AI 漏的场景：%s" % (
        coverage["leakage"]["rate"], coverage["leakage"]["missed_by_ai"],
        coverage["leakage"]["human_union_total"], coverage["leakage"]["missed_scenes"]))
    print("一致性 Jaccard：AI %.3f vs 人工 %.3f" % (
        consistency["overall"]["ai"], consistency["overall"]["human"]))
    print("提效比：端到端 %.2f× ± %.2f；纯生成 %.1f× ± %.1f（仅参考）" % (
        efficiency["e2e"]["mean"], efficiency["e2e"]["sd"],
        efficiency["pure"]["mean"], efficiency["pure"]["sd"]))
    print("分歧 %d 条：A %d / B %d / 其他 %d" % (
        disagreement["total"], len(A), len(B), len(other)))
    for m in threshold["methods"]:
        print("阈值 %s | 0.85 TP%d FP%d FN%d TN%d | 最佳 %.2f（%s）TP%d FP%d FN%d | pilot %d→%d" % (
            m["name"], m["at85"]["tp"], m["at85"]["fp"], m["at85"]["fn"], m["at85"]["tn"],
            m["best"]["t"], "、".join("%.2f" % t for t in m["best"]["range"]),
            m["best"]["tp"], m["best"]["fp"], m["best"]["fn"],
            m["pilot"]["hits85"], m["pilot"]["hits_best"]))
    print("已写入", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()