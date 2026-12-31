<p align="center">
  <img src="assets/icon.png" width="128" alt="Image Server">
</p>

<h1 align="center">Image Server</h1>

<p align="center">fnOS ネイティブアプリ Image Server · セルフホスト画像ライブラリ + ローカル管理パネル。インストール後すぐ使える、Docker 不要</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.1-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.en.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>日本語</b>
</p>

## これは何か

Image Server は NAS 上の画像フォルダを小さな画像ライブラリに変えるアプリです。1 つのポートが画像とディレクトリ一覧を配信し、もう 1 つのポートが閲覧・アップロード・名前変更・削除を行う管理パネルになります。管理パネルとギャラリーの各エンドポイントにはアクセスパスワードまたはアクセストークンが必要です。ネイティブプロセスとして動作し、NAS 標準の Python 3 だけで動きます。Docker は不要です。

こんな用途に：

- Markdown のメモや Web ページ、通知アイコン用の安定した画像直リンク
- スマホで撮った写真をアップロードしてリンクで共有
- 数枚の画像のためにオブジェクトストレージや画像ホスティングを用意したくない

## 機能

**ギャラリーサービス**
- 専用ポートで画像とディレクトリ一覧を配信（ログイン状態またはアクセストークンが必要）
- すべての画像にアクセストークン付きの直リンク（`/s/<トークン>/<ファイル名>`）があり、Markdown・Web ページ・通知アイコンなどから参照可能

**管理パネル**
- アクセスパスワードでログイン
- サムネイルのグリッド表示、検索対応
- アップロード、名前変更、削除（削除はまずごみ箱へ）
- 3 段階の表示密度（大 / 中 / リスト）
- ライト / ダーク / 自動 の 3 テーマ
- 公開 / LAN のベースアドレスを確認・コピー、画像の参照リンクをコピー（アクセストークンを自動付与）
- モバイル対応レイアウト

**ごみ箱**
- 削除済み画像を一覧する専用ページ
- 大きなプレビュー、選択削除、一括削除

**その他**
- デスクトップ入口は統合ゲートウェイ `/app/com-image-server`
- インストールウィザード：アクセスパスワード、ギャラリーポート、パネルポート、ギャラリーディレクトリ、任意の Cloudflare Tunnel ドメイン

## アーキテクチャ

```
画像直リンク / Markdown 参照
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS アプリ Image Server
┌────────────────────────────────────────────────────────────────┐
│  cmd/main  パネルプロセスの起動/停止                           │
│                                                                │
│  app/panel/server.py（1 プロセス・2 ポート）                   │
│    ├─ ギャラリーポート 28577  直リンク + 一覧                  │
│    ├─ パネルポート 28578  閲覧 / アップロード / 名前変更 / 削除│
│    └─ app.sock        統合ゲートウェイ /app/com-image-server   │
│                                                                │
│  ギャラリーディレクトリ（既定 /vol1/@appshare/image-server）   │
│  ごみ箱（TRIM_PKGVAR/trash）                                   │
└────────────────────────────────────────────────────────────────┘
```

## ディレクトリ構成

```
.
├── x86/                    # x86_64 ソース（manifest + cmd + wizard + app + アイコン）
├── arm/                    # ARM64 ソース（x86 と同期。platform のみ差分）
├── preflight.sh            # ビルド前のセルフチェックスクリプト
├── assets/                 # README 用画像
├── CHANGELOG.md
├── README.md              # 简体中文
├── README.en.md           # English
├── README.zh-TW.md        # 繁體中文
└── README.ja.md           # 日本語
```

アーキテクチャごとのディレクトリ（`x86/` または `arm/`）：

```
x86/
├── manifest                # fnOS アプリマニフェスト（バージョン・ポート・メンテナ）
├── ICON.PNG / ICON_256.PNG # デスクトップアイコン（64 / 256、角丸・透過 PNG）
├── cmd/                    # ライフサイクルスクリプト：start/stop/status、install/upgrade/config コールバック
├── wizard/                 # インストール / 設定 / アップグレード ウィザード
├── config/                 # 権限とリソース設定
└── app/
    ├── panel/              # ギャラリーサービス + 管理パネル（Python 標準ライブラリ、単一プロセス）
    └── ui/                 # デスクトップ UI リソース
```

## インストール

**アプリセンター**：公開後は「Image Server」を検索してインストール。

**手動インストール**：先に [Releases](https://github.com/baozhididi/Image-Server/releases) からアーキテクチャに合う `.fpk` をダウンロード。

1. fnOS アプリセンター → 手動インストール で、アーキテクチャに合う `.fpk` を選択
2. ウィザードでアクセスパスワード（6 文字以上）を設定し、ギャラリーポート（既定 `28577`）、パネルポート（既定 `28578`）、ギャラリーディレクトリ（空なら共有フォルダ `/vol1/@appshare/image-server`）、任意の公開ドメインを入力
3. デスクトップのアイコンからパネルを開くか、パネルポートに直接アクセス

## 設定

| 項目 | 既定値 | 説明 |
| --- | --- | --- |
| ギャラリーポート | 28577 | 画像直リンクとディレクトリ一覧のポート |
| 管理パネルポート | 28578 | ブラウザからパネルを開くポート |
| アクセスパスワード | インストール時に設定 | 6 文字以上。管理パネルへのログインとギャラリーへのアクセスに使用。1.0.1 ではインストール後にアプリ設定から変更できないため、変更するには再インストールが必要 |
| ギャラリーディレクトリ | 空 | 画像フォルダの絶対パス。空なら共有フォルダ `/vol1/@appshare/image-server`。アプリユーザーが読み書きできる必要があり、画像を読み取れない場合はフォルダのアクセス権を確認 |
| 公開ドメイン | 空 | 「公開リンクをコピー」に使用。空なら現在のアクセス先 |

ポート / ディレクトリ / ドメインの変更：fnOS のアプリ設定からウィザードを再実行（`wizard/config`）。保存後アプリは自動で再起動します。ディレクトリ変更が反映されない場合は、再インストールしてウィザードで指定してください。1.0.1 のアクセスパスワードはインストール後に変更できないため、変更するには再インストールしてください（1.0.2 では設定ページでパスワード変更が可能）。

ギャラリー直リンクにはアクセストークンが必要です。パネルの「リンクをコピー」は `/s/<トークン>/<ファイル名>` 形式のリンクを自動生成します。トークン付きリンクを公開しないでください。

## 開発とビルド

```bash
# 1. アーキテクチャのディレクトリを一時フォルダにコピーし、コピー側で編集する（ベースは直接編集しない）
cp -a x86 /tmp/image-build

# 2. セルフチェック（通過が必須）
./preflight.sh /tmp/image-build

# 3. 署名してパッケージ
cd /tmp/image-build && fnpack build

# 4. 旧版をアンインストール → 新版をインストール → パネルで確認
```

`preflight.sh` のチェック項目：`__pycache__` / `.pyc`、実行データ、残ったコメント、プライベート用語リスト（リポジトリ外の `.private-patterns` に置き、`BARK_PATTERNS_FILE` で指定）、さらに IP / メール / token 風の文字列を検出します。

## 実行時データ

すべてアプリの `TRIM_PKGVAR` ディレクトリ（`/vol1/@appdata/com.image.server/`）にあります：

| ファイル | 用途 |
| --- | --- |
| `trash/` | ごみ箱ディレクトリ |
| `settings.json` | パネルが保存した公開アドレス（`public_url`） |
| `ports.conf` | 保存されたポート |
| `gallery.conf` | 保存されたギャラリーディレクトリ |
| `auth.json` | パスワードハッシュ、セッションシークレット、ギャラリーアクセストークン |
| `access_password.txt` | パスワード未指定時のみ自動生成される初期パスワード（設定後は自動削除） |
| `panel.log` | パネルのログ |
| `panel.pid` | プロセス ID |

既定のギャラリーディレクトリは共有フォルダ `/vol1/@appshare/image-server`（システムがアプリユーザーに自動でアクセス権を付与）で、`TRIM_PKGVAR` の外にあります。ソースやリポジトリにこれらのデータは含まれません。

## 更新履歴

[CHANGELOG.md](CHANGELOG.md) を参照。
