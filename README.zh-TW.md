<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">飛牛 fnOS 原生應用 Image Server · 自託管圖片庫 + 本機管理面板，裝完即用，不依賴 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.1-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <b>繁體中文</b> · <a href="README.ja.md">日本語</a>
</p>

## 這是什麼

Image Server 把 NAS 上的一個圖片目錄變成小型圖庫：一個埠號直接對外提供圖片與目錄列表，另一個埠號是管理面板，用來瀏覽、上傳、改名、刪除。管理面板與圖庫介面均需存取密碼或存取權杖，原生行程執行，只用 NAS 內建的 Python 3，不需要 Docker。

適合這些情境：

- 給 Markdown 筆記、網頁、通知圖示提供穩定的圖片直連
- 手機拍完照上傳，隨時用連結分享
- 不想為了幾張圖去弄物件儲存或圖床

## 功能特色

**圖庫服務**
- 獨立埠號存取圖片與目錄列表，需登入狀態或存取權杖
- 每張圖片都有帶存取權杖的直連（`/s/<存取權杖>/<檔名>`），可用於 Markdown、網頁、通知圖示等外部引用

**管理面板**
- 存取密碼登入
- 縮圖網格瀏覽，支援搜尋
- 上傳、改名、刪除（刪除先進資源回收筒）
- 三檔顯示密度（大圖 / 中圖 / 列表）
- 日間 / 夜間 / 自動 三態主題
- 可檢視並複製公網 / 區網基地址，複製單張圖片的引用連結（自動附帶存取權杖）
- 行動裝置自適應

**資源回收筒**
- 獨立頁面列出已刪除的圖片
- 支援大圖預覽、勾選刪除、一鍵清空

**其他**
- 桌面入口走統一閘道 `/app/com-image-server`
- 安裝精靈：存取密碼、圖庫埠號、面板埠號、圖庫目錄、可選 Cloudflare Tunnel 網域

## 架構

```
圖庫直連 / Markdown 引用
      │  HTTPS  (Cloudflare Tunnel / 區網)
      ▼
fnOS 應用 Image Server
┌─────────────────────────────────────────────────────┐
│  cmd/main  啟動/停止 面板行程                       │
│                                                     │
│  app/panel/server.py（單一行程，雙埠號）            │
│    ├─ 圖庫埠號 28577  圖片直連 + 目錄列表           │
│    ├─ 面板埠號 28578  瀏覽 / 上傳 / 改名 / 刪除     │
│    └─ app.sock        統一閘道 /app/com-image-server│
│                                                     │
│  圖庫目錄（預設 /vol1/@appshare/image-server）      │
│  資源回收筒（TRIM_PKGVAR/trash）                    │
└─────────────────────────────────────────────────────┘
```

## 目錄結構

```
.
├── x86/                    # x86_64 原始碼（manifest + cmd + wizard + app + 圖示）
├── arm/                    # ARM64 原始碼（與 x86 同步，僅 platform 不同）
├── preflight.sh            # 建置前自我檢查腳本
├── assets/                 # README 用圖
├── CHANGELOG.md
├── README.md              # 简体中文
├── README.en.md           # English
├── README.zh-TW.md        # 繁體中文
└── README.ja.md           # 日本語
```

單一架構目錄（`x86/` 或 `arm/`）：

```
x86/
├── manifest                # fnOS 應用清單（版本、埠號、維護者）
├── ICON.PNG / ICON_256.PNG # 桌面圖示（64 / 256，圓角透明 PNG）
├── cmd/                    # 生命週期腳本：start/stop/status、install/upgrade/config 回呼
├── wizard/                 # 安裝 / 設定 / 升級 精靈
├── config/                 # 權限與資源設定
└── app/
    ├── panel/              # 圖庫服務 + 管理面板（Python 標準函式庫，單一行程）
    └── ui/                 # 桌面 UI 資源
```

## 安裝

**應用中心**：上架後直接搜尋「Image Server」安裝。

**手動安裝**：先從 [Releases](https://github.com/baozhididi/Image-Server/releases) 下載對應架構的 `.fpk`。

1. 在 fnOS 應用中心 → 手動安裝，選擇對應架構的 `.fpk`
2. 精靈設定存取密碼（至少 6 位），並填寫圖庫埠號（預設 `28577`）、面板埠號（預設 `28578`）、圖庫目錄（留空用共享目錄 `/vol1/@appshare/image-server`）與可選的公網網域
3. 裝完在桌面點圖示開啟面板，或直接存取面板埠號

## 設定

| 項目 | 預設 | 說明 |
| --- | --- | --- |
| 圖庫埠號 | 28577 | 圖片直連與目錄列表的埠號 |
| 管理面板埠號 | 28578 | 瀏覽器開啟面板的埠號 |
| 存取密碼 | 安裝時設定 | 至少 6 位，用於登入管理面板與存取圖庫；1.0.1 安裝後不可在設定中修改，僅可解除安裝重裝重置 |
| 圖庫目錄 | 空 | 圖片存放目錄的絕對路徑；留空用共享目錄 `/vol1/@appshare/image-server`。目錄需應用使用者可讀寫；如遇到無法讀取圖庫資料，請檢查對應的檔案目錄是否有給應用存取權限 |
| 公網網域 | 空 | 用於「複製公網連結」；留空用目前存取位址 |

改埠號 / 目錄 / 網域：在 fnOS 應用設定裡重新走一遍精靈（`wizard/config`），儲存後應用會自動重啟；如果改目錄後沒有生效，重新安裝並在精靈中指定目錄。1.0.1 的存取密碼安裝後不可修改，如需更換密碼請解除安裝後重新安裝（1.0.2 已在設定頁新增修改密碼功能）。

圖庫直連需要存取權杖，面板裡「複製連結」會自動產生帶 `/s/<存取權杖>/` 前綴的連結；請勿公開分享帶權杖的連結。

## 開發與建置

```bash
# 1. 複製一個架構目錄到暫存目錄，在副本裡改，不要直接改基準
cp -a x86 /tmp/image-build

# 2. 自我檢查（必須通過）
./preflight.sh /tmp/image-build

# 3. 簽章打包
cd /tmp/image-build && fnpack build

# 4. 移除舊版 → 安裝新版 → 開啟面板驗證
```

`preflight.sh` 檢查：`__pycache__` / `.pyc`、執行資料、殘留註解，以及個人資訊詞表（詞表放在倉庫外的 `.private-patterns`，用 `BARK_PATTERNS_FILE` 指定，不進倉庫），並偵測 IP / 信箱 / token 類敏感字串。

## 執行期資料

都在應用的 `TRIM_PKGVAR` 目錄（`/vol1/@appdata/com.image.server/`）：

| 檔案 | 用途 |
| --- | --- |
| `trash/` | 資源回收筒目錄 |
| `settings.json` | 面板儲存的公網位址（`public_url`） |
| `ports.conf` | 儲存的埠號 |
| `gallery.conf` | 儲存的圖庫目錄 |
| `auth.json` | 存取密碼雜湊、登入工作階段密鑰、圖庫存取權杖 |
| `access_password.txt` | 僅在未提供存取密碼時自動產生的初始密碼（設定密碼後自動清除） |
| `panel.log` | 面板日誌 |
| `panel.pid` | 行程號 |

預設圖庫目錄是共享目錄 `/vol1/@appshare/image-server`（系統自動授權給應用使用者），不在 `TRIM_PKGVAR` 下。原始碼與倉庫裡不會包含這些資料。

## 更新日誌

見 [CHANGELOG.md](CHANGELOG.md)。
