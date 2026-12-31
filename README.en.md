<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">Native fnOS app Image Server · self-hosted image library + local admin panel, ready out of the box, no Docker required</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.1-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## What is this

Image Server turns an image folder on your NAS into a small image library: one port serves the images and a directory listing, another port is an admin panel for browsing, uploading, renaming and deleting. The admin panel and gallery endpoints require the access password or an access token. It runs as a native process and only needs the Python 3 that ships with fnOS — no Docker.

Good for:

- A stable direct image link for Markdown notes, web pages and notification icons
- Uploading photos from your phone and sharing them as links
- Avoids setting up object storage or a third-party image host just for a few pictures

## Features

**Gallery service**
- Dedicated port for images and a directory listing; requires a signed-in session or access token
- Every image has a tokenized direct link (`/s/<token>/<filename>`), usable from Markdown, web pages, notification icons and more

**Admin panel**
- Access-password login
- Thumbnail grid, with search
- Upload, rename, delete (deletes go to the recycle bin first)
- Three density levels (large / medium / list)
- Light / dark / auto themes
- View and copy the public / LAN base address, copy an image's reference link (includes the access token automatically)
- Responsive on mobile

**Recycle bin**
- Separate page listing deleted images
- Large preview, delete selected, clear all

**Other**
- Desktop entry uses the unified gateway `/app/com-image-server`
- Install wizard: access password, gallery port, panel port, gallery directory, optional Cloudflare Tunnel domain

## Architecture

```
Direct image link / Markdown reference
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS app Image Server
┌────────────────────────────────────────────────────────────┐
│  cmd/main  start/stop the panel process                    │
│                                                            │
│  app/panel/server.py (one process, two ports)              │
│    ├─ gallery port 28577  direct links + listing           │
│    ├─ panel port 28578    browse / upload / rename / delete│
│    └─ app.sock            gateway /app/com-image-server    │
│                                                            │
│  Gallery dir (default /vol1/@appshare/image-server)        │
│  Recycle bin (TRIM_PKGVAR/trash)                           │
└────────────────────────────────────────────────────────────┘
```

## Repository layout

```
.
├── x86/                    # x86_64 source (manifest + cmd + wizard + app + icons)
├── arm/                    # ARM64 source (synced with x86; only platform differs)
├── preflight.sh            # pre-build self-check script
├── assets/                 # images used by README
├── CHANGELOG.md
├── README.md              # 简体中文
├── README.en.md           # English
├── README.zh-TW.md        # 繁體中文
└── README.ja.md           # 日本語
```

One architecture directory (`x86/` or `arm/`):

```
x86/
├── manifest                # fnOS app manifest (version, ports, maintainer)
├── ICON.PNG / ICON_256.PNG # desktop icons (64 / 256, rounded transparent PNG)
├── cmd/                    # lifecycle scripts: start/stop/status, install/upgrade/config callbacks
├── wizard/                 # install / config / upgrade wizards
├── config/                 # privilege and resource config
└── app/
    ├── panel/              # gallery server + admin panel (Python stdlib, single process)
    └── ui/                 # desktop UI assets
```

## Installation

**App Center**: once listed, search for “Image Server” and install.

**Manual install**: download the `.fpk` for your architecture from [Releases](https://github.com/baozhididi/Image-Server/releases) first.

1. fnOS App Center → manual install, pick the `.fpk` for your architecture
2. In the wizard set an access password (at least 6 characters), then fill in the gallery port (default `28577`), panel port (default `28578`), gallery directory (empty uses the shared folder `/vol1/@appshare/image-server`) and an optional public domain
3. Open the icon on the desktop to reach the panel, or open the panel port directly

## Configuration

| Item | Default | Description |
| --- | --- | --- |
| Gallery port | 28577 | Port for direct image links and the directory listing |
| Panel port | 28578 | Port for the browser admin panel |
| Access password | set at install | At least 6 characters; used to sign in to the admin panel and access the gallery. In 1.0.1 it cannot be changed in app settings after install; reinstall to reset it |
| Gallery directory | empty | Absolute path to the image folder; empty uses the shared folder `/vol1/@appshare/image-server`. Must be readable/writable by the app user; if the gallery data cannot be read, check that the folder grants access to the app |
| Public domain | empty | Used for “copy public link”; empty uses the current address |

Change the ports / directory / domain: run the wizard again from fnOS app settings (`wizard/config`); the app restarts automatically after saving. If a directory change does not take effect, reinstall and set the directory in the wizard. The 1.0.1 access password cannot be changed after install; reinstall to reset it (1.0.2 adds password change in the settings page).

Direct gallery links require the access token. “Copy link” in the panel automatically generates `/s/<token>/<filename>` links; do not share tokenized links publicly.

## Development & build

```bash
# 1. Copy one architecture directory to a temp folder and edit the copy, never the baseline
cp -a x86 /tmp/image-build

# 2. Self-check (must pass)
./preflight.sh /tmp/image-build

# 3. Sign and pack
cd /tmp/image-build && fnpack build

# 4. Uninstall old → install new → verify in the panel
```

What `preflight.sh` checks: `__pycache__` / `.pyc`, runtime data, leftover comments, a private-terms list (kept outside the repo as `.private-patterns`, pointed to by `BARK_PATTERNS_FILE`), plus IP / email / token-like strings.

## Runtime data

All kept in the app's `TRIM_PKGVAR` directory (`/vol1/@appdata/com.image.server/`):

| File | Purpose |
| --- | --- |
| `trash/` | Recycle bin directory |
| `settings.json` | Public address saved by the panel (`public_url`) |
| `ports.conf` | Saved ports |
| `gallery.conf` | Saved gallery directory |
| `auth.json` | Password hash, session secret and gallery access token |
| `access_password.txt` | Automatically generated initial password when no password was provided (removed after a password is set) |
| `panel.log` | Panel log |
| `panel.pid` | Process id |

The default gallery directory is the shared folder `/vol1/@appshare/image-server` (the system grants the app user access), outside `TRIM_PKGVAR`. None of this data lives in the source or in the repository.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).
