import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # 如果脚本放在 scripts/ 下改成 parent.parent
reqs = {r["id"]: r for r in map(json.loads,
        (ROOT / "data" / "requirements.jsonl").read_text(encoding="utf-8").splitlines())}

used = {}                                        # req_id -> 用例用到的 tag 并集
for line in (ROOT / "reports" / "run-2026-12-26" / "results.jsonl").read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    used.setdefault(row["req_id"], set()).update(row["scenario_tags"])

def main():
    lines = ["# 12/28 基线对照要先知道 AI 漏了哪些场景", "",
             "| req_id | 场景总数 | 已覆盖 | 未覆盖 | 覆盖率 | 已覆盖场景 | 未覆盖场景 |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for rid, req in sorted(reqs.items()):
        all_tags = set(req["scenario_tags"])
        cov = used.get(rid, set()) & all_tags
        miss = all_tags - cov
        cov_list = [t for t in req["scenario_tags"] if t in cov]
        miss_list = [t for t in req["scenario_tags"] if t in miss]
        lines.append("| %s | %d | %d | %d | %.0f%% | %s | %s |" % (
            rid, len(all_tags), len(cov), len(miss),
            len(cov) / len(all_tags) * 100,
            "、".join(cov_list), "、".join(miss_list)))
    out = Path(r"D:\work\qa-learning\week09\day58\覆盖率缺口表.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()