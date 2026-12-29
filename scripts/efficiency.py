import json
from pathlib import Path

root = Path("reports/experiment")

def rows(name):
    return [json.loads(l) for l in (root / name).read_text(encoding="utf-8").splitlines() if l.strip()]

base, gen = {}, {}
for r in rows("human-time.jsonl"):
    base[r["run"]] = base.get(r["run"], 0) + r["minutes"]
for r in rows("ai-time.jsonl"):
    gen[r["run"]] = gen.get(r["run"], 0) + r["gen_seconds"] / 60
review = {r["run"]: r["minutes"] for r in rows("review-time.jsonl")}

for run in sorted(base):
    pure = base[run] / gen[run]                    # 纯生成提效比
    e2e = base[run] / (gen[run] + review[run])     # 端到端提效比（主口径）
    print("R%d 基线 %.1f min | AI 生成 %.2f min | 复核 %.1f min | 纯生成 %.1f× | 端到端 %.2f×" % (
        run, base[run], gen[run], review[run], pure, e2e))