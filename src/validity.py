import re
from rules import CHANNEL_RE, PATH_RE
from text_utils import case_text, norm

def validity(case, req):
    """维度一 有效性：找得到功能吗？有没有需求没写的细节？"""
    text = req["text"]
    joined = case_text(case)
    paths = PATH_RE.findall(joined)
    for p in paths:
        if p not in text:
            return 0, "路径 %s 不在需求里（捏造）" % p
    if not paths:
        cjk = "".join(c for c in norm(joined) if "\u4e00" <= c <= "\u9fff")
        pairs = {cjk[i:i + 2] for i in range(len(cjk) - 1)}
        if not any(p in text for p in pairs):
            return 0, "用例内容在需求文本里找不到（疑似捏造）"
    details = re.findall(r"「[^」]+」|\d+", case["expected"]) + CHANNEL_RE.findall(case["expected"])
    values = [d.strip("「」") for d in details]
    missing = [d for d in values if d not in text]
    if details and not missing:
        return 5, "预期里的细节都能在需求里找到"
    if missing:
        return 4, "补了需求没写的细节：%s" % "、".join(missing)
    return 4, "预期只有方向，没写需求里的具体细节"