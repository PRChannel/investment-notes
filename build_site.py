#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 investment-notes 渲染成博客站点（GitHub Pages 用）。

用法: python3 build_site.py
产物: docs/
"""
import os
import re
import json
import shutil
import html
from datetime import date

import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, "docs")

SITE_NAME = "杨小乐投资笔记"
SITE_DESC = "一个普通投资者的长期记录。数据只取官方一手源，决策写下来，事后复盘。"
SITE_URL = "https://touzi.net487.com"
AUTHOR = "杨小乐"
TODAY = date.today().isoformat()


def seo_desc(summ, limit=140):
    """meta description 控制在搜索结果可显示的长度内。"""
    s = summ.strip()
    if len(s) <= limit:
        return s
    cut = s[:limit]
    for sep in ("。", "；", "，"):
        i = cut.rfind(sep)
        if i >= limit * 0.6:
            return cut[:i + 1]
    return cut + "…"


def jsonld_website():
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": SITE_URL + "/",
        "description": SITE_DESC,
        "inLanguage": "zh-CN",
        "publisher": {"@type": "Person", "name": AUTHOR},
    }, ensure_ascii=False)


def jsonld_article(title, desc, dt, cat, path):
    return json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": title,
                "description": desc,
                "datePublished": dt,
                "dateModified": dt,
                "inLanguage": "zh-CN",
                "articleSection": cat,
                "author": {"@type": "Person", "name": AUTHOR},
                "publisher": {"@type": "Person", "name": AUTHOR},
                "mainEntityOfPage": {"@type": "WebPage", "@id": SITE_URL + "/" + path},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "首页",
                     "item": SITE_URL + "/"},
                    {"@type": "ListItem", "position": 2, "name": cat,
                     "item": SITE_URL + "/archive.html"},
                    {"@type": "ListItem", "position": 3, "name": title,
                     "item": SITE_URL + "/" + path},
                ],
            },
        ],
    }, ensure_ascii=False)


def jsonld_about():
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "url": SITE_URL + "/about.html",
        "mainEntity": {
            "@type": "Person",
            "name": AUTHOR,
            "description": SITE_DESC,
            "knowsAbout": ["资产配置", "指数基金定投", "估值分析", "投资复盘"],
        },
    }, ensure_ascii=False)

# 博文：(slug, 源, 标题, 分类, 日期, 摘要, 是否置顶)
# 同一次分析的完整记录合并为一篇，不拆成多篇
POSTS = [
    ("global-index", "GLOBAL-INDEX.md", "2026年12月：全球宽基哪些有价值，且能在同花顺买到",
     "估值分析", "2026-12-18",
     "按「估值贵不贵、价格位置高不高、同花顺能不能真买到」三道闸门过一遍全球宽基。结论是只有港股一类三项全过线：恒生科技十年价格分位 2.6%、场内溢价 −0.56%、开放申购；恒生指数官方市盈率 12.82 倍处近 12 个月最低、十年分位 27.3%。美股全部排除——标普 500 十年分位 92.6%，同花顺代销的 8 只美指基金场内溢价 10.34%～40.90%，场外 5 只暂停申购、1 只单日限额 5 元，513100 最近一次恢复申购只维持了 22 天。日经 225 三只 ETF 全部开放、费率最低（0.20%+0.05%），但十年分位 87%～90%，且日本央行 12 月 18 日年内第三次加息至 1.5%。A 股宽基里只有中证 1000（十年分位 37.2%）和中证 A500 位置偏低；中证红利市盈率 9.04 倍最低但十年分位 89.3%，是估值便宜而价格已涨的典型陷阱。标普官方市盈率拿不到（官网拒绝境外 IP、耶鲁 Shiller 数据只到 2023 年 9 月、三个第三方口径互相冲突），美股部分只用价格分位。文末附全部官方数据网址与已知局限。",
     False),
    ("classic-books", "CLASSIC-BOOKS.md", "十本交易书的核心干货：读盘、时机、系统、心态",
     "方法论", "2026-12-18",
     "按「读盘 → 时机 → 系统 → 心态」四层拆十本经典：威科夫三大定律与吸筹派发结构、《量价分析》的努力与结果、《日本蜡烛图技术》的形态必须与西方工具合用、《股市趋势技术分析》的头肩底突破必须放量、《股票大作手回忆录》的关键点与最小阻力线、《专业投机原理》的 123 与 2B 法则、《笑傲股市》的 CAN SLIM 与杯柄形态、《海龟交易法则》的 N 值定仓与四层头寸上限、《以交易为生》的三重滤网与 2%/6% 法则、《交易心理分析》的五大基本事实。跳层使用是亏损的主要来源——只有读盘没有系统，等于有信号没仓位管理。十本书里重复最多的三件事：不在亏损仓位加码、止损在进场前定好、等待比频繁交易更重要。",
     False),
    ("value-scan", "VALUESCAN", "2026年12月：全市场扫描，盈利质量好、估值合理、股价没涨的 14 只",
     "选股扫描", "2026-12-18",
     "从全市场 5582 只 A 股出发，按盈利质量、估值合理、股价没涨三条线索逐层筛选，最终 14 只通过。ROE 三年均 ≥10%、扣非占比 ≥80%、经营现金流/净利 ≥0.8、毛利率与净利率在三级行业前 40%，个股 PE 与 PB 均不超过行业中位 1.2 倍，再用 TTM 重算要求 ≤25 倍，近一年涨幅 ≤+15%、距一年高点回撤 ≥15%。最便宜的铝业三只被剔除：TTM PE 只有 5.3～6.8 倍，但净利率是前三年均值的 1.6～2.4 倍，而沪铝主力近一年跌 12%、处一年区间 6% 分位——铝价在低位而利润率翻倍，是周期高点兑现的利润。行情软件的 PE 等于现价除以 2025 年报 EPS，对暴跌股失真，宁德时代快照 12.8 倍、TTM 只有 10.9 倍。14 只逐只用 F10 复核毛利率、每股净资产、每股经营现金流，三项全部一致。文末附完整漏斗、剔除说明与已知局限。",
     False),
    ("bank-stocks", "BANK-STOCKS.md", "2026年12月：银行股看着都一样？41家上市银行全量数据对比",
     "行业分析", "2026-12-17",
     "「银行股都差不多」是统计假象。四类银行的中位数确实接近（净息差 1.29%～1.58%），但组内差异是组间差异的 2～3 倍——农商行净息差极差 1.31pp（紫金 1.11% 到常熟 2.42%），是国有大行 0.36pp 的 3.6 倍。最硬的证据是江苏：GDP 5.2%，省内 9 家上市银行质量从 0 分到 8 分。拨备覆盖率是最直接的估值锚：≥350% 的 10 家 PB 中位 0.84、利润增速 +8.1%；<200% 的 9 家 PB 0.42、利润增速 −4.7%，3 家已击穿 150% 监管底线。地方银行的投资逻辑是净息差、不良率、拨备、区域四个维度同时过线，41 家里只有 4 家满足，而它们 PB 已 0.65～0.93——市场定价过了。上海银行是最佳反例：上海 GDP 5.5% 全国第二，但房地产敞口集中爆发，不良率一年从 1.18% 跳到 1.99%，Q3 单季净利 −92.77%。文末附逐家可核的 F10 网址与带网址条截图。",
     False),
    ("rmw-603000", "RMW-603000.md", "人民网（603000）：盯了很久，现在该买还是该等",
     "个股分析", "2026-12-17",
     "结论是观望。现价 15.61 卡在 13.85→16.67 波段的 0.382 回撤位，量能萎缩到 20 日均量的一半，Q3 单季扣非利润同比 −66.05%，利润表里投资收益 3,909 万相当于归母净利 3,945 万的 99.1%，主业几乎被投资收益盖过。「融券余额近一年 71% 分位」看着吓人，但 1,422 万只占流通市值 0.083%；真正该警惕的是融资余额一年内从 8.25 亿腰斩到 4.40 亿。估值 PE 78.52 自身分位低（近 5 年 35.3%）但绝对值不低——是上证综指的 5–6 倍，隐含年化收益率仅 1.27%。文末附全部数据来源链接与截图存证，并给出条件化的买卖点框架。",
     False),
    ("broad-index-valuation", "BROAD-INDEX-VALUATION.md", "2026年12月统计：哪些宽基在低位，哪些是假便宜",
     "估值分析", "2026-12-16",
     "2026 年 12 月截面统计（估值基准日 12-15、点位 12-16 收盘）：把 14 个主要宽基的 PE 和 PB 近 10 年分位并排看，两端同时便宜的只有四个——创业板指、中证1000、中证A500，加上跨市场的恒生科技。剩下的是三类陷阱：上证50 的 PE 11.86 倍最低但分位 89.14%（盈利增速预期只有 1.5%）；科创50 的 PE 从 99.95 倍掉到 43.92 倍是 12 月中旬调样纳新股造成的统计跳变，PB 分位 90.85% 才是真实位置；纳指100 分位 0.28% 但风险溢价仅 2.49%。文末脚注解释了 PE 与 PB 的两种算法差异，以及为什么必须两根柱子都低才算真便宜。所有结论仅对应该时点，估值位置随行情逐日变化。",
     False),
    ("investment-record", "MERGED", "投资计划第一天",
     "投资记录", "2026-12-16",
     "账户分成两个口袋：计划仓 ¥96,802 由这套方案管理，兴趣仓 ¥99,696 是个股，不算权益、不参与定投。计划仓权益 43.9%，低于 60% 目标，缺口 ¥38,867，所以每月定投全部买权益指数。文章开头是可直接照做的执行清单：两个口袋怎么分、每月怎么投、什么情况下改。",
     True),
    ("stock-decisions", "STOCK-DECISIONS.md", "六只个股的买入理由，和我犯的错",
     "复盘", "2026-12-16",
     "把每笔买入当时的理由原话记下来，再拿数据核对一遍，每只都配了当时的行情截图。国电电力的月K趋势判断是六笔里唯一站得住的，但它占个股 39.1%，同期净利掉了 41.5%——理由成立不等于仓位正确。山东高速的 RSI 37 其实不算低，中国核电买的是「我上次卖错了」，中信证券的分位确实低但低的原因是盈利在顶部。六条理由里没有一条提到估值或盈利，也没有一条写了什么情况下该卖。最后一节给了下一笔用的四道闸门：盈利质量、估值、股票性质、退出条件，按顺序过，任何一道不达标就淘汰。",
     False),
    ("trading-rules", "TRADING-RULES.md", "买点、卖点与通道终结",
     "方法论", "2026-12-16",
     "把五本书里的买卖点读成一张图：买点只做两类右侧（放量突破枢轴、缩量回踩支撑），卖点分三层（无条件止损、预警减仓、确认清仓），上升通道的终结用 123 法则看结构、用《量价分析》的努力与结果看真假。配 6 张示意图和一张速查卡，末尾写明搬到 A 股要修正的三处：7%–8% 止损偏紧、涨跌停会让缩量含义反转、成交量数据本身也可能失真。",
     False),
    ("signal-scan", "SIGNAL-SCAN.md", "101 只低 PE 标的里，有买点信号的有 20 只",
     "方法论", "2026-12-16",
     "拿四道闸门扫描出的 101 只低 PE 标的，用上一篇的方法论逐只找买点信号。93 只有数据，20 只近 5 日出现信号（回踩 15、突破 9、弹簧 1），30 只带终结预警。最刺眼的是无量突破 23 次、有效突破只有 9 次。但沪深300 距 60 日高点 −12.8%、均线空头排列，第一道闸门就没过，所以一个都不该现在买。待观察标的：物产环能 603071——两次放量突破、零预警、突破后三日站稳。文末附 101 只完整名单。",
     False),
]

# 合并进同一篇文章的各部分：(源文件, 大节标题, 需要剔除的小节编号——与报告正文重复的)
# PORTFOLIO.md 的内容已完整写入报告正文，不合并，避免整节重复。
# DECISIONS.md 是按版本组织的决策留档，与"一次完整输出"冲突，不并入正文。
MERGE_PARTS = [
    ("HOLDINGS-ANALYSIS.md", "持仓财报分析", []),
    ("MARKET.md", "市场估值快照", []),
    ("METHODOLOGY.md", "方法论与数据源", []),
]

REPORT_SRC = "40万资产配置方案_完整版_20261216.html"
VALUESCAN_SRC = "value_scan_20261218.html"

# 自定义域名（GitHub Pages 靠 docs/CNAME 识别，丢失后域名即失效）
CUSTOM_DOMAIN = "touzi.net487.com"

# 内嵌报告的样式覆盖：去掉卡片/色块/胶囊/进度条，改为纯排版。
# 必须放在报告自带样式之后，等权重下后写的生效。
RB_OVERRIDE = """
.rb .card,.rb .tldr,.rb .warn,.rb .bad,.rb .good,.rb .info,.rb .step{
  background:none!important;border-radius:0!important;box-shadow:none!important}
.rb .card{border:0!important;padding:0;margin:28px 0}
.rb .tldr{border:0!important;border-top:1px solid var(--line)!important;
  border-bottom:1px solid var(--line)!important;padding:18px 0!important;margin:28px 0!important;
  font-size:16.5px;line-height:1.85;color:var(--ink)}
.rb .tldr h3{font-size:13px!important;font-weight:600;letter-spacing:.1em;
  color:var(--faint);margin:0 0 10px!important}
.rb .warn,.rb .bad,.rb .good,.rb .info{border:0!important;border-left:2px solid var(--line)!important;
  padding:0 0 0 16px!important;margin:22px 0!important;color:var(--ink2);font-size:15px;line-height:1.85}
.rb .step{border:0!important;padding:0!important;margin:26px 0!important}
.rb .step .hd{font-size:16px;font-weight:600;margin-bottom:6px}
.rb .tag{background:none!important;border-radius:0!important;padding:0!important;
  font-size:13.5px;font-weight:600;letter-spacing:.04em;color:var(--ink)}
.rb .kpi{gap:0;margin:28px 0;border-top:1px solid var(--line)}
.rb .kpi>div{border:0!important;border-radius:0!important;padding:16px 20px 14px 0!important}
.rb .kpi .v{font-size:22px;font-weight:600;letter-spacing:-.01em}
.rb .two{gap:36px}
.rb .three{gap:30px}
.rb .three>.card{border-top:1px solid var(--line)!important;padding-top:14px!important}
.rb .bar{height:2px;background:var(--line);border-radius:0;margin-top:10px}
.rb .bar>i{background:var(--ink2)!important}
.rb th{background:none!important;border-bottom:1px solid var(--ink2)!important;
  color:var(--sub);font-weight:600}
.rb td{border-bottom:1px solid var(--line2);white-space:normal}
.rb td.num{white-space:nowrap}
.rb h3{color:var(--ink)!important;padding-left:0!important;border-left:0!important}
/* 表格内容左对齐：RB_OVERRIDE 排在报告自带样式之后，同权重下靠后生效 */
.rb th,.rb td,.rb td:first-child,.rb th:first-child{text-align:left!important}
/* 表格交给 .tablewrap 横向滚动，自身不再加外边距 */
.rb .tablewrap{margin:14px 0;max-width:100%}
.rb .tablewrap>table{margin:0}
/* 窄屏覆盖必须写在这里：报告内联 <style> 位于外链 style.css 之后，
   等权重下外链的 @media 规则会被报告自带规则盖掉 */
@media (max-width:760px){
  .rb table{font-size:12.5px}
  .rb th,.rb td{padding:7px 8px}
  .rb .tablewrap{margin:12px 0}
  .rb .ck-prog{flex-wrap:wrap;row-gap:8px}
  .rb .ck-bar{flex:1 1 120px}
  .rb .kpi .v{font-size:20px}
  .rb .fig svg{max-width:100%}
}
"""

CSS = """
:root{
  --ink:#1f2329; --ink2:#4a515a; --sub:#6b7280; --faint:#9aa1ab;
  --line:#ebedf0; --line2:#f3f4f6; --accent:#2563a8; --accent-soft:#f2f6fb;
  --up:#c0392b; --down:#1e8449;
  --maxw:800px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:#fff;color:var(--ink);
  /* clip 不创建滚动容器，吸顶导航与右侧目录的 sticky 不受影响 */
  overflow-x:clip;max-width:100%;
  font:16px/1.8 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",sans-serif;
  -webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}

/* ── 页头 ── */
.site-head{border-bottom:1px solid var(--line);background:#fff;position:sticky;top:0;z-index:30}
.site-head-in{max-width:1040px;margin:0 auto;padding:0 24px;height:60px;
  display:flex;align-items:center;gap:32px}
.site-name{font-size:18px;font-weight:700;color:var(--ink);letter-spacing:.02em;white-space:nowrap}
.site-name:hover{text-decoration:none}
.menu{display:flex;gap:24px;margin-left:auto;font-size:15px}
.menu a{color:var(--ink2);padding:4px 0;border-bottom:2px solid transparent}
.menu a:hover{color:var(--ink);text-decoration:none}
.menu a.on{color:var(--ink);font-weight:600;border-bottom-color:var(--accent)}

/* ── 布局 ── */
.wrap{max-width:var(--maxw);margin:0 auto;padding:48px 24px 80px}
.wrap.wide{max-width:1040px}

/* ── 首页 ── */
.intro{margin-bottom:44px}
.tools{margin-bottom:40px}
.tools .post-item{border-bottom:1px solid var(--line)}
.tools .post-item:last-child{border-bottom:0}
.intro h1{font-size:28px;font-weight:700;margin:0 0 12px;letter-spacing:.01em}
.intro p{margin:0;color:var(--sub);font-size:15.5px;line-height:1.8}
.sec-title{font-size:13px;font-weight:600;color:var(--faint);letter-spacing:.1em;
  margin:0 0 14px;padding-bottom:10px;border-bottom:1px solid var(--line)}
.post-list{list-style:none;margin:0;padding:0}
.post-item{padding:22px 0;border-bottom:1px solid var(--line2)}
.post-item:last-child{border-bottom:0}
.post-top{display:flex;align-items:center;gap:10px;font-size:13px;color:var(--faint);margin-bottom:8px}
.post-cat{color:var(--sub)}
.post-pin{color:var(--sub)}
.post-item h2{font-size:19px;font-weight:600;margin:0 0 8px;line-height:1.5}
.post-item h2 a{color:var(--ink)}
.post-item h2 a:hover{color:var(--accent);text-decoration:none}
.post-item p{margin:0;color:var(--ink2);font-size:14.5px;line-height:1.75}

/* ── 文章页 ── */
.crumb{font-size:13.5px;color:var(--faint);margin-bottom:26px}
.crumb a{color:var(--sub)}
.crumb span{margin:0 6px}
.post-head{margin-bottom:34px;padding-bottom:22px;border-bottom:1px solid var(--line)}
.post-head h1{font-size:28px;font-weight:700;line-height:1.45;margin:0 0 14px;letter-spacing:.01em}
.post-meta{font-size:13.5px;color:var(--faint);display:flex;gap:12px;align-items:center}
.post-body{font-size:16px;line-height:1.9}
.post-body h2{font-size:20px;font-weight:700;margin:44px 0 14px;line-height:1.5}
.post-body h3{font-size:17px;font-weight:600;margin:32px 0 10px}
.post-body h4{font-size:15.5px;font-weight:600;margin:24px 0 6px;color:var(--ink2)}
.post-body p{margin:14px 0}
.post-body ul,.post-body ol{margin:14px 0;padding-left:24px}
.post-body li{margin:7px 0}
.post-body hr{border:0;border-top:1px solid var(--line);margin:34px 0}
.post-body strong{font-weight:600;color:#111}
.post-body blockquote{margin:22px 0;padding:0 0 0 18px;
  border-left:2px solid var(--line);color:var(--ink2);font-size:15px}
.post-body blockquote p{margin:5px 0}
.post-body code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13.5px;
  background:var(--line2);padding:2px 6px;border-radius:3px;color:#374151}
.post-body pre{background:#fafbfc;border:0;border-radius:0;
  padding:14px 16px;overflow-x:auto;font-size:13.5px;line-height:1.7}
.post-body pre code{background:none;padding:0}
.post-body .tablewrap{overflow-x:auto;margin:20px 0;max-width:100%;
  -webkit-overflow-scrolling:touch;overscroll-behavior-x:contain}
/* 换行优先、滚动兜底：单元格默认换行；只有单列内容确实窄到没法读时，
   表格最小宽度才会超出容器，此时才出现横向滚动条 */
.post-body .tablewrap>table{margin:0}
/* 仅当换行后仍超宽（JS 判定溢出）才加右缘渐隐，提示还有内容；滚到头自动取消 */
.post-body .tablewrap.is-scroll{
  -webkit-mask-image:linear-gradient(to right,#000 calc(100% - 32px),transparent);
  mask-image:linear-gradient(to right,#000 calc(100% - 32px),transparent)}
.post-body table{border-collapse:collapse;width:100%;font-size:14px;table-layout:auto}
/* 桌面端：单元格允许换行，表格不超宽、不出横向滚动条。
   overflow-wrap:anywhere 而非 break-word —— 后者不参与最小宽度计算，
   超长 URL 仍会把表格撑宽；anywhere 会让最小宽度也按可断点算 */
.post-body th,.post-body td{padding:9px 10px;text-align:left;border-bottom:1px solid var(--line2);
  white-space:normal;overflow-wrap:anywhere;word-break:normal;vertical-align:top}
.post-body table{font-size:13.5px}
.post-body thead th{border-bottom:1px solid var(--ink2);font-weight:600;color:var(--sub);font-size:13px}
.post-body td:first-child,.post-body th:first-child{min-width:92px}
/* ── 待观察标记：表格里高亮整行，靠左侧竖线与加粗区分，不用红绿 ── */
.post-body tr.is-watch>td{background:#f4f7fb}
.post-body tr.is-watch>td:first-child{box-shadow:inset 3px 0 0 var(--accent)}
.post-body .watch-tag{display:inline-block;font-size:12px;font-weight:600;
  color:var(--accent);border:1px solid var(--accent);border-radius:3px;
  padding:0 5px;line-height:1.6;margin-left:4px;white-space:nowrap}
/* ── 宽表：列数多到换行会把数字拆断（如「11.71」拆成两行），此时不换行、走横向滚动 ── */
.post-body .tablewrap.wide{overflow-x:auto}
.post-body .tablewrap.wide table{font-size:12.5px;width:auto;min-width:100%}
.post-body .tablewrap.wide th,.post-body .tablewrap.wide td{
  white-space:nowrap;padding:7px 9px}
.post-body .tablewrap.wide td:first-child,.post-body .tablewrap.wide th:first-child{min-width:0}
/* ── 个股复盘：截图与读数并排 ── */
.post-body .shot{display:grid;grid-template-columns:236px minmax(0,1fr);gap:28px;
  align-items:start;margin:24px 0 28px}
.post-body .shot-pic{display:block;border:1px solid var(--line);border-radius:12px;
  overflow:hidden;background:#fff;line-height:0;box-shadow:0 1px 4px rgba(0,0,0,.05)}
.post-body .shot-pic{cursor:zoom-in}
.post-body .shot-pic:hover{border-color:var(--faint)}
.post-body .shot-pic img{width:100%;height:auto;display:block}
.post-body .shot-wide img{cursor:zoom-in}
/* ── 图片灯箱：当前页放大 + 遮罩，不新开页面 ── */
.lb{position:fixed;inset:0;z-index:9999;display:none;align-items:center;justify-content:center;
  background:rgba(15,18,22,.86);padding:28px;cursor:zoom-out;
  -webkit-tap-highlight-color:transparent}
.lb.on{display:flex}
.lb img{max-width:100%;max-height:100%;width:auto;height:auto;display:block;
  border-radius:6px;background:#fff;box-shadow:0 14px 56px rgba(0,0,0,.45)}
.lb-x{position:absolute;top:14px;right:16px;width:38px;height:38px;padding:0;
  border:1px solid rgba(255,255,255,.3);border-radius:50%;background:rgba(255,255,255,.1);
  color:#fff;font-size:22px;line-height:1;cursor:pointer}
.lb-x:hover{background:rgba(255,255,255,.2)}
.post-body .shot-t{font-size:14.5px;font-weight:600;color:var(--ink);margin:2px 0 12px}
.post-body .shot-note{font-size:14.5px;line-height:1.85;color:var(--ink2);min-width:0}
.post-body .shot-note ul{margin:0;padding-left:20px}
.post-body .shot-note li{margin:6px 0}
.post-body .shot-note b{color:var(--ink);font-weight:600}
.post-body .shot-hint{font-size:12.5px;color:var(--faint);margin:12px 0 0}
.post-body .shot-wide{margin:28px 0}
.post-body .shot-wide img{width:100%;height:auto;display:block;
  border:1px solid var(--line);border-radius:8px}
.post-body .shot-cap{font-size:13px;color:var(--sub);margin:10px 0 0;line-height:1.7}
/* ── 示意图：纯线条，宽度跟随正文，不加边框与底色（保持全站无卡片风格） ── */
.post-body figure.fig{margin:30px 0;padding:0}
.post-body figure.fig svg{display:block;width:100%;max-width:680px;height:auto;
  margin:0 auto;overflow:visible}
.post-body figure.fig figcaption{margin:14px 0 0;padding-top:10px;
  border-top:1px solid var(--line);font-size:13px;line-height:1.75;color:var(--sub)}
.post-body figure.fig figcaption b{color:var(--ink2);font-weight:600}
@media (max-width:760px){
  .post-body figure.fig{margin:24px 0}
  .post-body figure.fig figcaption{font-size:12.5px}
}
/* ── 速查卡迷你图示：嵌在表格单元格里，尺寸固定，不参与列宽分配 ── */
.post-body svg.mini{display:block;width:132px;height:68px;overflow:visible;
  margin:0;flex:none}
.post-body td:has(>svg.mini){padding:6px 8px;vertical-align:middle}
.post-body th:has(>svg.mini){padding:9px 8px}
/* 图示列不换行、不被压缩：SVG 自身有固定宽高，避免撑破表格 */
.post-body table:has(svg.mini){table-layout:auto}
@media (max-width:760px){
  .post-body svg.mini{width:104px;height:54px}
  .post-body td:has(>svg.mini){padding:5px 6px}
}
/* ── 注释：正文上标数字 ↔ 文末注释列表（学术论文式） ── */
.post-body sup.fn-ref{font-size:12px;line-height:1;vertical-align:super;margin:0 1px;
  scroll-margin-top:120px}
/* 跳转到位后短暂高亮，避免看不出落点 */
.post-body sup.fn-ref:target a{background:#fff3bf;border-radius:3px}
.post-body sup.fn-ref a{color:var(--accent);text-decoration:none;padding:0 2px;font-weight:600}
.post-body sup.fn-ref a:hover{text-decoration:underline}
.post-body .fn-list{margin:16px 0 0;padding:0;border-top:1px solid var(--line)}
/* 脚注条目：整条一个容器，内部段落统一字号与行距 */
.post-body .fn-list .fn-item{margin:0;padding:14px 0 0;scroll-margin-top:88px}
.post-body .fn-list .fn-item:target{background:#fffbea;
  box-shadow:-8px 0 0 #fffbea,8px 0 0 #fffbea}
/* 脚注内所有文字统一 13.5px / 1.75，避免段落与表格字号不一 */
.post-body .fn-list .fn-item p{margin:0;padding:8px 0 0;font-size:13.5px;
  line-height:1.75;color:var(--ink2);text-indent:0}
.post-body .fn-list .fn-item p.fn-head{padding-top:0}
/* 悬挂缩进：编号顶格，正文换行后对齐 */
.post-body .fn-list .fn-item p.fn-head{padding-left:1.7em;text-indent:-1.7em}
/* 旧结构兼容：单段脚注直接用 <p id="fnN"> */
.post-body .fn-list p{margin:0;padding:10px 0 0 1.7em;text-indent:-1.7em;
  font-size:13.5px;line-height:1.75;color:var(--ink2);scroll-margin-top:88px}
.post-body .fn-list p:target{background:#fffbea;box-shadow:-8px 0 0 #fffbea,8px 0 0 #fffbea}
.post-body .fn-n{color:var(--accent);font-weight:600;margin-right:1px}
.post-body .fn-list b{color:var(--ink);font-weight:600}
.post-body .fn-back{color:var(--faint);text-decoration:none;margin-left:4px;font-size:12px}
.post-body .fn-back:hover{color:var(--accent)}
/* 脚注里的表格：占满脚注宽度，字号与脚注正文一致 */
.post-body .fn-list table.fn-t{width:100%;min-width:0;margin:12px 0 14px;
  font-size:13.5px;line-height:1.6;text-indent:0;border-collapse:collapse;table-layout:auto}
.post-body .fn-list table.fn-t th,.post-body .fn-list table.fn-t td{
  padding:8px 10px;border-bottom:1px solid var(--line2);white-space:nowrap;
  text-align:left;min-width:0}
.post-body .fn-list table.fn-t th:first-child,.post-body .fn-list table.fn-t td:first-child{
  padding-left:0}
.post-body .fn-list table.fn-t th:last-child,.post-body .fn-list table.fn-t td:last-child{
  padding-right:0;text-align:right}
.post-body .fn-list table.fn-t th{color:var(--sub);font-weight:600;font-size:13.5px;
  border-bottom:1px solid var(--ink2)}
.post-body .fn-list table.fn-t td:first-child,.post-body .fn-list table.fn-t th:first-child{min-width:0}
/* 窄屏：脚注表格允许换行，不横向滚动 */
@media (max-width:760px){
  .post-body .fn-list table.fn-t{font-size:12.5px}
  .post-body .fn-list table.fn-t th,.post-body .fn-list table.fn-t td{
    padding:7px 6px;white-space:normal;overflow-wrap:anywhere}
  .post-body .fn-list table.fn-t th{font-size:12.5px}
}
/* 脚注内的角标引用（脚注之间互引） */
.post-body .fn-list sup.fn-ref a{font-size:12px}
/* 截图上方的来源网址条：可点击，跳原始网页 */
.post-body .shot-src{display:flex;align-items:baseline;gap:8px;margin:26px 0 8px;
  font-size:13px;line-height:1.6;flex-wrap:wrap}
.post-body .shot-src .tag{flex:none;font-size:11.5px;font-weight:600;color:#fff;
  background:var(--ink2);border-radius:3px;padding:1px 6px;letter-spacing:.02em}
.post-body .shot-src .tag.official{background:var(--accent)}
.post-body .shot-src a{color:var(--accent);word-break:break-all;font-size:13px}
.post-body .shot-src a:hover{text-decoration:underline}
.post-body .shot-src .when{color:var(--faint);font-size:12.5px;flex:none}
@media (max-width:760px){
  .post-body .shot-src{margin:20px 0 6px;font-size:12.5px}
  .post-body .shot-src a{font-size:12px}
}
.post-body tbody tr:hover{background:#fcfcfd}
/* 大节：合并进来的各部分 */
.post-body h2.part{margin:72px 0 26px;padding:14px 0 0;border-top:2px solid var(--ink);
  border-bottom:0;font-size:22px;font-weight:700;letter-spacing:.02em}
.post-body h2.part:first-child{margin-top:0}
.post-body h3{font-size:17.5px;font-weight:600;margin:36px 0 10px}
/* 锚点跳转留白：吸顶导航 60px + 呼吸空间，标题不被遮挡 */
.post-body h2,.post-body h3,.rb h2,.rb h3{scroll-margin-top:88px}
html{scroll-behavior:smooth;scroll-padding-top:88px}

/* 文章目录：右侧悬浮固定 */
.post-wrap{max-width:1080px}
.post-grid{display:grid;grid-template-columns:minmax(0,1fr) 216px;gap:48px;align-items:start}
.post-grid>*{min-width:0}
/* 正文列自己消化溢出，避免宽表格把整页撑宽导致目录被横向划走。
   用 clip 而非 hidden：不创建滚动容器，锚点跳转与 sticky 不受影响 */
.post-main{min-width:0;max-width:100%;overflow-x:clip}
.side-toc{position:sticky;top:92px;max-height:calc(100vh - 132px);overflow-y:auto;
  padding-left:18px;border-left:1px solid var(--line);
  scrollbar-width:thin;scrollbar-color:var(--line) transparent}
.side-toc::-webkit-scrollbar{width:4px}
.side-toc::-webkit-scrollbar-thumb{background:var(--line);border-radius:2px}
.side-toc .toc-title{font-size:12.5px;font-weight:600;color:var(--faint);letter-spacing:.1em;
  margin-bottom:12px}
.side-toc ul{list-style:none;margin:0;padding:0}
.side-toc li{margin:0}
.side-toc a{display:block;padding:6px 0;font-size:13.5px;line-height:1.55;color:var(--sub);
  border:0;transition:color .15s}
.side-toc a:hover{color:var(--ink);text-decoration:none}
.side-toc a.on{color:var(--ink);font-weight:600}
.side-toc a.on::before{content:"";position:absolute;left:-18px;width:2px;height:17px;
  margin-top:2px;background:var(--ink)}
.side-toc li{position:relative}
/* 窄屏：目录回到正文顶部，可折叠 */
.toc-m{display:none;margin:0 0 34px;padding-bottom:16px;border-bottom:1px solid var(--line)}
.toc-m summary{font-size:13px;font-weight:600;color:var(--faint);letter-spacing:.1em;
  cursor:pointer;list-style:none;padding:2px 0}
.toc-m summary::-webkit-details-marker{display:none}
.toc-m summary::after{content:"+";float:right;color:var(--faint);font-weight:400}
.toc-m[open] summary::after{content:"−"}
.toc-m ul{list-style:none;margin:12px 0 0;padding:0;max-height:52vh;overflow-y:auto}
.toc-m a{display:block;padding:5px 0;font-size:14.5px;color:var(--ink2);border:0}
.toc-m a:hover{color:var(--accent)}
/* 窄屏下目录吸顶：滚动时不划走，随时可展开跳转 */
@media (max-width:1080px){
  .toc-m{position:sticky;top:60px;z-index:20;background:#fff;
    margin:0 0 26px;padding:10px 0 12px;border-bottom:1px solid var(--line)}
  .toc-m[open]{padding-bottom:14px;box-shadow:0 8px 16px -12px rgba(0,0,0,.18)}
  /* 目录吸顶后，锚点留白要加上目录高度 */
  .post-body h2,.post-body h3,.rb h2,.rb h3{scroll-margin-top:124px}
}

/* 上下篇 */
.pager{display:flex;gap:16px;margin-top:56px;padding-top:24px;border-top:1px solid var(--line);font-size:14.5px}
.pager a{flex:1;color:var(--ink)}
.pager a:hover{color:var(--accent);text-decoration:none}
.pager a.next{text-align:right}
.pager small{display:block;font-size:12.5px;color:var(--faint);margin-bottom:4px}

/* ── 归档 ── */
.year{font-size:22px;font-weight:700;margin:40px 0 12px}
.year:first-child{margin-top:0}
.arc-list{list-style:none;margin:0;padding:0}
.arc-list li{display:flex;gap:16px;padding:11px 0;border-bottom:1px solid var(--line2);font-size:15px}
.arc-list li span{color:var(--faint);font-size:13.5px;flex:0 0 96px;padding-top:2px}

/* ── 关于 ── */
.about h2{font-size:19px;font-weight:700;margin:40px 0 12px}
.about p{margin:12px 0;color:var(--ink2)}
.about ul{padding-left:22px;color:var(--ink2)}
.about li{margin:8px 0}

/* ── 页脚 ── */
.site-foot{border-top:1px solid var(--line);padding:28px 24px 48px;
  font-size:13px;color:var(--faint);line-height:1.9}
.site-foot-in{max-width:1040px;margin:0 auto}
.foot-links{margin-top:14px;padding-top:14px;border-top:1px solid var(--line2)}
.foot-links a{color:var(--ink2)}
.foot-links a:hover{color:var(--accent)}

/* ── 内嵌报告 ── */
.post-body .rb{font-size:15px;line-height:1.75;background:#fff!important;padding:0!important;
  color:var(--ink);max-width:none}
.rb *{box-sizing:border-box}
.rb .wrap{max-width:none;padding:0;margin:0}
.rb h2{font-size:20px;font-weight:700;margin:40px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line)}
.rb h3{font-size:16px;font-weight:600;margin:24px 0 9px;color:#1f4e79}
.rb .meta{color:var(--sub);font-size:13px;margin-bottom:18px}
.rb table{margin:14px 0;font-size:14px}
.rb th,.rb td{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left}
.rb th{background:#f5f7fa;font-weight:600;color:var(--sub);font-size:13px}
.rb td:first-child,.rb th:first-child{text-align:left}
.rb .card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:18px 20px;margin:16px 0}
.rb .tldr{background:#f2f6fb;border-left:4px solid #1f4e79}
.rb .kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0}
.rb .kpi>div{border:1px solid var(--line);border-radius:8px;padding:13px 14px}
.rb .kpi .k{font-size:12.5px;color:var(--sub)}
.rb .kpi .v{font-size:22px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums}
.rb .kpi .n{font-size:12px;color:var(--sub);margin-top:2px}
.rb .up{color:var(--up);font-weight:600}
.rb .down{color:var(--down);font-weight:600}
.rb .num{font-variant-numeric:tabular-nums}
.rb .tag{display:inline-block;padding:2px 8px;border-radius:20px;font-size:12px;font-weight:600}
.rb .t-buy{background:#fdecea;color:var(--up)}
.rb .t-hold{background:#eaf3ec;color:var(--down)}
.rb .t-wait{background:#e8f0f8;color:var(--accent)}
.rb .warn{background:#fff8e6;border-left:4px solid #b7791f;padding:13px 16px;border-radius:6px;margin:14px 0}
.rb .bad{background:#fdecea;border-left:4px solid var(--up);padding:13px 16px;border-radius:6px;margin:14px 0}
.rb .good{background:#eaf3ec;border-left:4px solid var(--down);padding:13px 16px;border-radius:6px;margin:14px 0}
.rb .info{background:#e8f0f8;border-left:4px solid var(--accent);padding:13px 16px;border-radius:6px;margin:14px 0}
.rb .step{border:1px solid var(--line);border-left:4px solid #1f4e79;border-radius:8px;padding:15px 18px;margin:12px 0}
.rb .step .hd{font-weight:700;font-size:16px;margin-bottom:7px}
.rb .chart{width:100%;height:340px}
.rb .chart-t{font-size:13.5px;color:var(--sub);margin:20px 0 2px;font-weight:600}
.rb .foot{margin-top:30px;padding-top:14px;border-top:1px solid var(--line);color:var(--sub);font-size:12.5px}
.rb .src{font-size:12px;color:var(--sub);margin-top:6px}
.rb .two{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.rb .three{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.rb .bar{height:8px;background:#eef1f4;border-radius:4px;overflow:hidden;margin-top:6px}
.rb .bar>i{display:block;height:100%;background:#1f4e79}

@media (max-width:1080px){
  .post-grid{grid-template-columns:1fr;gap:0}
  .side-toc{display:none}
  .toc-m{display:block}
}
@media (max-width:760px){
  .site-head-in{padding:0 16px;gap:16px}
  .site-name{font-size:16px}
  .menu{gap:16px;font-size:14px}
  .wrap{padding:32px 16px 56px}
  .intro h1,.post-head h1{font-size:23px}
  .post-item h2{font-size:17px}
  .pager{flex-direction:column}
  .rb .kpi{grid-template-columns:repeat(2,1fr)}
  .rb .two,.rb .three{grid-template-columns:1fr}
  .rb .chart{height:260px}
  /* 窄屏表格：换行优先、滚动兜底。
     首列是标签（「突破买点」「向上假突破」），给 4.8em 保证标签不拆行；
     数据列给 3.2em（约 40px，够放 5–6 位数字）。
     2–7 列的表正常换行不出滚动条；8 列以上的密集数值表，
     强行换行会把「¥13,884」拆成两行，此时才横向滚动 */
  .post-body table{font-size:12.5px}
  .post-body th,.post-body td{padding:7px 5px;white-space:normal;
    overflow-wrap:anywhere;min-width:3.2em}
  .post-body td:first-child,.post-body th:first-child{min-width:4.8em}
  .post-body .tablewrap.wide table{font-size:12px}
  .post-body .tablewrap.wide th,.post-body .tablewrap.wide td{padding:6px 7px}
  .post-body thead th{font-size:12px}
  .rb table{font-size:12.5px}
  .rb th,.rb td{padding:7px 8px}
  .rb .tablewrap{margin:14px 0}
  .rb .ck-prog{flex-wrap:wrap;row-gap:8px}
  .rb .ck-bar{flex:1 1 120px}
  /* 窄屏截图：改为上下堆叠，图片限宽居中 */
  .post-body .shot{grid-template-columns:1fr;gap:16px;margin:20px 0 24px}
  .post-body .shot-pic{max-width:250px;margin:0 auto}
  .post-body .shot-wide img{border-radius:6px}
  .lb{padding:14px}
  .lb img{border-radius:4px}
  .lb-x{top:10px;right:10px;width:34px;height:34px;font-size:20px}
  /* 窄屏锚点留白：吸顶导航 60px + 吸顶目录 ~44px */
  .post-body h2,.post-body h3,.rb h2,.rb h3{scroll-margin-top:124px}
  html{scroll-padding-top:124px}
  .post-body sup.fn-ref{scroll-margin-top:132px}
  .post-body .fn-list p{scroll-margin-top:124px}
  .post-body .fn-list .fn-item{scroll-margin-top:124px}
}
"""


def scope_css(css, prefix=".rb"):
    """把报告样式的作用域限定到 prefix 下，避免与博客样式冲突。"""
    out = []
    i, n = 0, len(css)

    def scope_selectors(sel):
        parts = []
        for s in sel.split(","):
            s = s.strip()
            if not s:
                continue
            if s in (":root", "html", "body"):
                parts.append(prefix)
            elif s == "*":
                parts.append(prefix + " *")
            else:
                parts.append(prefix + " " + s)
        return ", ".join(parts)

    while i < n:
        brace = css.find("{", i)
        if brace < 0:
            break
        sel = css[i:brace].strip()
        depth, j = 0, brace
        while j < n:
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        inner = css[brace + 1:j]
        if sel.startswith("@media") or sel.startswith("@supports"):
            out.append("%s{%s}" % (sel, scope_css(inner, prefix)))
        elif sel.startswith("@"):
            out.append("%s{%s}" % (sel, inner))
        else:
            out.append("%s{%s}" % (scope_selectors(sel), inner))
        i = j + 1
    return "\n".join(out)


def report_body():
    """把终版配置方案 HTML 的正文、样式、图表脚本拆出来内嵌进博文。"""
    with open(os.path.join(WORKSPACE, REPORT_SRC), encoding="utf-8") as f:
        raw = f.read()

    style = re.search(r"<style>(.*?)</style>", raw, re.S).group(1)
    body = re.search(r"<body[^>]*>(.*)</body>", raw, re.S).group(1)
    scripts = re.findall(r"<script>(.*?)</script>", raw, re.S)
    js = scripts[-1] if scripts else ""

    # 去掉报告自带大标题（博文头部已有）与外层 wrap
    body = re.sub(r"<header>.*?</header>", "", body, flags=re.S)
    body = re.sub(r"<script>.*?</script>", "", body, flags=re.S)
    body = re.sub(r'<div class="wrap">', "", body, count=1)
    body = re.sub(r"</div>\s*$", "", body.rstrip(), count=1)
    # 表格统一包横向滚动容器：窄屏靠容器内滑动，不撑破整页
    body = re.sub(r"<table(\s[^>]*)?>", lambda m: '<div class="tablewrap"><table%s>' % (m.group(1) or ""), body)
    body = body.replace("</table>", "</table></div>")
    # 去掉 emoji，正文用文字表达
    body = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]\uFE0F?", "", body)
    # 去掉表格行的内联底色（保留字重，靠粗体区分重点行）
    body = re.sub(r'(<tr style=")(?:font-weight:700;)?background:#[0-9a-fA-F]{6}(")',
                  lambda m: m.group(1) + ('font-weight:700' if "font-weight" in m.group(0) else "") + m.group(2),
                  body)
    # 图表去掉红绿阈值配色：统一深色柱，阈值信息交给数字和正文
    js = js.replace(
        "color: function(p){ return p.value >= 80 ? C.red : (p.value <= 30 ? C.green : C.blue); }",
        "color: C.accent")
    js = js.replace("itemStyle: { color: '#9db8d4' }", "itemStyle: { color: '#a8b4c0' }")
    # 折线与参考线去掉红色：主线用深蓝，参考线用灰
    js = js.replace(
        "lineStyle: { width: 2.2, color: C.red }, itemStyle: { color: C.red }, areaStyle: { color: 'rgba(208,52,44,0.08)' }",
        "lineStyle: { width: 2.2, color: C.accent }, itemStyle: { color: C.accent }, areaStyle: { color: 'rgba(31,78,121,0.06)' }")
    js = js.replace("itemStyle: { color: C.red }", "itemStyle: { color: C.accent }")
    js = re.sub(r"lineStyle: \{ width: 2\.2, color: C\.red \}", "lineStyle: { width: 2.2, color: C.accent }", js)
    js = js.replace("areaStyle: { color: 'rgba(208,52,44,0.08)' }", "areaStyle: { color: 'rgba(31,78,121,0.06)' }")
    js = js.replace("fontSize: 11, color: C.red }, lineStyle: { color: C.red, type: 'dashed' }",
                    "fontSize: 11, color: C.ink }, lineStyle: { color: C.sub, type: 'dashed' }")
    js = js.replace("fontSize: 11, color: C.red }, lineStyle: { color: C.red, type: 'dotted' }",
                    "fontSize: 11, color: C.sub }, lineStyle: { color: C.sub, type: 'dotted' }")

    return (
        "<style>%s\n%s</style>"
        '<div class="rb">%s</div>'
        "<script>%s</script>" % (scope_css(style), RB_OVERRIDE, body, js)
    )


# 价值扫描页的样式覆盖：报告自带 .note/.warn 有底色、.card 有边框，
# 站点是「白底 + 1px 细线、无卡片」的扁平风格，这里统一压平。
VS_OVERRIDE = """
.rb .card{border:0!important;padding:20px 0 0;margin:30px 0 0;
  border-top:1px solid var(--line)!important}
.rb .card:first-of-type{border-top:0!important;padding-top:0}
.rb .note,.rb .warn{background:none!important;border-left:2px solid var(--line)!important;
  padding:0 0 0 16px!important;margin:22px 0!important;color:var(--ink2);
  font-size:15px;line-height:1.85}
.rb .note b,.rb .warn b{color:var(--ink)}
.rb .tablewrap{margin:20px 0;max-width:100%}
.rb .tablewrap>table{margin:0}
@media (max-width:760px){
  .rb table{font-size:12.5px}
  .rb th,.rb td{padding:7px 8px}
  .rb .tablewrap{margin:14px 0}
}
"""


def valuescan_body():
    """把价值扫描页的正文、样式、渲染脚本拆出来内嵌进博文。

    与 report_body 的差别：这份报告没有图表，只有一张宽表和一批由 JS 渲染的
    详情卡片，因此不做图表配色改写；表格已自带 .tablewrap，不再二次包裹。
    """
    with open(os.path.join(WORKSPACE, VALUESCAN_SRC), encoding="utf-8") as f:
        raw = f.read()

    style = re.search(r"<style>(.*?)</style>", raw, re.S).group(1)
    body = re.search(r"<body[^>]*>(.*)</body>", raw, re.S).group(1)
    scripts = re.findall(r"<script>(.*?)</script>", raw, re.S)
    js = scripts[-1] if scripts else ""

    # 剥掉独立页自带的外壳：页头、面包屑、大标题区、页脚、脚本
    body = re.sub(r"<header class=\"site-head\">.*?</header>", "", body, flags=re.S)
    body = re.sub(r"<nav class=\"crumb\".*?</nav>", "", body, flags=re.S)
    body = re.sub(r"<div class=\"post-head\">.*?</div>\s*</div>", "", body, flags=re.S)
    body = re.sub(r"<footer class=\"site-foot\">.*?</footer>", "", body, flags=re.S)
    body = re.sub(r"<script>.*?</script>", "", body, flags=re.S)
    # 去掉外层 wrap（博文已有 .post-wrap）
    body = re.sub(r'<div class="wrap">', "", body, count=1)
    body = re.sub(r"</div>\s*$", "", body.rstrip(), count=1)

    return (
        "<style>%s\n%s</style>"
        '<div class="rb">%s</div>'
        "<script>%s</script>" % (scope_css(style), VS_OVERRIDE, body, js)
    )


def protect_raw(text):
    """把脚注区（raw HTML）整块挖出来，避免被 markdown 拆散。

    markdown 会把 <div class="fn-list"> 里的内容当普通段落重新解析，
    还会被后面 "</table>" → "</table></div>" 的替换提前闭合容器，
    导致脚注后半段掉出 .fn-list 样式（字号变回正文 16px）。

    fn-list 内部还嵌着 .fn-item 的 </div>，所以不能用非贪婪正则，
    这里按 div 嵌套深度找到真正配对的闭合标签。
    """
    blocks = []
    out = []
    pos = 0
    opener = '<div class="fn-list">'
    while True:
        start = text.find(opener, pos)
        if start < 0:
            out.append(text[pos:])
            break
        out.append(text[pos:start])
        depth = 0
        i = start
        end = -1
        for m in re.finditer(r"<div\b[^>]*>|</div>", text[start:]):
            depth += 1 if m.group(0) != "</div>" else -1
            if depth == 0:
                end = start + m.end()
                break
        if end < 0:
            out.append(text[start:])
            break
        blocks.append(text[start:end])
        out.append("\n\n<!--RAWBLOCK%d-->\n\n" % (len(blocks) - 1))
        pos = end
    return "".join(out), blocks


def restore_raw(body, blocks):
    for i, blk in enumerate(blocks):
        body = body.replace("<p><!--RAWBLOCK%d--></p>" % i, blk)
        body = body.replace("<!--RAWBLOCK%d-->" % i, blk)
    return body


def part_body(fname, part_title, drop_nums):
    """把一个 md 文件转成文章的一个大节。

    - 去掉文件自带的一级标题（改为大节标题）
    - 小节编号去掉（合并后各文件编号会冲突），标题降一级
    - drop_nums 里的小节整节剔除（与报告正文重复）
    """
    with open(os.path.join(ROOT, fname), encoding="utf-8") as f:
        text = f.read()

    text = text.replace("](./data/)", "](../data/snapshot_20261216.json)")
    for other, other_title, _ in MERGE_PARTS:
        text = text.replace("](./%s)" % other, "](#%s)" % other_title)

    # 剔除重复小节：从 "## 编号、" 到下一个 "## " 或文末
    for num in drop_nums:
        text = re.sub(
            r"\n## %s、.*?(?=\n## |\Z)" % re.escape(num), "\n", text, flags=re.S
        )

    # 一级标题（文件标题）去掉
    text = re.sub(r"^# .*?\n", "", text, count=1, flags=re.M)
    # 整体降一级：二级→三级、三级→四级，去掉中文序号避免编号冲突
    text = re.sub(r"^## [一二三四五六七八九十]+、", "@@H2@@ ", text, flags=re.M)
    text = re.sub(r"^## ", "@@H2@@ ", text, flags=re.M)
    text = re.sub(r"^### ", "@@H3@@ ", text, flags=re.M)
    text = text.replace("@@H2@@ ", "### ").replace("@@H3@@ ", "#### ")
    # 去掉孤立的分隔线
    text = re.sub(r"\n---\n(?=\n)", "\n", text)
    # 去掉 emoji（标题里的 ⚠️ 等），正文用文字表达
    text = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]\uFE0F?\s?", "", text)

    text, raw_blocks = protect_raw(text)
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "attr_list", "sane_lists"],
        output_format="html5",
    )
    body = body.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
    body = restore_raw(body, raw_blocks)
    return '<h2 class="part" id="%s">%s</h2>\n%s' % (part_title, html.escape(part_title), body)


def merged_body():
    """一篇文章 = 报告正文 + 各笔记大节。"""
    chunks = [report_body()]
    for fname, part_title, drop_nums in MERGE_PARTS:
        chunks.append(part_body(fname, part_title, drop_nums))
    return "\n".join(chunks)


def md_body(fname):
    with open(os.path.join(ROOT, fname), encoding="utf-8") as f:
        text = f.read()
    for slug, fn, *_ in POSTS:
        if fn.endswith(".md"):
            text = text.replace("](./%s)" % fn, "](%s.html)" % slug)
    text = text.replace("](./data/)", "](data/snapshot_20261216.json)")
    text, raw_blocks = protect_raw(text)
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "attr_list", "sane_lists"],
        output_format="html5",
    )
    body = body.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
    # 列数 ≥ 12 的宽表：换行会把数字拆断，改走横向滚动
    def _mark_wide(m):
        blk = m.group(0)
        first = re.search(r"<tr>(.*?)</tr>", blk, re.S)
        if first and len(re.findall(r"<t[hd]", first.group(1))) >= 12:
            return blk.replace('<div class="tablewrap">', '<div class="tablewrap wide">', 1)
        return blk
    body = re.sub(r'<div class="tablewrap">.*?</div>', _mark_wide, body, flags=re.S)
    # 含「待观察」标记的整行高亮
    body = re.sub(r"<tr>((?:(?!</tr>).)*?watch-tag.*?)</tr>",
                  r'<tr class="is-watch">\1</tr>', body, flags=re.S)
    body = restore_raw(body, raw_blocks)
    return body


def head_html(active):
    items = [("index.html", "首页"), ("archive.html", "归档"),
             ("industry-map.html", "行业图谱"), ("about.html", "关于")]
    menu = "".join(
        '<a href="%s"%s>%s</a>' % (u, ' class="on"' if u == active else "", t)
        for u, t in items
    )
    return (
        '<header class="site-head"><div class="site-head-in">'
        '<a class="site-name" href="index.html">%s</a>'
        '<nav class="menu">%s</nav></div></header>' % (SITE_NAME, menu)
    )


def shell(title, active, body, wide=False, desc=None, path="", og_type="website",
          published=None, section=None, jsonld="", echarts=False):
    """整页外壳。每页独立的 title / description / canonical / OG / 结构化数据。"""
    page_desc = desc or SITE_DESC
    url = SITE_URL + ("/" + path.lstrip("/") if path else "/")
    full_title = "%s · %s" % (title, SITE_NAME) if title != SITE_NAME else SITE_NAME
    art_meta = ""
    if published:
        art_meta = (
            '<meta property="article:published_time" content="%s">'
            '<meta property="article:modified_time" content="%s">'
            '<meta property="article:author" content="%s">'
            % (published, TODAY, AUTHOR)
        )
        if section:
            art_meta += '<meta property="article:section" content="%s">' % html.escape(section)
    ld = '<script type="application/ld+json">%s</script>' % jsonld if jsonld else ""
    ech = '<script src="assets/echarts.min.js"></script>' if echarts else ""
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">
<meta name="author" content="{author}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<meta name="theme-color" content="#ffffff">
<link rel="canonical" href="{url}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/atom+xml" title="{site}" href="{root}feed.xml">
<meta property="og:locale" content="zh_CN">
<meta property="og:site_name" content="{site}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{full_title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
{art_meta}
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{full_title}">
<meta name="twitter:description" content="{desc}">
<link rel="stylesheet" href="assets/style.css">
{ech}
{ld}
</head>
<body>
{head}
<main class="wrap{wide}">{body}</main>
<footer class="site-foot"><div class="site-foot-in">
{site} · 记录于 {today}<br>
数据来源：中证指数公司、中国债券信息网、深交所 / 上交所、天天基金、腾讯行情。<br>
本站为个人投资记录，基于公开数据与量化分析，不构成投资建议。市场有风险，投资需谨慎。
<div class="foot-links">友情链接：<a href="https://www.epr.ink/?=touzibiji" target="_blank" rel="noopener">新闻稿发布</a></div>
</div></footer>
</body>
</html>
""".format(full_title=html.escape(full_title), site=SITE_NAME,
           desc=html.escape(page_desc), author=AUTHOR, url=url, root=SITE_URL + "/",
           og_type=og_type, art_meta=art_meta, ech=ech, ld=ld,
           head=head_html(active), body=body, wide=" wide" if wide else "",
           today=TODAY)


def build_index():
    items = []
    for slug, _, title, cat, dt, summ, pin in POSTS:
        pins = '<span class="post-pin">置顶</span>' if pin else ""
        items.append(
            '<li class="post-item">'
            '<div class="post-top"><time datetime="%s">%s</time>'
            '<span class="post-cat">%s</span>%s</div>'
            '<h2><a href="posts/%s.html">%s</a></h2>'
            '<p>%s</p></li>' % (dt, dt, html.escape(cat), pins, slug, html.escape(title),
                                html.escape(summ))
        )
    intro = ('<div class="intro"><h1>%s</h1><p>%s</p></div>'
             % (SITE_NAME, html.escape(SITE_DESC)))
    tools = (
        '<section class="tools"><h2 class="sec-title">工具</h2>'
        '<ul class="post-list"><li class="post-item">'
        '<div class="post-top"><span class="post-cat">行业结构图谱</span></div>'
        '<h2><a href="industry-map.html">全行业脑图：336 个申万三级行业的上下游与分支</a></h2>'
        '<p>从「吃穿住行用医教学玩钱能造算他」13 个生活场景出发，或按申万行业树、'
        '5 条产业链三条线索，逐层展开到三级行业。只呈现分类与位置，不含估值与财务数据。</p>'
        '</li></ul></section>'
    )
    body = (intro + tools + '<h2 class="sec-title">文章</h2>'
            + '<ul class="post-list">%s</ul>' % "".join(items))
    return shell(SITE_NAME, "index.html", body, path="", jsonld=jsonld_website())


def build_archive():
    by_year = {}
    for slug, _, title, cat, dt, _, _ in POSTS:
        by_year.setdefault(dt[:4], []).append((dt, slug, title, cat))
    blocks = []
    for year in sorted(by_year, reverse=True):
        rows = "".join(
            '<li><span>%s</span><a href="posts/%s.html">%s</a></li>'
            % (dt[5:], slug, html.escape(title))
            for dt, slug, title, cat in sorted(by_year[year], reverse=True)
        )
        blocks.append('<h2 class="year">%s</h2><ul class="arc-list">%s</ul>' % (year, rows))
    body = '<h1 class="sec-title">归档</h1>' + "".join(blocks)
    return shell("归档", "archive.html", body, path="archive.html",
                 desc="按年份归档的全部文章：投资计划、持仓财报分析、市场估值快照与个股复盘。",
                 jsonld=jsonld_website())


def build_about():
    body = """<div class="about">
<h1 class="sec-title">关于</h1>
<p>这是<strong>杨小乐</strong>的个人投资记录站。第一次正式把投资这件事写下来，是 2026 年 12 月 16 日。</p>
<p>以前买什么、为什么买，全凭当时的感觉，过几个月就记不清了。所以决定换个做法：每一次决策都写下来，数据只取官方一手源，事后回头复盘。</p>

<h2>记录原则</h2>
<ul>
<li><strong>只用一手数据源</strong>：中证指数公司官方接口、中国债券信息网、交易所披露的定期报告。第三方平台的预计算分位数一律不用。</li>
<li><strong>决策前先确认真实规模</strong>：同一个事实（如费率差 0.40%/年）在不同持仓规模下，结论完全相反。</li>
<li><strong>图表数据必须来自接口返回</strong>：禁止手写填充。</li>
<li><strong>区分"相对便宜"和"绝对便宜"</strong>：股债利差高，可能来自债券端而非股票端。</li>
</ul>

<h2>这里会写什么</h2>
<ul>
<li>资产配置方案与执行进度</li>
<li>持仓标的的财报分析</li>
<li>市场估值与利率环境的定期快照</li>
<li>每一次决策的依据与事后复盘</li>
<li>分析方法、数据源与踩过的坑</li>
</ul>

<h2>数据文件</h2>
<ul>
<li><a href="data/snapshot_20261216.json">组合快照 JSON</a></li>
<li><a href="data/holdings_20261216.csv">持仓明细 CSV</a></li>
<li><a href="data/index_valuation_20261216.csv">指数估值 CSV</a></li>
<li><a href="data/etf_facts_20261216.csv">ETF 要素 CSV</a></li>
</ul>

<h2>工具</h2>
<ul>
<li><a href="industry-map.html">全行业脑图</a>：336 个申万三级行业的生活场景、产业链位置与上下游关系</li>
</ul>
</div>"""
    return shell("关于", "about.html", body, path="about.html",
                 desc="杨小乐的个人投资记录站：只用官方一手数据源，每一次决策都写下来，事后复盘。",
                 jsonld=jsonld_about())


def add_heading_ids(body_html):
    """给所有 h2 补 id，并按文档顺序返回 (id, 文本) 列表用于目录。"""
    items = []
    seq = [0]

    def repl(m):
        attrs, inner = m.group(1), m.group(2)
        found = re.search(r'id="([^"]+)"', attrs)
        if found:
            hid = found.group(1)
        else:
            hid = "sec-%d" % seq[0]
            attrs = attrs + ' id="%s"' % hid
        seq[0] += 1
        text = re.sub(r"<[^>]+>", "", inner).strip()
        items.append((hid, text))
        return "<h2%s>%s</h2>" % (attrs, inner)

    out = re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, body_html, flags=re.S)
    return out, items


TOC_SPY_JS = """<script>
(function(){
  /* 表格横向滚动提示：内容超出时才加右缘渐隐，滚到头自动取消 */
  var wraps = Array.prototype.slice.call(document.querySelectorAll('.tablewrap'));
  function sync(w){
    var over = w.scrollWidth - w.clientWidth > 2;
    var atEnd = w.scrollLeft + w.clientWidth >= w.scrollWidth - 2;
    w.classList.toggle('is-scroll', over && !atEnd);
  }
  function syncAll(){ wraps.forEach(sync); }
  wraps.forEach(function(w){
    w.addEventListener('scroll', function(){ sync(w); }, {passive:true});
  });
  window.addEventListener('resize', syncAll, {passive:true});
  syncAll();
  if (window.ResizeObserver) new ResizeObserver(syncAll).observe(document.body);

  /* 图片灯箱：当前页放大，背后遮罩，不新开页面 */
  var pics = Array.prototype.slice.call(
    document.querySelectorAll('.shot-pic, .shot-wide img'));
  if (pics.length) {
    var lb = document.createElement('div');
    lb.className = 'lb';
    lb.setAttribute('role', 'dialog');
    lb.setAttribute('aria-modal', 'true');
    lb.innerHTML = '<button type="button" class="lb-x" aria-label="关闭">\u00d7</button><img alt="">';
    document.body.appendChild(lb);
    var lbImg = lb.querySelector('img');
    function openLb(src, alt){
      lbImg.setAttribute('src', src);
      lbImg.setAttribute('alt', alt || '');
      lb.classList.add('on');
      document.documentElement.style.overflow = 'hidden';
      document.body.style.overflow = 'hidden';
    }
    function closeLb(){
      lb.classList.remove('on');
      document.documentElement.style.overflow = '';
      document.body.style.overflow = '';
    }
    pics.forEach(function(el){
      el.addEventListener('click', function(e){
        e.preventDefault();
        var img = el.tagName === 'IMG' ? el : el.querySelector('img');
        if (!img) return;
        openLb(el.getAttribute('href') || img.getAttribute('src'),
               img.getAttribute('alt'));
      });
    });
    lb.addEventListener('click', closeLb);
    document.addEventListener('keydown', function(e){
      if ((e.key === 'Escape' || e.key === 'Esc') && lb.classList.contains('on')) closeLb();
    });
  }

  /* 目录高亮 */
  var links = Array.prototype.slice.call(
    document.querySelectorAll('.side-toc a, .toc-m a'));
  if (!links.length) return;
  var map = {};
  links.forEach(function(a){
    var id = decodeURIComponent(a.getAttribute('href').slice(1));
    var el = document.getElementById(id);
    if (el) (map[id] = map[id] || []).push(a);
  });
  var ids = Object.keys(map);
  function mark(id){
    links.forEach(function(a){ a.classList.remove('on'); });
    (map[id] || []).forEach(function(a){ a.classList.add('on'); });
  }
  function onScroll(){
    var y = window.scrollY + 150, cur = ids[0];
    for (var i = 0; i < ids.length; i++){
      var el = document.getElementById(ids[i]);
      if (el && el.getBoundingClientRect().top + window.scrollY <= y) cur = ids[i];
    }
    mark(cur);
  }
  window.addEventListener('scroll', onScroll, {passive:true});
  onScroll();

  /* 窄屏目录：默认展开（折叠成一行时看起来像没有目录）；
     点条目后收起，开始往下读时也自动收起一次，避免吸顶后挡住正文 */
  var tocM = document.querySelector('.toc-m');
  if (tocM) {
    tocM.addEventListener('click', function(e){
      if (e.target.tagName === 'A') tocM.removeAttribute('open');
    });
    var autoClosed = false;
    window.addEventListener('scroll', function(){
      if (autoClosed || !tocM.hasAttribute('open')) return;
      if (window.scrollY > 240) { tocM.removeAttribute('open'); autoClosed = true; }
    }, {passive:true});
  }
})();
</script>
"""


def build_post(idx):
    slug, src, title, cat, dt, summ, _ = POSTS[idx]
    if src == "MERGED":
        body_html = merged_body()
    elif src == "REPORT":
        body_html = report_body()
    elif src == "VALUESCAN":
        body_html = valuescan_body()
    else:
        body_html = md_body(src)
        body_html = re.sub(r"<h1>.*?</h1>", "", body_html, count=1, flags=re.S)

    prev = POSTS[idx - 1] if idx > 0 else None
    nxt = POSTS[idx + 1] if idx < len(POSTS) - 1 else None
    pager = []
    if prev:
        pager.append('<a href="%s.html"><small>上一篇</small>%s</a>'
                     % (prev[0], html.escape(prev[2])))
    else:
        pager.append('<span style="flex:1"></span>')
    if nxt:
        pager.append('<a class="next" href="%s.html"><small>下一篇</small>%s</a>'
                     % (nxt[0], html.escape(nxt[2])))
    else:
        pager.append('<span style="flex:1"></span>')

    # 给正文所有 h2 补锚点（报告的 8 个小节原先没有 id，无法跳转）
    body_html, toc_items = add_heading_ids(body_html)
    toc_links = "".join(
        '<li><a href="#%s">%s</a></li>' % (u, html.escape(tx)) for u, tx in toc_items
    )
    side_toc = '<aside class="side-toc"><div class="toc-title">目录</div><ul>%s</ul></aside>' % toc_links
    # 窄屏目录默认展开：折叠成一行「目录 +」时看起来像没有目录
    toc_m = '<details class="toc-m" open><summary>目录</summary><ul>%s</ul></details>' % toc_links

    body = (
        '<nav class="crumb" aria-label="面包屑"><a href="../index.html">首页</a><span>/</span>'
        '<a href="../archive.html">%s</a></nav>'
        '<header class="post-head"><h1>%s</h1>'
        '<div class="post-meta"><time datetime="%s">%s</time><span>·</span>'
        '<span>%s</span></div></header>'
        '<div class="post-grid">'
        '<div class="post-main">%s'
        '<article class="post-body">%s</article>'
        '<nav class="pager" aria-label="文章导航">%s</nav>'
        '</div>%s</div>'
        % (html.escape(cat), html.escape(title), dt, dt, html.escape(cat),
           toc_m, body_html, "".join(pager), side_toc)
    )
    page = shell(title, "", body, path="posts/%s.html" % slug, og_type="article",
                 desc=seo_desc(summ), published=dt, section=cat,
                 jsonld=jsonld_article(title, seo_desc(summ), dt, cat,
                                       "posts/%s.html" % slug),
                 echarts=src in ("MERGED", "REPORT"))
    page = page.replace('<main class="wrap">', '<main class="wrap post-wrap">')
    page = page.replace("</body>", TOC_SPY_JS + "</body>")
    page = page.replace('href="assets/', 'href="../assets/')
    page = page.replace('src="assets/', 'src="../assets/')
    page = page.replace('href="index.html"', 'href="../index.html"')
    page = page.replace('href="archive.html"', 'href="../archive.html"')
    page = page.replace('href="about.html"', 'href="../about.html"')
    page = page.replace('href="industry-map.html"', 'href="../industry-map.html"')
    page = page.replace('href="data/', 'href="../data/')
    page = page.replace('href="posts/', 'href="')
    return page


def html_to_text(h):
    """把文章 HTML 压成纯文本，供 llms-full.txt 使用（保留标题层级与列表）。"""
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", h, flags=re.S)
    # 示意图的 SVG 源码对纯文本版没有价值，只保留图注
    h = re.sub(r"<svg[^>]*>.*?</svg>", "", h, flags=re.S)
    h = re.sub(r"<figcaption[^>]*>(.*?)</figcaption>", r"\n（\1）\n", h, flags=re.S)
    h = re.sub(r"<h([1-4])[^>]*>(.*?)</h\1>",
               lambda m: "\n\n%s %s\n" % ("#" * int(m.group(1)), m.group(2)), h, flags=re.S)
    h = re.sub(r"<li[^>]*>", "\n- ", h)
    h = re.sub(r"<t[dh][^>]*>", " | ", h)
    h = re.sub(r"<br\s*/?>", "\n", h)
    h = re.sub(r"</(p|tr|div|section|table|ul|ol)>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = html.unescape(h)
    h = re.sub(r"[ \t]+", " ", h)
    h = re.sub(r"\n\s*\n\s*\n+", "\n\n", h)
    return h.strip()


def build_sitemap():
    urls = [("", TODAY, "weekly", "1.0"),
            ("archive.html", TODAY, "weekly", "0.6"),
            ("industry-map.html", TODAY, "monthly", "0.8"),
            ("about.html", TODAY, "monthly", "0.5")]
    for slug, _, _, _, dt, _, _ in POSTS:
        urls.append(("posts/%s.html" % slug, dt, "monthly", "0.9"))
    rows = "".join(
        "<url><loc>%s/%s</loc><lastmod>%s</lastmod>"
        "<changefreq>%s</changefreq><priority>%s</priority></url>"
        % (SITE_URL, p, lm, cf, pr) for p, lm, cf, pr in urls
    )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % rows)


def build_robots():
    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web",
            "anthropic-ai", "PerplexityBot", "Google-Extended", "Googlebot",
            "Bingbot", "Applebot", "CCBot", "Amazonbot", "DuckDuckBot",
            "facebookexternalhit", "Twitterbot", "LinkedInBot", "Bytespider",
            "Sogou web spider", "Baiduspider", "YandexBot", "YouBot"]
    groups = ["User-agent: *\nAllow: /\n"]
    for b in bots:
        groups.append("User-agent: %s\nAllow: /\n" % b)
    return "\n".join(groups) + "\nSitemap: %s/sitemap.xml\n" % SITE_URL


def build_llms_txt():
    lines = ["# %s" % SITE_NAME, "",
             "> %s" % SITE_DESC, "",
             "数据只取官方一手源（中证指数公司、中国债券信息网、交易所定期报告），"
             "每一次决策都写下来，事后复盘。站内全部内容为个人投资记录，不构成投资建议。",
             "", "## 文章", ""]
    for slug, _, title, cat, dt, summ, _ in POSTS:
        lines.append("- [%s](%s/posts/%s.html)：%s" % (title, SITE_URL, slug, seo_desc(summ, 200)))
    lines += ["", "## 数据", "",
              "- [组合快照 JSON](%s/data/snapshot_20261216.json)：账户结构、持仓、估值与选股闸门"
              % SITE_URL,
              "- [持仓明细 CSV](%s/data/holdings_20261216.csv)" % SITE_URL,
              "- [指数估值 CSV](%s/data/index_valuation_20261216.csv)" % SITE_URL,
              "- [ETF 要素 CSV](%s/data/etf_facts_20261216.csv)" % SITE_URL,
              "", "## 全文", "",
              "- [全部文章纯文本](%s/llms-full.txt)" % SITE_URL, ""]
    return "\n".join(lines)


def build_llms_full():
    out = ["# %s · 全部文章纯文本" % SITE_NAME, "", "> %s" % SITE_DESC, ""]
    for slug, _, title, cat, dt, summ, _ in POSTS:
        with open(os.path.join(OUT, "posts", slug + ".html"), encoding="utf-8") as f:
            page = f.read()
        m = re.search(r'<article class="post-body">(.*?)</article>', page, re.S)
        text = html_to_text(m.group(1) if m else page)
        out += ["", "---", "", "## %s" % title, "",
                "分类：%s ｜ 发布：%s ｜ 链接：%s/posts/%s.html" % (cat, dt, SITE_URL, slug),
                "", text, ""]
    return "\n".join(out)


def build_feed():
    entries = []
    for slug, _, title, cat, dt, summ, _ in POSTS:
        link = "%s/posts/%s.html" % (SITE_URL, slug)
        entries.append(
            "<entry>"
            "<title>%s</title>"
            '<link href="%s" rel="alternate" type="text/html"/>'
            "<id>%s</id>"
            "<published>%sT00:00:00+08:00</published>"
            "<updated>%sT00:00:00+08:00</updated>"
            '<category term="%s"/>'
            "<summary>%s</summary>"
            "</entry>"
            % (html.escape(title), link, link, dt, dt, html.escape(cat),
               html.escape(seo_desc(summ, 300)))
        )
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="zh-CN">'
            "<title>%s</title><subtitle>%s</subtitle>"
            '<link href="%s/" rel="alternate" type="text/html"/>'
            '<link href="%s/feed.xml" rel="self" type="application/atom+xml"/>'
            "<id>%s/</id><updated>%sT00:00:00+08:00</updated>"
            "<author><name>%s</name></author>%s</feed>\n"
            % (SITE_NAME, html.escape(SITE_DESC), SITE_URL, SITE_URL, SITE_URL,
               TODAY, AUTHOR, "".join(entries)))


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#1f4e79"/>
<path d="M14 44 L26 32 L36 38 L50 20" fill="none" stroke="#fff" stroke-width="5"
  stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="50" cy="20" r="4.5" fill="#fff"/>
</svg>
"""

PAGE_404 = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>页面不存在 · {site}</title>
<meta name="robots" content="noindex,follow">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<main class="wrap">
<h1>页面不存在</h1>
<p>这个地址没有内容，可能是链接过期或拼写有误。</p>
<p><a href="/">回到首页</a> · <a href="/archive.html">看归档</a></p>
</main>
</body>
</html>
"""


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "assets"))
    os.makedirs(os.path.join(OUT, "posts"))
    os.makedirs(os.path.join(OUT, "data"))

    with open(os.path.join(OUT, "assets", "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)

    # 自定义域名：构建时必须重新写入，否则 push_api 的"删除远端残留"会把它删掉
    with open(os.path.join(OUT, "CNAME"), "w", encoding="utf-8") as f:
        f.write(CUSTOM_DOMAIN + "\n")

    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index())
    with open(os.path.join(OUT, "archive.html"), "w", encoding="utf-8") as f:
        f.write(build_archive())
    with open(os.path.join(OUT, "about.html"), "w", encoding="utf-8") as f:
        f.write(build_about())
    for i in range(len(POSTS)):
        with open(os.path.join(OUT, "posts", POSTS[i][0] + ".html"), "w", encoding="utf-8") as f:
            f.write(build_post(i))

    srcdir = os.path.join(ROOT, "data")
    for fn in os.listdir(srcdir):
        src = os.path.join(srcdir, fn)
        if fn.startswith(".bak_") or os.path.isdir(src):
            continue
        shutil.copyfile(src, os.path.join(OUT, "data", fn))

    # 复盘文章用到的行情截图
    imgdir = os.path.join(ROOT, "img")
    if os.path.isdir(imgdir):
        os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
        for fn in sorted(os.listdir(imgdir)):
            if fn.startswith("."):
                continue
            shutil.copyfile(os.path.join(imgdir, fn), os.path.join(OUT, "img", fn))

    # ECharts 自托管，避免 CDN 被墙导致图表空白
    vendor = os.path.join(ROOT, "vendor", "echarts.min.js")
    if os.path.exists(vendor):
        shutil.copyfile(vendor, os.path.join(OUT, "assets", "echarts.min.js"))
    else:
        print("  ! 缺少 vendor/echarts.min.js，图表将无法渲染")

    # 独立工具页：全行业脑图（由 industry_map/build_mindmap.py 生成，单文件无外部依赖）
    map_src = os.path.join(ROOT, "industry-map.html")
    if os.path.exists(map_src):
        shutil.copyfile(map_src, os.path.join(OUT, "industry-map.html"))
    else:
        print("  ! 缺少 industry-map.html，导航里的「行业图谱」会 404")

    with open(os.path.join(OUT, ".nojekyll"), "w") as f:
        f.write("")

    # ── 抓取与订阅：搜索引擎 + 大模型 ──
    files = {
        "sitemap.xml": build_sitemap(),
        "robots.txt": build_robots(),
        "llms.txt": build_llms_txt(),
        "feed.xml": build_feed(),
        "404.html": PAGE_404.format(site=SITE_NAME),
    }
    for fn, content in files.items():
        with open(os.path.join(OUT, fn), "w", encoding="utf-8") as f:
            f.write(content)
    # llms-full.txt 需要先有文章页，所以放在最后生成
    with open(os.path.join(OUT, "llms-full.txt"), "w", encoding="utf-8") as f:
        f.write(build_llms_full())
    with open(os.path.join(OUT, "assets", "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON)

    print("构建完成 ->", OUT)
    for root, _, files in os.walk(OUT):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            print("  %-40s %6.1f KB" % (os.path.relpath(p, OUT), os.path.getsize(p) / 1024))


if __name__ == "__main__":
    build()
