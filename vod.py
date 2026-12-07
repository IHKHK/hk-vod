import json
import requests
from concurrent.futures import ThreadPoolExecutor

# --- 設定區 ---

# 來源類型:
#   "config" — 直接有 sites 陣列嘅 TVBox 配置 (mirror 成獨立自洽 config)
#   "multi"  — 只有 urls 陣列嘅配置合集 (展開加入 index)
# 每個來源: (名稱, 來源 URL 或本機路徑, 相對路徑 base URL, 類型)
VOD_SOURCES = [
    (
        "guoting",
        "https://framagit.org/guoting/bh/-/raw/main/api.json?ref_type=heads",
        "https://framagit.org/guoting/bh/-/raw/main/",
        "config",
    ),
    (
        "duo",
        "duo/duo.json",
        "https://raw.githubusercontent.com/IHKHK/hk-vod/main/duo/",
        "config",
    ),
    (
        "noimank",
        "https://gitlab.com/noimank/tvbox/-/raw/main/tvboxmuti.json",
        None,
        "multi",
    ),
    (
        "collection",
        "vod_sources/multi.json",
        None,
        "multi",
    ),
]

# 呢個 repo 嘅 raw base (用於 index 指向本 repo 產生嘅 config)
RAW_BASE = "https://raw.githubusercontent.com/IHKHK/hk-vod/main/"
VOD_OUTPUT = "vod.json"

# --- 邏輯區 ---

def fetch_json(ref, timeout=15):
    """抓取 JSON (http 或本機)，回傳 dict 或 None"""
    try:
        if ref.startswith("http"):
            response = requests.get(ref, timeout=timeout)
            response.raise_for_status()
            return response.json()
        with open(ref, encoding="utf-8") as f:
            return json.load(f)
    except (requests.RequestException, json.JSONDecodeError, OSError):
        return None

def rewrite_relative(value, base):
    if isinstance(value, str) and value.startswith("./"):
        return base + value[2:]
    return value

def rewrite_entry(entry, base):
    if isinstance(entry, dict):
        return {k: rewrite_entry(v, base) for k, v in entry.items()}
    if isinstance(entry, list):
        return [rewrite_entry(v, base) for v in entry]
    return rewrite_relative(entry, base)

def url_base(url):
    return url.rsplit("/", 1)[0] + "/"

def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✅ 已寫入 {path}", flush=True)

GUOTING_ENGINES = {
    "csp_XBPQ", "csp_XYQHiker", "csp_XPath", "csp_XYQHikerAL", "csp_XPathMacFilter",
    "csp_XPathFilter", "csp_XYQBiu", "csp_AppYsV2",
}

def is_compatible_site(site, guoting_apis):
    api = str(site.get("api", ""))
    typ = site.get("type")
    if typ == 1:
        return True
    # drpy/js style
    if "drpy" in api or api.endswith(".js") or api.endswith(".py"):
        return True
    # generic engines supported by guoting spider
    if api in GUOTING_ENGINES:
        return True
    # csp supported by guoting spider (same api name exists in guoting)
    if api.startswith("csp_") and api in guoting_apis:
        return True
    # plain json ext sites with no csp api
    if not api.startswith("csp_") and api:
        return True
    return False

def merge_sites_into_base(base_config, extra_configs):
    """以 base_config(guoting) 為主，追加相容站點，key 去重"""
    merged = json.loads(json.dumps(base_config))  # deep copy
    seen_keys = set()
    sites = []
    for s in merged.get("sites", []):
        k = s.get("key")
        if k:
            if k in seen_keys:
                continue
            seen_keys.add(k)
        sites.append(s)
    guoting_apis = {str(s.get("api", "")) for s in merged.get("sites", [])}

    added = 0
    for cfg, base, name in extra_configs:
        for site in cfg.get("sites", []):
            site = rewrite_entry(site, base)
            k = site.get("key")
            if k and k in seen_keys:
                continue
            if not is_compatible_site(site, guoting_apis):
                continue
            if k:
                seen_keys.add(k)
            sites.append(site)
            added += 1
    merged["sites"] = sites
    return merged, added

def main():
    index_urls = []
    seen = set()

    def add_url(url, name):
        if not url or url in seen:
            return
        seen.add(url)
        index_urls.append({"url": url, "name": name})

    guoting_config = None
    guoting_base = None
    extra_configs = []  # (config, base, name) for migration

    for name, ref, base, kind in VOD_SOURCES:
        print(f"📥 正在載入 {name}: {ref}", flush=True)

        if kind == "config":
            config = fetch_json(ref)
            if not isinstance(config, dict) or not isinstance(config.get("sites"), list):
                print(f"⚠️ 跳過 {name}：無效 config", flush=True)
                continue

            if name == "guoting":
                guoting_config = config
                guoting_base = base
                add_url(ref, name)
                write_json(f"{name}.json", config)
                continue

            # 其他 config：mirror + 納入 migration
            mirrored = rewrite_entry(json.loads(json.dumps(config)), base) if base else config
            extra_configs.append((mirrored, base or "", name))
            if ref.startswith("http"):
                add_url(ref, name)
                write_json(f"{name}.json", config)
            else:
                out_name = f"{name}.json"
                write_json(out_name, mirrored)
                add_url(RAW_BASE + out_name, name)
            continue

        if kind == "multi":
            collection = fetch_json(ref)
            if not isinstance(collection, dict):
                print(f"⚠️ 跳過 {name}：無效合集", flush=True)
                continue
            items = [(item.get("url"), item.get("name") or name)
                     for item in collection.get("urls", []) if item.get("url")]
            # 加入 index
            for url, label in items:
                add_url(url, label)
            print(f"   {name}: 加入 {len(items)} 條", flush=True)

            # 並發抓取子 config 作 migration
            urls = [u for u, _ in items]
            with ThreadPoolExecutor(max_workers=16) as pool:
                fetched = list(pool.map(fetch_json, urls))
            ok = 0
            for (url, label), cfg in zip(items, fetched):
                if isinstance(cfg, dict) and isinstance(cfg.get("sites"), list):
                    extra_configs.append((cfg, url_base(url), label))
                    ok += 1
            print(f"   {name}: 可 migration 子配置 {ok}/{len(items)}", flush=True)

    if not index_urls:
        print("❌ 沒有任何來源可用。", flush=True)
        raise SystemExit(1)

    # 以 guoting 為主檔做 migration 合併
    if isinstance(guoting_config, dict):
        main_cfg, added = merge_sites_into_base(guoting_config, extra_configs)
        # main 用 guoting 原樣 top-level，但 sites 已合併；相對路徑要改成 guoting base
        # 注意：guoting base sites 本身可能有 ./ 相對路徑，要改寫
        main_cfg["sites"] = [rewrite_entry(s, guoting_base) if not str(s.get("api","")).startswith("http") else s for s in main_cfg["sites"]]
        # 更安全：全部改寫一次
        main_fixed = {}
        for k, v in main_cfg.items():
            if k == "sites":
                main_fixed[k] = [rewrite_entry(s, guoting_base) if any(str(x).startswith('./') for x in json.dumps(s, ensure_ascii=False).split('"')) else s for s in v]
            else:
                main_fixed[k] = rewrite_entry(v, guoting_base)
        # 簡化：直接整體改寫一次（guoting base）
        main_fixed = rewrite_entry(main_cfg, guoting_base)
        write_json("main.json", main_fixed)
        # 把 main 放 index 第一位
        main_url = RAW_BASE + "main.json"
        index_urls = [{"url": main_url, "name": "main(guoting主檔)"}] + [u for u in index_urls if u["url"] != main_url]
        print(f"🧩 main.json: guoting 主檔 + 合併相容站點 {added} 個，總 {len(main_fixed.get('sites',[]))} 站", flush=True)

    write_json(VOD_OUTPUT, {"urls": index_urls})
    print(f"🎉 完成！index 共 {len(index_urls)} 條來源。", flush=True)

if __name__ == "__main__":
    main()
