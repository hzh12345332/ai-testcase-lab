#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""项目 3 评分器 v0：按 docs/scoring.md v2 给一条用例规则打分。

用法：python src/scorer.py
读 data/requirements.jsonl + review/calibration-cases.json；
“已有用例” = 同 req_id、排在当前样例之前的样例（按文件顺序）。
"""
import json
from pathlib import Path
from coverage import coverage
from executable import executable
from rules import WEIGHTS
from text_utils import similarity
from validity import validity

ROOT = Path(__file__).resolve().parent.parent

def load_requirements():
    reqs = {}
    for line in (ROOT / "data" / "requirements.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        reqs[r["id"]] = r
    return reqs

def verdict(scores, total, dedupe_hit):
    """scoring.md §4/§5：查重命中 → 一票否决 → 总分阈值 → 覆盖贡献封顶。"""
    if dedupe_hit:
        return "弃用"                      # 查重命中：不进总分
    if scores["validity"] == 0 or scores["executable"] == 0:
        return "弃用"                      # 一票否决
    if total >= 3.5:
        v = "可直接采用"
    elif total >= 2.0:
        v = "修改后采用"
    else:
        v = "弃用"
    if scores["coverage"] <= 2 and v == "可直接采用":
        v = "修改后采用"                   # 覆盖贡献 ≤2：封顶
    return v


def score_case(case, req, existing):
    v, rv = validity(case, req)
    e, re_ = executable(case)
    c, dedupe_hit, rc = coverage(case, existing)
    scores = {"validity": v, "executable": e, "coverage": c}
    total = None if dedupe_hit else round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS), 1)
    return {"case_id": case["case_id"], "req_id": case["req_id"], "scores": scores,
            "total": total, "verdict": verdict(scores, total, dedupe_hit),
            "dedupe_hit": dedupe_hit,
            "reasons": {"validity": rv, "executable": re_, "coverage": rc}}


def main():
    cases = json.loads((ROOT / "review" / "calibration-cases.json").read_text(encoding="utf-8"))
    reqs = load_requirements()
    done, ok = [], 0
    for c in cases:
        existing = [x for x in done if x["req_id"] == c["req_id"]]
        res = score_case(c, reqs[c["req_id"]], existing)
        expected = c.get("expect", {}).get("verdict", "")
        same = res["verdict"] == expected
        ok += same
        print("%-10s %s total=%-4s %-5s 手写:%-5s %s" % (
            res["case_id"], res["scores"], res["total"], res["verdict"],
            expected, "OK" if same else "!! 不一致"))
        print("           理由: " + " | ".join("%s=%s" % kv for kv in res["reasons"].items()))
        done.append(c)
    print("判定一致: %d/%d" % (ok, len(cases)))
    print("--- 相似度（字符 2-gram Jaccard）---")
    for rid in ("REQ-A-001", "REQ-B-001"):
        group = [c for c in cases if c["req_id"] == rid]
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                print("%s ↔ %s = %.3f" % (group[i]["case_id"], group[j]["case_id"], similarity(group[i], group[j])))


if __name__ == "__main__":
    main()