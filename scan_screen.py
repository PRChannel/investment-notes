#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按四道闸门筛全 A 股。数据来自 data/scan/*.json（scan_fetch.py 抓取）。

闸门 1 盈利质量：最新一期净利同比 > 0，且 ROE 未连续下滑（近 3 期同比全部下滑即淘汰）
闸门 2 估值    ：盈利收益率 1/PE_TTM ≥ 沪深300 盈利收益率（7.60%）
闸门 3 股票性质：近 5 年年报净利不大起大落；大起大落且处于盈利顶部即淘汰
闸门 4 退出条件：本人写，脚本不判断，只标记"待补"

用法: python3 scan_screen.py [--top N]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(ROOT, "data", "scan")
HS300_EY = 7.60                      # 沪深300 盈利收益率基准（%）
PE_LIMIT = 100.0 / HS300_EY          # 1/PE ≥ 7.60% → PE ≤ 13.158
VOLATILE_PCT = 60.0                  # 年度净利同比波动超过 60% 视为大起大落
TOP_RATIO = 0.85                     # 最新年报净利 ≥ 5 年最大值的 85% 视为盈利顶部
MIN_MCAP_YI = 50.0                   # 市值低于 50 亿仅标记，不淘汰
ROE_ONEOFF = 30.0                    # ROE > 30% 视为疑似一次性损益，不可持续
SJLTZ_CAP = 300.0                    # 净利同比 > 300% 视为低基数/一次性，不算盈利质量

# 天然周期行业：净利波动不必然超过阈值，但盈利顶部时低 PE 是陷阱，强制按周期股处理
CYCLICAL_BOARDS = (
    "证券", "航运", "工业金属", "能源金属", "煤炭", "钢铁", "石油", "炼化",
    "化学纤维", "化学原料", "养殖", "水泥", "玻璃", "造纸", "航运港口",
    "多元金融", "稀有金属", "小金属", "贵金属", "农产品", "饲料", "船舶",
)


def load(name):
    p = os.path.join(CACHE, name + ".json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def index_by_code(rows):
    return {r["SECURITY_CODE"]: r for r in rows or []}


def main():
    val = None
    for dt in ("2026-12-16", "2026-12-15"):
        val = load("valuation_%s" % dt)
        if val:
            val_date = dt
            break
    if not val:
        print("缺少估值数据，先跑 scan_fetch.py")
        return
    val = index_by_code(val)

    fin = {}
    for rd in ("2026-09-30", "2026-06-30", "2026-03-31",
               "2025-12-31", "2025-09-30", "2025-06-30", "2025-03-31"):
        rows = load("fin_%s" % rd)
        if rows:
            fin[rd] = index_by_code(rows)

    annual = {}
    for y in ("2021-12-31", "2022-12-31", "2023-12-31", "2024-12-31", "2025-12-31"):
        rows = load("fin_%s" % y)
        if rows:
            annual[y] = index_by_code(rows)

    q3, q2, q1 = fin.get("2026-09-30", {}), fin.get("2026-06-30", {}), fin.get("2026-03-31", {})
    q3p, q2p, q1p = fin.get("2025-09-30", {}), fin.get("2025-06-30", {}), fin.get("2025-03-31", {})

    total = len(val)
    stats = {"total": total, "st": 0, "no_pe": 0, "gate1": 0, "gate2": 0,
             "gate3": 0, "pass": 0}
    passed, g1_pes = [], []

    for code, v in val.items():
        name = v.get("SECURITY_NAME_ABBR") or ""
        if "ST" in name.upper():
            stats["st"] += 1
            continue
        pe = v.get("PE_TTM")
        if not pe or pe <= 0:
            stats["no_pe"] += 1
            continue

        # ── 闸门 1：盈利质量 ──
        r3 = q3.get(code)
        if not r3:
            continue
        sjltz = r3.get("SJLTZ")
        roe3 = r3.get("WEIGHTAVG_ROE")
        roe3p = (q3p.get(code) or {}).get("WEIGHTAVG_ROE")
        roe2 = (q2.get(code) or {}).get("WEIGHTAVG_ROE")
        roe2p = (q2p.get(code) or {}).get("WEIGHTAVG_ROE")
        roe1 = (q1.get(code) or {}).get("WEIGHTAVG_ROE")
        roe1p = (q1p.get(code) or {}).get("WEIGHTAVG_ROE")

        if sjltz is None or sjltz <= 0:
            stats["gate1"] += 1
            continue
        # 扭亏为盈：去年同期净利为负或为零，同比增速没有意义
        base_np = (q3p.get(code) or {}).get("PARENT_NETPROFIT")
        if base_np is None or base_np <= 0:
            stats["gate1"] += 1
            continue
        # 低基数反转：去年同期净利不足 1 亿却同比暴增，增速来自基数而非经营改善
        if base_np < 1e8 and sjltz > 200:
            stats["gate1"] += 1
            continue
        # 同比暴增：超过 300% 基本来自低基数或一次性损益，不构成盈利质量
        if sjltz > SJLTZ_CAP:
            stats["gate1"] += 1
            continue
        # 持续性：近 3 期（Q3/Q2/Q1）净利同比至少 2 期为正，排除单期一次性
        sj2 = (q2.get(code) or {}).get("SJLTZ")
        sj1 = (q1.get(code) or {}).get("SJLTZ")
        pos = sum(1 for x in (sjltz, sj2, sj1) if x is not None and x > 0)
        have = sum(1 for x in (sjltz, sj2, sj1) if x is not None)
        if have >= 2 and pos < 2:
            stats["gate1"] += 1
            continue
        # ROE 异常高：多半是一次性损益（资产出售、补贴、减值转回），不可持续
        if roe3 is not None and roe3 > ROE_ONEOFF:
            stats["gate1"] += 1
            continue
        declines = 0
        compared = 0
        for a, b in ((roe3, roe3p), (roe2, roe2p), (roe1, roe1p)):
            if a is not None and b is not None:
                compared += 1
                if a < b:
                    declines += 1
        if compared >= 2 and declines == compared:
            stats["gate1"] += 1
            continue

        # ── 闸门 2：估值 ──
        g1_pes.append(pe)
        if pe > PE_LIMIT:
            stats["gate2"] += 1
            continue

        # ── 闸门 3：股票性质 ──
        np_series = []
        for y in sorted(annual):
            r = annual[y].get(code)
            if r and r.get("PARENT_NETPROFIT") is not None:
                np_series.append((y[:4], r["PARENT_NETPROFIT"]))
        g3 = "通过"
        g3_note = ""
        board = v.get("BOARD_NAME") or ""
        forced_cycle = any(k in board for k in CYCLICAL_BOARDS)
        if len(np_series) < 4:
            stats["gate3"] += 1
            continue
        vals = [x[1] for x in np_series]
        if any(x <= 0 for x in vals):
            volatile = True
        else:
            swings = []
            for i in range(1, len(vals)):
                swings.append(abs(vals[i] - vals[i - 1]) / abs(vals[i - 1]) * 100)
            volatile = max(swings) > VOLATILE_PCT
        if volatile or forced_cycle:
            mx = max(vals)
            last = vals[-1]
            at_top = last >= mx * TOP_RATIO
            if at_top:
                stats["gate3"] += 1
                continue
            g3 = "周期股"
            g3_note = "盈利不在顶部，但属周期属性，估值改看 PB"

        ey = 100.0 / pe
        mcap_yi = (v.get("TOTAL_MARKET_CAP") or 0) / 1e8
        passed.append({
            "code": code, "name": name, "board": v.get("BOARD_NAME") or "",
            "pe": pe, "ey": ey, "vs": ey - HS300_EY, "pb": v.get("PB_MRQ"),
            "sjltz": sjltz, "roe": roe3, "roe_yoy": (roe3 - roe3p) if (roe3 and roe3p) else None,
            "gpm": r3.get("XSMLL"), "mcap_yi": mcap_yi,
            "g3": g3, "g3_note": g3_note,
            "np5": [(y, round(x / 1e8, 2)) for y, x in np_series],
            "small": mcap_yi < MIN_MCAP_YI,
        })

    stats["pass"] = len(passed)
    passed.sort(key=lambda x: -x["ey"])

    out = {
        "val_date": val_date,
        "hs300_ey_pct": HS300_EY,
        "pe_limit": PE_LIMIT,
        "stats": stats,
        "passed": passed,
    }
    with open(os.path.join(CACHE, "screen_result.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("估值日期 %s ｜ 基准 沪深300 盈利收益率 %.2f%% → PE 上限 %.2f"
          % (val_date, HS300_EY, PE_LIMIT))
    print("全市场 %d 只" % stats["total"])
    print("  剔除 ST              %5d" % stats["st"])
    print("  剔除 PE 为负/缺失    %5d" % stats["no_pe"])
    print("  闸门1 盈利质量淘汰   %5d" % stats["gate1"])
    print("  闸门2 估值淘汰       %5d" % stats["gate2"])
    print("  闸门3 周期/数据不足  %5d" % stats["gate3"])
    print("  通过前三关           %5d" % stats["pass"])
    print()

    # 敏感性：基准变动时闸门 2 的通过数（其余条件不变）
    print("基准敏感性（仅闸门 2 变动）：")
    for b in (6.5, 7.0, 7.6, 8.0, 8.5, 9.0):
        n = sum(1 for pe in g1_pes if pe <= 100.0 / b)
        print("  沪深300 盈利收益率 %.1f%% → PE 上限 %5.2f → 通过 %4d 只"
              % (b, 100.0 / b, n))
    print()

    boards = {}
    for p in passed:
        boards[p["board"]] = boards.get(p["board"], 0) + 1
    print("通过前三关的板块分布：")
    for b, n in sorted(boards.items(), key=lambda x: -x[1])[:15]:
        print("  %-16s %3d" % (b, n))
    print("  其中周期股标记 %d 只、小市值（<50亿）%d 只"
          % (sum(1 for p in passed if p["g3"] == "周期股"),
             sum(1 for p in passed if p["small"])))
    print()

    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 30
    print("%-8s %-10s %-14s %7s %7s %7s %8s %7s %8s" %
          ("代码", "名称", "板块", "PE", "盈利%收益率", "超额pp", "净利同比", "ROE", "市值亿"))
    for p in passed[:top]:
        print("%-8s %-10s %-14s %7.2f %8.2f%% %+7.2f %+8.1f%% %7.2f %8.0f %s" %
              (p["code"], p["name"], p["board"][:12], p["pe"], p["ey"], p["vs"],
               p["sjltz"], p["roe"] or 0, p["mcap_yi"],
               ("小市值 " if p["small"] else "") + p["g3"]))

    write_reports(out)


def write_reports(out):
    """把结果写成 CSV 明细与 Markdown 报告。"""
    import csv
    rep_dir = os.path.join(ROOT, "reports")
    os.makedirs(rep_dir, exist_ok=True)
    csv_path = os.path.join(rep_dir, "scan_20261216.csv")
    cols = ["code", "name", "board", "pe", "ey", "vs", "pb", "sjltz", "roe",
            "roe_yoy", "gpm", "mcap_yi", "g3", "small"]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for p in out["passed"]:
            w.writerow({k: (round(p[k], 2) if isinstance(p[k], float) else p[k])
                        for k in cols})
    print("\n明细已写出 ->", csv_path)


if __name__ == "__main__":
    main()
