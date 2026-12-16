#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过 GitHub Git Data API 提交本地工作区到远端 main 分支（绕开 git 协议被阻断的问题）。

用法: python3 push_api.py ["提交说明"]
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = "PRChannel/investment-notes"
SKIP_DIRS = {".git", "__pycache__"}  # 注意：docs/ 必须上传，Pages 靠它


def token():
    out = subprocess.run(
        ["security", "find-internet-password", "-s", "github.com", "-w"],
        capture_output=True, text=True,
    )
    return out.stdout.strip()


def api(method, path, tok, data=None):
    url = "https://api.github.com" + path
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:500])
        raise


def main():
    msg = sys.argv[1] if len(sys.argv) > 1 else "chore: sync via API"
    tok = token()

    ref = api("GET", "/repos/%s/git/ref/heads/main" % REPO, tok)
    base_sha = ref["object"]["sha"]
    base_commit = api("GET", "/repos/%s/git/commits/%s" % (REPO, base_sha), tok)
    base_tree = base_commit["tree"]["sha"]
    print("base:", base_sha[:8])

    # 收集文件
    entries = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn == ".DS_Store":
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            with open(full, "rb") as f:
                blob = api("POST", "/repos/%s/git/blobs" % REPO, tok, {
                    "content": base64.b64encode(f.read()).decode(),
                    "encoding": "base64",
                })
            entries.append({
                "path": rel.replace(os.sep, "/"),
                "mode": "100755" if os.access(full, os.X_OK) else "100644",
                "type": "blob",
                "sha": blob["sha"],
            })
    print("blobs:", len(entries))

    # 远端存在但本地已删除的文件，标记删除（否则 GitHub Pages 会继续提供旧页面）
    local_paths = {e["path"] for e in entries}
    remote = api("GET", "/repos/%s/git/trees/%s?recursive=1" % (REPO, base_tree), tok)
    for item in remote.get("tree", []):
        if item["type"] == "blob" and item["path"] not in local_paths:
            # 保护：自定义域名文件绝不能删
            if item["path"] == "docs/CNAME":
                print("  跳过受保护文件:", item["path"])
                continue
            print("  删除远端残留:", item["path"])
            entries.append({
                "path": item["path"], "mode": "100644",
                "type": "blob", "sha": None,
            })

    tree = api("POST", "/repos/%s/git/trees" % REPO, tok, {
        "base_tree": base_tree, "tree": entries,
    })
    commit = api("POST", "/repos/%s/git/commits" % REPO, tok, {
        "message": msg, "tree": tree["sha"], "parents": [base_sha],
        "author": {"name": "PRChannel", "email": "anmaowangluo@gmail.com"},
    })
    api("PATCH", "/repos/%s/git/refs/heads/main" % REPO, tok, {
        "sha": commit["sha"], "force": False,
    })
    print("committed:", commit["sha"][:8], commit["html_url"])


if __name__ == "__main__":
    main()
