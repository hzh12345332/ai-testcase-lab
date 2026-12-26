from rules import BOUNDARY_RE, SIM_THRESHOLD
from text_utils import case_text, similarity

def coverage(case, existing):
    """维度三 覆盖贡献：先查重；再看场景标签；再看新边界。"""
    if not existing:
        return 5, False, "该需求无既有用例"
    sims = [(e["case_id"], similarity(case, e)) for e in existing]
    top_id, top_sim = max(sims, key=lambda x: x[1])
    if top_sim > SIM_THRESHOLD:
        return 0, True, "查重命中：与 %s 相似度 %.2f" % (top_id, top_sim)
    covered = set()
    for e in existing:
        covered |= set(e.get("scenario_tags", []))
    new_tags = set(case.get("scenario_tags", [])) - covered
    if new_tags:
        return 5, False, "新场景：%s" % "、".join(sorted(new_tags))
    if BOUNDARY_RE.search(case_text(case)):
        return 3, False, "同场景但带新边界/异常"
    return 2, False, "同场景、无新边界/异常"