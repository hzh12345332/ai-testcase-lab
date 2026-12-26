#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量跑：4 条需求 → 生成 → 解析 → 逐条打分（按生成顺序累积 existing）→ 落盘 + 指标雏形。

用法：python src/batch.py [每需求条数，默认 5]
输出：reports/run-2026-12-26/results.jsonl（每条 = 用例 + 打分） + 控制台汇总
"""
import json
import sys
from pathlib import Path

from generator import PROMPT_VERSION, generate_cases
from scorer import load_requirements, score_case

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "reports" / "run-2026-12-26"


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    reqs = load_requirements()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for rid in sorted(reqs):
        req = reqs[rid]
        cases, rejects, raw = generate_cases(req, n)
        done, buckets = [], {"可直接采用": 0, "修改后采用": 0, "弃用": 0}
        covered = set()
        for c in cases:
            res = score_case(c, req, done)
            done.append(c)
            buckets[res["verdict"]] += 1
            covered |= set(c["scenario_tags"])
            rows.append(dict(c, scores=res["scores"], total=res["total"],
                             verdict=res["verdict"], dedupe_hit=res["dedupe_hit"],
                             reasons=res["reasons"], prompt_version=PROMPT_VERSION))
        total = len(done)
        effective = (buckets["可直接采用"] + buckets["修改后采用"]) / total if total else 0
        coverage = len(covered) / len(req["scenario_tags"])
        print("%s  生成 %d | 可直接采用 %d 修改后采用 %d 弃用 %d | 有效率 %.0f%% | 覆盖率 %.0f%% | 拒收 %d" % (
            rid, total, buckets["可直接采用"], buckets["修改后采用"], buckets["弃用"],
            effective * 100, coverage * 100, len(rejects)))
    out = OUT_DIR / "results.jsonl"
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                   encoding="utf-8", newline="\n")
    print("已写入 %s（%d 条）" % (out.relative_to(ROOT), len(rows)))


if __name__ == "__main__":
    main()