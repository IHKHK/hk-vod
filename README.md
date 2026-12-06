# 📺 HK VOD Auto Updater | 點播源自動更新

以 [guoting/bh](https://framagit.org/guoting/bh) 為首嘅 TVBox 點播架構，定時合併多個 VOD 來源，輸出單一 `vod.json`。

## 🚀 訂閱地址

| 線路 | 鏈接 |
| :--- | :--- |
| **CDN (推薦)** | `https://cdn.jsdelivr.net/gh/IHKHK/hk-vod@main/vod.json` |
| **GitHub Raw** | `https://raw.githubusercontent.com/IHKHK/hk-vod/main/vod.json` |

## ✨ 特點

- **多源合併**：guoting / duo / noimank / collection (59 條) 等來源
- **並發抓取**：16 線程、15s timeout，快速更新
- **去重**：按 `key` 去重
- **相對路徑改寫**：每個來源用自身 base 改寫成絕對 URL
- **全自動**：GitHub Actions 每日 12:00 / 00:00 HKT 更新

## 🛠️ 自行部署

1. Fork 本倉
2. 啟用 Actions
3. 改 `vod.py` 嘅 `VOD_SOURCES` 加入來源
4. 手動觸發或等定時更新

## ⚠️ 免責聲明

僅供學習交流，不存儲任何視頻，所有來源均來自網際網路公開渠道。