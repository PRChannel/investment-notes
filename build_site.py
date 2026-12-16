#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 investment-notes 渲染成静态站点（GitHub Pages 用）。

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

PAGES = [
    ("index", "README.md", "概览"),
    ("portfolio", "PORTFOLIO.md", "组合"),
    ("holdings", "HOLDINGS-ANALYSIS.md", "持仓分析"),
    ("market", "MARKET.md", "市场估值"),
    ("decisions", "DECISIONS.md", "决策日志"),
    ("methodology", "METHODOLOGY.md", "方法论"),
]

REPORTS = [
    ("40万资产配置方案_完整版_20261216.html", "all-in-one-20261216.html",
     "40 万资产配置方案", "终版"),
]

# 首页 KPI
KPIS = [
    ("总可投资资金", "¥400,000", "含待转入 ¥200,000"),
    ("已投金额", "¥36,762", "占 9.19%"),
    ("目标权益占比", "69.2%", "沪深300 + A500 + 存量"),
    ("沪深300 PE", "13.16", "近五年分位 72.8%"),
]

CSS = """
:root{
  --paper:#ffffff; --panel:#ffffff; --ink:#14181d; --ink2:#3b444e;
  --sub:#6a737d; --faint:#9aa2ab; --line:#e8e9ec; --line2:#f2f3f5;
  --gold:#9a7b3f; --gold-soft:#faf6ee; --navy:#1c3a5e; --navy-soft:#f3f6fa;
  --up:#b3261e; --down:#1b7a3d;
  --serif:"Songti SC","Source Han Serif SC","Noto Serif CJK SC",Georgia,"Times New Roman",serif;
  --sans:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",sans-serif;
  --maxw:900px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:15.5px/1.85 var(--sans);
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:var(--navy);text-decoration:none;border-bottom:1px solid rgba(28,58,94,.22);transition:border-color .15s,color .15s}
a:hover{border-bottom-color:var(--navy)}

/* ── 顶部 ── */
.topbar{position:sticky;top:0;z-index:40;background:rgba(255,255,255,.94);
  backdrop-filter:saturate(180%) blur(12px);-webkit-backdrop-filter:saturate(180%) blur(12px);
  border-bottom:1px solid var(--line)}
.topbar-in{max-width:1180px;margin:0 auto;padding:0 28px;height:56px;display:flex;align-items:center;gap:30px}
.logo{font:600 15px/1 var(--serif);letter-spacing:.14em;color:var(--ink);border:0;white-space:nowrap}
.logo i{font-style:normal;color:var(--gold)}
.nav{display:flex;gap:6px;flex:1;overflow-x:auto;scrollbar-width:none}
.nav::-webkit-scrollbar{display:none}
.nav a{font-size:13.5px;color:var(--sub);padding:7px 10px;border:0;white-space:nowrap;position:relative;
  transition:color .15s}
.nav a:hover{color:var(--ink)}
.nav a.active{color:var(--ink);font-weight:600}
.nav a.active::after{content:"";position:absolute;left:10px;right:10px;bottom:-1px;height:2px;background:var(--gold)}
.nav a .dot{color:var(--gold);margin-left:5px;font-size:11px}
.topdate{font-size:12px;color:var(--faint);letter-spacing:.04em;white-space:nowrap}

/* ── 封面 ── */
.hero{background:#fff;padding:70px 28px 30px;position:relative}
.hero::before{content:"";position:absolute;left:0;top:0;width:100%;height:2px;
  background:linear-gradient(90deg,var(--navy) 0%,var(--gold) 62%,transparent 100%);opacity:.85}
.hero-in{max-width:var(--maxw);margin:0 auto}
.eyebrow{font-size:11px;letter-spacing:.32em;text-transform:uppercase;color:var(--gold);margin-bottom:20px}
.hero h1{font:400 42px/1.3 var(--serif);margin:0 0 18px;letter-spacing:.03em;color:var(--ink)}
.hero p{margin:0;max-width:660px;color:var(--sub);font-size:15px;line-height:1.85}
.hero .rule{width:44px;height:2px;background:var(--gold);margin:28px 0 0}

/* ── KPI ── */
.kpis{max-width:var(--maxw);margin:0 auto;padding:0 28px}
.kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);background:var(--panel);
  border-top:2px solid var(--ink);border-bottom:1px solid var(--line)}
.kpi{padding:22px 24px 22px 0;border-right:1px solid var(--line2)}
.kpi:not(:first-child){padding-left:24px}
.kpi:last-child{border-right:0;padding-right:0}
.kpi .k-label{font-size:11.5px;letter-spacing:.08em;color:var(--sub);margin-bottom:10px}
.kpi .k-val{font:400 26px/1.2 var(--serif);color:var(--ink);letter-spacing:.01em;
  font-variant-numeric:tabular-nums}
.kpi .k-note{font-size:12px;color:var(--faint);margin-top:7px}

/* ── 正文 ── */
.main{max-width:var(--maxw);margin:0 auto;padding:52px 28px 90px}
.meta{font-size:12.5px;color:var(--sub);letter-spacing:.02em;margin:-6px 0 22px}
h1{font:400 32px/1.4 var(--serif);margin:0 0 20px;letter-spacing:.03em}
h2{font:600 20px/1.5 var(--serif);margin:54px 0 16px;padding-bottom:12px;
  border-bottom:1px solid var(--line);position:relative;letter-spacing:.02em}
h2::before{content:"";position:absolute;left:0;bottom:-1px;width:40px;height:2px;background:var(--gold)}
h3{font:600 16px/1.6 var(--sans);margin:32px 0 10px;letter-spacing:.01em}
h4{font:600 14px/1.6 var(--sans);margin:22px 0 6px;color:var(--ink2)}
p{margin:12px 0}
ul,ol{margin:12px 0;padding-left:24px}
li{margin:6px 0}
li::marker{color:var(--gold)}
hr{border:0;border-top:1px solid var(--line);margin:36px 0}
strong{font-weight:650;color:#0a0d11}
blockquote{margin:22px 0;padding:14px 20px;background:var(--gold-soft);
  border-left:2px solid var(--gold);border-radius:0 2px 2px 0;color:#5a4c2f;font-size:14.5px}
blockquote p{margin:5px 0}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;
  background:var(--line2);padding:2px 6px;border-radius:3px;color:#3d4854}
pre{background:#f7f8fa;color:#2c3640;border:1px solid var(--line);
  padding:16px 18px;border-radius:3px;overflow-x:auto;font-size:13px;line-height:1.75}
pre code{background:none;color:inherit;padding:0}

/* ── 表格 ── */
.tablewrap{overflow-x:auto;margin:22px 0;border:1px solid var(--line);border-radius:2px;background:var(--panel)}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}
th,td{padding:11px 14px;text-align:left;border-bottom:1px solid var(--line2);white-space:nowrap}
thead th{background:#fafbfc;font-weight:600;font-size:12.5px;letter-spacing:.05em;color:var(--ink2);
  border-bottom:1px solid var(--line)}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:var(--navy-soft)}
td:first-child,th:first-child{white-space:normal;min-width:112px;font-weight:600;color:var(--ink)}

/* ── 目录卡片 ── */
.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:0;background:var(--panel);
  border-top:2px solid var(--ink);border-bottom:1px solid var(--line);margin:26px 0}
.card{background:var(--panel);padding:24px 26px 24px 0;display:block;border:0;position:relative;
  transition:background .15s}
.card:nth-child(odd){border-right:1px solid var(--line2)}
.card:nth-child(even){padding-left:26px}
.card:nth-child(-n+4){border-bottom:1px solid var(--line2)}
.card:hover{background:var(--navy-soft);border:0}
.card:hover h3{color:var(--navy)}
.card .c-idx{font:400 12px/1 var(--serif);color:var(--gold);letter-spacing:.14em;margin-bottom:11px}
.card h3{margin:0 0 6px;font:600 16px/1.5 var(--serif);color:var(--ink)}
.card p{margin:0;font-size:13px;color:var(--sub);line-height:1.7}

/* ── 页脚 ── */
.foot{max-width:var(--maxw);margin:0 auto;padding:26px 28px 60px;border-top:1px solid var(--line);
  font-size:12px;color:var(--faint);line-height:1.9}
.foot b{color:var(--sub);font-weight:600}

@media (max-width:900px){
  .hero{padding:46px 20px 24px}
  .hero h1{font-size:29px}
  .kpis{padding:0 16px}
  .kpi-grid{grid-template-columns:repeat(2,1fr)}
  .kpi{padding:18px 14px 18px 0}
  .kpi:not(:first-child){padding-left:14px}
  .kpi:nth-child(2){border-right:0;padding-right:0}
  .kpi:nth-child(1),.kpi:nth-child(2){border-bottom:1px solid var(--line2)}
  .main{padding:36px 18px 64px}
  .cards{grid-template-columns:1fr}
  .card{padding:20px 0!important;border-right:0!important;border-bottom:1px solid var(--line2)}
  .card:last-child{border-bottom:0}
  .topbar-in{padding:0 16px;gap:14px}
  .topdate{display:none}
  h1{font-size:25px}
}
"""


def md_to_html(fname):
    with open(os.path.join(ROOT, fname), encoding="utf-8") as f:
        text = f.read()
    for slug, fn, _ in PAGES:
        text = text.replace("](./%s)" % fn, "](%s.html)" % slug)
    text = text.replace("](./data/)", "](data/snapshot_20261216.json)")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "attr_list", "sane_lists"],
        output_format="html5",
    )
    body = body.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
    return body


def nav_html(active):
    items = []
    for slug, _, label in PAGES:
        cls = ' class="active"' if slug == active else ""
        items.append('<a href="%s.html"%s>%s</a>' % (slug, cls, label))
    for _, out, title, tag in REPORTS:
        items.append('<a href="reports/%s">%s<span class="dot">%s</span></a>'
                     % (out, html.escape(title), html.escape(tag)))
    return "".join(items)


def hero_html():
    kpi = "".join(
        '<div class="kpi"><div class="k-label">%s</div><div class="k-val">%s</div><div class="k-note">%s</div></div>'
        % tuple(html.escape(x) for x in k) for k in KPIS
    )
    return (
        '<section class="hero"><div class="hero-in">'
        '<div class="eyebrow">Investment Notes</div>'
        '<h1>投资笔记</h1>'
        '<p>个人投资组合的持续跟踪记录。所有数据取自中证指数公司、中国债券信息网、交易所定期报告等一手源，'
        '不采信新闻稿与营销稿。</p><div class="rule"></div></div></section>'
        '<div class="kpis"><div class="kpi-grid">%s</div></div>' % kpi
    )


def toc_cards():
    items = [
        ("01", "portfolio.html", "组合总览", "持仓明细、目标配置、执行进度与定投节奏"),
        ("02", "holdings.html", "持仓财报分析", "7 只标的逐个财务分析：营收、利润、ROE、股息与估值"),
        ("03", "market.html", "市场估值", "指数估值分位、利率环境与股债利差"),
        ("04", "decisions.html", "决策日志", "每次决策的依据、数据与事后复盘"),
        ("05", "methodology.html", "方法论与数据源", "官方接口清单、口径陷阱与避坑记录"),
        ("06", "reports/all-in-one-20261216.html", "40 万资产配置方案", "终版完整报告（含交互图表）"),
    ]
    cards = "".join(
        '<a class="card" href="%s"><div class="c-idx">%s</div><h3>%s</h3><p>%s</p></a>'
        % (u, i, html.escape(t), html.escape(d)) for i, u, t, d in items
    )
    return '<h2>目录</h2><div class="cards">%s</div>' % cards


def page(slug, title, body, with_hero=False, with_toc=False):
    hero = hero_html() if with_hero else ""
    if with_toc:
        body = body + toc_cards()
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · 投资笔记</title>
<meta name="description" content="个人投资组合跟踪：持仓财报分析、指数估值分位、决策日志与数据方法论">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="topbar"><div class="topbar-in">
<a class="logo" href="index.html">投资<i>·</i>笔记</a>
<nav class="nav">{nav}</nav>
<span class="topdate">更新于 {date}</span>
</div></header>
{hero}
<main class="main">{body}</main>
<footer class="foot">
<b>数据来源</b>　中证指数公司 · 中国债券信息网 · 深交所 / 上交所 · 天天基金 · 腾讯行情<br>
<b>说明</b>　本站为个人投资记录，基于公开数据与量化分析，仅供参考，不构成投资建议。市场有风险，投资需谨慎。
</footer>
</body>
</html>
""".format(title=html.escape(title), nav=nav_html(slug), date=date.today().isoformat(),
           hero=hero, body=body)


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    os.makedirs(os.path.join(OUT, "reports"))
    os.makedirs(os.path.join(OUT, "data"))

    with open(os.path.join(OUT, "assets", "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)

    for slug, fname, label in PAGES:
        body = md_to_html(fname)
        if slug == "index":
            # 首页：去掉重复标题、引言段落与旧目录表（改用卡片），去掉与 KPI 重复的"当前状态"
            body = re.sub(r"<h1>.*?</h1>", "", body, count=1, flags=re.S)
            body = re.sub(r"<h2>目录</h2>.*?</table></div>", "", body, flags=re.S)
            body = re.sub(r"<p>个人投资组合的持续跟踪记录。.*?</p>", "", body, count=1, flags=re.S)
            body = re.sub(r"<h2>当前状态</h2>.*?</ul>", "", body, flags=re.S)
            body = re.sub(r"^\s*<hr\s*/?>\s*", "", body)
            body = re.sub(r"(<blockquote>.*?</blockquote>)", r"\1", body, flags=re.S)
            html_out = page(slug, label, toc_cards() + body, with_hero=True)
        else:
            html_out = page(slug, label, body)
        with open(os.path.join(OUT, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(html_out)

    for src, dst, title, tag in REPORTS:
        s = os.path.join(WORKSPACE, src)
        if not os.path.exists(s):
            print("  ! 缺少报告:", src)
            continue
        with open(s, encoding="utf-8") as f:
            raw = f.read()
        backbar = (
            '<div style="position:sticky;top:0;z-index:99;background:rgba(250,249,246,.94);'
            'backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);'
            'border-bottom:1px solid #e6e3dc;padding:0 20px;height:44px;display:flex;'
            'align-items:center;gap:14px;font:13px/1 -apple-system,\'PingFang SC\',sans-serif">'
            '<a href="../index.html" style="color:#1d3a5f;text-decoration:none;font-weight:600">'
            '← 返回投资笔记</a>'
            '<span style="color:#98a1ab">|</span>'
            '<span style="color:#3a434d">%s</span>'
            '<span style="margin-left:auto;font-size:11px;color:#9a7b3f;'
            'background:#f3ecdd;padding:2px 9px;border-radius:20px">%s</span></div>'
            % (html.escape(title), html.escape(tag))
        )
        raw = re.sub(r"(<body[^>]*>)", r"\1" + backbar, raw, count=1)
        with open(os.path.join(OUT, "reports", dst), "w", encoding="utf-8") as f:
            f.write(raw)

    srcdir = os.path.join(ROOT, "data")
    for fn in os.listdir(srcdir):
        shutil.copyfile(os.path.join(srcdir, fn), os.path.join(OUT, "data", fn))

    with open(os.path.join(OUT, ".nojekyll"), "w") as f:
        f.write("")

    print("构建完成 ->", OUT)
    for root, _, files in os.walk(OUT):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            print("  %-42s %6.1f KB" % (os.path.relpath(p, OUT), os.path.getsize(p) / 1024))


if __name__ == "__main__":
    build()
