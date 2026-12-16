#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对给定标的清单做买点信号扫描（纯技术面 + 量价验证）。

方法论对齐 TRADING-RULES.md：
  突破买点  破前高/横盘上沿 + 突破日量 > 前5日均量1.5倍
  回踩买点  缩量回踩10/20日均线或趋势线，量萎缩到均量一半左右
  弹簧买点  跌破区间下缘后迅速收回，回测极低量
  终结预警  量价背离、放量滞涨、跌破趋势线、反弹不创新高

用法: python3 scan_signal.py reports/scan_20261216.csv
"""
import csv
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}


def symbol(code):
    """6位代码 -> 腾讯 symbol。sh 沪市 / sz 深市 / bj 北交所。"""
    c = code.strip()
    if c.startswith(("60", "68", "9")):
        return "sh" + c
    if c.startswith(("4", "8", "92")):
        return "bj" + c
    return "sz" + c


def kline(code, n=140):
    """腾讯前复权日K。返回 (name, rows)。"""
    sym = symbol(code)
    url = ("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?"
           "param=%s,day,,,%d,qfq" % (sym, n))
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        d = json.loads(r.read().decode())
    data = (d.get("data") or {}).get(sym) or {}
    kl = data.get("qfqday") or data.get("day") or []
    rows = []
    for p in kl:
        if len(p) < 6:
            continue
        try:
            rows.append({
                "date": p[0], "open": float(p[1]), "close": float(p[2]),
                "high": float(p[3]), "low": float(p[4]),
                "vol": float(p[5]),
            })
        except (ValueError, TypeError):
            continue
    # 补涨跌幅
    for i in range(1, len(rows)):
        prev = rows[i - 1]["close"]
        rows[i]["chg"] = (rows[i]["close"] - prev) / prev * 100 if prev else 0.0
    if rows:
        rows[0]["chg"] = 0.0
    name = ""
    qt = data.get("qt") or {}
    if qt.get(sym):
        name = qt[sym][1] if len(qt[sym]) > 1 else ""
    return name, rows


def ma(vals, n):
    if len(vals) < n:
        return None
    return sum(vals[-n:]) / n


def analyze(rows):
    """返回 dict：均线、量能、形态判定。"""
    if len(rows) < 60:
        return None
    c = [r["close"] for r in rows]
    v = [r["vol"] for r in rows]
    h = [r["high"] for r in rows]
    l = [r["low"] for r in rows]
    last = rows[-1]

    m5, m10, m20, m60 = ma(c, 5), ma(c, 10), ma(c, 20), ma(c, 60)
    v5 = ma(v, 5)
    v5_prev = sum(v[-10:-5]) / 5 if len(v) >= 10 else None
    v20 = ma(v, 20)
    vr = last["vol"] / v5 if v5 else None          # 当日量比（对前5日均量）
    vr20 = last["vol"] / v20 if v20 else None

    # 趋势结构：高低点是否逐级抬高
    hh20 = max(h[-21:-1])
    hh60 = max(h[-61:-1])
    ll20 = min(l[-21:-1])
    ll60 = min(l[-61:-1])
    # 近 60 日的阶段高低点
    idx_hi60 = h.index(max(h[-60:]), len(h) - 60)
    idx_lo60 = l.index(min(l[-60:]), len(l) - 60)

    # 上升通道判定：近 60 日低点抬高 + 均线多头
    ma_bull = m5 > m10 > m20 and c[-1] > m20
    above_m60 = c[-1] > m60 if m60 else False

    # 距离前高（突破判定用）
    gap_hh20 = (last["close"] - hh20) / hh20 * 100
    gap_hh60 = (last["close"] - hh60) / hh60 * 100

    # 趋势线：用近 60 日两个主要低点连线，外推到今天
    tl_now = None
    if idx_lo60 < len(l) - 5:
        # 找 idx_lo60 之后的最低点作为第二锚点
        seg = l[idx_lo60:]
        if len(seg) > 3:
            j = seg.index(min(seg[1:])) + idx_lo60
            if j > idx_lo60 and j < len(l) - 1:
                slope = (l[j] - l[idx_lo60]) / (j - idx_lo60)
                tl_now = l[idx_lo60] + slope * (len(l) - 1 - idx_lo60)
    tl_gap = (last["close"] - tl_now) / tl_now * 100 if tl_now else None

    # 回踩幅度：从近 20 日高点回落
    drop20 = (last["close"] - max(h[-20:])) / max(h[-20:]) * 100

    # 区间（近 40 日箱体）
    box_hi = max(h[-40:])
    box_lo = min(l[-40:])
    box_pos = (last["close"] - box_lo) / (box_hi - box_lo) * 100 if box_hi > box_lo else None

    # 量价背离：创新高但量低于前一波
    div = False
    if last["high"] >= hh60 and v5 and v5_prev:
        div = v5 < v5_prev * 0.85

    # 放量滞涨：量比高但涨幅小 / 长上影
    upper_shadow = (last["high"] - max(last["close"], last["open"])) / (last["high"] - last["low"]) * 100 \
        if last["high"] > last["low"] else 0
    stall = vr and vr > 1.8 and last["chg"] < 1.0

    return {
        "close": last["close"], "date": last["date"], "chg": last["chg"],
        "m5": m5, "m10": m10, "m20": m20, "m60": m60,
        "v5": v5, "v20": v20, "vr": vr, "vr20": vr20,
        "ma_bull": ma_bull, "above_m60": above_m60,
        "hh20": hh20, "hh60": hh60, "ll20": ll20, "ll60": ll60,
        "gap_hh20": gap_hh20, "gap_hh60": gap_hh60,
        "tl_now": tl_now, "tl_gap": tl_gap,
        "drop20": drop20, "box_hi": box_hi, "box_lo": box_lo, "box_pos": box_pos,
        "div": div, "stall": stall, "upper_shadow": upper_shadow,
        "idx_hi60": idx_hi60, "idx_lo60": idx_lo60,
        "low_lo60": min(l[-60:]), "high_hi60": max(h[-60:]),
        "bars": len(rows),
    }


def main(path):
    codes = []
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            codes.append((row["code"].strip(), row["name"].strip(),
                          row.get("board", ""), row.get("g3", ""),
                          row.get("pe", ""), row.get("roe", ""),
                          row.get("sjltz", ""), row.get("mcap_yi", "")))
    print("待扫描 %d 只" % len(codes))
    out = []
    for i, (code, name, board, g3, pe, roe, sjltz, mcap) in enumerate(codes, 1):
        try:
            nm, rows = kline(code)
            a = analyze(rows)
            if a:
                a.update({"code": code, "name": name or nm, "board": board,
                          "g3": g3, "pe": pe, "roe": roe, "sjltz": sjltz,
                          "mcap": mcap})
                out.append(a)
        except Exception as e:
            sys.stdout.write("\n  %s %s 失败: %s\n" % (code, name, e))
            time.sleep(1.5)
        sys.stdout.write("\r  进度 %d/%d  已得 %d" % (i, len(codes), len(out)))
        sys.stdout.flush()
        time.sleep(0.25)
    print()
    with open(os.path.join(ROOT, "reports", "signal_raw.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print("已保存 reports/signal_raw.json  %d 条" % len(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "reports/scan_20261216.csv")
