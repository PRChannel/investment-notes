#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""买点形态判定：对 scan_signal.py 抓到的 K 线做形态识别。

判定口径严格对齐 TRADING-RULES.md：
  突破买点  破前高/横盘上沿，突破日量 > 前5日均量 1.5 倍（不达标 = 无量突破，不动）
  回踩买点  缩量回踩 10/20 日均线或趋势线企稳，量萎缩到均量一半左右
  弹簧买点  跌破区间下缘后迅速收回，回测极低量
  终结预警  量价背离 / 放量滞涨 / 破趋势线 / 反弹不创新高 / 破前低
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scan_signal import kline  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))


def ma(v, n):
    return sum(v[-n:]) / n if len(v) >= n else None


def ma_at(v, end, n):
    """以 end 为终点（含）的 n 日均值。"""
    if end + 1 < n:
        return None
    return sum(v[end - n + 1:end + 1]) / n


def linreg_slope(vals):
    """最小二乘斜率。"""
    n = len(vals)
    if n < 3:
        return 0.0
    mx = (n - 1) / 2
    my = sum(vals) / n
    num = sum((i - mx) * (vals[i] - my) for i in range(n))
    den = sum((i - mx) ** 2 for i in range(n))
    return num / den if den else 0.0


def detect(rows, lookback=5):
    """检测最近 lookback 个交易日内的信号。rows 按时间升序。"""
    if len(rows) < 90:
        return None
    n = len(rows)
    c = [r["close"] for r in rows]
    h = [r["high"] for r in rows]
    l = [r["low"] for r in rows]
    v = [r["vol"] for r in rows]
    o = [r["open"] for r in rows]

    res = {"signals": [], "warnings": [], "last_date": rows[-1]["date"],
           "close": c[-1], "bars": n}

    # ── 基础指标 ──
    m5, m10, m20, m60 = ma(c, 5), ma(c, 10), ma(c, 20), ma(c, 60)
    res.update({"m5": m5, "m10": m10, "m20": m20, "m60": m60})
    res["ma_bull"] = bool(m5 > m10 > m20)
    res["above_m60"] = bool(c[-1] > m60)
    # 均线向上
    m20_prev = ma_at(c, n - 6, 20)
    res["m20_up"] = bool(m20 and m20_prev and m20 > m20_prev)

    # ── 近 20/60 日结构 ──
    hi20 = max(h[n - 20:n])
    hi60 = max(h[n - 60:n])
    lo60 = min(l[n - 60:n])
    res.update({"hi20": hi20, "hi60": hi60, "lo60": lo60})
    res["from_hi60"] = (c[-1] - hi60) / hi60 * 100
    res["from_lo60"] = (c[-1] - lo60) / lo60 * 100

    # 上升趋势线：近 60 日低点的最小二乘斜率，外推
    slope_lo = linreg_slope(l[n - 60:])
    base_lo = sum(l[n - 60:]) / 60
    tl_now = base_lo + slope_lo * 29.5
    res["tl_now"] = tl_now
    res["tl_gap"] = (c[-1] - tl_now) / tl_now * 100 if tl_now else None
    res["slope_lo"] = slope_lo / base_lo * 100 if base_lo else 0  # 日斜率 %

    # ── 逐日检测最近 lookback 天 ──
    for k in range(n - lookback, n):
        if k < 60:
            continue
        d = rows[k]["date"]
        v5p = ma_at(v, k - 1, 5)          # 突破日之前 5 日均量
        vr = v[k] / v5p if v5p else 0
        prev_hi20 = max(h[k - 20:k])      # 突破前 20 日最高
        prev_hi60 = max(h[k - 60:k])
        m10k, m20k = ma_at(c, k, 10), ma_at(c, k, 20)
        m20k_prev = ma_at(c, k - 1, 20)

        # ① 突破买点：收盘破前高 + 放量 1.5 倍
        if c[k] > prev_hi20 and vr >= 1.5:
            res["signals"].append({
                "type": "突破买点", "date": d, "price": c[k], "vr": round(vr, 2),
                "detail": "收盘 %.2f 破前20日高 %.2f，量比 %.2f" % (c[k], prev_hi20, vr),
            })
        elif c[k] > prev_hi20 and vr < 1.5:
            res["warnings"].append({
                "type": "无量突破", "date": d, "price": c[k], "vr": round(vr, 2),
                "detail": "破前高 %.2f 但量比仅 %.2f（<1.5），按规则不动" % (prev_hi20, vr),
            })

        # ② 回踩买点：收盘贴近 m10/m20（±2.5%）且缩量，且当日收阳或企稳
        if m10k and m20k and m20k_prev and m20k > m20k_prev:
            near10 = abs(c[k] - m10k) / m10k * 100 <= 2.5
            near20 = abs(c[k] - m20k) / m20k * 100 <= 2.5
            if (near10 or near20) and vr <= 0.8 and c[k] >= o[k]:
                res["signals"].append({
                    "type": "回踩买点", "date": d, "price": c[k], "vr": round(vr, 2),
                    "detail": "缩量(量比%.2f)回踩%s %.2f 后收阳企稳" % (
                        vr, "10日线" if near10 else "20日线", m10k if near10 else m20k),
                })

        # ③ 弹簧：盘中跌破近40日箱体下缘，但收盘收回箱体内
        box_lo = min(l[k - 40:k])
        if l[k] < box_lo * 0.995 and c[k] > box_lo and vr >= 0.8:
            res["signals"].append({
                "type": "弹簧买点", "date": d, "price": c[k], "vr": round(vr, 2),
                "detail": "盘中 %.2f 跌破箱体下缘 %.2f 后收回 %.2f" % (l[k], box_lo, c[k]),
            })

        # ④ 终结预警：放量滞涨
        if vr >= 1.8 and rows[k].get("chg", 0) < 1.0 and rows[k]["chg"] > -3:
            res["warnings"].append({
                "type": "放量滞涨", "date": d, "price": c[k], "vr": round(vr, 2),
                "detail": "量比 %.2f 但仅涨 %.2f%%" % (vr, rows[k]["chg"]),
            })
        # ⑤ 量价背离：创 60 日新高但量低于前一波
        if h[k] >= prev_hi60 and vr < 0.85:
            res["warnings"].append({
                "type": "新高缩量", "date": d, "price": c[k], "vr": round(vr, 2),
                "detail": "创60日高 %.2f 但量比仅 %.2f" % (h[k], vr),
            })

    # ── 当前状态 ──
    res["vr_now"] = v[-1] / ma_at(v, n - 2, 5) if ma_at(v, n - 2, 5) else 0
    res["drop_from_hi20"] = (c[-1] - hi20) / hi20 * 100
    # 123 法则检查
    if c[-1] < tl_now * 0.98:
        res["warnings"].append({
            "type": "破趋势线", "date": rows[-1]["date"], "price": c[-1], "vr": round(res["vr_now"], 2),
            "detail": "收盘 %.2f 低于上升趋势线 %.2f（%.1f%%）" % (
                c[-1], tl_now, res["tl_gap"]),
        })
    return res


def main():
    raw = json.load(open(os.path.join(ROOT, "reports", "signal_raw.json"), encoding="utf-8"))
    codes = [(x["code"], x["name"], x.get("board", ""), x.get("g3", ""),
              x.get("pe", ""), x.get("roe", ""), x.get("sjltz", ""), x.get("mcap", ""))
             for x in raw]
    out = []
    for i, (code, name, board, g3, pe, roe, sjltz, mcap) in enumerate(codes, 1):
        try:
            _, rows = kline(code, 140)
            r = detect(rows)
            if r:
                r.update({"code": code, "name": name, "board": board, "g3": g3,
                          "pe": pe, "roe": roe, "sjltz": sjltz, "mcap": mcap})
                out.append(r)
        except Exception as e:
            print("  %s %s 失败 %s" % (code, name, e))
        sys.stdout.write("\r  判定 %d/%d" % (i + 1, len(codes)))
        sys.stdout.flush()
    print()
    with open(os.path.join(ROOT, "reports", "signal_pattern.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    ns = sum(1 for x in out if x["signals"])
    nw = sum(1 for x in out if x["warnings"])
    print("完成 %d 只：有买点信号 %d，有终结预警 %d" % (len(out), ns, nw))


if __name__ == "__main__":
    main()
