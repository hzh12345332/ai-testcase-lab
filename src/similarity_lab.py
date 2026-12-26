#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""相似度方法对比（12/26）：在 9 条手写样例上跑 3 种文本相似度 → 方法对比表。

用法：python src/similarity_lab.py
输出：reports/similarity-methods.md
"""
import json
from pathlib import Path

from text_utils import case_text, norm

ROOT = Path(__file__).resolve().parent.parent


def ngrams(s, n):
    s = norm(s)
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def m_bigram(a, b):
    return jaccard(ngrams(case_text(a), 2), ngrams(case_text(b), 2))


def m_trigram(a, b):
    return jaccard(ngrams(case_text(a), 3), ngrams(case_text(b), 3))


def m_charset(a, b):
    return jaccard(set(norm(case_text(a))), set(norm(case_text(b))))


METHODS = [("2-gram Jaccard（v0）", m_bigram), ("3-gram Jaccard", m_trigram), ("字集合 Jaccard", m_charset)]
# 手写认为「是重复」的对（从 calibration-cases.md 的查重命中判定来）
DUP_PAIRS = {("CASE-B-001", "CASE-B-002"), ("CASE-B-001", "CASE-B-003")}


def main():
    cases = json.loads((ROOT / "review" / "calibration-cases.json").read_text(encoding="utf-8"))
    lines = ["# 相似度方法对比（2026-12-26）", "",
             "> 对象：9 条手写样例（7 校准 + 2 加练）同 req 两两配对；手写判「查重命中」的对标了【重复】。",
             "> 阈值 0.85 是手写的，**没实验过** → 12/28–29 用标注样本做阈值实验。", "",
             "| 对 | 手写 | 2-gram Jaccard（v0） | 3-gram Jaccard | 字集合 Jaccard |",
             "|---|---|---|---|---|"]
    for i in range(len(cases)):
        for j in range(i + 1, len(cases)):
            a, b = cases[i], cases[j]
            if a["req_id"] != b["req_id"]:
                continue
            pair = (a["case_id"], b["case_id"])
            label = "重复" if pair in DUP_PAIRS else "—"
            vals = ["%.3f" % f(a, b) for _, f in METHODS]
            lines.append("| %s ↔ %s | %s | %s |" % (a["case_id"], b["case_id"], label, " | ".join(vals)))
    out = ROOT / "reports" / "similarity-methods.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[6:]))
    print("已写入", out.relative_to(ROOT))


if __name__ == "__main__":
    main()