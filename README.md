# モダン開発ツール カタログ（コンテナで試せる）

`index.html` 1枚の静的サイトです。ツールの追加は `index.html` 内の `TOOLS` 配列に1行足すだけです。

## GitHub Pages で公開する手順
1. GitHub で新規リポジトリを作成
2. このフォルダの内容を push（`main` ブランチ）
3. リポジトリの Settings → Pages → Source を **GitHub Actions** に設定
4. push 後、`https://<ユーザー名>.github.io/<リポジトリ名>/` で閲覧可能

```sh
git init -b main
git add .
git commit -m "init"
git remote add origin https://github.com/<ユーザー名>/<リポジトリ名>.git
git push -u origin main
```

## 客観指標（GitHub スター数など）
- `scripts/fetch_metrics.py` が GitHub API からスター数・最新リリース・ライセンス・最終 push を取得し、`metrics.json` に保存します。
- `.github/workflows/metrics.yml` が毎週月曜に自動実行します。初回は Actions タブから **Update metrics** を手動実行（Run workflow）してください。
- 取得後、`pages.yml` が自動で再デプロイします。
- 対象リポジトリの追加・修正は `scripts/fetch_metrics.py` の `REPOS` を編集します。
