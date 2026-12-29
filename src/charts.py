#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Day 60：用纯标准库把 metrics.json 画成 SVG + 一个 index.html。

为什么不用 matplotlib：本机 DSH python 与 D:\\Python312 都实测没有 matplotlib。
依赖：Python 标准库（html / json / pathlib）。
读：reports/experiment/metrics.json（src/metrics.py 产物）
写：reports/figures/01-coverage.svg、02-efficiency.svg、03-agreement.svg、
    04-threshold.svg、index.html
用法：python src/charts.py
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "reports" / "experiment" / "metrics.json"
OUT = ROOT / "reports" / "figures"
FONT = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif"
BLUE, LIGHT, GOLD, OLIVE, RED = "#1F4E79", "#8FAADC", "#C9A227", "#6B8E23", "#C0392B"
W, H = 760, 400
LEFT, RIGHT, TOP, BOTTOM = 64, 22, 104, 58


def esc(s):
    return html.escape(str(s), quote=True)


def svg_open(title, subtitle):
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (W, H, W, H),
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        '<text x="24" y="30" font-family="%s" font-size="17" font-weight="bold" fill="%s">%s</text>' % (FONT, BLUE, esc(title)),
        '<text x="24" y="50" font-family="%s" font-size="11" fill="#595959">%s</text>' % (FONT, esc(subtitle)),
    ]


def legend(series, y=72):
    x = 24
    out = []
    for s in series:
        out.append('<rect x="%d" y="%d" width="12" height="12" fill="%s"/>' % (x, y - 10, s["color"]))
        out.append('<text x="%d" y="%d" font-family="%s" font-size="11" fill="#333333">%s</text>' % (
            x + 17, y, FONT, esc(s["name"])))
        x += 17 + 12 * len(s["name"]) + 26
    return out


def axes(ymin, ymax, yticks, xlabels, y_fmt="%d"):
    x0, x1 = LEFT, W - RIGHT
    y0, y1 = TOP, H - BOTTOM
    out = [
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#BFBFBF" stroke-width="1"/>' % (x0, y1, x1, y1),
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#BFBFBF" stroke-width="1"/>' % (x0, y0, x0, y1),
    ]
    for t in yticks:
        y = y0 + (ymax - t) / (ymax - ymin) * (y1 - y0)
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#E6E6E6" stroke-width="1"/>' % (x0, y, x1, y))
        out.append('<text x="%d" y="%.1f" font-family="%s" font-size="10" fill="#595959" text-anchor="end">%s</text>' % (
            x0 - 8, y + 4, FONT, esc(y_fmt % t)))
    n = len(xlabels)
    for i, lab in enumerate(xlabels):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        out.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" fill="#333333" text-anchor="middle">%s</text>' % (
            x, y1 + 20, FONT, esc(lab)))
    return out


def bar_chart(path, title, subtitle, xlabels, series, ymax, yticks, y_fmt="%d", ymin=0):
    x0, x1 = LEFT, W - RIGHT
    y0, y1 = TOP, H - BOTTOM
    out = svg_open(title, subtitle)
    out += legend(series)
    out += axes(ymin, ymax, yticks, xlabels, y_fmt)
    n = len(xlabels)
    gw = (x1 - x0) / n
    bw = gw * 0.68 / len(series)
    for i in range(n):
        for j, s in enumerate(series):
            v = s["values"][i]
            y = y0 + (ymax - v) / (ymax - ymin) * (y1 - y0)
            x = x0 + i * gw + gw * 0.16 + j * bw
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (
                x, y, bw - 2, y1 - y, s["color"]))
            label_y = y
            if s.get("errors"):
                e = s["errors"][i]
                if e:
                    ye = y0 + (ymax - (v + e)) / (ymax - ymin) * (y1 - y0)
                    yb = y0 + (ymax - (v - e)) / (ymax - ymin) * (y1 - y0)
                    cx = x + (bw - 2) / 2
                    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333333" stroke-width="1"/>' % (
                        cx, max(y0, ye), cx, min(y1, yb)))
                    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333333" stroke-width="1"/>' % (
                        cx - 4, max(y0, ye), cx + 4, max(y0, ye)))
                    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#333333" stroke-width="1"/>' % (
                        cx - 4, min(y1, yb), cx + 4, min(y1, yb)))
                    label_y = max(y0, ye)
            out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="9" fill="#333333" text-anchor="middle">%s</text>' % (
                x + (bw - 2) / 2, label_y - 5, FONT, esc(s.get("labels", ["%.1f" % v] * n)[i])))
    if ymin < 0:
        yz = y0 + (ymax - 0) / (ymax - ymin) * (y1 - y0)
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#BFBFBF" stroke-width="1"/>' % (x0, yz, x1, yz))
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


def line_chart(path, title, subtitle, series, ymax=6):
    """series: [{"name","color","points":[(x,y),...],"best":(x,y)}]；x ∈ [0.10, 0.90]"""
    x0, x1 = LEFT, W - RIGHT
    y0, y1 = TOP, H - BOTTOM
    out = svg_open(title, subtitle)
    out += legend(series)
    xmin, xmax = 0.10, 0.90
    # y 网格 / 刻度
    for t in range(0, ymax + 1):
        y = y0 + (ymax - t) / ymax * (y1 - y0)
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#E6E6E6" stroke-width="1"/>' % (x0, y, x1, y))
        out.append('<text x="%d" y="%.1f" font-family="%s" font-size="10" fill="#595959" text-anchor="end">%d</text>' % (
            x0 - 8, y + 4, FONT, t))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#BFBFBF" stroke-width="1"/>' % (x0, y1, x1, y1))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#BFBFBF" stroke-width="1"/>' % (x0, y0, x0, y1))
    for i in range(9):
        t = 0.10 + 0.10 * i
        x = x0 + (t - xmin) / (xmax - xmin) * (x1 - x0)
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#E6E6E6" stroke-width="1"/>' % (x, y0, x, y1))
        out.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" fill="#333333" text-anchor="middle">%.2f</text>' % (
            x, y1 + 20, FONT, t))
    out.append('<text x="%d" y="%d" font-family="%s" font-size="10" fill="#595959">阈值</text>' % (
        x1 - 22, H - 12, FONT))
    # 0.85 参考线
    x85 = x0 + (0.85 - xmin) / (xmax - xmin) * (x1 - x0)
    out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1.5" stroke-dasharray="5 4"/>' % (
        x85, y0, x85, y1, RED))
    out.append('<text x="%.1f" y="%d" font-family="%s" font-size="10" fill="%s" text-anchor="middle">0.85（现）</text>' % (
        x85 - 8, y0 - 6, FONT, RED))
    for s in series:
        pts = []
        for t, v in s["points"]:
            x = x0 + (t - xmin) / (xmax - xmin) * (x1 - x0)
            y = y0 + (ymax - v) / ymax * (y1 - y0)
            pts.append("%.1f,%.1f" % (x, y))
        out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2"/>' % (" ".join(pts), s["color"]))
        for t, v in s["points"]:
            x = x0 + (t - xmin) / (xmax - xmin) * (x1 - x0)
            y = y0 + (ymax - v) / ymax * (y1 - y0)
            out.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (x, y, s["color"]))
        if s.get("best"):
            bt, bv = s["best"]
            bx = x0 + (bt - xmin) / (xmax - xmin) * (x1 - x0)
            by = y0 + (ymax - bv) / ymax * (y1 - y0)
            out.append('<circle cx="%.1f" cy="%.1f" r="5.5" fill="none" stroke="%s" stroke-width="2"/>' % (
                bx, by, s["color"]))
            out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="9" fill="%s" text-anchor="middle">best %.2f</text>' % (
                bx, by - 9, FONT, s["color"], bt))
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


def main():
    if not IN.exists():
        raise SystemExit("缺 reports/experiment/metrics.json —— 先跑 python src/metrics.py")
    m = json.loads(IN.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    cov, eff, agree, th = m["coverage"], m["efficiency"], m["agreement"], m["threshold"]
    reqs = m["sample"]

    # 图 1：覆盖率（每需求 3 轮均值 ± 样本标准差）
    h = [cov["per_req"]["human"][rid]["mean"] for rid in reqs]
    a = [cov["per_req"]["ai"][rid]["mean"] for rid in reqs]
    hs = [cov["per_req"]["human"][rid]["sd"] for rid in reqs]
    as_ = [cov["per_req"]["ai"][rid]["sd"] for rid in reqs]
    bar_chart(OUT / "01-coverage.svg",
              "场景覆盖率：人工 vs AI（3 轮均值 ± 样本标准差）",
              "分母 = 每个需求的 9 个 scenario_tags；误差棒 = 样本标准差（n−1）；AI 每轮均值高，但 A-001 的方差很大",
              ["REQ-A-001", "REQ-B-001", "REQ-C-001"],
              [{"name": "人工", "color": LIGHT, "values": h, "errors": hs,
                "labels": ["%.1f%%" % v for v in h]},
               {"name": "AI", "color": BLUE, "values": a, "errors": as_,
                "labels": ["%.1f%%" % v for v in a]}],
              ymax=100, yticks=[0, 20, 40, 60, 80, 100], y_fmt="%d")

    # 图 2：提效比（每轮 人工 vs AI 端到端）
    base = [r["base_min"] for r in eff["by_run"]]
    tot = [r["ai_total_min"] for r in eff["by_run"]]
    ratio = [r["e2e_ratio"] for r in eff["by_run"]]
    bar_chart(OUT / "02-efficiency.svg",
              "每轮耗时：人工 vs AI 端到端（含人工复核）",
              "单位：分钟（越低越快）。柱下 R1/R2/R3 的括号内为端到端提效比；AI 生成仅 8.9–16.4 s，复核占 AI 总耗时 98%+",
              ["R1（%.2f×）" % ratio[0], "R2（%.2f×）" % ratio[1], "R3（%.2f×）" % ratio[2]],
              [{"name": "人工基线", "color": LIGHT, "values": base,
                "labels": ["%.1f" % v for v in base]},
               {"name": "AI 端到端", "color": BLUE, "values": tot,
                "labels": ["%.2f" % v for v in tot]}],
              ymax=45, yticks=[0, 10, 20, 30, 40], y_fmt="%d")

    # 图 3：一致率
    cats = ["R1", "R2", "R3", "合计"]
    rule = [m["rule"]["efficiency_by_run"][r]["rate"] for r in ("1", "2", "3")] + [m["rule"]["efficiency"]["mean"]]
    acc = [m["human_review"]["acceptable_by_run"][r]["rate"] for r in ("1", "2", "3")] + [m["human_review"]["acceptable"]["rate"]]
    agr = [agree["by_run"][r]["rate"] for r in ("1", "2", "3")] + [agree["overall"]["rate"]]
    bar_chart(OUT / "03-agreement.svg",
              "规则 vs 人工：有效率 / 可采纳率 / 一致率",
              "单位：%（3 轮与合计）。规则有效率 = (可直接+修改后)÷解析成功；人工可采纳率 = 人工判可直接/修改后；一致率 = verdict 完全相同",
              cats,
              [{"name": "规则有效率", "color": BLUE, "values": rule,
                "labels": ["%.1f" % v for v in rule]},
               {"name": "人工可采纳率", "color": LIGHT, "values": acc,
                "labels": ["%.1f" % v for v in acc]},
               {"name": "规则 vs 人工一致率", "color": GOLD, "values": agr,
                "labels": ["%.1f" % v for v in agr]}],
              ymax=100, yticks=[0, 20, 40, 60, 80, 100], y_fmt="%d")

    # 图 4：阈值扫描（误判数 = FP+FN）
    short = {"2-gram Jaccard（v0）": "2-gram", "3-gram Jaccard": "3-gram", "字集合 Jaccard": "字集合"}
    series = []
    colors = {"2-gram Jaccard（v0）": BLUE, "3-gram Jaccard": GOLD, "字集合 Jaccard": OLIVE}
    for mt in th["methods"]:
        pts = [(p["t"], p["errors"]) for p in mt["sweep"]]
        best = mt["best"]
        series.append({"name": short.get(mt["name"], mt["name"]), "color": colors.get(mt["name"], BLUE),
                       "points": pts, "best": (best["t"], best["fp"] + best["fn"])})
    line_chart(OUT / "04-threshold.svg",
               "去重阈值扫描：误判数（FP+FN）随阈值变化",
               "10 对标注（重复 2 / 不重复 8）× 3 方法 × 17 阈值；虚线 0.85 为现阈值；圈出的是各方法最佳点（如 2-gram 0.40）",
               series, ymax=6)

    # 汇总 HTML
    pages = [
        ("01-coverage.svg", "图 1｜覆盖率（3 轮均值 ± 样本标准差）",
         "AI 每轮覆盖率 %s 高于人工 %s，但 A-001 的 AI 三轮是 55.6%% / 100.0%% / 55.6%%：只报最高那次会藏掉方差。" % (
             "80.2% ± 7.7pp", "59.3% ± 3.7pp")),
        ("02-efficiency.svg", "图 2｜每轮耗时与端到端提效比",
         "人工约 %s min/轮，AI 端到端约 %s min/轮；端到端 %s（逐轮 %s）。生成只有 8.9–16.4 s，复核才是大头。" % (
             "37.1", "16.1", "2.32× ± 0.21", " / ".join("%.2f×" % v for v in ratio))),
        ("03-agreement.svg", "图 3｜规则有效率、人工可采纳率、一致率",
         "规则有效率 82.2%，人工可采纳率 100%，两者一致率只有 60.0%：18 条分歧 = A 类 8（规则误杀）+ B 类 10（规则过宽）。"),
        ("04-threshold.svg", "图 4｜阈值扫描：误判数",
         "0.85 三方法都是 TP0 / FP0 / FN2 / TN8；最佳 2-gram 0.40、3-gram 0.30、字集合 0.60（均 TP1 / FP0 / FN1）；B-001↔B-002 分数倒挂 → 特征问题，不是阈值问题；SIM_THRESHOLD 保持 0.85。"),
    ]
    blocks = []
    for src, title, note in pages:
        blocks.append('<section><h2>%s</h2><img src="%s" alt="%s"><p>%s</p></section>' % (
            esc(title), esc(src), esc(title), esc(note)))
    html_text = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>Day 60 项目 3 实验图表</title>
<style>
body{font-family:Microsoft YaHei,PingFang SC,sans-serif;max-width:900px;margin:32px auto;padding:0 16px;color:#222;line-height:1.6}
h1{color:#1F4E79;font-size:22px}h2{color:#1F4E79;font-size:16px;margin-top:28px}
section{border-top:1px solid #ddd;padding-top:12px}img{width:100%%;height:auto;border:1px solid #eee}
.note{color:#666;font-size:12px}
</style></head><body>
<h1>项目 3 实验图表（Day 60，2026-12-29）</h1>
<p>数据：<code>reports/experiment/metrics.json</code>（由 <code>src/metrics.py</code> 计算）；图：<code>src/charts.py</code> 用 Python 标准库生成 SVG（本机无 matplotlib）。口径见 <code>docs/experiment.md</code> §5。</p>
%s
<p class="note">全部数字可从 <code>reports/experiment/</code> 下的 JSONL 复算；本页与 SVG 可离线打开。由 src/charts.py 生成，勿手改。</p>
</body></html>
""" % "\n".join(blocks)
    (OUT / "index.html").write_text(html_text, encoding="utf-8", newline="\n")

    print("已写入：")
    for name in ("01-coverage.svg", "02-efficiency.svg", "03-agreement.svg", "04-threshold.svg", "index.html"):
        print(" ", (OUT / name).relative_to(ROOT))
    print("浏览器打开：", (OUT / "index.html"))


if __name__ == "__main__":
    main()