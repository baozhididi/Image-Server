<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">飛牛 fnOS 原生應用 Image Server · 自託管圖片庫 + 本機管理面板，裝完即用，不依賴 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <b>繁體中文</b> · <a href="README.ja.md">日本語</a>
</p>

## 這是什麼

Image Server 把 NAS 上的一個圖片目錄變成小型圖庫：一個埠號直接對外提供圖片與目錄列表，另一個埠號是管理面板，用來瀏覽、上傳、改名與刪除。管理面板與圖庫介面均需存取密碼或存取權杖，原生行程執行，只用 fnOS 內建的 Python 3，不需要 Docker。

- **自託管圖庫**：一個埠號（預設 `28577`）直接提供圖片與目錄列表，每張圖片都有帶存取權杖的直連（`/s/<權杖>/<檔名>`）
- **本機管理面板**：另一個埠號（預設 `28578`）完成瀏覽、搜尋、上傳、改名與刪除，桌面入口走統一閘道 `/app/com-image-server`
- **原生行程**：直接執行在 NAS 上，無需 Docker，隨應用啟動/停止
- **安全存取**：存取密碼登入、圖庫直連權杖校驗、路徑穿越與符號連結越界攔截

## 介面預覽

> 介面預覽使用虛構的示範資料（網域、裝置名稱、金鑰與日誌均為範例）。
| 圖庫 | 複製連結 |
| --- | --- |
| ![圖庫](assets/screenshot-gallery.png) | ![複製連結](assets/screenshot-link.png) |

| 資源回收筒 | 設定 |
| --- | --- |
| ![資源回收筒](assets/screenshot-trash.png) | ![設定](assets/screenshot-settings.png) |

| 夜間模式 | 手機端 |
| --- | --- |
| ![夜間模式](assets/screenshot-gallery-dark.png) | ![手機端](assets/screenshot-mobile-gallery.png) |

## 功能特色

**圖庫服務**

- 獨立埠號存取圖片與目錄列表，需登入狀態或存取權杖
- 每張圖片都有帶存取權杖的直連（`/s/<存取權杖>/<檔名>`），可用於 Markdown、網頁、通知圖示等外部引用

**管理面板**

- 存取密碼登入，支援在設定頁修改密碼與登出
- 縮圖網格瀏覽，支援搜尋
- 上傳、改名、刪除（刪除先進資源回收筒）
- 三檔顯示密度（大圖 / 中圖 / 列表）
- 日間 / 夜間 / 自動三態主題
- 可檢視並複製公網 / 區網基地址，複製單張圖片的引用連結（自動附帶存取權杖）
- 行動裝置自適應

**資源回收筒**

- 獨立頁面列出已刪除的圖片
- 支援大圖預覽、勾選刪除、一鍵清空

**設定頁**

- 圖片數、資源回收筒佔用、總佔用、最近更新、其他檔案與目前版本
- 圖庫目錄展示與授權提示
- 修改存取密碼、登出

**其他**

- 桌面入口走統一閘道 `/app/com-image-server`
- 應用中心與介面圖示統一為 1024×1024 高畫質版本，手機端圖示清晰不模糊
- 安裝精靈：存取密碼、圖庫埠號、面板埠號、圖庫目錄、可選 Cloudflare Tunnel 網域
- 應用設定儲存後自動重啟；圖庫目錄無法讀取時提示檢查目錄存取權限

## 架構

```
圖庫直連 / Markdown 引用
      │  HTTPS  (Cloudflare Tunnel / 區網)
      ▼
fnOS 應用 Image Server
┌───────────────────────────────────────────────────────┐
│  cmd/main  啟動/停止 面板行程                         │
│                                                       │
│  app/panel/server.py（單一行程，雙埠號）              │
│    ├─ 圖庫埠號 28577  圖片直連 + 目錄列表             │
│    ├─ 面板埠號 28578  瀏覽 / 上傳 / 改名 / 刪除       │
│    └─ app.sock        統一閘道 /app/com-image-server  │
│                                                       │
│  圖庫目錄（預設 /vol1/@appshare/image-server）        │
│  資源回收筒（TRIM_PKGVAR/trash）                      │
└───────────────────────────────────────────────────────┘
```

## 目錄結構

```
.
├── x86/                    # x86_64 原始碼（manifest + cmd + wizard + config + app + 圖示）
├── arm/                    # ARM64 原始碼（與 x86 同步，platform = arm）
├── assets/                 # README 圖片
├── preflight.sh            # 建置前自我檢查腳本
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

單一架構目錄（`x86/` 或 `arm/`）：

```
x86/（或 arm/）
├── manifest                # fnOS 應用清單（platform = x86 / arm）
├── ICON.PNG / ICON_256.PNG # 應用圖示（1024×1024 高畫質）
├── cmd/                    # 生命週期腳本（start / stop / restart / status）
├── wizard/                 # 安裝 / 設定 / 升級精靈
├── config/                 # 權限與資源設定
└── app/
    ├── panel/              # 圖庫服務 + 管理面板（Python 標準函式庫，單一行程，含 1024×1024 面板圖示）
    └── ui/                 # 桌面入口資源（含 1024×1024 圖示）
```

## 安裝

**應用中心**：上架後直接搜尋「Image Server」安裝。

**手動安裝**：從 [Releases](https://github.com/baozhididi/Image-Server/releases) 下載對應架構的安裝包（`com.image.server_1.0.2_x86.fpk` 或 `com.image.server_1.0.2_arm.fpk`），在 fnOS 應用中心 → 手動安裝。

1. 在精靈設定存取密碼（至少 6 位），並填寫圖庫埠號（預設 `28577`）、面板埠號（預設 `28578`）、圖庫目錄（留空用共享目錄 `/vol1/@appshare/image-server`）與可選的公網網域
2. 裝完在桌面點圖示開啟面板，或直接存取面板埠號
3. 登入後點「複製連結」即可取得帶存取權杖的直連；設定頁可修改存取密碼

> 圖庫直連需要存取權杖，面板裡「複製連結」會自動產生帶 `/s/<存取權杖>/` 前綴的連結；請勿公開分享帶權杖的連結。

## 設定

| 項目 | 預設 | 說明 |
| --- | --- | --- |
| 圖庫埠號 | 28577 | 圖片直連與目錄列表的埠號 |
| 管理面板埠號 | 28578 | 瀏覽器存取面板的埠號 |
| 存取密碼 | 安裝時設定 | 至少 6 位，用於登入管理面板與存取圖庫；可在設定頁修改 |
| 圖庫目錄 | 空 | 圖片存放目錄的絕對路徑；留空用共享目錄 `/vol1/@appshare/image-server`。目錄需應用使用者可讀寫；若無法讀取圖庫資料，請檢查對應目錄是否已授權應用存取 |
| 公網網域 | 空 | 用於「複製公網連結」；留空則使用目前存取位址 |

修改埠號 / 目錄 / 網域：在 fnOS 應用設定裡重新走一遍精靈（`wizard/config`），儲存後應用會自動重啟；若修改目錄後未生效，請重新安裝並在精靈中指定目錄。
修改密碼：登入面板 → 右上角設定 → 「修改存取密碼」，儲存後需重新登入。

## 資料位置

| 內容 | 路徑 |
| --- | --- |
| 資料目錄（密碼雜湊、工作階段金鑰、埠號、圖庫設定、日誌等） | `/vol1/@appdata/com.image.server/` |
| 程式目錄 | `/vol1/@appcenter/com.image.server/` |
| 預設圖庫目錄（系統自動授權） | `/vol1/@appshare/image-server` |
| 資源回收筒 | `/vol1/@appdata/com.image.server/trash/` |
| 桌面存取入口 | `/app/com-image-server` |
| 圖庫埠號 / 面板埠號 | `28577` / `28578`（安裝 / 設定精靈可改） |

資料目錄中的主要檔案：

| 檔案 | 用途 |
| --- | --- |
| `auth.json` | 存取密碼雜湊、登入工作階段金鑰、圖庫存取權杖 |
| `access_password.txt` | 僅在未提供存取密碼時自動產生的初始密碼（設定密碼後自動清除） |
| `ports.conf` | 儲存的埠號 |
| `gallery.conf` | 儲存的圖庫目錄 |
| `settings.json` | 面板儲存的公網位址（`public_url`） |
| `panel.log` / `panel.pid` | 面板日誌與行程編號 |
| `trash/` | 資源回收筒目錄 |

預設圖庫目錄是共享目錄 `/vol1/@appshare/image-server`，不在資料目錄下；原始碼與倉庫裡不會包含這些資料。

## 開發與建置

純 Python 標準函式庫專案，無上游二進位依賴。需要本機已設定 fnpack 開發者憑證：

```bash
# 1. 複製對應架構目錄到暫存工作目錄（以 x86 為例，arm 同理）
cp -a x86 /tmp/image-build-x86
cp -a arm /tmp/image-build-arm

# 2. 執行建置前自我檢查
./preflight.sh /tmp/image-build-x86
./preflight.sh /tmp/image-build-arm

# 3. 打包（由 fnpack 簽章）
cd /tmp/image-build-x86 && fnpack build
cd /tmp/image-build-arm && fnpack build

# 產物命名：com.image.server_1.0.2_x86.fpk / com.image.server_1.0.2_arm.fpk
```

同時提供 `x86_64` 與 `ARM64` 兩種架構（`manifest` 中 `platform = x86 / arm`）。`preflight.sh` 檢查 `__pycache__` / `.pyc`、執行資料、殘留註解，以及個人資訊詞表（詞表放在倉庫外的 `.private-patterns`，可用 `IMG_PATTERNS_FILE` 指定，不進倉庫），並偵測 IP / 信箱 / token 類敏感字串。

## 更新日誌

見 [CHANGELOG.md](CHANGELOG.md)。

## 致謝與聲明

- Image Server 的管理面板與圖庫服務為本專案自研程式碼
- 本專案為第三方 fnOS 應用，與飛牛官方無隸屬關係
- 專案倉庫：[github.com/baozhididi/Image-Server](https://github.com/baozhididi/Image-Server)
