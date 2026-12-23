#!/usr/bin/env python3
"""
每日同步 LiveContainer 源：查每个收录应用对应 GitHub 仓库的最新 release，
匹配 IPA 资产、核对包名，回写 apps.json 的版本号 / 发布日期 / 大小 / 下载直链。

原则：
- 安装包始终留在作者 Release 上，本脚本只更新指向作者 Release 的直链（套公益代理前缀），不转存 IPA。
- 不自动改写人工撰写的 localizedDescription / versionDescription / iconURL / subtitle / tintColor。
- 包名（bundleIdentifier）核对不一致、资产匹配不唯一或发布为 prerelease/draft 时，跳过该条并告警，不强行上线。
- 脚本只更新工作区的 apps.json；是否提交由 GitHub Actions 工作流判断 diff 后决定。

仅使用 Python 标准库，便于在 ubuntu-latest runner 上零依赖运行。
"""

import io
import json
import os
import plistlib
import re
import sys
import urllib.error
import urllib.request
import zipfile

APPS_JSON = "apps.json"
PROXY = "https://gh-proxy.com/"
API = "https://api.github.com"

# bundleIdentifier -> 同步规则
# prefix: 文件名需包含的小写关键字；exclude: 命中任一关键字即排除；ext: 资产扩展名
SYNC = {
    "me.ssus.gestaltedit1": {
        "owner": "frs0n", "repo": "GestaltEdit",
        "prefix": "gestaltedit", "exclude": ["lite", ".tipa"],
    },
    "cz.kolbi.wqfiles": {
        "owner": "kolbicz", "repo": "WQFiles",
        "prefix": "wqfiles", "exclude": ["trollstore", "lite", ".tipa"],
    },
    "app.local.iPadn": {
        "owner": "mengangs", "repo": "ipadn",
        "prefix": "ipadn", "exclude": ["lite"],
    },
    "mumu.pduola.WQManager": {
        "owner": "hseons", "repo": "WQManager",
        "prefix": "wqmanager",
        "exclude": ["hdmanager", "hdmanager-", ".sha256", "dsym", ".zip"],
    },
    "com.kianuni.Camlo": {
        "owner": "Kianuni", "repo": "Camlo",
        "prefix": "camlo", "exclude": ["lite"],
    },
}


def http_get(url: str) -> dict:
    """发起 GitHub API 请求，带可选的 GITHUB_TOKEN 提额。"""
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "lc-source-sync")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_ipa(assets: list, rule: dict) -> list:
    """按规则筛出候选 IPA 资产（可能 0 / 1 / 多个）。"""
    cands = []
    prefix = rule["prefix"]
    exclude = rule["exclude"]
    for a in assets:
        name = a["name"].lower()
        if not name.endswith(".ipa"):
            continue
        if prefix and prefix not in name:
            continue
        if any(x in name for x in exclude):
            continue
        cands.append(a)
    return cands


def read_main_bundle(data: bytes):
    """解包 IPA，返回主包 (bundleID, version)；排除 Watch 扩展包。"""
    z = zipfile.ZipFile(io.BytesIO(data))
    main_bid = None
    main_ver = None
    for n in z.namelist():
        if not n.endswith("Info.plist"):
            continue
        low = n.lower()
        if "/watch/" in low or "watchkitapp" in low or "/watch/" in n:
            continue
        try:
            d = plistlib.loads(z.read(n))
        except Exception:
            continue
        bid = d.get("CFBundleIdentifier")
        ver = d.get("CFBundleShortVersionString")
        if bid and main_bid is None:
            main_bid, main_ver = bid, ver
    return main_bid, main_ver


def strip_v(tag: str) -> str:
    return re.sub(r"^v", "", tag or "")


def sync_one(app: dict, rule: dict, logs: list) -> bool:
    """同步单个应用；返回是否改动了 apps.json。"""
    bid = app["bundleIdentifier"]
    owner, repo = rule["owner"], rule["repo"]
    rel_url = f"{API}/repos/{owner}/{repo}/releases/latest"

    try:
        rel = http_get(rel_url)
    except urllib.error.HTTPError as e:
        logs.append(f"  ! {app['name']}: 获取 latest release 失败 HTTP {e.code}，跳过")
        return False
    except Exception as e:
        logs.append(f"  ! {app['name']}: 获取 latest release 异常 {e}，跳过")
        return False

    if rel.get("prerelease") or rel.get("draft"):
        logs.append(f"  - {app['name']}: latest 为 prerelease/draft，跳过")
        return False

    cands = pick_ipa(rel.get("assets", []), rule)
    if len(cands) == 0:
        logs.append(f"  ! {app['name']}: 未匹配到 IPA 资产，跳过")
        return False
    if len(cands) > 1:
        names = [a["name"] for a in cands]
        logs.append(f"  ! {app['name']}: 匹配到多个 IPA {names}，为避免误选跳过")
        return False

    asset = cands[0]
    new_url = PROXY + asset["browser_download_url"]
    new_size = int(asset["size"])
    new_date = rel["published_at"]
    new_tag = strip_v(rel["tag_name"])

    # 大小与链接都与当前一致则视为未更新，无需下载核对，直接跳过。
    # 版本号不参与短路：避免 tag 与包内 CFBundleShortVersionString 不一致时误判。
    if app.get("size") == new_size and app.get("downloadURL") == new_url:
        logs.append(f"  = {app['name']}: 已是最新 {new_tag}")
        return False

    # 下载 IPA 核对包名（主包），包名不符则不上线。
    data = None
    try:
        req = urllib.request.Request(asset["browser_download_url"])
        req.add_header("User-Agent", "lc-source-sync")
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
    except Exception as e:
        logs.append(f"  ! {app['name']}: 下载 IPA 核对失败 {e}，跳过")
        return False

    check_bid, plist_ver = read_main_bundle(data)
    if check_bid and check_bid != bid:
        logs.append(f"  ! {app['name']}: 包名由 {bid} 变为 {check_bid}，跳过并请人工确认")
        return False

    new_version = plist_ver or new_tag
    old_version = app.get("version")
    app["version"] = new_version
    app["versionDate"] = new_date
    app["size"] = new_size
    app["downloadURL"] = new_url
    logs.append(f"  + {app['name']}: {old_version} -> {new_version} "
                f"({new_size} bytes, {asset['name']})")
    return True


def main() -> int:
    with open(APPS_JSON, encoding="utf-8") as f:
        source = json.load(f)

    apps = source.get("apps", [])
    logs = ["开始同步…"]
    changed = False
    unmatched = []

    for app in apps:
        bid = app["bundleIdentifier"]
        rule = SYNC.get(bid)
        if not rule:
            unmatched.append(app["name"])
            continue
        try:
            if sync_one(app, rule, logs):
                changed = True
        except Exception as e:  # 单条异常不影响其他条目
            logs.append(f"  ! {app['name']}: 未预期异常 {e}，跳过")

    for line in logs:
        print(line)

    if unmatched:
        print(f"  ~ 未配置同步规则（保留现有条目）: {', '.join(unmatched)}")

    if changed:
        # 写回，保持中文可读、缩进 2、末尾换行。
        with open(APPS_JSON, "w", encoding="utf-8") as f:
            json.dump(source, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("apps.json 已更新。")
    else:
        print("无版本更新。")

    return 0


if __name__ == "__main__":
    sys.exit(main())
