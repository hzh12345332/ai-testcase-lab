#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调 DeepSeek 生成用例：读 prompts/v1.md → 拼 prompt → 调 API → 解析。

用法：python src/generator.py REQ-A-001 [条数，默认 5]
"""
import json
import os
import sys
from pathlib import Path
from urllib import request

from parser import parse_cases

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-chat"
TEMPERATURE = 0.2
PROMPT_VERSION = "v1"
SYSTEM = "你是资深测试工程师，只输出 JSON，不输出任何解释或 Markdown 代码块。"


def load_env():
    env = {}
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    if os.environ.get("DEEPSEEK_API_KEY"):
        env["DEEPSEEK_API_KEY"] = os.environ["DEEPSEEK_API_KEY"]
    return env


def build_messages(req, n):
    tpl = (ROOT / "prompts" / ("%s.md" % PROMPT_VERSION)).read_text(encoding="utf-8")
    user = (tpl.replace("<<REQ_ID>>", req["id"])
               .replace("<<TITLE>>", req["title"])
               .replace("<<TEXT>>", req["text"])
               .replace("<<TAGS>>", "、".join(req["scenario_tags"]))
               .replace("<<N>>", str(n)))
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def call_deepseek(messages, api_key):
    body = json.dumps({"model": MODEL, "messages": messages,
                       "temperature": TEMPERATURE}).encode("utf-8")
    req = request.Request(API, data=body,
                          headers={"Content-Type": "application/json",
                                   "Authorization": "Bearer " + api_key})
    with request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def generate_cases(req, n, api_key=None):
    """返回 (cases, rejects, raw_text)。"""
    api_key = api_key or load_env().get("DEEPSEEK_API_KEY", "")
    if not api_key:
        raise SystemExit("没找到 DEEPSEEK_API_KEY（检查 .env）")
    raw = call_deepseek(build_messages(req, n), api_key)
    cases, rejects = parse_cases(raw, req, req["id"])
    for i, c in enumerate(cases, 1):
        c["case_id"] = "%s-G%02d" % (req["id"], i)
    return cases, rejects, raw


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from scorer import load_requirements
    req_id = sys.argv[1] if len(sys.argv) > 1 else "REQ-A-001"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    req = load_requirements()[req_id]
    cases, rejects, raw = generate_cases(req, n)
    print("--- 原始输出 ---")
    print(raw)
    print("--- 解析：%d 条，拒收 %d 条 ---" % (len(cases), len(rejects)))
    for c in cases:
        print(c["case_id"], c["scenario_tags"], "|", c["steps"])
    for cid, why in rejects:
        print("拒收", cid, why)


if __name__ == "__main__":
    main()