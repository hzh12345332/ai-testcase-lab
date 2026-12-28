#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""相似度方法 × 阈值实验（12/28）：在 10 对手写标注对上扫阈值 → 误判统计。

用法：python src/threshold_lab.py
输出：reports/similarity-threshold.md
读：review/calibration-cases.json、reports/run-2026-12-26/results.jsonl（影响预览）
"""
import json
from pathlib import Path

from similarity_lab import DUP_PAIRS, METHODS

ROOT = Path(__file__).resolve().parent.parent
THRESHOLDS = [round(0.10 + 0.05 * i, 2) for i in range(17)]   # 0.10–0.90
CURRENT = 0.85
PILOT = ROOT / "reports" / "run-2026-12-26" / "results.jsonl"


def labeled_pairs(cases):
    """同 req 两两配对；标签来自 similarity_lab 的 DUP_PAIRS（手写判查重命中）。"""
    out = []
    for i in range(len(cases)):
        for j in range(i + 1, len(cases)):
            a, b = cases[i], cases[j]
            if a["req_id"] != b["req_id"]:
                continue
            out.append((a, b, (a["case_id"], b["case_id"]) in DUP_PAIRS))
    return out


def confusion(pairs, fn, t):
    """similarity > t 判重复（与 scoring.md 的 > 0.85 一致）。"""
    tp = fp = fn_ = tn = 0
    for a, b, label in pairs:
        hit = fn(a, b) > t
        if hit and label:
            tp += 1
        elif hit:
            fp += 1
        elif label:
            fn_ += 1
        else:
            tn += 1
    return tp, fp, fn_, tn


def stats(tp, fp, fn_, tn):
    total = tp + fp + fn_ + tn
    return {
        "errors": fp + fn_,
        "acc": (tp + tn) / total if total else 0.0,
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
        "fnr": fn_ / (fn_ + tp) if fn_ + tp else 0.0,
        "recall": tp / (tp + fn_) if tp + fn_ else 0.0,
    }


def sweep(pairs, fn):
    rows = []
    for t in THRESHOLDS:
        tp, fp, fn_, tn = confusion(pairs, fn, t)
        rows.append({"t": t, "tp": tp, "fp": fp, "fn": fn_, "tn": tn, "m": stats(tp, fp, fn_, tn)})
    return rows


def main():
    cases = json.loads((ROOT / "review" / "calibration-cases.json").read_text(encoding="utf-8"))
    pairs = labeled_pairs(cases)
    pos = sum(1 for _, _, label in pairs if label)
    scores = [[round(f(a, b), 3) for _, f in METHODS] for a, b, _ in pairs]
    results = []
    for mi, (name, fn) in enumerate(METHODS):
        rows = sweep(pairs, fn)
        best_err = min(r["m"]["errors"] for r in rows)
        best_rows = [r for r in rows if r["m"]["errors"] == best_err]
        # 误判最少 → FP 最少 → 阈值更高（更保守，少误杀）
        best = min(best_rows, key=lambda r: (r["fp"], -r["t"]))
        at85 = next(r for r in rows if abs(r["t"] - CURRENT) < 1e-9)
        results.append({"name": name, "rows": rows, "best": best,
                        "best_range": [r["t"] for r in best_rows], "at85": at85})

    L = []
    L += ["# 相似度方法 × 阈值实验（2026-12-28）", "",
          "> 样本：9 条手写样例 → 同 req 10 对（**2 对重复 / 8 对不重复**）。",
          "> 判定：`similarity > t` 判「重复」（与 scoring.md v2.1 的 `> 0.85` 一致）。",
          "> **正例只有 2 个** → 本报告只做初筛，不据此改 `SIM_THRESHOLD=0.85`；改阈值要等标注集扩到正例 ≥ 8。", "",
          "## 1. 标注对与三种方法得分", "",
          "| 对 | 标签 | 2-gram Jaccard（v0） | 3-gram Jaccard | 字集合 Jaccard |",
          "|---|---|---|---|---|"]
    for (a, b, label), vals in zip(pairs, scores):
        L.append("| %s ↔ %s | %s | %s |" % (a["case_id"], b["case_id"],
                                            "重复" if label else "不重复", " | ".join("%.3f" % v for v in vals)))
    L += ["", "## 2. 当前阈值 0.85 的混淆矩阵", "",
          "| 方法 | TP | FP | FN | TN | 误判数（FP+FN） | 误报率 FP/(FP+TN) | 漏报率 FN/(FN+TP) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in results:
        c = r["at85"]
        L.append("| %s | %d | %d | %d | %d | %d | %.0f%% | %.0f%% |" % (
            r["name"], c["tp"], c["fp"], c["fn"], c["tn"], c["m"]["errors"],
            c["m"]["fpr"] * 100, c["m"]["fnr"] * 100))
    L += ["", "## 3. 网格扫描（0.10–0.90，步长 0.05）后的最佳阈值", "",
          "> 选择规则：误判数（FP+FN）最小 → 并列取 FP 少 → 再并列取阈值更高（更保守）。", "",
          "| 方法 | 最佳阈值 | 最佳阈值区间（网格内并列） | TP | FP | FN | TN | 误判数 | 误报率 | 漏报率 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        b = r["best"]
        L.append("| %s | %.2f | %s | %d | %d | %d | %d | %d | %.0f%% | %.0f%% |" % (
            r["name"], b["t"], "、".join("%.2f" % t for t in r["best_range"]),
            b["tp"], b["fp"], b["fn"], b["tn"], b["m"]["errors"],
            b["m"]["fpr"] * 100, b["m"]["fnr"] * 100))
    L += ["", "## 4. 每个阈值下的误判数（FP+FN）", "",
          "| 阈值 | 2-gram | 3-gram | 字集合 |", "|---|---|---|---|"]
    for i, t in enumerate(THRESHOLDS):
        L.append("| %.2f | %s |" % (t, " | ".join(str(results[j]["rows"][i]["m"]["errors"]) for j in range(3))))

    # 影响预览：pilot 20 条的 40 对（无标签）
    L += ["", "## 5. 影响预览：12/26 pilot 20 条 AI 用例（40 对，无标签）", "",
          "> 只是看「阈值改了对 AI 用例对的命中数有多少影响」；没有人工标签，**不能算准确率**。", ""]
    if PILOT.exists():
        rows = [json.loads(l) for l in PILOT.read_text(encoding="utf-8").splitlines() if l.strip()]
        by = {}
        for r in rows:
            by.setdefault(r["req_id"], []).append(r)
        pairs2 = []
        for g in by.values():
            for i in range(len(g)):
                for j in range(i + 1, len(g)):
                    pairs2.append((g[i], g[j]))
        L += ["| 方法 | 40 对中 > 0.85 的对数 | 40 对中 > 最佳阈值的对数 |", "|---|---|---|"]
        for r in results:
            name, fn = next((n, f) for n, f in METHODS if n == r["name"])
            hits85 = sum(1 for a, b in pairs2 if fn(a, b) > CURRENT)
            hits_best = sum(1 for a, b in pairs2 if fn(a, b) > r["best"]["t"])
            L.append("| %s | %d | %d（阈值 %.2f） |" % (name, hits85, hits_best, r["best"]["t"]))
        L += ["", "## 6. 结论（写进 `docs/experiment.md` / 笔记）", "",
              "1. **0.85 在标注集上一个重复都没抓到**：%s。" % "、".join(
                  "%s TP=%d/FN=%d" % (r["name"].split("（")[0], r["at85"]["tp"], r["at85"]["fn"]) for r in results),
              "2. **阈值调低最多抓 1/2**：三种方法最佳都是 TP=1、FP=0、FN=1（误判 1/10）。",
              "3. **抓不到的是 B-001↔B-002**：它在三种方法下都不如「不重复」的 B-001↔B-004 分数高（2-gram 0.116 < 0.316；字集合 0.250 < 0.576）——**任何阈值都分不开，是特征问题不是阈值问题**。",
              "4. **影响**：pilot 40 对里，2-gram 0.85 只标 2 对；降到最佳阈值会标 11 对（无标签，无法判断多标的是否误杀）。",
              "5. **决定**：`SIM_THRESHOLD` 先保持 0.85，不动词表/特征；下一步扩标注（≥ 30 对、正例 ≥ 8）或加「场景标签 + 操作对象 + 操作类型」三元组特征，再开阈值实验 v2。"]
    else:
        L += ["（没找到 `reports/run-2026-12-26/results.jsonl`，跳过影响预览）"]
    out = ROOT / "reports" / "similarity-threshold.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")

    # 控制台只打关键行
    print("标注对 %d（重复 %d / 不重复 %d）；阈值网格 %d 个" % (
        len(pairs), pos, len(pairs) - pos, len(THRESHOLDS)))
    for r in results:
        c, b = r["at85"], r["best"]
        print("%s | 0.85: TP%d FP%d FN%d | 最佳 %.2f（%s）: TP%d FP%d FN%d" % (
            r["name"], c["tp"], c["fp"], c["fn"], b["t"],
            "、".join("%.2f" % t for t in r["best_range"]),
            b["tp"], b["fp"], b["fn"]))
    print("已写入", out.relative_to(ROOT))


if __name__ == "__main__":
    main()