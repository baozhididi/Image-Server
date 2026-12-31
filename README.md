<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">飞牛 fnOS 原生应用 Image Server · 自托管图片库 + 本地管理面板，装完即用，不依赖 Docker</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.1-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <b>简体中文</b> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## 这是什么

Image Server 把 NAS 上的一个图片目录变成一个小图库：一个端口直接对外提供图片和目录列表，另一个端口是管理面板，用来浏览、上传、改名、删除。管理面板和图库接口均需访问密码或访问令牌，原生进程运行，只用 NAS 自带的 Python 3，不需要 Docker。

适合这些场景：

- 给 Markdown 笔记、网页、通知图标提供一个稳定的图片直链
- 手机上拍完照上传，随时用链接分享
- 不想为了几张图去折腾对象存储或图床

## 功能特性

**图库服务**
- 独立端口访问图片与目录列表，需登录状态或访问令牌
- 每张图片都有带访问令牌的直链（`/s/<访问令牌>/<文件名>`），可用于 Markdown、网页、通知图标等外部引用

**管理面板**
- 访问密码登录
- 缩略图网格浏览，支持搜索
- 上传、改名、删除（删除先进回收站）
- 三档显示密度（大图 / 中图 / 列表）
- 日间 / 夜间 / 自动 三态主题
- 可查看并复制公网 / 内网基地址，复制单张图片的引用链接（自动附带访问令牌）
- 移动端自适应

**回收站**
- 独立页面列出已删除的图片
- 支持大图预览、勾选删除、一键清空

**其它**
- 桌面入口走统一网关 `/app/com-image-server`
- 安装向导：访问密码、图库端口、面板端口、图库目录、可选 Cloudflare Tunnel 域名

## 架构

```
图库直链 / Markdown 引用
      │  HTTPS  (Cloudflare Tunnel / 局域网)
      ▼
fnOS 应用 Image Server
┌─────────────────────────────────────────────────────┐
│  cmd/main  启动/停止 面板进程                       │
│                                                     │
│  app/panel/server.py（单进程，双端口）              │
│    ├─ 图库端口 28577  图片直链 + 目录列表           │
│    ├─ 面板端口 28578  浏览 / 上传 / 改名 / 删除     │
│    └─ app.sock        统一网关 /app/com-image-server│
│                                                     │
│  图库目录（默认 /vol1/@appshare/image-server）      │
│  回收站（TRIM_PKGVAR/trash）                        │
└─────────────────────────────────────────────────────┘
```

## 目录结构

```
.
├── x86/                    # x86_64 源码（manifest + cmd + wizard + app + 图标）
├── arm/                    # ARM64 源码（与 x86 同步，仅 platform 不同）
├── preflight.sh            # 构建前自检脚本
├── assets/                 # README 用图
├── CHANGELOG.md
├── README.md              # 简体中文
├── README.en.md           # English
├── README.zh-TW.md        # 繁體中文
└── README.ja.md           # 日本語
```

单个架构目录（`x86/` 或 `arm/`）：

```
x86/
├── manifest                # fnOS 应用清单（版本、端口、维护者）
├── ICON.PNG / ICON_256.PNG # 桌面图标（64 / 256，圆角透明 PNG）
├── cmd/                    # 生命周期脚本：start/stop/status、install/upgrade/config 回调
├── wizard/                 # 安装 / 配置 / 升级 向导
├── config/                 # 权限与资源配置
└── app/
    ├── panel/              # 图库服务 + 管理面板（Python 标准库，单进程）
    └── ui/                 # 桌面 UI 资源
```

## 安装

**应用中心**：上架后直接搜索「Image Server」安装。

**手动安装**：先从 [Releases](https://github.com/baozhididi/Image-Server/releases) 下载对应架构的 `.fpk`。

1. 在 fnOS 应用中心 → 手动安装，选择对应架构的 `.fpk`
2. 向导设置访问密码（至少 6 位），并填写图库端口（默认 `28577`）、面板端口（默认 `28578`）、图库目录（留空用共享目录 `/vol1/@appshare/image-server`）和可选的公网域名
3. 装完在桌面点图标打开面板，或直接访问面板端口

## 配置

| 项 | 默认 | 说明 |
| --- | --- | --- |
| 图库端口 | 28577 | 图片直链和目录列表的端口 |
| 管理面板端口 | 28578 | 浏览器访问面板的端口 |
| 访问密码 | 安装时设置 | 至少 6 位，用于登录管理面板和访问图库；1.0.1 安装后不可在设置中修改，仅可卸载重装重置 |
| 图库目录 | 空 | 图片存放目录的绝对路径；留空用共享目录 `/vol1/@appshare/image-server`。目录要应用用户可读写；如遇到无法读取图库数据，请检查对应的文件目录是否有给应用访问权限 |
| 公网域名 | 空 | 用于「复制公网链接」；留空则用当前访问地址 |

改端口 / 目录 / 域名：在 fnOS 应用设置里重新走一遍向导（`wizard/config`），保存后应用会自动重启；如果改目录后没有生效，重新安装并在向导中指定目录。1.0.1 的访问密码安装后不可修改，如需更换密码请卸载后重新安装（1.0.2 已在设置页新增修改密码功能）。

图库直链需要访问令牌，面板里「复制链接」会自动生成带 `/s/<访问令牌>/` 前缀的链接；请勿公开分享带令牌的链接。

## 开发与构建

```bash
# 1. 复制一个架构目录到临时目录，在副本里改，不要直接改基线
cp -a x86 /tmp/image-build

# 2. 自检（必须通过）
./preflight.sh /tmp/image-build

# 3. 签名打包
cd /tmp/image-build && fnpack build

# 4. 卸载旧版 → 安装新版 → 打开面板验证
```

`preflight.sh` 检查：`__pycache__` / `.pyc`、运行数据、残留注释，以及个人信息词表（词表放在仓库外的 `.private-patterns`，用 `BARK_PATTERNS_FILE` 指定，不进仓库），并检测 IP / 邮箱 / token 类敏感串。

## 运行时数据

都在应用的 `TRIM_PKGVAR` 目录（`/vol1/@appdata/com.image.server/`）：

| 文件 | 用途 |
| --- | --- |
| `trash/` | 回收站目录 |
| `settings.json` | 面板保存的公网地址（`public_url`） |
| `ports.conf` | 保存的端口 |
| `gallery.conf` | 保存的图库目录 |
| `auth.json` | 访问密码哈希、登录会话密钥、图库访问令牌 |
| `access_password.txt` | 仅当未提供访问密码时自动生成的初始密码（设置密码后自动清除） |
| `panel.log` | 面板日志 |
| `panel.pid` | 进程号 |

默认图库目录是共享目录 `/vol1/@appshare/image-server`（系统自动授权给应用用户），不在 `TRIM_PKGVAR` 下。源码和仓库里不会包含这些数据。

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。
