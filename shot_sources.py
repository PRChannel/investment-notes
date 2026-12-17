#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对数据来源网页截图存证。

每张截图顶部注入固定网址条（无头浏览器截图不含地址栏），
让截图自身携带"这是哪个网址、什么时候截的"证据。
"""
import json
import subprocess
import sys
import time

BAR_JS = """
(function(){
  var bar = document.createElement('div');
  bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:2147483647;' +
    'background:#1f2329;color:#fff;font:600 13px/1.5 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;' +
    'padding:8px 14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis';
  bar.innerHTML = '<span style="color:#8fb3d9">来源网址</span>\\u3000%s\\u3000' +
    '<span style="color:#9aa1ab">\\uff5c %s \\u00b7 \\u622a\\u56fe 2026-12-16</span>';
  document.body.appendChild(bar);
  document.body.style.paddingTop = '36px';
  window.scrollTo(0, 0);
  return 'ok';
})()
"""


KILL_JS = """
(function(){
  var kill = ['.login-modal','.modal-mask','.popup','.app-pop','.em-modal','#loginModal',
              '[class*="login-dialog"]','[class*="captcha"]','[class*="verify"]',
              '[class*="slide"]','[id*="captcha"]','[id*="verify"]'];
  kill.forEach(function(s){
    document.querySelectorAll(s).forEach(function(e){ e.style.display='none'; });
  });
  document.querySelectorAll('iframe').forEach(function(e){
    var r=e.getBoundingClientRect();
    if (r.width < 700 && r.height < 700 && r.width > 100) e.style.display='none';
  });
  document.querySelectorAll('div,section,span').forEach(function(e){
    var cs = getComputedStyle(e);
    if ((cs.position === 'fixed' || cs.position === 'absolute') &&
        parseInt(cs.zIndex || 0, 10) > 900) { e.style.display='none'; }
  });
  document.body.style.overflow = 'auto';
  document.documentElement.style.overflow = 'auto';
  return 'ok';
})()
"""


def ab(*args):
    r = subprocess.run(["agent-browser", *args], capture_output=True, text=True, timeout=180)
    return (r.stdout or "") + (r.stderr or "")


def shot(name, url, label, viewport=(1280, 1600), wait=5, scroll=0):
    print("== %s ==" % name)
    ab("open", url)
    time.sleep(wait)
    ab("set", "viewport", str(viewport[0]), str(viewport[1]))
    time.sleep(2)
    if scroll:
        ab("eval", "window.scrollTo(0,%d);'ok'" % scroll)
        time.sleep(2)
    ab("eval", KILL_JS)
    time.sleep(1)
    ab("eval", BAR_JS % (url.replace("'", ""), label))
    time.sleep(2)
    out = "img/%s.jpg" % name
    r = ab("screenshot", "--screenshot-format", "jpeg", "--screenshot-quality", "86", out)
    print("  ", r.strip().splitlines()[-1] if r.strip() else "(no output)")
    return out


if __name__ == "__main__":
    targets = json.load(open(sys.argv[1], encoding="utf-8"))
    for t in targets:
        try:
            shot(t["name"], t["url"], t["label"],
                 tuple(t.get("viewport", [1280, 1600])),
                 t.get("wait", 5), t.get("scroll", 0))
        except Exception as e:
            print("  FAIL %s: %s" % (t["name"], e))
    ab("close")
