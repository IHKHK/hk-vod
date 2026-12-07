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

def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✅ 已寫入 {path}", flush=True)

def main():
    index_urls = []
    seen = set()

    def add_url(url, name):
        if not url or url in seen:
            return
        seen.add(url)
        index_urls.append({"url": url, "name": name})

    for name, ref, base, kind in VOD_SOURCES:
        print(f"📥 正在載入 {name}: {ref}", flush=True)

        if kind == "config":
            config = fetch_json(ref)
            if not isinstance(config, dict) or not isinstance(config.get("sites"), list):
                print(f"⚠️ 跳過 {name}：無效 config", flush=True)
                continue
            # 遠端 config：index 直接用原始 URL（保證同原版完全一致，search 行為不變）
            # 本機 config：改寫相對路徑成絕對 URL 後 mirror 到 repo
            if ref.startswith("http"):
                add_url(ref, name)
                # 另存一份原樣參考（不改寫）
                write_json(f"{name}.json", config)
            else:
                config = rewrite_entry(config, base)
                out_name = f"{name}.json"
                write_json(out_name, config)
                add_url(RAW_BASE + out_name, name)
            continue

        if kind == "multi":
            collection = fetch_json(ref)
            if not isinstance(collection, dict):
                print(f"⚠️ 跳過 {name}：無效合集", flush=True)
                continue
            items = [(item.get("url"), item.get("name") or name)
                     for item in collection.get("urls", []) if item.get("url")]
            for url, label in items:
                add_url(url, label)
            print(f"   {name}: 加入 {len(items)} 條", flush=True)

    if not index_urls:
        print("❌ 沒有任何來源可用。", flush=True)
        raise SystemExit(1)

    write_json(VOD_OUTPUT, {"urls": index_urls})
    print(f"🎉 完成！index 共 {len(index_urls)} 條來源。", flush=True)

if __name__ == "__main__":
    main()
