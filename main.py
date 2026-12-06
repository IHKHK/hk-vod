import requests
import re
import datetime
from concurrent.futures import ThreadPoolExecutor
from opencc import OpenCC

# 初始化繁簡轉換器
cc = OpenCC('s2t')

# --- 設定區 ---

# 1. 來源列表
SOURCE_URLS = [
    "https://raw.githubusercontent.com/imDazui/Tvlist-awesome-m3u-m3u8/refs/heads/master/m3u/1300%E4%B8%AA%E7%9B%B4%E6%92%AD%E6%BA%90%E5%85%A8%E9%83%A8%E6%9C%89%E6%95%88%E3%80%90%E5%85%A8%E9%83%A84k%E8%80%81%E7%94%B5%E8%84%91%E5%88%AB%E7%94%A8%E3%80%91.m3u8",
    "https://raw.githubusercontent.com/imDazui/Tvlist-awesome-m3u-m3u8/refs/heads/master/m3u/5000%E4%B8%AA%E7%9B%B4%E6%92%AD%E6%BA%90%E5%85%A8%E9%83%A8%E6%9C%89%E6%95%88.m3u",
    "https://raw.githubusercontent.com/imDazui/Tvlist-awesome-m3u-m3u8/refs/heads/master/m3u/%E6%88%91%E7%9A%84%E6%92%AD%E6%94%BE%E6%BA%90.m3u8",
    "https://raw.githubusercontent.com/suxuang/myIPTV/refs/heads/main/ipv4.m3u",
    "https://raw.githubusercontent.com/fanmingming/live/main/tv/m3u/ipv6.m3u",
    "https://raw.githubusercontent.com/Guovin/iptv-api/refs/heads/gd/output/result.m3u",
    "https://raw.githubusercontent.com/YueChan/Live/main/IPTV.m3u",
    "https://raw.githubusercontent.com/Kimentanm/aptv/master/m3u/iptv.m3u",
    "https://raw.githubusercontent.com/yuanzl77/IPTV/main/live.m3u",
    "https://iptv-org.github.io/iptv/countries/hk.m3u",
    "https://raw.githubusercontent.com/joevess/IPTV/main/home.m3u8",
    "https://raw.githubusercontent.com/YanG-1989/m3u/main/Gather.m3u",
    "https://raw.githubusercontent.com/iptv-org/iptv/refs/heads/master/streams/hk.m3u",
    "https://raw.githubusercontent.com/Free-TV/IPTV/refs/heads/master/playlists/playlist_hong_kong.m3u8",
    "https://raw.githubusercontent.com/vbskycn/iptv/refs/heads/master/tv/iptv4.m3u",
    "https://epg.pw/test_channels_hong_kong.m3u",
    "https://raw.githubusercontent.com/hujingguang/ChinaIPTV/main/cnTV_AutoUpdate.m3u8",
    "https://raw.githubusercontent.com/MercuryZz/IPTVN/refs/heads/Files/GAT.m3u",
    "https://cdn.qd.je/live.m3u"
]

ALL_LIVE_SOURCE = "https://iptv-org.github.io/iptv/index.m3u"
REPLAY_SOURCE = "https://iptv.yang-1989.xyz/playlist.m3u"
REPLAY_GROUPS = {
    "•中國「Relay」": "China",
    "•台灣「Relay」": "Taiwan Replay",
    "•香港「Relay」": "Hong Kong",
}
JAPAN_SOURCE = "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_japan.m3u8"
KOREA_SOURCE = "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_korea.m3u8"
TAIWAN_SOURCE = "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_taiwan.m3u8"
SAMSUNGTVPLUS_SOURCE = "https://raw.githubusercontent.com/BuddyChewChew/app-m3u-generator/refs/heads/main/playlists/samsungtvplus_all.m3u"
COUNTRY_GROUP_SOURCES = [
    (SAMSUNGTVPLUS_SOURCE, "Canada", "Canada"),
    (SAMSUNGTVPLUS_SOURCE, "United States", "United States"),
]
IYOUHUN_SOURCE = "https://www.iyouhun.com/tv/zb"
IPTV445_SOURCE = "https://iptv.445569.xyz/live.m3u"
IPTV445_HK_GROUP = "🔥港澳台频道[普通]"
# 445569 普通 group 內，名稱對應 Hong Kong 既有頻道嘅改名
IPTV445_HK_NAME_MAP = {
    "翡翠台": "翡翠台",
    "TVB Plus": "TVB Plus",
    "TVB星河": "TVB星河",
    "RTHK31": "RTHK31",
    "RTHK32": "RTHK32",
    "HOY76": "HOY TV",
    "HOY77": "HOY 資訊台",
    "HOY78": "HOY 國際財經台",
}
SUXUANG_SOURCE = "https://raw.githubusercontent.com/suxuang/myIPTV/main/ipv4.m3u"
SUXUANG_HK_GROUP = "港澳代理"
# suxuang 港澳代理 group 內，名稱統一 (源用簡體/別名)
SUXUANG_HK_NAME_MAP = {
    "翡翠台 backup": "翡翠台",
    "RHK 31": "RTHK31",
    "RHK 32": "RTHK32",
    "J2": "TVB Plus",
    "Viu6": "ViuTVsix",
    "VIUTV1": "ViuTV",
    "iNews新聞台": "Now新聞台",
    "HOY資訊台": "HOY 資訊台",
}
ALLOWED_COUNTRIES = {"US", "CA", "UK", "GB", "HK", "CN", "TW", "JP", "KR"}
COUNTRIES_SOURCE = "https://iptv-org.github.io/api/countries.json"
EXCLUDED_ENTRY_TERMS = (
    "latin america",
    "french",
    "german",
    "hispanic",
    "latin",
    "espanol",
    "español",
    "czech",
)
EXCLUDED_GROUPS = {"Shop", "Auto"}
# 已知失效 (403/timeout) 嘅 URL，每次更新自動剔除
BLOCKED_URLS = {
    "https://hoytv-live-stream.hoy.tv/ch77/index-fhd.m3u8",
    "https://hoytv-live-stream.hoy.tv/ch78/index-fhd.m3u8",
    "http://173.208.234.146/live/nowxw.m3u8",
    "http://mag.trexlive.me:80/play/live.php?extension=ts&mac=00:1A:79:06:9A:77&stream=153399",
    "http://74.91.26.218:82/live/inews.m3u8",
    "http://iactive-clink.com:8081/live/yifaTV-007.m3u8",
    "http://main.light-ott.net:80/play/live.php?extension=ts&mac=00:1B:79:42:10:51&stream=1495601",
    "http://mag.trexlive.me:80/play/live.php?extension=ts&mac=00:1A:79:72:F3:F0&stream=153399",
    "http://116.77.33.98:44330/tsfile/live/1009_1.m3u8?key=txiptv&playlive=0&authid=0",
    "http://31.43.191.125:8080/restream/restream/34560",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=fct3",
    "http://218.206.193.218:8888/hls/66/index.m3u8",
    "http://zmgd.zyrnet.com:8888/hls/110/index.m3u8",
    "http://219.145.93.74:10000/tsfile/live/1002_1.m3u8?key=txiptv&playlive=1&authid=0",
    "https://7612-5516-affc-d88b.kylintv.tv/live/pxinhd_iphone.m3u8",
    "http://173.208.234.146/live/fhzw.m3u8",
    "http://31.43.191.125:8080/restream/restream/34629",
    "http://218.206.193.218:8888/hls/67/index.m3u8",
    "http://mag.trexlive.me:80/play/live.php?extension=ts&mac=00:1A:79:7E:2F:ED&stream=114695",
    "http://zmgd.zyrnet.com:8888/hls/109/index.m3u8",
    "http://173.208.234.146/live/fhzx.m3u8",
    "http://31.43.191.125:8080/restream/restream/34641",
    "http://173.208.234.146/live/fhxg.m3u8",
    "http://php.jdshipin.com/TVOD/iptv.php?id=huali2",
    "http://r.jdshipin.com/ZQ4kN",
    "http://php.jdshipin.com/TVOD/iptv.php?id=mzt2",
    "http://116.77.33.98:44330/tsfile/live/1012_1.m3u8?key=txiptv&playlive=0&authid=0",
    "https://rthklive2-lh.akamaihd.net/i/rthk32_1@168450/index_2052_av-b.m3u8",
    "http://r.jdshipin.com/CkuBd",
    "http://php.jdshipin.com/TVOD/iptv.php?id=wxxw",
    "http://ottproxy2.ist.ooo/livehls/MOB-U1-NO/01.m3u8",
    "http://ottproxy2.ist.ooo/livehls/MOB-U1-NO/02.m3u8",
    "http://ottproxy2.ist.ooo/livehls/MOB-U1-NO/03.m3u8",
    "http://31.43.191.125:8080/restream/restream/34848",
    "http://r.jdshipin.com/qClQf",
    "http://r.jdshipin.com/qrfbg",
    "http://r.jdshipin.com/n90gt",
    "http://r.jdshipin.com/GeWKr",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=fct4",
    "http://116.77.33.98:44330/tsfile/live/1008_1.m3u8?key=txiptv&playlive=0&authid=0",
    "http://45.192.97.170:8880/play/1215.m3u8",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=j1",
    "https://v3.mediacast.hk/webcast/bshdlive-pc/playlist.m3u8",
    "http://r.jdshipin.com/sFw4S",
    "http://php.jdshipin.com/TVOD/iptv.php?id=hoytv",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=rthk31",
    "http://php.jdshipin.com:8880/TVOD/iptv.php?id=rthk32",
    "http://r.jdshipin.com/Nr5jq",
    "http://php.jdshipin.com/TVOD/iptv.php?id=j2",
    "http://r.jdshipin.com/vSJvl",
    "http://r.jdshipin.com/TcKr2",
    "http://php.jdshipin.com/TVOD/iptv.php?id=viutv2",
    "https://live.catvod.com/catvod_com.php?id=pearl_twn&token=05d8fe589f67caed6b7b614f78116089c6b230145b67baa03591e97c6647654e%3A1756452263",
    "http://cm61-10-2-143.hkcable.com.hk/live_freedirect/freehd209_h.live/chunklist_w1949275579.m3u8",
    "http://183.237.95.108:9901/tsfile/live/1103_1.m3u8?key=txiptv&playlive=0&authid=0",
    "http://api.kkitv.itv888.vip:8080/streams/48uxa7dlbga/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/91wc8xdtj8/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/au9u4ktua3t/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/bvdslcl5cts/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/emzampd6m1i/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/i76tznm59xp/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/jutaw8wu0j9/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/mty4v56ud39/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/o0ey7z1y0y/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/o6fp2zqodp/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/qi0oiujn7hh/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/vny1wblsnch/index.m3u8",
    "http://api.kkitv.itv888.vip:8080/streams/wzt3qbit80m/index.m3u8",
    "http://iptv.4666888.xyz/iptv2A.php?id=19",
    "http://iptv.4666888.xyz/iptv2A.php?id=29",
    "http://iptv.4666888.xyz/iptv2A.php?id=30",
    "http://iptv.4666888.xyz/iptv2A.php?id=31",
    "http://iptv.4666888.xyz/iptv2A.php?id=34",
    "http://iptv.4666888.xyz/iptv2A.php?id=45",
    "http://mag.trexlive.me:80/play/live.php?extension=ts&mac=00:1A:79:7E:2F:ED&stream=153399",
    "http://mag.trexlive.me:80/play/live.php?extension=ts&mac=00:1A:79:7E:2F:ED&stream=156407",
    "http://r.jdshipin.com/0Rp07",
    "http://r.jdshipin.com/NfC0f",
    "http://r.jdshipin.com/Voac4",
    "http://r.jdshipin.com/cCCzW",
    "http://r.jdshipin.com/sXuuD",
    "http://r.jdshipin.com/thuYX",
    "http://r.jdshipin.com/yDoTN",
    "https://cdn11.163189.xyz/163189/hoy76",
    "https://rthklive1-lh.akamaihd.net/i/rthk31_1@167495/index_2052_av-b.m3u8",
}
PRIORITY_GROUPS = ["Hong Kong", "macau", "China", "Taiwan", "Japan", "Korea", "United States", "Canada"]
# 同名頻道統一 logo (name -> logo URL)，套用於 Hong Kong / China / Taiwan
LOGO_OVERRIDES = {
    "翡翠台": "https://iptv.yang-1989.xyz/logo/翡翠台.webp",
    "翡翠台4K": "https://iptv.yang-1989.xyz/logo/翡翠台4K.webp",
    "明珠台": "https://iptv.yang-1989.xyz/logo/明珠台.webp",
    "無綫新聞台": "https://iptv.yang-1989.xyz/logo/無綫新聞台.webp",
    "無線新聞台": "https://iptv.yang-1989.xyz/logo/無綫新聞台.webp",
    "TVB無線新聞": "https://iptv.yang-1989.xyz/logo/無綫新聞台.webp",
    "有線新聞": "https://iptv.yang-1989.xyz/logo/有線新聞.webp",
    "鳳凰中文": "https://iptv.yang-1989.xyz/logo/凤凰中文台.webp",
    "鳳凰資訊": "https://iptv.yang-1989.xyz/logo/凤凰资讯台.webp",
    "鳳凰香港": "https://iptv.yang-1989.xyz/logo/凤凰香港台.webp",
    "HOY TV": "https://iptv.yang-1989.xyz/logo/HOY TV.webp",
    "HOY 資訊台": "https://iptv.yang-1989.xyz/logo/HOY 資訊台.webp",
    "HOY 國際財經台": "https://iptv.yang-1989.xyz/logo/HOY 資訊台.webp",
    "ViuTV": "https://iptv.yang-1989.xyz/logo/ViuTV.webp",
    "ViuTVsix": "https://iptv.yang-1989.xyz/logo/ViuTVsix.webp",
    "TVB Plus": "https://iptv.yang-1989.xyz/logo/TVB Plus.webp",
    "RTHK31": "https://iptv.yang-1989.xyz/logo/RTHK31.webp",
    "RTHK32": "https://iptv.yang-1989.xyz/logo/RTHK32.webp",
}
# 香港頻道名稱統一 (移除 字幕/官方/電台/回看/Relay 等後綴，及常見別名)
NAME_OVERRIDES = {
    "明珠台(字幕)": "明珠台",
    "明珠台(WebVTT字幕)": "明珠台",
    "明珠台「Relay」": "明珠台",
    "TVB明珠台": "明珠台",
    "TVB Plus(字幕)": "TVB Plus",
    "TVB Plus(WebVTT字幕)": "TVB Plus",
    "TVB Plus「Relay」": "TVB Plus",
    "翡翠台4K(字幕)": "翡翠台4K",
    "翡翠台(字幕)": "翡翠台",
    "翡翠台(WebVTT字幕)": "翡翠台",
    "翡翠台「Relay」": "翡翠台",
    "Now直播台「Relay」": "Now直播台",
    "鳳凰衛視·資訊「72小時回看」": "鳳凰資訊",
    "TVB無線新聞": "TVB無線新聞",
    "無線新聞台": "TVB無線新聞",
    "無線新聞": "TVB無線新聞",
    "無綫新聞台": "TVB無線新聞",
    "無綫新聞": "TVB無線新聞",
    "無綫新聞台「Relay」": "TVB無線新聞",
    "Now新聞台「Relay」": "Now新聞台",
    "NOW新聞": "Now新聞台",
    "NOW新聞台": "Now新聞台",
    "NOW NEWS": "Now新聞台",
    "ViuTV「Relay」": "ViuTV",
    "ViuTVsix「Relay」": "ViuTVsix",
    "HOY78": "HOY 資訊台",
    "HOY資訊台": "HOY 資訊台",
    "港台電視31 (官方)": "港台電視31",
    "港台電視31": "RTHK31",
    "港台電視32": "RTHK32",
    "RTHK31": "RTHK31",
    "RTHK32": "RTHK32",
    "鳳凰衛視·中文「72小時回看」": "鳳凰中文",
    "AM864「電台」": "AM864",
    "雷霆881「電台」": "雷霆881",
    "叱吒903「電台」": "叱咤903",
    "PopC「Relay」": "PopC",
    "Love Nature 4K「Relay」": "Love Nature 4K",
    "Now Sports 精選「Relay」": "Now Sports 精選",
    "澳視澳門「官方」": "澳視澳門",
    "澳門Macau「官方」": "澳門Macau",
    "有線新聞": "HOY 有線新聞",
}

# 2. 包含關鍵字 (必須包含這些字才抓取)
KEYWORDS = [
    "ViuTV", "HOY", "RTHK", "Jade", "Pearl", "J2", "J5", "Now", "TVB Plus", "TVBPlus", "TVB+",
    "无线", "無線", "有线", "有線", "翡翠", "明珠", "港台", 
]

# 3. 黑名單關鍵字 (包含這些字的一律丟棄)
BLOCK_KEYWORDS = [
    # 來自你的日誌分析 (美國/英語台)
    "FOX", "Pluto", "Local", "NBC", "CBS", "ABC", "AXS", "Snowy", 
    "Reuters", "Mirror", "ET Now", "The Now", "Right Now", "News Now",
    "Chopper", "Wow", "UHD", "8K", "Career", "Comics", "Movies",
    "CBTV",
    
    # 來自你的日誌分析 (大陸/澳門台)
    "浙江", "杭州", "西湖", "廣東", "珠江", "大灣區", # 排除 "杭州西湖明珠"
    "澳門", "Macau", "有線 CH", "互動新聞",           # 排除澳門有線
    "CCTV", "CGTN", "鳳凰", "凤凰", "華麗", "星河", "延时", "測試", "iHOY", "福建"
]

# 4. 【已更新】頻道排序優先級 (越上面越靠前)
ORDER_KEYWORDS = [
    "翡翠", "無線新聞", "明珠", "J2", "J5", "財經",  # TVB系列
    "ViuTV", "Viutv", "VIUTV", "ViuTV 6", "ViuTVsix",  # Viu系列 (包含你加入的大小寫變體)
    "HOY", "奇妙", "有線",                         # HOY/Cable系列
    "港台電視31", "RTHK 31",                      # RTHK系列
    "港台電視32", "RTHK 32",
    "Now新聞", "Now直播"                          # Now系列
]

# 5. 必備的官方/穩定源
STATIC_CHANNELS = [
    {"name": "港台電視31", "url": "https://rthklive1-lh.akamaihd.net/i/rthk31_1@167495/index_2052_av-b.m3u8"},
    {"name": "港台電視32", "url": "https://rthklive2-lh.akamaihd.net/i/rthk32_1@168450/index_2052_av-b.m3u8"}
]

# 6. catvod 香港頻道 (名稱已統一)
CATVOD_HK_CHANNELS = [
    {"name": "翡翠台", "url": "https://live.catvod.com/catvod_com.php?id=jade_twn&token=e960bb618ea13130f68a84fac9f5584730243dd87530ef8a784e37ca7787556f%3A1756452263"},
    {"name": "翡翠台", "url": "https://live.catvod.com/catvod_com.php?id=Jade_xue&token=66c3b3b629239f5493a8171c01696aa93b548da5225aac09547018d1a3261052%3A1756452263"},
    {"name": "Now新聞台", "url": "https://live.catvod.com/catvod_com.php?id=inews_twn&token=50f0a210fbbd9e81d8bbefb59e40784227e2e34222381983f3fa9ce4e9175641%3A1756452263"},
    {"name": "TVB Plus", "url": "https://live.catvod.com/catvod_com.php?id=j2_twn&token=a57bd05a43adb4b8e00a2c1665cbadf1e1f98089020116a8da1c01206a78874a%3A1756452263"},
    {"name": "明珠台", "url": "https://live.catvod.com/catvod_com.php?id=pearl_twn&token=05d8fe589f67caed6b7b614f78116089c6b230145b67baa03591e97c6647654e%3A1756452263"},
    {"name": "鳳凰香港", "url": "https://live.catvod.com/catvod_com.php?id=hkphoenix_twn&token=46490ebd3bd0fde1e9614f9b1ea9666fe8422c8716f328efac87347e69e74474%3A1756452263"},
    {"name": "HOY 資訊台", "url": "https://live.catvod.com/catvod_com.php?id=hoycaijing_twn&token=f680bca24d2341758f93155f999108511fb0640c9a63da71c4dc1519f880f082%3A1756452263"},
    {"name": "RTHK31", "url": "https://live.catvod.com/catvod_com.php?id=rhk31_twn&token=137796001d5980c888362ca3457fc9f554ea1cf2da19922704954a566443c3e2%3A1756452263"},
    {"name": "ViuTV", "url": "https://live.catvod.com/catvod_com.php?id=viu1_twn&token=d04f1656e3f70080a3f464f287f3f78d889878612de2a305b71d23904fa65981%3A1756452263"},
    {"name": "RTHK32", "url": "https://live.catvod.com/catvod_com.php?id=rhk32_twn&token=813d63cf8fbda9a8d39c0c0ea7e2fb7c99d553ad041e56433f3e75dbca9303da%3A1756452263"},
    {"name": "鳳凰衛視", "url": "https://live.catvod.com/catvod_com.php?id=phoenixtv_hd&token=2d57a281d2dea31f6f73dd9b32a8fcabd22a9b073a911f0ef8e492b19c347910%3A1756452263"},
    {"name": "鳳凰資訊", "url": "https://live.catvod.com/catvod_com.php?id=phoenixinfo_hd&token=161525b90a13ba0397a5ced85887098c862bbe2e2f77abf9094485cf00860d14%3A1756452263"},
    {"name": "ViuTVsix", "url": "https://live.catvod.com/catvod_com.php?id=viusix_twn&token=9379609b527f050614eb8a162c347dd9eea20b2c495a89bb596d556014af58dc%3A1756452263"},
]

# --- 邏輯區 ---

def check_url(url):
    """檢測鏈接是否有效 (並發 + 短 timeout)"""
    try:
        response = requests.get(url, timeout=2, stream=True)
        return response.status_code == 200
    except:
        return False

def check_urls(channels, workers=32):
    """並發檢測多個頻道，回傳有效嘅頻道列表 (保持原順序)"""
    results = [False] * len(channels)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(check_url, ch["url"]): index
            for index, ch in enumerate(channels)
        }
        for future, index in future_map.items():
            results[index] = future.result()
    return [ch for ch, ok in zip(channels, results) if ok]

def filter_dead_urls(content, workers=32):
    """並發檢測所有 entry 嘅 URL，剔除無回應 (非 200) 嘅頻道"""
    lines = content.splitlines()
    first_entry = next(
        (index for index, line in enumerate(lines) if line.startswith("#EXTINF")),
        len(lines),
    )
    header = lines[:first_entry]
    entries = get_m3u_entries(content)

    def entry_url(entry):
        return next((l.strip() for l in entry if l.strip().startswith("http")), "")

    urls = [entry_url(e) for e in entries]
    results = [False] * len(entries)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {pool.submit(check_url, u): i for i, u in enumerate(urls) if u}
        for future, index in future_map.items():
            results[index] = future.result()

    kept = [e for e, ok in zip(entries, results) if ok]
    removed = len(entries) - len(kept)
    print(f"🔗 連線檢測: 保留 {len(kept)} / 剔除 {removed} 個失效頻道。", flush=True)
    return "\n".join(header + [line for entry in kept for line in entry])

def get_sort_key(item):
    name = item["name"]
    return (0 if re.search(r'[\u4e00-\u9fff]', name) else 1, name.casefold())

def sort_m3u_entries(content):
    header = []
    entries = []
    current_entry = None

    for line in content.splitlines():
        if line.startswith("#EXTINF"):
            if current_entry:
                entries.append(current_entry)
            current_entry = [line]
        elif current_entry:
            current_entry.append(line)
        else:
            header.append(line)

    if current_entry:
        entries.append(current_entry)

    def entry_sort_key(entry):
        group = re.search(r'group-title="([^"]*)"', entry[0])
        group_name = group.group(1) if group else ""
        try:
            group_order = (0, PRIORITY_GROUPS.index(group_name), 0)
        except ValueError:
            chinese_first = 0 if re.search(r'[\u4e00-\u9fff]', group_name) else 1
            group_order = (1, chinese_first, group_name.casefold())
        return (*group_order, get_sort_key({"name": entry[0].split(",", 1)[-1]}))

    entries.sort(key=entry_sort_key)
    return "\n".join(header + [line for entry in entries for line in entry])

def get_m3u_entries(content):
    entries = []
    current_entry = None

    for line in content.splitlines():
        if line.startswith("#EXTINF"):
            if current_entry:
                entries.append(current_entry)
            current_entry = [line]
        elif current_entry:
            current_entry.append(line)

    if current_entry:
        entries.append(current_entry)
    return entries

def get_excluded_feed_countries():
    try:
        response = requests.get(COUNTRIES_SOURCE, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法讀取國家資料: {e}", flush=True)
        return set()

    return {
        country["name"].casefold()
        for country in response.json()
        if country["code"] not in ALLOWED_COUNTRIES
    }

def is_allowed_country_entry(entry, excluded_feed_countries):
    metadata = entry[0]
    tvg_id = re.search(r'tvg-id="([^"]+)"', metadata)
    if tvg_id:
        tvg_id_value = tvg_id.group(1)
        feed_country = tvg_id_value.partition("@")[2].casefold()
        if feed_country in excluded_feed_countries:
            return False

        country = re.search(r'\.([a-z]{2})(?:@|$)', tvg_id_value, re.IGNORECASE)
        if country and country.group(1).upper() in ALLOWED_COUNTRIES:
            return True

    tvg_country = re.search(r'tvg-country="([^"]+)"', metadata)
    return bool(tvg_country and tvg_country.group(1).upper() in ALLOWED_COUNTRIES)

def filter_allowed_country_entries(content):
    lines = content.splitlines()
    first_entry = next(
        (index for index, line in enumerate(lines) if line.startswith("#EXTINF")),
        len(lines),
    )
    header = lines[:first_entry]
    excluded_feed_countries = get_excluded_feed_countries()
    entries = [
        entry
        for entry in get_m3u_entries(content)
        if is_allowed_country_entry(entry, excluded_feed_countries)
    ]
    print(f"🌎 保留 {len(entries)} 個指定國家頻道。", flush=True)
    return "\n".join(header + [line for entry in entries for line in entry])

def filter_unwanted_entries(content):
    lines = content.splitlines()
    first_entry = next(
        (index for index, line in enumerate(lines) if line.startswith("#EXTINF")),
        len(lines),
    )
    header = lines[:first_entry]
    entries = []
    removed_blocked = 0
    for entry in get_m3u_entries(content):
        group = re.search(r'group-title="([^"]*)"', entry[0])
        metadata = entry[0].casefold()
        if group and group.group(1) in EXCLUDED_GROUPS:
            continue
        if any(term in metadata for term in EXCLUDED_ENTRY_TERMS):
            continue
        urls = {line.strip() for line in entry if line.strip().startswith("http")}
        if urls & BLOCKED_URLS:
            removed_blocked += 1
            continue
        entries.append(entry)

    print(f"🧹 篩選後保留 {len(entries)} 個頻道 (剔除 {removed_blocked} 個已知失效源)。", flush=True)
    return "\n".join(header + [line for entry in entries for line in entry])

def set_group_title(line, group_name):
    group = re.search(r'group-title="([^"]*)"', line)
    if group:
        return f'{line[:group.start()]}group-title="{group_name}"{line[group.end():]}'
    return line.replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{group_name}"', 1)

def set_group_for_url(content, url, group_name):
    lines = content.splitlines()
    for index, line in enumerate(lines):
        if line.strip() != url:
            continue
        for entry_index in range(index - 1, -1, -1):
            if lines[entry_index].startswith("#EXTINF"):
                lines[entry_index] = set_group_title(lines[entry_index], group_name)
                return "\n".join(lines)
    return content

def get_replay_entries(existing_urls):
    try:
        response = requests.get(REPLAY_SOURCE, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新 Replay 清單: {e}", flush=True)
        return []

    entries = []
    for entry in get_m3u_entries(response.text):
        group = re.search(r'group-title="([^"]*)"', entry[0])
        if not group or group.group(1) not in REPLAY_GROUPS:
            continue

        urls = [line.strip() for line in entry if line.strip().startswith("http")]
        if not urls or any(url in existing_urls for url in urls):
            continue

        entry[0] = (
            f'{entry[0][:group.start()]}group-title="{REPLAY_GROUPS[group.group(1)]}"'
            f'{entry[0][group.end():]}'
        )
        entries.append(entry)
        existing_urls.update(urls)

    print(f"🔁 已加入 {len(entries)} 個 Replay 頻道。", flush=True)
    return entries

def get_country_entries(source, country, existing_urls):
    try:
        response = requests.get(source, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新 {country} 清單: {e}", flush=True)
        return [], []

    entries = []
    existing_japan_urls = []
    for entry in get_m3u_entries(response.text):
        urls = [line.strip() for line in entry if line.strip().startswith("http")]
        if not urls:
            continue

        if any(url in existing_urls for url in urls):
            existing_japan_urls.extend(urls)
            continue

        entry[0] = set_group_title(entry[0], country)
        entries.append(entry)
        existing_urls.update(urls)

    print(
        f"🌐 已加入 {len(entries)} 個 {country} 頻道，重新分類 {len(existing_japan_urls)} 個既有頻道。",
        flush=True,
    )
    return entries, existing_japan_urls

def get_country_group_entries(source, group_name, target_group, existing_urls):
    try:
        response = requests.get(source, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新 {target_group} 清單: {e}", flush=True)
        return []

    entries = []
    for entry in get_m3u_entries(response.text):
        group = re.search(r'group-title="([^"]*)"', entry[0])
        if not group or group.group(1) != group_name:
            continue

        urls = [line.strip() for line in entry if line.strip().startswith("http")]
        if not urls or any(url in existing_urls for url in urls):
            continue

        entry[0] = set_group_title(entry[0], target_group)
        entries.append(entry)
        existing_urls.update(urls)

    print(f"🌐 已加入 {len(entries)} 個 {target_group} 頻道。", flush=True)
    return entries

def get_iyouhun_hong_kong_entries(existing_urls):
    try:
        response = requests.get(IYOUHUN_SOURCE, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新游魂港澳台清單: {e}", flush=True)
        return []

    entries = []
    group = None
    for line in response.text.splitlines():
        name, separator, url = line.strip().partition(",")
        if not separator:
            continue
        if url == "#genre#":
            group = name
            continue
        if group != "💓港澳台📶" or not url.startswith("http") or url in existing_urls:
            continue

        entries.append([
            f'#EXTINF:-1 group-title="Hong Kong",{name}',
            url,
        ])
        existing_urls.add(url)

    print(f"🇭🇰 已加入 {len(entries)} 個游魂港澳台頻道。", flush=True)
    return entries

def get_iptv445_hong_kong_entries(existing_urls):
    """由 iptv.445569.xyz 普通 group 搬香港台 (TVB 全部，TVBS 除外)"""
    try:
        response = requests.get(IPTV445_SOURCE, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新 445569 清單: {e}", flush=True)
        return []

    entries = []
    for entry in get_m3u_entries(response.text):
        group = re.search(r'group-title="([^"]*)"', entry[0])
        if not group or group.group(1) != IPTV445_HK_GROUP:
            continue

        name = entry[0].rpartition(",")[2].strip()
        if "tvbs" in name.lower().replace(" ", ""):
            continue

        target = IPTV445_HK_NAME_MAP.get(name)
        if not target:
            continue

        urls = [line.strip() for line in entry if line.strip().startswith("http")]
        if not urls or any(url in existing_urls for url in urls):
            continue

        entry[0] = set_group_title(entry[0], "Hong Kong")
        entry[0] = entry[0].rpartition(",")[0] + "," + target
        entries.append(entry)
        existing_urls.update(urls)

    print(f"🇭🇰 已加入 {len(entries)} 個 445569 香港頻道。", flush=True)
    return entries

def get_suxuang_hong_kong_entries(existing_urls):
    """由 suxuang ipv4.m3u 港澳代理 group 搬港澳台 (名稱統一)"""
    try:
        response = requests.get(SUXUANG_SOURCE, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新 suxuang 清單: {e}", flush=True)
        return []

    entries = []
    for entry in get_m3u_entries(response.text):
        group = re.search(r'group-title="([^"]*)"', entry[0])
        if not group or group.group(1) != SUXUANG_HK_GROUP:
            continue

        name = cc.convert(entry[0].rpartition(",")[2].strip()).replace('臺', '台')
        name = NAME_OVERRIDES.get(name, name)
        name = SUXUANG_HK_NAME_MAP.get(name, name)

        urls = [line.strip() for line in entry if line.strip().startswith("http")]
        if not urls or any(url in existing_urls for url in urls):
            continue

        entry[0] = set_group_title(entry[0], "Hong Kong")
        entry[0] = entry[0].rpartition(",")[0] + "," + name
        entries.append(entry)
        existing_urls.update(urls)

    print(f"🇭🇰 已加入 {len(entries)} 個 suxuang 港澳代理頻道。", flush=True)
    return entries

def fetch_and_parse():
    found_channels = []
    
    print("🚀 任務開始！正在抓取網路源...", flush=True)
    
    for index, source in enumerate(SOURCE_URLS):
        print(f"  [{index+1}/{len(SOURCE_URLS)}] 正在讀取: {source}", flush=True)
        try:
            r = requests.get(source, timeout=15)
            r.encoding = 'utf-8'
            
            if r.status_code != 200:
                print(f"    ⚠️ 無法讀取 (Status: {r.status_code})", flush=True)
                continue
            
            lines = r.text.split('\n')
            current_name = ""
            count_added = 0
            
            for line in lines:
                line = line.strip()
                if not line: continue
                
                if line.startswith("#EXTINF"):
                    match = re.search(r',(.+)$', line)
                    if match:
                        raw_name = match.group(1).strip()
                        # 轉繁體
                        converted_name = cc.convert(raw_name)
                        # 修正「臺」為「台」
                        current_name = converted_name.replace('臺', '台')
                        
                elif line.startswith("http") and current_name:
                    # 1. 黑名單檢查
                    if any(b.lower() in current_name.lower() for b in BLOCK_KEYWORDS):
                        current_name = ""
                        continue

                    # 2. 白名單檢查
                    if any(cc.convert(k).replace('臺', '台').lower() in current_name.lower() for k in KEYWORDS):
                        # 去重
                        if not any(c['url'] == line for c in found_channels):
                            found_channels.append({"name": current_name, "url": line})
                            count_added += 1
                    current_name = "" # 重置
            
            print(f"    ✅ 抓取成功，新增 {count_added} 個頻道", flush=True)
            
        except Exception as e:
            print(f"    ❌ 抓取錯誤: {e}", flush=True)

    return found_channels

def generate_m3u(channels):
    total = len(channels)
    print(f"\n🔍 共找到 {total} 個潛在頻道，開始檢測有效性...", flush=True)
    
    final_list = []
    
    # 1. 加入靜態源
    for static in STATIC_CHANNELS:
        final_list.append(static)
        
    # 2. 檢測網路源 (並發)
    valid_channels = check_urls(channels)
    final_list.extend(valid_channels)
    print(f"🟢 有效 {len(valid_channels)} / 🔴 失效 {total - len(valid_channels)}", flush=True)

    # 3. 排序
    print("\n🔄 正在進行排序...", flush=True)
    final_list.sort(key=get_sort_key)

    # 4. 寫入文件
    content = '#EXTM3U x-tvg-url="https://epg.112114.xyz/pp.xml"\n'
    content += f'# Update: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n'
    
    for item in final_list:
        final_name = item["name"].replace('臺', '台')
        content += f'#EXTINF:-1 group-title="Hong Kong" logo="https://epg.112114.xyz/logo/{final_name}.png",{final_name}\n'
        content += f'{item["url"]}\n'

    with open("hk_live.m3u", "w", encoding="utf-8") as f:
        f.write(content)

    print(f"\n🎉 全部完成！共收錄 {len(final_list)} 個有效頻道。", flush=True)
    return final_list

def normalize_group(line):
    group = re.search(r'group-title="([^"]*)"', line)
    if not group:
        return line

    categories = group.group(1).split(";")
    return f'{line[:group.start()]}group-title="{categories[0]}"{line[group.end():]}'

def strip_relay_suffix(line):
    """移除頻道名尾嘅 「Relay」 及 （WEBVTT字幕） 後綴"""
    if not line.startswith("#EXTINF"):
        return line
    head, separator, name = line.rpartition(",")
    if not separator:
        return line
    for suffix in ("「Relay」", "（WEBVTT字幕）", "(WEBVTT字幕)", "WEBVTT字幕", "（字幕）", "(字幕)"):
        name = name.replace(suffix, "")
    return f'{head}{separator}{name.strip()}'

def normalize_hk_channel_name(line):
    """香港頻道名稱統一 (只套用於 Hong Kong)"""
    if not line.startswith("#EXTINF") or 'group-title="Hong Kong"' not in line:
        return line
    head, separator, name = line.rpartition(",")
    if not separator:
        return line
    return f'{head}{separator}{NAME_OVERRIDES.get(name.strip(), name)}'

def apply_logo_override(line):
    """同名頻道統一 logo (只套用於 Hong Kong / China / Taiwan)"""
    if not line.startswith("#EXTINF"):
        return line
    if not any(f'group-title="{g}"' in line for g in ("Hong Kong", "China", "Taiwan")):
        return line
    name = line.rpartition(",")[2].strip()
    logo = LOGO_OVERRIDES.get(name)
    if not logo:
        return line
    line = re.sub(r'\s*(?:tvg-)?logo="[^"]*"', "", line)
    match = re.search(r'\s*group-title="', line)
    if match:
        return f'{line[:match.start()]} logo="{logo}"{line[match.start():]}'
    return line.replace("#EXTINF:-1", f'#EXTINF:-1 logo="{logo}"', 1)

def traditionalize_entry_name(line):
    """將 Hong Kong / China / Taiwan 頻道名稱轉繁體 (臺→台)"""
    if not line.startswith("#EXTINF"):
        return line
    if not any(f'group-title="{g}"' in line for g in ("Hong Kong", "China", "Taiwan")):
        return line
    head, separator, name = line.rpartition(",")
    if not separator:
        return line
    return f'{head}{separator}{cc.convert(name).replace("臺", "台")}'

def set_macau_group(line):
    """澳門字頭頻道歸入 macau group；咪咕頻道歸入 China"""
    if not line.startswith("#EXTINF"):
        return line
    name = line.rpartition(",")[2]
    if name.startswith("澳"):
        return set_group_title(line, "macau")
    if "咪咕" in name or "廣州" in name or "廣東" in name:
        return set_group_title(line, "China")
    return line

def normalize_entry_line(line):
    """套用完整名稱正規化管線 (繁簡/去後綴/名稱統一/logo)"""
    return set_macau_group(
        apply_logo_override(
            normalize_hk_channel_name(
                strip_relay_suffix(
                    traditionalize_entry_name(normalize_group(line))
                )
            )
        )
    )

def generate_all_m3u(hk_channels):
    print("\n🌍 正在更新全球頻道清單...", flush=True)
    try:
        response = requests.get(ALL_LIVE_SOURCE, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"⚠️ 無法更新全球清單: {e}", flush=True)
        return

    global_lines = [
        normalize_entry_line(line)
        for line in response.text.rstrip().splitlines()
    ]
    global_content = filter_allowed_country_entries("\n".join(global_lines))
    global_lines = global_content.splitlines()
    existing_urls = {
        line.strip() for line in global_content.splitlines()
        if line.strip().startswith("http")
    }
    additions = []

    for channel in hk_channels:
        if channel["url"] not in existing_urls:
            additions.append(channel)
            existing_urls.add(channel["url"])

    extra_entries = []
    for channel in additions:
        name = channel["name"].replace('臺', '台')
        extra_entries.append([
            f'#EXTINF:-1 group-title="Hong Kong",{name}',
            channel["url"],
        ])

    extra_entries.extend(get_replay_entries(existing_urls))
    japan_entries, existing_japan_urls = get_country_entries(JAPAN_SOURCE, "Japan", existing_urls)
    korea_entries, existing_korea_urls = get_country_entries(KOREA_SOURCE, "Korea", existing_urls)
    taiwan_entries, existing_taiwan_urls = get_country_entries(TAIWAN_SOURCE, "Taiwan", existing_urls)
    extra_entries.extend(japan_entries)
    extra_entries.extend(korea_entries)
    extra_entries.extend(taiwan_entries)
    for source, group_name, target_group in COUNTRY_GROUP_SOURCES:
        extra_entries.extend(
            get_country_group_entries(source, group_name, target_group, existing_urls)
        )
    extra_entries.extend(get_iyouhun_hong_kong_entries(existing_urls))
    extra_entries.extend(get_iptv445_hong_kong_entries(existing_urls))
    extra_entries.extend(get_suxuang_hong_kong_entries(existing_urls))
    for channel in CATVOD_HK_CHANNELS:
        if channel["url"] in existing_urls:
            continue
        extra_entries.append([
            f'#EXTINF:-1 group-title="Hong Kong",{channel["name"]}',
            channel["url"],
        ])
        existing_urls.add(channel["url"])

    if extra_entries:
        extra_content = "# Added from hk_live.m3u and Yang replay source\n"
        for entry in extra_entries:
            entry[0] = normalize_entry_line(entry[0])
            extra_content += "\n".join(entry) + "\n"
        global_content = f"{global_lines[0]}\n{extra_content}" + "\n".join(global_lines[1:])

    for url in existing_japan_urls:
        global_content = set_group_for_url(global_content, url, "Japan")
    for url in existing_korea_urls:
        global_content = set_group_for_url(global_content, url, "Korea")
    for url in existing_taiwan_urls:
        global_content = set_group_for_url(global_content, url, "Taiwan")

    global_content = global_content.replace('group-title="Taiwan Replay"', 'group-title="Taiwan"')
    global_content = filter_unwanted_entries(global_content)
    global_content = filter_dead_urls(global_content)
    global_content = sort_m3u_entries(global_content)

    with open("all_live.m3u", "w", encoding="utf-8") as f:
        f.write(global_content + "\n")

    print(f"🌍 全球清單已更新，加入 {len(additions)} 個香港頻道。", flush=True)

if __name__ == "__main__":
    candidates = fetch_and_parse()
    channels = generate_m3u(candidates)
    generate_all_m3u(channels)
