<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">fnOS ネイティブアプリ Image Server · セルフホスト画像ライブラリ + ローカル管理パネル。インストール後すぐ使える、Docker 不要</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>日本語</b>
</p>

## これは何か

Image Server は NAS 上の画像フォルダを小さな画像ライブラリに変えるアプリです。1 つのポートが画像とディレクトリ一覧を配信し、もう 1 つのポートが閲覧・アップロード・名前変更・削除を行う管理パネルになります。管理パネルとギャラリーの各エンドポイントにはアクセスパスワードまたはアクセストークンが必要です。ネイティブプロセスとして動作し、fnOS 標準の Python 3 だけで動きます。Docker は不要です。

- **セルフホストギャラリー**：1 つのポート（既定 `28577`）で画像とディレクトリ一覧を配信し、すべての画像にアクセストークン付きの直リンク（`/s/<トークン>/<ファイル名>`）があります
- **ローカル管理パネル**：もう 1 つのポート（既定 `28578`）で閲覧・検索・アップロード・名前変更・削除ができ、デスクトップ入口は統合ゲートウェイ `/app/com-image-server` を使用
- **ネイティブプロセス**：NAS 上で直接動作し Docker 不要、アプリと一緒に起動・停止
- **安全なアクセス**：パスワードログイン、ギャラリー直リンクのトークン検証、パストラバーサルとシンボリックリンクの越境を遮断

## スクリーンショット

> スクリーンショットは架空のデモデータを使用しています（ドメイン・デバイス名・キー・ログはすべて例です）。
| ギャラリー | リンクをコピー |
| --- | --- |
| ![ギャラリー](assets/screenshot-gallery.png) | ![リンクをコピー](assets/screenshot-link.png) |

| ごみ箱 | 設定 |
| --- | --- |
| ![ごみ箱](assets/screenshot-trash.png) | ![設定](assets/screenshot-settings.png) |

| ダークテーマ | モバイル |
| --- | --- |
| ![ダークテーマ](assets/screenshot-gallery-dark.png) | ![モバイル](assets/screenshot-mobile-gallery.png) |

## 機能

**ギャラリーサービス**

- 専用ポートで画像とディレクトリ一覧を配信（ログイン状態またはアクセストークンが必要）
- すべての画像にアクセストークン付きの直リンク（`/s/<トークン>/<ファイル名>`）があり、Markdown・Web ページ・通知アイコンなどから参照可能

**管理パネル**

- アクセスパスワードでログイン、設定ページでパスワード変更とログアウトが可能
- サムネイルのグリッド表示、検索対応
- アップロード、名前変更、削除（削除はまずごみ箱へ）
- 3 段階の表示密度（大 / 中 / リスト）
- ライト / ダーク / 自動 の 3 テーマ
- 公開 / LAN のベースアドレスを確認・コピー、画像の参照リンクをコピー（アクセストークンを自動付与）
- モバイル対応レイアウト

**ごみ箱**

- 削除済み画像を一覧する専用ページ
- 大きなプレビュー、選択削除、一括削除

**設定ページ**

- 画像数、ごみ箱の使用量、合計使用量、最終更新、その他のファイル、現在のバージョン
- ギャラリーディレクトリの表示と権限ヒント
- アクセスパスワードの変更、ログアウト

**その他**

- デスクトップ入口は統合ゲートウェイ `/app/com-image-server`
- アプリセンターと UI のアイコンを 1024×1024 の高解像度に統一し、モバイルでも鮮明に表示
- インストールウィザード：アクセスパスワード、ギャラリーポート、パネルポート、ギャラリーディレクトリ、任意の Cloudflare Tunnel ドメイン
- アプリ設定の保存後に自動で再起動。ギャラリーディレクトリを読み取れない場合は権限確認を案内

## アーキテクチャ

```
画像直リンク / Markdown 参照
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS アプリ Image Server
┌────────────────────────────────────────────────────────┐
│  cmd/main  パネルプロセスの起動/停止                   │
│                                                        │
│  app/panel/server.py（1 プロセス・2 ポート）           │
│    ├─ ギャラリーポート 28577  直リンク + 一覧          │
│    ├─ パネルポート 28578  閲覧 / アップロード / 変更   │
│    └─ app.sock  統合ゲートウェイ /app/com-image-server │
│                                                        │
│  ギャラリーディレクトリ（既定 /vol1/@appshare/image-server） │
│  ごみ箱（TRIM_PKGVAR/trash）                           │
└────────────────────────────────────────────────────────┘
```

## ディレクトリ構成

```
.
├── x86/                    # x86_64 ソース（manifest + cmd + wizard + config + app + アイコン）
├── arm/                    # ARM64 ソース（x86 と同期、platform = arm）
├── assets/                 # README 用画像
├── preflight.sh            # ビルド前セルフチェックスクリプト
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

アーキテクチャごとのディレクトリ（`x86/` または `arm/`）：

```
x86/（または arm/）
├── manifest                # fnOS アプリマニフェスト（platform = x86 / arm）
├── ICON.PNG / ICON_256.PNG # アプリアイコン（1024×1024 高解像度）
├── cmd/                    # ライフサイクルスクリプト（start / stop / restart / status）
├── wizard/                 # インストール / 設定 / アップグレードウィザード
├── config/                 # 権限とリソース設定
└── app/
    ├── panel/              # ギャラリーサービス + 管理パネル（Python 標準ライブラリ、単一プロセス、1024×1024 パネルアイコン入り）
    └── ui/                 # デスクトップ入口リソース（1024×1024 アイコン入り）
```

## インストール

**アプリセンター**：公開後は「Image Server」を検索してインストール。

**手動インストール**：[Releases](https://github.com/baozhididi/Image-Server/releases) からアーキテクチャに合うパッケージ（`com.image.server_1.0.2_x86.fpk` または `com.image.server_1.0.2_arm.fpk`）をダウンロードし、fnOS アプリセンター → 手動インストール。

1. ウィザードでアクセスパスワード（6 文字以上）、ギャラリーポート（既定 `28577`）、パネルポート（既定 `28578`）、ギャラリーディレクトリ（空なら共有フォルダ `/vol1/@appshare/image-server`）、任意の公開ドメインを設定
2. デスクトップのアイコンからパネルを開くか、パネルポートに直接アクセス
3. ログイン後「リンクをコピー」でアクセストークン付きの直リンクを取得。設定ページでアクセスパスワードを変更可能

> ギャラリー直リンクにはアクセストークンが必要です。パネルの「リンクをコピー」は `/s/<トークン>/` プレフィックス付きのリンクを自動生成します。トークン付きリンクを公開しないでください。

## 設定

| 項目 | 既定値 | 説明 |
| --- | --- | --- |
| ギャラリーポート | 28577 | 画像直リンクとディレクトリ一覧のポート |
| 管理パネルポート | 28578 | ブラウザからパネルを開くポート |
| アクセスパスワード | インストール時に設定 | 6 文字以上。管理パネルへのログインとギャラリーへのアクセスに使用。設定ページで変更可能 |
| ギャラリーディレクトリ | 空 | 画像フォルダの絶対パス。空なら共有フォルダ `/vol1/@appshare/image-server`。アプリユーザーが読み書きできる必要があり、画像を読み取れない場合はフォルダのアクセス権を確認 |
| 公開ドメイン | 空 | 「公開リンクをコピー」に使用。空なら現在のアクセス先 |

ポート / ディレクトリ / ドメインの変更：fnOS のアプリ設定からウィザードを再実行（`wizard/config`）。保存後アプリは自動で再起動します。ディレクトリ変更が反映されない場合は、再インストールしてウィザードで指定してください。
パスワード変更：パネル右上の設定 → 「アクセスパスワードを変更」。保存後は再ログインが必要です。

## データの保存先

| 項目 | パス |
| --- | --- |
| データディレクトリ（パスワードハッシュ、セッションキー、ポート、ギャラリー設定、ログなど） | `/vol1/@appdata/com.image.server/` |
| プログラムディレクトリ | `/vol1/@appcenter/com.image.server/` |
| 既定のギャラリーディレクトリ（自動承認） | `/vol1/@appshare/image-server` |
| ごみ箱 | `/vol1/@appdata/com.image.server/trash/` |
| デスクトップ入口 | `/app/com-image-server` |
| ギャラリーポート / パネルポート | `28577` / `28578`（ウィザードで変更可能） |

データディレクトリの主なファイル：

| ファイル | 用途 |
| --- | --- |
| `auth.json` | パスワードハッシュ、セッションキー、ギャラリーアクセストークン |
| `access_password.txt` | パスワード未指定時のみ自動生成される初期パスワード（設定後に自動削除） |
| `ports.conf` | 保存されたポート |
| `gallery.conf` | 保存されたギャラリーディレクトリ |
| `settings.json` | パネルが保存した公開アドレス（`public_url`） |
| `panel.log` / `panel.pid` | パネルログとプロセス ID |
| `trash/` | ごみ箱ディレクトリ |

既定のギャラリーディレクトリは共有フォルダ `/vol1/@appshare/image-server` で、データディレクトリの外にあります。これらのデータはソースやリポジトリには含まれません。

## 開発とビルド

Python 標準ライブラリのみのプロジェクトで、上流バイナリへの依存はありません。fnpack と開発者証明書が必要です：

```bash
# 1. アーキテクチャごとのディレクトリを一時作業ディレクトリにコピー
cp -a x86 /tmp/image-build-x86
cp -a arm /tmp/image-build-arm

# 2. ビルド前セルフチェック
./preflight.sh /tmp/image-build-x86
./preflight.sh /tmp/image-build-arm

# 3. パッケージ（fnpack で署名）
cd /tmp/image-build-x86 && fnpack build
cd /tmp/image-build-arm && fnpack build

# 出力: com.image.server_1.0.2_x86.fpk / com.image.server_1.0.2_arm.fpk
```

`x86_64` と `ARM64` の両方を提供しています（`manifest` の `platform = x86 / arm`）。`preflight.sh` は `__pycache__` / `.pyc`、実行データ、残ったコメント、プライベート用語リスト（リポジトリ外の `.private-patterns`、`IMG_PATTERNS_FILE` で指定可能）、IP / メール / token 風の文字列をチェックします。

## 更新履歴

[CHANGELOG.md](CHANGELOG.md) を参照してください。

## クレジットと免責

- Image Server の管理パネルとギャラリーサービスは本プロジェクト独自のコードです
- 本プロジェクトはサードパーティの fnOS アプリであり、飛牛公式とは関係ありません
- リポジトリ：[github.com/baozhididi/Image-Server](https://github.com/baozhididi/Image-Server)
