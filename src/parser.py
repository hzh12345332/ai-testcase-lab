# -*- coding: utf-8 -*-
"""把模型输出解析成结构化用例：去围栏 → 找 JSON 数组 → 校验字段。"""
import json
import re

REQUIRED = ("precondition", "steps", "expected")


def extract_json_array(text):
    """模型爱在 JSON 外套 ```json ... ``` 或加解释 → 取第一对 [ ] 之间的内容。"""
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        raise ValueError("没找到 JSON 数组")
    return json.loads(text[start:end + 1])


def parse_cases(text, req, prefix):
    """返回 (cases, rejects)。坏数据不丢，进 rejects 看原因。"""
    raw = extract_json_array(text)
    cases, rejects = [], []
    tag_set = set(req["scenario_tags"])
    for i, item in enumerate(raw, 1):
        cid = "%s-G%02d" % (prefix, i)
        if not isinstance(item, dict):
            rejects.append((cid, "不是对象"))
            continue
        missing = [k for k in REQUIRED if not str(item.get(k, "")).strip()]
        if missing:
            rejects.append((cid, "缺字段：" + ",".join(missing)))
            continue
        tags = item.get("scenario_tags") or []
        if isinstance(tags, str):
            tags = [tags]
        good = [t for t in tags if t in tag_set]
        if not good:
            rejects.append((cid, "scenario_tags 不在清单里：%s" % "、".join(map(str, tags))))
            continue
        cases.append({"case_id": cid, "req_id": req["id"],
                      "precondition": item["precondition"].strip(),
                      "steps": item["steps"].strip(),
                      "expected": item["expected"].strip(),
                      "scenario_tags": good})
    return cases, rejects