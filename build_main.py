#!/usr/bin/env python3
"""合併 guoting api.json + my_sources.json -> main.json / my.json

用法:
    python3 build_main.py            # 用本地 api.json（快）
    python3 build_main.py --refresh  # 先抓最新 guoting api.json 再合併

規則:
    - guoting api.json 係底（保留 spider/parses/rules/doh/hosts/flags/ijk/ads 等）
    - my_sources.json 嘅 sites 會合併入去，同 key 以你嘅為準
    - 重複站點（同 name+api，或同 api+ext）會跳過
    - my_sources.json 嘅 lives 按 url 去重合併
    - 加 site 必須兼容 guoting 嘅 spider.jar（type 3 csp_* / type 1 JSON API 等）
"""

import argparse
import copy
import json
import os
import urllib.request

API_URL = "https://framagit.org/guoting/bh/-/raw/main/api.json"
BASE_FILE = "api.json"
MY_FILE = "my_sources.json"
OUTPUTS = ("main.json", "my.json")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def fetch_api(url=API_URL):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def merge_sites(base_sites, my_sites):
    merged = [copy.deepcopy(s) for s in base_sites if isinstance(s, dict)]
    by_key = {}
    for i, site in enumerate(merged):
        if site.get("key"):
            by_key[site["key"]] = i

    added = overridden = skipped = 0
    for site in my_sites:
        if not isinstance(site, dict) or not site.get("api"):
            skipped += 1
            continue

        key = site.get("key")
        if key and key in by_key:
            merged[by_key[key]] = copy.deepcopy(site)
            overridden += 1
            continue

        duplicate = any(
            (x.get("name") == site.get("name") and x.get("api") == site.get("api"))
            or (
                site.get("ext")
                and x.get("api") == site.get("api")
                and x.get("ext") == site.get("ext")
            )
            for x in merged
        )
        if duplicate:
            skipped += 1
            continue

        merged.append(copy.deepcopy(site))
        if key:
            by_key[key] = len(merged) - 1
        added += 1

    return merged, added, overridden, skipped


def merge_lives(base_lives, my_lives):
    merged = [copy.deepcopy(l) for l in (base_lives or []) if isinstance(l, dict)]
    seen = {l.get("url") for l in merged if l.get("url")}

    added = skipped = 0
    for live in my_lives or []:
        if not isinstance(live, dict) or not live.get("url"):
            skipped += 1
            continue
        if live["url"] in seen:
            skipped += 1
            continue
        merged.append(copy.deepcopy(live))
        seen.add(live["url"])
        added += 1

    return merged, added, skipped


def main():
    parser = argparse.ArgumentParser(description="Build main.json from guoting api.json + my_sources.json")
    parser.add_argument("--refresh", action="store_true", help="先抓最新 guoting api.json")
    args = parser.parse_args()

    if args.refresh:
        cfg = fetch_api()
        dump_json(BASE_FILE, cfg)
        print(f"⬇️  已更新 {BASE_FILE}")

    if not os.path.exists(BASE_FILE):
        raise SystemExit(f"❌ 找不到 {BASE_FILE}，請先執行 --refresh")

    cfg = load_json(BASE_FILE)
    mine = load_json(MY_FILE) if os.path.exists(MY_FILE) else {}

    base_sites = cfg.get("sites") or []
    merged_sites, added, overridden, skipped = merge_sites(base_sites, mine.get("sites") or [])

    result = copy.deepcopy(cfg)
    result["sites"] = merged_sites

    base_lives = cfg.get("lives") or []
    if mine.get("lives"):
        merged_lives, live_added, live_skipped = merge_lives(base_lives, mine["lives"])
        result["lives"] = merged_lives
        print(f"📺 lives: +{live_added}（跳過 {live_skipped}）")

    overrides = mine.get("overrides") or {}
    for key, value in overrides.items():
        result[key] = value

    for output in OUTPUTS:
        dump_json(output, result)

    print(
        f"✅ sites: {len(merged_sites)} 站"
        f"（底 {len(base_sites)}，新增 {added}，覆蓋 {overridden}，跳過 {skipped}）"
    )
    print(f"✅ 已寫入 {' / '.join(OUTPUTS)}")


if __name__ == "__main__":
    main()
