<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">Native fnOS app Image Server · self-hosted image library + local admin panel, ready out of the box, no Docker required</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## What is this

Image Server turns an image folder on your NAS into a small image library: one port serves images and a directory listing, and another port runs an admin panel for browsing, uploading, renaming and deleting images. Both the admin panel and the gallery endpoints require the access password or an access token. It runs as a native process and only needs the Python 3 that ships with fnOS — no Docker.

- **Self-hosted gallery**: one port (default `28577`) serves images and a directory listing, and every image has a tokenized direct link (`/s/<token>/<filename>`)
- **Local admin panel**: another port (default `28578`) handles browsing, search, upload, rename and delete; the desktop entry uses the fnOS gateway at `/app/com-image-server`
- **Native process**: runs directly on the NAS without Docker and starts/stops with the app
- **Secure access**: password login, gallery link token validation, and path traversal / symlink escape protection

## Screenshots

> Screenshots use fictional demo data (domains, device names, keys and logs are examples).
| Gallery | Copy link |
| --- | --- |
| ![Gallery](assets/screenshot-gallery.png) | ![Copy link](assets/screenshot-link.png) |

| Recycle bin | Settings |
| --- | --- |
| ![Recycle bin](assets/screenshot-trash.png) | ![Settings](assets/screenshot-settings.png) |

| Dark theme | Mobile |
| --- | --- |
| ![Dark theme](assets/screenshot-gallery-dark.png) | ![Mobile](assets/screenshot-mobile-gallery.png) |

## Features

**Gallery service**

- Dedicated port for images and a directory listing; requires a signed-in session or an access token
- Every image has a tokenized direct link (`/s/<token>/<filename>`), usable from Markdown, web pages, notification icons and more

**Admin panel**

- Access-password login, with password change and sign-out on the settings page
- Thumbnail grid with search
- Upload, rename, delete (deleted files go to the recycle bin first)
- Three density levels (large / medium / list)
- Light / dark / auto themes
- View and copy the public / LAN base address, and copy an image's reference link (includes the access token automatically)
- Responsive on mobile

**Recycle bin**

- Separate page listing deleted images
- Large preview, delete selected, clear all

**Settings page**

- Image count, recycle bin usage, total usage, last update, other files and current version
- Gallery directory display and permission hint
- Change access password, sign out

**Other**

- Desktop entry through the fnOS gateway at `/app/com-image-server`
- App Center and UI icons use unified 1024×1024 HD artwork, sharp on mobile
- Install wizard: access password, gallery port, panel port, gallery directory, optional Cloudflare Tunnel domain
- The app restarts automatically after app settings are saved; if the gallery directory is unreadable, the panel prompts you to check its permissions

## Architecture

```
Direct image link / Markdown reference
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS app Image Server
┌──────────────────────────────────────────────────────────┐
│  cmd/main  start/stop the panel process                  │
│                                                          │
│  app/panel/server.py (one process, two ports)            │
│    ├─ gallery port 28577  direct links + listing         │
│    ├─ panel port 28578    browse / upload / rename / del │
│    └─ app.sock            gateway /app/com-image-server  │
│                                                          │
│  Gallery dir (default /vol1/@appshare/image-server)      │
│  Recycle bin (TRIM_PKGVAR/trash)                         │
└──────────────────────────────────────────────────────────┘
```

## Repository layout

```
.
├── x86/                    # x86_64 source (manifest + cmd + wizard + config + app + icons)
├── arm/                    # ARM64 source (synced with x86, platform = arm)
├── assets/                 # README images
├── preflight.sh            # pre-build self-check script
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

One architecture directory (`x86/` or `arm/`):

```
x86/ (or arm/)
├── manifest                # fnOS app manifest (platform = x86 / arm)
├── ICON.PNG / ICON_256.PNG # app icons (1024×1024 HD)
├── cmd/                    # lifecycle scripts (start / stop / restart / status)
├── wizard/                 # install / config / upgrade wizards
├── config/                 # privilege and resource config
└── app/
    ├── panel/              # gallery server + admin panel (Python stdlib, single process, with 1024×1024 panel icon)
    └── ui/                 # desktop entry assets (with 1024×1024 icons)
```

## Installation

**App Center**: once listed, search for “Image Server” and install.

**Manual install**: download the package for your architecture (`com.image.server_1.0.2_x86.fpk` or `com.image.server_1.0.2_arm.fpk`) from [Releases](https://github.com/baozhididi/Image-Server/releases), then use fnOS App Center → manual install.

1. In the wizard, set an access password (at least 6 characters), the gallery port (default `28577`), the panel port (default `28578`), the gallery directory (empty uses the shared folder `/vol1/@appshare/image-server`) and an optional public domain
2. Open the panel from the desktop icon or by visiting the panel port directly
3. After signing in, “Copy link” generates a tokenized direct link; the access password can be changed on the settings page

> Gallery direct links require the access token. “Copy link” in the panel automatically generates links with the `/s/<token>/` prefix; do not share tokenized links publicly.

## Configuration

| Item | Default | Description |
| --- | --- | --- |
| Gallery port | 28577 | Port for direct image links and the directory listing |
| Panel port | 28578 | Port for the browser admin panel |
| Access password | set at install | At least 6 characters; used to sign in to the panel and access the gallery; changeable on the settings page |
| Gallery directory | empty | Absolute path to the image folder; empty uses the shared folder `/vol1/@appshare/image-server`. Must be readable/writable by the app user; if gallery data cannot be read, check that the folder grants access to the app |
| Public domain | empty | Used for “copy public link”; empty uses the current address |

Change ports / directory / domain: run the wizard again from fnOS app settings (`wizard/config`); the app restarts automatically after saving. If a directory change does not take effect, reinstall and set the directory in the wizard.
Change password: open the panel → Settings (top right) → “Change access password”; sign in again after saving.

## Data locations

| Item | Path |
| --- | --- |
| Data directory (password hash, session secret, ports, gallery settings, logs, etc.) | `/vol1/@appdata/com.image.server/` |
| Program directory | `/vol1/@appcenter/com.image.server/` |
| Default gallery directory (auto-authorized) | `/vol1/@appshare/image-server` |
| Recycle bin | `/vol1/@appdata/com.image.server/trash/` |
| Desktop entry | `/app/com-image-server` |
| Gallery port / panel port | `28577` / `28578` (changeable in the wizard) |

Main files in the data directory:

| File | Purpose |
| --- | --- |
| `auth.json` | Password hash, session secret and gallery access token |
| `access_password.txt` | Initial password generated when no password was provided (removed after a password is set) |
| `ports.conf` | Saved ports |
| `gallery.conf` | Saved gallery directory |
| `settings.json` | Public address saved by the panel (`public_url`) |
| `panel.log` / `panel.pid` | Panel log and process id |
| `trash/` | Recycle bin directory |

The default gallery directory is the shared folder `/vol1/@appshare/image-server`, outside the data directory. None of this data lives in the source or in the repository.

## Development & build

Pure Python standard-library project with no upstream binaries. Requires fnpack and a developer certificate:

```bash
# 1. Copy each architecture directory to a temp working directory
cp -a x86 /tmp/image-build-x86
cp -a arm /tmp/image-build-arm

# 2. Run the pre-build self-check
./preflight.sh /tmp/image-build-x86
./preflight.sh /tmp/image-build-arm

# 3. Pack (signed by fnpack)
cd /tmp/image-build-x86 && fnpack build
cd /tmp/image-build-arm && fnpack build

# Output: com.image.server_1.0.2_x86.fpk / com.image.server_1.0.2_arm.fpk
```

Both `x86_64` and `ARM64` are provided (`platform = x86 / arm` in the manifest). `preflight.sh` checks for `__pycache__` / `.pyc`, runtime data, leftover comments, a private-terms list (kept outside the repo as `.private-patterns`, selectable with `IMG_PATTERNS_FILE`), and IP / email / token-like strings.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Credits & disclaimer

- The Image Server admin panel and gallery service are original code from this project
- This is a third-party fnOS app and is not affiliated with fnOS / 飞牛
- Repository: [github.com/baozhididi/Image-Server](https://github.com/baozhididi/Image-Server)
