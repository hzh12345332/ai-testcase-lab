#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""项目 3 实验数据管线（#34）：AI 3 轮 + 人工基线导入 + 盲评复核合并。

用法：
  python src/experiment.py ai [1 2 3]        # 跑 AI 组（默认 3 轮）→ ai-r{n}.jsonl + ai-time.jsonl
  python src/experiment.py baseline [1 2 3]  # 导入 human-r{n}.txt → human-r{n}.jsonl + human-time.jsonl
  python src/experiment.py sheet [1 2 3]     # 生成盲评材料 review-r{n}.md + 待填 review-r{n}.txt
  python src/experiment.py review [1 2 3]    # 合并人工复核 → ai-r{n}-reviewed.jsonl + review-time.jsonl

协议见 docs/experiment.md：主样本 3 条、N=5、3 轮；跑数据期间不改 prompt / 词表 / 阈值。
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

from generator import PROMPT_VERSION, generate_cases
from scorer import load_requirements, score_case

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "experiment"
SAMPLE = ("REQ-A-001", "REQ-B-001", "REQ-C-001")   # scope §7：simple / medium / complex 各 1
N = 5                                               # 每需求每轮条数
RUNS = (1, 2, 3)
VERDICTS = ("可直接采用", "修改后采用", "弃用")
HEAD_RE = re.compile(r"^##\s+(REQ-[ABC]-\d{3})\s+([\d.]+)\s*min\s*$")


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                    encoding="utf-8", newline="\n")


def drop_runs(path, runs):
    return [r for r in read_jsonl(path) if r["run"] not in runs]


def sort_times(rows):
    return sorted(rows, key=lambda r: (r["run"], SAMPLE.index(r["req_id"]) if r.get("req_id") in SAMPLE else 99))


def run_ai(runs, force=False):
    reqs = load_requirements()
    OUT.mkdir(parents=True, exist_ok=True)
    times = drop_runs(OUT / "ai-time.jsonl", runs)
    rejects_all = drop_runs(OUT / "ai-rejects.jsonl", runs)
    for run in runs:
        out = OUT / ("ai-r%d.jsonl" % run)
        if out.exists() and not force:
            print("跳过 run %d：%s 已存在（确要重跑加 --force）" % (run, out.relative_to(ROOT)))
            continue
        if force and (OUT / ("ai-r%d-reviewed.jsonl" % run)).exists():
            print("注意：run %d 重跑后，旧 ai-r%d-reviewed.jsonl 对应的是旧用例；请重新跑 sheet + review" % (run, run))
        rows, trows, rj = [], [], []
        for rid in SAMPLE:
            req = reqs[rid]
            t0 = time.perf_counter()
            cases, rejects, _raw = generate_cases(req, N)
            seconds = time.perf_counter() - t0
            done = []
            for i, c in enumerate(cases, 1):
                c["case_id"] = "AI-R%d-%s-%02d" % (run, rid, i)
                c["req_id"] = rid
                c["group"], c["run"] = "ai", run
                res = score_case(c, req, done)
                done.append(c)
                rows.append(dict(c, scores=res["scores"], total=res["total"],
                                 verdict=res["verdict"], dedupe_hit=res["dedupe_hit"],
                                 reasons=res["reasons"], prompt_version=PROMPT_VERSION))
            for cid, why in rejects:
                rj.append({"run": run, "req_id": rid, "case_id": cid, "why": why})
            trows.append({"run": run, "req_id": rid, "gen_seconds": round(seconds, 1),
                          "cases": len(cases), "rejects": len(rejects)})
            print("run %d %s | 生成 %d 拒收 %d | %.1fs" % (run, rid, len(cases), len(rejects), seconds))
        write_jsonl(out, rows)
        times += trows
        write_jsonl(OUT / "ai-time.jsonl", sort_times(times))
        rejects_all += rj
        if rejects_all:
            write_jsonl(OUT / "ai-rejects.jsonl", rejects_all)
        short = [t for t in trows if t["cases"] != N]
        for t in short:
            print("注意：run %d %s 只有 %d/%d 条解析成功（拒收 %d）—— 拒收是 AI 输出质量的一部分，不重试、不手改；Day60 按实际条数算，拒收率单列" % (
                run, t["req_id"], t["cases"], N, t["rejects"]))
        dist = Counter(r["verdict"] for r in rows)
        print("已写入 %s（%d 条）：%s" % (out.relative_to(ROOT), len(rows), dict(dist)))


def import_baseline(runs):
    reqs = load_requirements()
    OUT.mkdir(parents=True, exist_ok=True)
    times = drop_runs(OUT / "human-time.jsonl", runs)
    for run in runs:
        src = OUT / ("human-r%d.txt" % run)
        if not src.exists():
            print("缺 %s —— 先按 §2 的表单格式写完人工基线" % src.relative_to(ROOT))
            continue
        problems, order, minutes_by_req, blocks = [], [], {}, {}
        cur = None
        for lineno, raw in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
            s = raw.strip()
            if not s:
                continue
            if s.startswith("##"):
                m = HEAD_RE.match(s)
                if not m:
                    problems.append((lineno, "小节标题应写成 `## REQ-A-001 9.5 min`：" + s))
                    cur = None
                    continue
                rid, minutes = m.group(1), float(m.group(2))
                if rid not in SAMPLE:
                    problems.append((lineno, "不在主样本里（%s）：%s" % ("、".join(SAMPLE), rid)))
                    cur = None
                    continue
                if rid in blocks:
                    problems.append((lineno, "需求重复出现：" + rid))
                    cur = None
                    continue
                if minutes <= 0:
                    problems.append((lineno, "用时要 > 0：" + rid))
                cur = rid
                order.append(rid)
                minutes_by_req[rid] = minutes
                blocks[rid] = []
                continue
            if s.startswith("#"):
                continue
            if cur is None:
                problems.append((lineno, "这行前面没有有效的 `## REQ-...` 小节"))
                continue
            parts = [p.strip() for p in s.split("|")]
            if len(parts) != 4:
                problems.append((lineno, "应有 4 列（前置 | 步骤 | 预期 | 场景标签），实际 %d 列" % len(parts)))
                continue
            pre, steps, exp, tags_txt = parts
            if not (pre and steps and exp):
                problems.append((lineno, "前置 / 步骤 / 预期不能为空"))
                continue
            tags = [t.strip() for t in re.split(r"[、,，;；]", tags_txt) if t.strip()]
            if not tags:
                problems.append((lineno, "场景标签不能为空（用「、」分隔）"))
                continue
            unknown = [t for t in tags if t not in reqs[cur]["scenario_tags"]]
            if unknown:
                problems.append((lineno, "标签不在 %s 的清单里：%s" % (cur, "、".join(unknown))))
                continue
            blocks[cur].append({"req_id": cur, "precondition": pre, "steps": steps,
                                "expected": exp, "scenario_tags": tags})
        for rid in SAMPLE:
            if rid not in blocks:
                problems.append(("", "缺需求小节：" + rid))
            elif len(blocks[rid]) != N:
                problems.append(("", "%s 写了 %d 条，协议要求 %d 条" % (rid, len(blocks[rid]), N)))
        if problems:
            print("human-r%d.txt 有 %d 个问题，未落盘：" % (run, len(problems)))
            for ln, msg in problems:
                print("  %s%s" % ("L%s：" % ln if ln else "", msg))
            continue
        rows, trows = [], []
        for rid in SAMPLE:
            req = reqs[rid]
            done = []
            for i, c in enumerate(blocks[rid], 1):
                c["case_id"] = "H-R%d-%s-%02d" % (run, rid, i)
                c["group"], c["run"], c["prompt_version"] = "human", run, None
                res = score_case(c, req, done)
                done.append(c)
                rows.append(dict(c, scores=res["scores"], total=res["total"],
                                 verdict=res["verdict"], dedupe_hit=res["dedupe_hit"],
                                 reasons=res["reasons"]))
            trows.append({"run": run, "req_id": rid,
                          "minutes": round(minutes_by_req[rid], 1), "cases": N})
        out = OUT / ("human-r%d.jsonl" % run)
        write_jsonl(out, rows)
        times += trows
        write_jsonl(OUT / "human-time.jsonl", sort_times(times))
        covers = []
        for rid in SAMPLE:
            used = {t for c in blocks[rid] for t in c["scenario_tags"]} & set(reqs[rid]["scenario_tags"])
            covers.append("%s %d/%d" % (rid, len(used), len(reqs[rid]["scenario_tags"])))
        print("已写入 %s（%d 条），用时：%s" % (out.relative_to(ROOT), len(rows),
              " / ".join("%s %.1f min" % (rid, minutes_by_req[rid]) for rid in SAMPLE)))
        print("覆盖场景：" + " / ".join(covers))


def make_sheets(runs):
    OUT.mkdir(parents=True, exist_ok=True)
    for run in runs:
        rows = read_jsonl(OUT / ("ai-r%d.jsonl" % run))
        if not rows:
            print("缺 ai-r%d.jsonl —— 先跑 `python src/experiment.py ai`" % run)
            continue
        md = ["# AI 用例人工复核 · run %d" % run, "",
              "> 盲评：这里不显示规则分和规则判定。只按 docs/scoring.md 的判据判"
              "「可直接采用 / 修改后采用 / 弃用」，填进同目录的 `review-r%d.txt`。" % run, ""]
        for r in rows:
            md += ["## %s（%s）" % (r["case_id"], r["req_id"]), "",
                   "- 前置：" + r["precondition"],
                   "- 步骤：" + r["steps"],
                   "- 预期：" + r["expected"],
                   "- 场景标签：" + "、".join(r["scenario_tags"]), ""]
        (OUT / ("review-r%d.md" % run)).write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
        form = OUT / ("review-r%d.txt" % run)
        if not form.exists():
            form.write_text("\n".join([
                "# run %d 人工复核：case_id | 人工判定（可直接采用/修改后采用/弃用） | 理由" % run,
                "# review_minutes: 0   ← 改成你这轮复核实际用的分钟数（计时）",
                ""] + ["%s |  | " % r["case_id"] for r in rows]) + "\n",
                encoding="utf-8", newline="\n")
            print("已生成待填：", form.relative_to(ROOT))
        else:
            print("已存在（不覆盖）：", form.relative_to(ROOT))
        print("可读版：", (OUT / ("review-r%d.md" % run)).relative_to(ROOT))


def merge_reviews(runs):
    OUT.mkdir(parents=True, exist_ok=True)
    times = drop_runs(OUT / "review-time.jsonl", runs)
    for run in runs:
        rows = read_jsonl(OUT / ("ai-r%d.jsonl" % run))
        form = OUT / ("review-r%d.txt" % run)
        if not rows or not form.exists():
            print("缺 ai-r%d.jsonl 或 review-r%d.txt" % (run, run))
            continue
        by_id = {r["case_id"]: r for r in rows}
        verdicts, reasons, problems, minutes = {}, {}, [], None
        for lineno, raw in enumerate(form.read_text(encoding="utf-8").splitlines(), 1):
            s = raw.strip()
            if not s:
                continue
            if s.startswith("#"):
                m = re.match(r"^#\s*review_minutes\s*[:：]\s*([\d.]+)", s)
                if m:
                    minutes = float(m.group(1))
                continue
            parts = [p.strip() for p in s.split("|")]
            if len(parts) < 2:
                problems.append((lineno, "应写成 `case_id | 人工判定 | 理由`")); continue
            cid, verdict = parts[0], parts[1]
            if cid not in by_id:
                problems.append((lineno, "未知 case_id：" + cid)); continue
            if verdict not in VERDICTS:
                problems.append((lineno, "判定只能是 %s，当前是「%s」" % ("/".join(VERDICTS), verdict))); continue
            if cid in verdicts:
                problems.append((lineno, "重复判定：" + cid)); continue
            verdicts[cid] = verdict
            reasons[cid] = parts[2] if len(parts) > 2 else ""
        missing = [cid for cid in by_id if cid not in verdicts]
        if missing:
            problems.append(("", "漏评 %d 条：%s" % (len(missing), "、".join(missing))))
        if minutes is None or minutes <= 0:
            problems.append(("", "`# review_minutes:` 还没填（> 0）"))
        if problems:
            print("review-r%d.txt 有 %d 个问题，未合并：" % (run, len(problems)))
            for ln, msg in problems:
                print("  %s%s" % ("L%s：" % ln if ln else "", msg))
            continue
        reviewed = [dict(r, human_verdict=verdicts[r["case_id"]], human_reason=reasons[r["case_id"]])
                    for r in rows]
        write_jsonl(OUT / ("ai-r%d-reviewed.jsonl" % run), reviewed)
        times += [{"run": run, "minutes": round(minutes, 1), "cases": len(rows)}]
        write_jsonl(OUT / "review-time.jsonl", sort_times(times))
        same = sum(r["verdict"] == r["human_verdict"] for r in reviewed)
        print("run %d：%d 条，规则 vs 人工一致 %d/%d（%.0f%%）" % (
            run, len(reviewed), same, len(reviewed), same / len(reviewed) * 100))
        print("  规则：%s" % dict(Counter(r["verdict"] for r in reviewed)))
        print("  人工：%s" % dict(Counter(r["human_verdict"] for r in reviewed)))
        for r in reviewed:
            if r["verdict"] != r["human_verdict"]:
                print("  分歧 %s | 规则=%s 人工=%s | %s" % (
                    r["case_id"], r["verdict"], r["human_verdict"], r["human_reason"]))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if not args:
        print(__doc__)
        return
    cmd, runs = args[0], ([int(x) for x in args[1:]] or list(RUNS))
    if cmd == "ai":
        run_ai(runs, force)
    elif cmd == "baseline":
        import_baseline(runs)
    elif cmd == "sheet":
        make_sheets(runs)
    elif cmd == "review":
        merge_reviews(runs)
    else:
        print("未知子命令：", cmd)
        print(__doc__)


if __name__ == "__main__":
    main()