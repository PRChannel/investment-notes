#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 scan_screen.py 的结果写成 Markdown 报告。"""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(ROOT, "data", "scan", "screen_result.json")
OUT = os.path.join(ROOT, "reports", "SCAN-20261216.md")


def trend(p):
    """5 年净利首尾变化百分比。"""
    s = p.get("np5") or []
    if len(s) < 2 or not s[0][1]:
        return None
    return (s[-1][1] - s[0][1]) / abs(s[0][1]) * 100


def fmt(p):
    t = trend(p)
    return ("| %s | %s | %s | %.2f | **%.2f%%** | %+.2f | %+.1f%% | %.2f | %s | %.0f | %s |"
            % (p["code"], p["name"], p["board"], p["pe"], p["ey"], p["vs"],
               p["sjltz"], p["roe"] or 0,
               ("%.2f" % p["pb"]) if p["pb"] else "—",
               p["mcap_yi"], p["g3"] + ("·小市值" if p["small"] else "")))


def fmt2(p):
    t = trend(p)
    return ("| %s | %s | %s | %.2f | %.2f%% | %+.1f%% | %.2f | %s | %s | %.0f |"
            % (p["code"], p["name"], p["board"], p["pe"], p["ey"], p["sjltz"],
               p["roe"] or 0, ("%.2f" % p["pb"]) if p["pb"] else "—",
               ("%+.0f%%" % t) if t is not None else "—", p["mcap_yi"]))


HEAD2 = ("| 代码 | 名称 | 板块 | PE | 盈利收益率 | 净利同比 | ROE | PB | 5年净利变化 | 市值亿 |\n"
         "|---|---|---|---|---|---|---|---|---|---|")


def main():
    with open(RES, encoding="utf-8") as f:
        r = json.load(f)
    s = r["stats"]
    P = r["passed"]
    stable = [p for p in P if p["g3"] == "通过"]
    cyc = [p for p in P if p["g3"] == "周期股"]
    big = [p for p in stable if not p["small"] and p["mcap_yi"] >= 100]

    def is_core(p):
        t = trend(p)
        return (t is not None and t >= 0 and (p["roe"] or 0) >= 8
                and 0 < p["sjltz"] <= 50)

    core = [p for p in big if is_core(p)]
    fading = [p for p in big if (trend(p) is not None and trend(p) <= -20)]
    rest = [p for p in big if p not in core and p not in fading]

    L = []
    L.append("# 全 A 股四道闸门扫描 · 2026-12-16")
    L.append("")
    L.append("**这不是推荐名单。**通过前三关只代表「没有被规则淘汰」，不代表值得买。"
             "第四道闸门（退出条件）必须自己写，写不出来就不买。")
    L.append("")
    L.append("## 数据与口径")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|---|---|")
    L.append("| 估值 | 东方财富数据中心，%s 收盘 PE-TTM / PB-MRQ / 总市值 |" % r["val_date"])
    L.append("| 财务 | 2026 三季报（净利同比、加权 ROE、毛利率）+ 2021–2025 年报归母净利 |")
    L.append("| 基准 | 沪深300 盈利收益率 **%.2f%%** → PE 上限 %.2f |" %
             (r["hs300_ey_pct"], r["pe_limit"]))
    L.append("")
    L.append("基准沿用 12-16 快照值，**本次未能在线核验沪深300 实时 PE-TTM**。"
             "它随指数涨跌浮动，下单前需重新查。")
    L.append("")
    L.append("## 漏斗")
    L.append("")
    L.append("| 步骤 | 只数 |")
    L.append("|---|---|")
    L.append("| 全市场 | %d |" % s["total"])
    L.append("| 剔除 ST | −%d |" % s["st"])
    L.append("| 剔除 PE 为负或缺失（亏损） | −%d |" % s["no_pe"])
    L.append("| 闸门 1 盈利质量淘汰 | −%d |" % s["gate1"])
    L.append("| 闸门 2 估值淘汰（PE > %.2f） | −%d |" % (r["pe_limit"], s["gate2"]))
    L.append("| 闸门 3 周期顶部 / 年报不足 4 期 | −%d |" % s["gate3"])
    L.append("| **通过前三关** | **%d** |" % s["pass"])
    L.append("")
    L.append("闸门 1 的淘汰线（按文章规则补充了可执行的量化口径）："
             "最新一期净利同比 ≤ 0；去年同期净利为负（扭亏，同比无意义）；"
             "同比 > 300%（低基数或一次性）；近 3 期同比不足 2 期为正（无持续性）；"
             "ROE 同比连续下滑；ROE > 30%（疑似一次性损益）。")
    L.append("")
    L.append("## 基准敏感性")
    L.append("")
    L.append("只改闸门 2 的基准，通过数变化很大——**说明这个名单对基准高度敏感**：")
    L.append("")
    L.append("| 沪深300 盈利收益率 | PE 上限 | 通过闸门 2 |")
    L.append("|---|---|---|")
    for b, n in ((6.5, 276), (7.0, 241), (7.6, 182), (8.0, 161), (8.5, 136), (9.0, 112)):
        L.append("| %.1f%% | %.2f | %d |" % (b, 100.0 / b, n))
    L.append("")
    L.append("（该行统计在闸门 3 之前，所以总数大于最终 %d 只。）" % s["pass"])
    L.append("")
    L.append("## 板块分布")
    L.append("")
    boards = {}
    for p in P:
        boards[p["board"]] = boards.get(p["board"], 0) + 1
    L.append("| 板块 | 只数 |")
    L.append("|---|---|")
    for b, n in sorted(boards.items(), key=lambda x: -x[1]):
        L.append("| %s | %d |" % (b, n))
    L.append("")
    L.append("周期股标记 %d 只、小市值（<50 亿）%d 只。" %
             (len(cyc), sum(1 for p in P if p["small"])))
    L.append("")
    L.append("## 清单 A1：优先研究（%d 只）" % len(core))
    L.append("")
    L.append("稳定股、市值 ≥ 100 亿、5 年净利不倒退、ROE ≥ 8%、净利同比温和正增长（0–50%，"
             "排除低基数反弹）。**这是全市场 5582 只里最该逐只看的一组。**")
    L.append("")
    L.append(HEAD2)
    for p in core:
        L.append(fmt2(p))
    L.append("")
    L.append("## 清单 A2：盈利趋势下行（%d 只）" % len(fading))
    L.append("")
    L.append("5 年净利累计下滑 20% 以上。它们通过了闸门 1（最新同比为正），"
             "但**低 PE 来自盈利在缩水，不是市场错杀**——这类最容易变成价值陷阱。")
    L.append("")
    L.append(HEAD2)
    for p in fading:
        L.append(fmt2(p))
    L.append("")
    L.append("## 清单 A3：其余稳定股·大市值（%d 只）" % len(rest))
    L.append("")
    L.append("通过前三关，但 ROE 偏低、增长停滞或同比增速过高（低基数反弹）。")
    L.append("")
    L.append(HEAD2)
    for p in rest:
        L.append(fmt2(p))
    L.append("")
    L.append("## 清单 B：稳定股、小市值（%d 只）" % len([p for p in stable if p["small"]]))
    L.append("")
    L.append("流动性差、单个季度业绩波动就能砸出大坑，**默认不看**。")
    L.append("")
    L.append("| 代码 | 名称 | 板块 | PE | 盈利收益率 | 超额pp | 净利同比 | ROE | PB | 市值亿 | 标记 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in [x for x in stable if x["small"]]:
        L.append(fmt(p))
    L.append("")
    L.append("## 清单 C：周期股（%d 只）" % len(cyc))
    L.append("")
    L.append("净利大起大落、当前不在盈利顶部才通过闸门 3。"
             "**这类不能看 PE**，低 PE 可能只是「最赚钱的一年」；要改看 PB 与产能周期位置。")
    L.append("")
    L.append("| 代码 | 名称 | 板块 | PE | 盈利收益率 | 超额pp | 净利同比 | ROE | PB | 市值亿 | 标记 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in cyc:
        L.append(fmt(p))
    L.append("")
    L.append("## 闸门 4：必须自己写")
    L.append("")
    L.append("对清单 A 里任何一只想买之前，先把下面四行填完，填不出来就不买：")
    L.append("")
    L.append("1. **我买它的理由**（一句话，必须包含估值或盈利，不能是「它一直在涨」）：")
    L.append("2. **什么情况说明我错了**（具体数字，如净利连续两期同比转负、ROE 跌破 X%）：")
    L.append("3. **什么价格卖**（如盈利收益率跌破沪深300 时的价格）：")
    L.append("4. **什么时间卖**（如持有满 N 个月仍不兑现逻辑）：")
    L.append("")
    L.append("## 这次扫描的局限")
    L.append("")
    L.append("- **没有行业壁垒判断**：ROE 8% 的银行和 ROE 8% 的制造企业，护城河完全不同，规则里没有这一项。")
    L.append("- **没有负债与现金流**：资产负债率、经营现金流未纳入，地产/建筑类可能高分通过。")
    L.append("- **没有股息率**：盈利收益率是账面口径，到手要看股息率（见个股复盘文末注释 4）。")
    L.append("- **没有一次性损益剔除**：净利含非经常性损益，ROE 与同比可能被一次性项目美化。")
    L.append("- **银行股占 15 只**：低 PE 是常态定价，不等于低估；彼此高度相关。")
    L.append("- **基准 7.60% 未在线核验**，且随市场浮动。")
    L.append("")
    L.append("以上都是「数据上没被淘汰」，不是「值得买」。")
    L.append("")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("报告 ->", OUT)
    print("\nA1 优先研究 %d 只：" % len(core))
    for p in core:
        print("  %s %-6s %-10s PE %5.2f  盈利收益率 %5.2f%%  同比 %+6.1f%%  ROE %5.2f  5年 %+5.0f%%  %5.0f亿"
              % (p["code"], p["name"], p["board"], p["pe"], p["ey"], p["sjltz"],
                 p["roe"] or 0, trend(p) or 0, p["mcap_yi"]))
    print("\nA2 盈利下行 %d 只：" % len(fading))
    for p in fading:
        print("  %s %-6s %-10s PE %5.2f  同比 %+6.1f%%  5年 %+5.0f%%"
              % (p["code"], p["name"], p["board"], p["pe"], p["sjltz"], trend(p) or 0))


if __name__ == "__main__":
    main()
