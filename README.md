<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">飞牛 fnOS 原生应用 Image Server · 自托管图片库 + 本地管理面板，装完即用，不依赖 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <b>简体中文</b> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## 这是什么

Image Server 把 NAS 上的一个图片目录变成一个小图库：一个端口直接提供图片和目录列表，另一个端口是管理面板，用来浏览、上传、改名和删除图片。管理面板与图库接口均需访问密码或访问令牌，原生进程运行，只用 fnOS 自带的 Python 3，不需要 Docker。

- **自托管图库**：一个端口（默认 `28577`）直接提供图片与目录列表，每张图片都有带访问令牌的直链（`/s/<令牌>/<文件名>`）
- **本地管理面板**：另一个端口（默认 `28578`）完成浏览、搜索、上传、改名与删除，桌面入口走统一网关 `/app/com-image-server`
- **原生进程**：直接运行在 NAS 上，无需 Docker，随应用启动/停止
- **安全访问**：访问密码登录、图库直链令牌校验、路径穿越与符号链接越界拦截

## 界面预览

> 界面预览使用虚构的演示数据（域名、设备名、密钥与日志均为示例）。
| 图库 | 复制链接 |
| --- | --- |
| ![图库](assets/screenshot-gallery.png) | ![复制链接](assets/screenshot-link.png) |

| 回收站 | 设置 |
| --- | --- |
| ![回收站](assets/screenshot-trash.png) | ![设置](assets/screenshot-settings.png) |

| 夜间模式 | 手机端 |
| --- | --- |
| ![夜间模式](assets/screenshot-gallery-dark.png) | ![手机端](assets/screenshot-mobile-gallery.png) |

## 功能特性

**图库服务**

- 独立端口访问图片与目录列表，需登录会话或访问令牌
- 每张图片都有带访问令牌的直链（`/s/<访问令牌>/<文件名>`），可用于 Markdown、网页、通知图标等外部引用

**管理面板**

- 访问密码登录，支持在设置页修改密码与退出登录
- 缩略图网格浏览，支持搜索
- 上传、改名、删除（删除先进回收站）
- 三档显示密度（大图 / 中图 / 列表）
- 日间 / 夜间 / 自动三态主题
- 可查看并复制公网 / 内网基地址，复制单张图片的引用链接（自动附带访问令牌）
- 移动端自适应

**回收站**

- 独立页面列出已删除的图片
- 支持大图预览、勾选删除、一键清空

**设置页**

- 图片数、回收站占用、总占用、最近更新、其他文件与当前版本
- 图库目录展示与授权提示
- 修改访问密码、退出登录

**其它**

- 桌面入口走统一网关 `/app/com-image-server`
- 应用中心与界面图标为 1024×1024 高清版本，手机端图标清晰不模糊
- 安装向导：访问密码、图库端口、面板端口、图库目录、可选 Cloudflare Tunnel 域名
- 应用设置保存后自动重启；图库目录不可读时提示检查目录访问权限

## 架构

```
图库直链 / Markdown 引用
      │  HTTPS  (Cloudflare Tunnel / 局域网)
      ▼
fnOS 应用 Image Server
┌───────────────────────────────────────────────────────┐
│  cmd/main  启动/停止 面板进程                         │
│                                                       │
│  app/panel/server.py（单进程，双端口）                │
│    ├─ 图库端口 28577  图片直链 + 目录列表             │
│    ├─ 面板端口 28578  浏览 / 上传 / 改名 / 删除       │
│    └─ app.sock        统一网关 /app/com-image-server  │
│                                                       │
│  图库目录（默认 /vol1/@appshare/image-server）        │
│  回收站（TRIM_PKGVAR/trash）                          │
└───────────────────────────────────────────────────────┘
```

## 目录结构

```
.
├── x86/                    # x86_64 源码（manifest + cmd + wizard + config + app + 图标）
├── arm/                    # ARM64 源码（与 x86 同步，platform = arm）
├── assets/                 # README 图片
├── preflight.sh            # 构建前自检脚本
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

单个架构目录（`x86/` 或 `arm/`）：

```
x86/（或 arm/）
├── manifest                # fnOS 应用清单（platform = x86 / arm）
├── ICON.PNG / ICON_256.PNG # 应用图标（1024×1024 高清）
├── cmd/                    # 生命周期脚本（start / stop / restart / status）
├── wizard/                 # 安装 / 配置 / 升级向导
├── config/                 # 权限与资源配置
└── app/
    ├── panel/              # 图库服务 + 管理面板（Python 标准库，单进程，含 1024×1024 面板图标）
    └── ui/                 # 桌面入口资源（含 1024×1024 图标）
```

## 安装

**应用中心**：上架后直接搜索「Image Server」安装。

**手动安装**：从 [Releases](https://github.com/baozhididi/Image-Server/releases) 下载对应架构的安装包（`com.image.server_1.0.2_x86.fpk` 或 `com.image.server_1.0.2_arm.fpk`），在 fnOS 应用中心 → 手动安装。

1. 在向导中设置访问密码（至少 6 位），并填写图库端口（默认 `28577`）、面板端口（默认 `28578`）、图库目录（留空使用共享目录 `/vol1/@appshare/image-server`）和可选的公网域名
2. 装完在桌面点图标打开面板，或直接访问面板端口
3. 登录后点「复制链接」即可获得带访问令牌的直链；设置页可修改访问密码

> 图库直链需要访问令牌，面板里「复制链接」会自动生成带 `/s/<访问令牌>/` 前缀的链接；请勿公开分享带令牌的链接。

## 配置

| 项 | 默认 | 说明 |
| --- | --- | --- |
| 图库端口 | 28577 | 图片直链和目录列表的端口 |
| 管理面板端口 | 28578 | 浏览器访问面板的端口 |
| 访问密码 | 安装时设置 | 至少 6 位，用于登录管理面板和访问图库；可在设置页修改 |
| 图库目录 | 空 | 图片存放目录的绝对路径；留空用共享目录 `/vol1/@appshare/image-server`。目录要应用用户可读写；如遇到无法读取图库数据，请检查对应的文件目录是否有给应用访问权限 |
| 公网域名 | 空 | 用于「复制公网链接」；留空则用当前访问地址 |

改端口 / 目录 / 域名：在 fnOS 应用设置里重新走一遍向导（`wizard/config`），保存后应用会自动重启；如果改目录后没有生效，重新安装并在向导中指定目录。
改密码：登录面板 → 右上角设置 → 「修改访问密码」，保存后需重新登录。

## 数据位置

| 内容 | 路径 |
| --- | --- |
| 数据目录（密码哈希、会话密钥、端口、图库设置、日志等） | `/vol1/@appdata/com.image.server/` |
| 程序目录 | `/vol1/@appcenter/com.image.server/` |
| 默认图库目录（系统自动授权） | `/vol1/@appshare/image-server` |
| 回收站 | `/vol1/@appdata/com.image.server/trash/` |
| 桌面访问入口 | `/app/com-image-server` |
| 图库端口 / 面板端口 | `28577` / `28578`（安装 / 配置向导可改） |

数据目录中的主要文件：

| 文件 | 用途 |
| --- | --- |
| `auth.json` | 访问密码哈希、登录会话密钥、图库访问令牌 |
| `access_password.txt` | 仅当未提供访问密码时自动生成的初始密码（设置密码后自动清除） |
| `ports.conf` | 保存的端口 |
| `gallery.conf` | 保存的图库目录 |
| `settings.json` | 面板保存的公网地址（`public_url`） |
| `panel.log` / `panel.pid` | 面板日志与进程号 |
| `trash/` | 回收站目录 |

默认图库目录是共享目录 `/vol1/@appshare/image-server`，不在数据目录下；源码和仓库里不会包含这些数据。

## 开发与构建

纯 Python 标准库项目，无上游二进制依赖。需要本机已配置 fnpack 开发者证书：

```bash
# 1. 复制对应架构目录到临时工作目录（以 x86 为例，arm 同理）
cp -a x86 /tmp/image-build-x86
cp -a arm /tmp/image-build-arm

# 2. 运行构建前自检
./preflight.sh /tmp/image-build-x86
./preflight.sh /tmp/image-build-arm

# 3. 打包（由 fnpack 签名）
cd /tmp/image-build-x86 && fnpack build
cd /tmp/image-build-arm && fnpack build

# 产物命名：com.image.server_1.0.2_x86.fpk / com.image.server_1.0.2_arm.fpk
```

同时提供 `x86_64` 与 `ARM64` 两种架构（`manifest` 中 `platform = x86 / arm`）。`preflight.sh` 检查 `__pycache__` / `.pyc`、运行数据、残留注释，以及个人信息词表（词表放在仓库外的 `.private-patterns`，可用 `IMG_PATTERNS_FILE` 指定，不进仓库），并检测 IP / 邮箱 / token 类敏感串。

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

## 致谢与声明

- Image Server 的管理面板与图库服务为本项目自研代码
- 本项目为第三方 fnOS 应用，与飞牛官方无隶属关系
- 项目仓库：[github.com/baozhididi/Image-Server](https://github.com/baozhididi/Image-Server)
