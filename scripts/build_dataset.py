#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/requirements.md（人写的需求描述卡）解析成 data/requirements.jsonl（机读）"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "requirements.md"
DST = ROOT / "data" / "requirements.jsonl"

HEAD = re.compile(r"^=== (REQ-[ABC]-\d{3}) ===\s*$")
KEYS = ["source_type", "source_url", "license", "complexity", "scenario_tags", "title"]
OK_SOURCE = {"A", "B", "C"}
OK_COMPLEX = {"simple", "medium", "complex"}


def parse(text):
    cards, cur, in_body, body = [], None, False, []
    for line in text.split("\n"):
        m = HEAD.match(line)
        if m:
            if cur is not None:
                cards.append((cur, body))
            cur, in_body, body = {"id": m.group(1)}, False, []
            continue
        if cur is None:
            continue
        if not in_body:
            if line.strip() == "":
                in_body = True
                continue
            if ":" in line:
                k, v = line.split(":", 1)
                cur[k.strip()] = v.strip()
            continue
        body.append(line)
    if cur is not None:
        cards.append((cur, body))

    out, errors = [], []
    for card, body in cards:
        rid = card["id"]
        for k in KEYS:
            if not card.get(k):
                errors.append("%s 缺字段 %s" % (rid, k))
        if card.get("source_type") not in OK_SOURCE:
            errors.append("%s 的 source_type 要是 A/B/C" % rid)
        if rid[4] != card.get("source_type"):
            errors.append("%s 的 id 与 source_type 不匹配" % rid)
        if card.get("complexity") not in OK_COMPLEX:
            errors.append("%s 的 complexity 要是 simple/medium/complex" % rid)
        text_body = "\n".join(body).strip()
        if not text_body:
            errors.append("%s 正文为空" % rid)
        card["scenario_tags"] = [
            t.strip() for t in re.split(r"[,，]", card.get("scenario_tags", "")) if t.strip()
        ]
        if len(card["scenario_tags"]) < 2:
            errors.append("%s 的 scenario_tags 至少要有 2 个" % rid)
        card["text"] = text_body
        out.append(card)
    return out, errors


def main():
    cards, errors = parse(SRC.read_text(encoding="utf-8"))
    ids = [c["id"] for c in cards]
    if len(ids) != len(set(ids)):
        errors.append("有重复的 id")
    if not cards:
        errors.append("一条需求都没解析到")
    if errors:
        print("校验失败：")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    DST.write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in cards) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    srcs = sorted({c["source_type"] for c in cards})
    comp = sorted({c["complexity"] for c in cards})
    print("OK: %d 条需求 | 来源 %s | 复杂度 %s" % (len(cards), ",".join(srcs), ",".join(comp)))
    if srcs != ["A", "B", "C"]:
        print("提示：三类来源还没覆盖全（现在只有 %s）" % ",".join(srcs))
    if comp != ["complex", "medium", "simple"]:
        print("提示：三种复杂度还没覆盖全（现在只有 %s）" % ",".join(comp))


if __name__ == "__main__":
    main()