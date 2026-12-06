import json
import requests
from concurrent.futures import ThreadPoolExecutor

# --- 設定區 ---

# 來源類型:
#   "config" — 直接有 sites 陣列嘅 TVBox 配置
#   "multi"  — 只有 urls 陣列嘅配置合集 (逐個 fetch 子配置)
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
        "https://raw.githubusercontent.com/IHKHK/hk-iptv/main/duo/",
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

# 輸出檔案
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

def url_base(url):
    """由 URL 推斷相對路徑 base (到最後一個 /)"""
    return url.rsplit("/", 1)[0] + "/"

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

def load_source(source):
    """載入來源，回傳 [(config, base), ...]"""
    name, ref, base, kind = source
    print(f"📥 正在載入 {name}: {ref}", flush=True)

    if kind == "multi":
        collection = fetch_json(ref)
        if not isinstance(collection, dict):
            return []
        sub_urls = [item.get("url") for item in collection.get("urls", []) if item.get("url")]
        results = []
        with ThreadPoolExecutor(max_workers=16) as pool:
            fetched = list(pool.map(fetch_json, sub_urls))
        for sub_url, sub_config in zip(sub_urls, fetched):
            if isinstance(sub_config, dict):
                results.append((sub_config, url_base(sub_url)))
        return results

    config = fetch_json(ref)
    return [(config, base)] if isinstance(config, dict) else []

def merge_configs(loaded):
    """合併多個 (config, base)，sites/lives 串聯 (按 key 去重)，top-level 取第一個"""
    merged = {}
    sites = []
    lives = []
    seen_keys = set()
    for config, base in loaded:
        if not merged:
            for key, value in config.items():
                if key in ("sites", "lives"):
                    continue
                merged[key] = rewrite_entry(value, base)
        for site in config.get("sites", []):
            site = rewrite_entry(site, base)
            key = site.get("key")
            if key and key in seen_keys:
                continue
            if key:
                seen_keys.add(key)
            sites.append(site)
        for life in config.get("lives", []):
            lives.append(rewrite_entry(life, base))

    merged["sites"] = sites
    if lives:
        merged["lives"] = lives
    return merged

def write_vod_json(config):
    with open(VOD_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    print(f"✅ 已寫入 {VOD_OUTPUT}", flush=True)

if __name__ == "__main__":
    loaded = []
    for source in VOD_SOURCES:
        loaded.extend(load_source(source))

    if not loaded:
        print("❌ 沒有任何來源載入成功。", flush=True)
        raise SystemExit(1)

    merged = merge_configs(loaded)
    write_vod_json(merged)
    print(
        f"🎉 完成！共 {len(merged.get('sites', []))} 個 VOD 站點"
        f"（{len(loaded)} 個子配置合併）。",
        flush=True,
    )