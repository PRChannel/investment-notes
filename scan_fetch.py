#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全 A 股四道闸门扫描：抓取东方财富数据中心公开接口，结果缓存到 data/scan/。

闸门：
  1 盈利质量  净利同比为正，且 ROE 未连续下滑
  2 估值      盈利收益率 1/PE_TTM ≥ 沪深300 盈利收益率（基准 7.60%）
  3 股票性质  近 5 年净利不大起大落（周期股识别）
  4 退出条件  由本人写，脚本不判断

用法:
  python3 scan_fetch.py            # 抓取并缓存
  python3 scan_fetch.py --probe    # 只探测最新交易日与字段
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://datacenter-web.eastmoney.com/api/data/v1/get"
ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(ROOT, "data", "scan")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}

# 沪深300 盈利收益率基准（2026-12-16 快照值，随指数涨跌浮动）
HS300_EY_PCT = 7.60


def fetch(report, filt=None, columns="ALL", size=500, sort="SECURITY_CODE"):
    """翻页取回整个报表。返回 list[dict]。"""
    out, page, pages = [], 1, 1
    while page <= pages:
        params = {
            "reportName": report, "columns": columns, "pageSize": size,
            "pageNumber": page, "sortColumns": sort, "sortTypes": 1,
        }
        if filt:
            params["filter"] = filt
        url = API + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode())
        res = d.get("result") or {}
        pages = res.get("pages", 1)
        out.extend(res.get("data") or [])
        sys.stdout.write("\r  %s %s 第 %d/%d 页  累计 %d" %
                         (report, filt or "", page, pages, len(out)))
        sys.stdout.flush()
        page += 1
        time.sleep(0.12)
    print()
    return out


def save(name, rows):
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
    print("  saved %s.json  %d 行" % (name, len(rows)))


def load(name):
    p = os.path.join(CACHE, name + ".json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def probe():
    for dt in ("2026-12-16", "2026-12-15"):
        params = {
            "reportName": "RPT_VALUEANALYSIS_DET", "columns": "SECURITY_CODE,"
            "SECURITY_NAME_ABBR,TRADE_DATE,PE_TTM,PB_MRQ,TOTAL_MARKET_CAP,BOARD_NAME",
            "pageSize": 3, "pageNumber": 1, "sortColumns": "SECURITY_CODE", "sortTypes": 1,
            "filter": "(TRADE_DATE='%s')" % dt,
        }
        url = API + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode())
        res = d.get("result") or {}
        print(dt, "count=", res.get("count"), res.get("data"))


if __name__ == "__main__":
    if "--probe" in sys.argv:
        probe()
        sys.exit(0)

    # 1) 估值快照（最新交易日）
    val = None
    for dt in ("2026-12-16", "2026-12-15", "2026-12-12"):
        val = fetch("RPT_VALUEANALYSIS_DET", "(TRADE_DATE='%s')" % dt,
                    columns="SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,CLOSE_PRICE,"
                            "PE_TTM,PE_LAR,PB_MRQ,PS_TTM,TOTAL_MARKET_CAP,BOARD_NAME")
        if val:
            print("估值快照日期:", dt)
            save("valuation_%s" % dt, val)
            break

    # 2) 近 5 期业绩（净利同比 / ROE / 毛利率 / 归母净利）
    for rd in ("2026-09-30", "2026-06-30", "2026-03-31",
               "2025-12-31", "2025-09-30"):
        rows = fetch("RPT_LICO_FN_CPD", "(REPORTDATE='%s')" % rd,
                     columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORTDATE,"
                             "PARENT_NETPROFIT,TOTAL_OPERATE_INCOME,SJLTZ,YSTZ,"
                             "WEIGHTAVG_ROE,XSMLL,BPS,BASIC_EPS")
        save("fin_%s" % rd, rows)

    # 3) 近 5 年年报净利（周期股识别）
    for rd in ("2021-12-31", "2022-12-31", "2023-12-31", "2024-12-31", "2025-12-31"):
        rows = fetch("RPT_LICO_FN_CPD", "(REPORTDATE='%s')" % rd,
                     columns="SECURITY_CODE,SECURITY_NAME_ABBR,REPORTDATE,"
                             "PARENT_NETPROFIT,TOTAL_OPERATE_INCOME,SJLTZ,"
                             "WEIGHTAVG_ROE,XSMLL")
        save("fin_%s" % rd, rows)

    print("抓取完成 ->", CACHE)
