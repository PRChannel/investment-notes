#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 investment-notes 的 Markdown 渲染成静态站点（GitHub Pages 用）。

用法: python3 build_site.py
产物: docs/
"""
import os
import re
import shutil
import html
from datetime import date

import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "docs")

# 页面顺序与导航文案
PAGES = [
    ("index", "README.md", "首页"),
    ("portfolio", "PORTFOLIO.md", "组合总览"),
    ("holdings", "HOLDINGS-ANALYSIS.md", "持仓财报分析"),
    ("market", "MARKET.md", "市场估值"),
    ("decisions", "DECISIONS.md", "决策日志"),
    ("methodology", "METHODOLOGY.md", "方法论"),
]

REPORTS = [
    ("40万资产配置方案_完整版_20261216.html", "all-in-one-20261216.html", "40 万资产配置方案（完整版）", "最终版"),
    ("40万配置方案_真实持仓版_20261216.html", "real-holdings-20261216.html", "40 万配置方案（真实持仓版）", ""),
    ("40万配置_分位复核与建仓修订_20261216.html", "valuation-review-20261216.html", "估值分位复核与建仓修订", ""),
    ("40万配置_官方数据版_20261216.html", "official-data-20261216.html", "40 万配置（官方数据版）", ""),
    ("40万配置_数据复核版_20261216.html", "data-review-20261216.html", "40 万配置（数据复核版）", "早期版本"),
    ("创业板50ETF华安_持仓分析_20261216.html", "chinext50-etf-20261216.html", "创业板 50ETF 华安 持仓分析", ""),
]

CSS = """
:root{
  --bg:#f7f8fa; --panel:#ffffff; --ink:#1b1f24; --sub:#5b6470; --line:#e3e6ea;
  --brand:#1a5fb4; --brand-soft:#e8f0fb; --up:#c62828; --down:#2e7d32;
  --radius:10px; --maxw:1080px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--bg); color:var(--ink);
  font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",sans-serif;
}
a{color:var(--brand); text-decoration:none}
a:hover{text-decoration:underline}
.layout{display:flex; min-height:100vh}
/* 侧栏 */
.side{
  width:248px; flex:0 0 248px; background:var(--panel);
  border-right:1px solid var(--line); padding:22px 16px; position:sticky; top:0; height:100vh; overflow-y:auto;
}
.brand{font-size:17px; font-weight:700; letter-spacing:.02em; margin:0 0 4px}
.brand-sub{font-size:12px; color:var(--sub); margin:0 0 18px}
.nav-title{font-size:11px; letter-spacing:.08em; color:var(--sub); margin:18px 0 8px; text-transform:uppercase}
.nav a{
  display:block; padding:7px 10px; border-radius:8px; color:var(--ink);
  font-size:14px; line-height:1.4; margin-bottom:2px;
}
.nav a:hover{background:var(--brand-soft); text-decoration:none}
.nav a.active{background:var(--brand); color:#fff; font-weight:600}
.nav a .tag{
  float:right; font-size:10px; background:var(--brand-soft); color:var(--brand);
  padding:1px 6px; border-radius:20px; margin-top:2px;
}
.nav a.active .tag{background:rgba(255,255,255,.22); color:#fff}
/* 主体 */
.main{flex:1; min-width:0; padding:34px 40px 72px}
.wrap{max-width:var(--maxw); margin:0 auto}
.meta{font-size:12px; color:var(--sub); margin-bottom:18px}
h1{font-size:27px; line-height:1.35; margin:0 0 16px; letter-spacing:.01em}
h2{font-size:20px; margin:38px 0 12px; padding-bottom:8px; border-bottom:1px solid var(--line)}
h3{font-size:16px; margin:26px 0 8px}
h4{font-size:14.5px; margin:20px 0 6px; color:var(--sub)}
p{margin:10px 0}
ul,ol{margin:10px 0; padding-left:22px}
li{margin:4px 0}
hr{border:0; border-top:1px solid var(--line); margin:26px 0}
strong{font-weight:650}
blockquote{
  margin:14px 0; padding:10px 14px; background:#fbfcfd;
  border-left:3px solid var(--brand); color:var(--sub); border-radius:0 8px 8px 0;
}
blockquote p{margin:4px 0}
code{
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:13px;
  background:#eef1f5; padding:1px 5px; border-radius:5px; color:#31404f;
}
pre{background:#1f2733; color:#e6edf3; padding:14px 16px; border-radius:var(--radius); overflow-x:auto}
pre code{background:none; color:inherit; padding:0}
/* 表格 */
.tablewrap{overflow-x:auto; margin:14px 0; border:1px solid var(--line); border-radius:var(--radius); background:var(--panel)}
table{border-collapse:collapse; width:100%; font-size:13.5px}
th,td{padding:9px 12px; text-align:left; border-bottom:1px solid var(--line); white-space:nowrap}
th{background:#f4f6f9; font-weight:650; position:sticky; top:0}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:#fafbfc}
td:first-child,th:first-child{white-space:normal; min-width:110px}
/* 卡片 */
.cards{display:grid; grid-template-columns:repeat(auto-fill,minmax(300px,1fr)); gap:14px; margin:16px 0}
.card{background:var(--panel); border:1px solid var(--line); border-radius:var(--radius); padding:16px 18px}
.card h3{margin:0 0 6px; font-size:15.5px}
.card p{margin:0; font-size:13px; color:var(--sub)}
.card .tag{display:inline-block; font-size:11px; background:var(--brand-soft); color:var(--brand); padding:1px 8px; border-radius:20px; margin-top:8px}
.foot{margin-top:44px; padding-top:16px; border-top:1px solid var(--line); font-size:12px; color:var(--sub)}
.mobtn{display:none}
@media (max-width:860px){
  .layout{display:block}
  .side{position:fixed; left:0; top:0; z-index:20; transform:translateX(-100%); transition:transform .22s}
  .side.open{transform:none; box-shadow:0 8px 30px rgba(0,0,0,.14)}
  .main{padding:60px 18px 56px}
  .mobtn{display:block; position:fixed; left:12px; top:12px; z-index:30; background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:7px 11px; font-size:13px}
  h1{font-size:22px}
}
"""


def md_to_html(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    # 站内 .md 链接 -> 对应 html
    for slug, fname, _ in PAGES:
        text = text.replace("](./%s)" % fname, "](%s.html)" % slug)
        text = text.replace("](./%s#)" % fname, "](%s.html)" % slug)
    text = text.replace("](./data/)", "](data/snapshot_20261216.json)")
    text = text.replace("](data/", "](data/")
    text = re.sub(r"\]\(\./data/\)", "](data/snapshot_20261216.json)", text)
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "attr_list", "sane_lists", "toc"],
        output_format="html5",
    )
    # 表格加横向滚动容器
    body = body.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
    return body


def nav_html(active):
    items = []
    for slug, _, label in PAGES:
        cls = ' class="active"' if slug == active else ""
        items.append('<a href="%s.html"%s>%s</a>' % (slug, cls, label))
    reps = ['<a href="reports.html"%s>全部报告</a>' % (' class="active"' if active == "reports" else "")]
    for _, out, title, tag in REPORTS:
        taghtml = '<span class="tag">%s</span>' % html.escape(tag) if tag else ""
        reps.append('<a href="reports/%s">%s%s</a>' % (out, html.escape(title), taghtml))
    data = [
        ('data/snapshot_20261216.json', '组合快照 JSON'),
        ('data/holdings_20261216.csv', '持仓明细 CSV'),
        ('data/index_valuation_20261216.csv', '指数估值 CSV'),
        ('data/etf_facts_20261216.csv', 'ETF 要素 CSV'),
    ]
    datas = "".join('<a href="%s">%s</a>' % (u, t) for u, t in data)
    return (
        '<div class="brand">投资笔记</div>'
        '<div class="brand-sub">杨小乐 · 更新于 %s</div>'
        '<div class="nav nav-title">笔记</div><div class="nav">%s</div>'
        '<div class="nav nav-title">分析报告</div><div class="nav">%s</div>'
        '<div class="nav nav-title">数据文件</div><div class="nav">%s</div>'
        % (date.today().isoformat(), "".join(items), "".join(reps), datas)
    )


def page(slug, title, body):
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · 投资笔记</title>
<meta name="description" content="个人投资组合跟踪：持仓财报分析、指数估值分位、决策日志、数据方法论">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<button class="mobtn" onclick="document.querySelector('.side').classList.toggle('open')">☰ 目录</button>
<div class="layout">
<aside class="side">%s</aside>
<main class="main"><div class="wrap">
%s
<div class="foot">数据来源：中证指数公司、中国债券信息网、深交所/上交所、天天基金、腾讯行情。本站为个人投资记录，不构成投资建议。</div>
</div></main>
</div>
</body>
</html>
""" % (html.escape(title), nav_html(slug), body)


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    os.makedirs(os.path.join(OUT, "reports"))
    os.makedirs(os.path.join(OUT, "data"))

    with open(os.path.join(OUT, "assets", "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)

    for slug, fname, label in PAGES:
        body = md_to_html(os.path.join(ROOT, fname))
        with open(os.path.join(OUT, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(page(slug, label, body))

    # 报告原文拷贝
    for src, dst, _, _ in REPORTS:
        s = os.path.join(WORKSPACE, src)
        if os.path.exists(s):
            shutil.copyfile(s, os.path.join(OUT, "reports", dst))
        else:
            print("  ! 缺少报告:", src)

    # 数据文件
    srcdir = os.path.join(ROOT, "data")
    for fn in os.listdir(srcdir):
        shutil.copyfile(os.path.join(srcdir, fn), os.path.join(OUT, "data", fn))

    # 报告索引页
    cards = "".join(
        '<div class="card"><h3><a href="reports/%s">%s</a></h3><p>%s</p>%s</div>'
        % (dst, html.escape(title), "2026-12-16", '<span class="tag">%s</span>' % html.escape(tag) if tag else "")
        for _, dst, title, tag in REPORTS
    )
    idx = (
        "<h1>分析报告</h1>"
        '<p class="meta">共 %d 份 · 图表使用 ECharts，联网状态下可正常交互</p>'
        '<div class="cards">%s</div>' % (len(REPORTS), cards)
    )
    with open(os.path.join(OUT, "reports.html"), "w", encoding="utf-8") as f:
        f.write(page("reports", "分析报告", idx))

    with open(os.path.join(OUT, ".nojekyll"), "w") as f:
        f.write("")

    print("构建完成 ->", OUT)
    for root, _, files in os.walk(OUT):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            print("  %-46s %6.1f KB" % (os.path.relpath(p, OUT), os.path.getsize(p) / 1024))


if __name__ == "__main__":
    build()
