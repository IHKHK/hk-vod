# 📺 HK VOD Auto Updater | 點播源自動更新

以 [guoting/bh](https://framagit.org/guoting/bh) 為首嘅 TVBox 點播架構，定時更新並輸出 **多源 index**（每個來源保持自洽 spider/parses/rules），解決混合合併導致搜尋失效嘅問題。

## 🚀 訂閱地址（多源 index）

| 線路 | 鏈接 |
| :--- | :--- |
| **CDN (推薦)** | `https://cdn.jsdelivr.net/gh/IHKHK/hk-vod@main/vod.json` |
| **GitHub Raw** | `https://raw.githubusercontent.com/IHKHK/hk-vod/main/vod.json` |

單獨源：
- Guoting：`https://raw.githubusercontent.com/IHKHK/hk-vod/main/guoting.json`
- Duo：`https://raw.githubusercontent.com/IHKHK/hk-vod/main/duo.json`

## ✨ 特點

- **多源 index**：`vod.json` 為 TVBox `urls` index，可逐個切換來源
- **自洽 config**：每個來源獨立保留自己嘅 spider/parses/rules/sites（唔再混合）
- **自動 mirror**：guoting/duo 同步並改寫相對路徑為絕對 URL
- **合集展開**：noimank / collection (59 條) 展開加入 index（去重）
- **全自動**：GitHub Actions 每日 12:00 / 00:00 HKT 更新

## 🛠️ 自行部署

1. Fork 本倉
2. 啟用 Actions
3. 改 `vod.py` 嘅 `VOD_SOURCES` 加入來源
4. 手動觸發或等定時更新

## ⚠️ 免責聲明

僅供學習交流，不存儲任何視頻，所有來源均來自網際網路公開渠道。
