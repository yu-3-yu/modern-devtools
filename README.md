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
