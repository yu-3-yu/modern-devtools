# モダン開発ツールカタログ

コンテナで試せる開発・運用ツールを、評価・ライセンス・起動コマンドつきでまとめた静的サイトです。

公開先: https://yu-3-yu.github.io/modern-devtools/

## 構成

| 場所 | 内容 |
|---|---|
| `index.html`、`assets/` | 画面（ビルド不要） |
| `data/catalog.json` | ツール、カテゴリ、用途別比較。**編集するのは主にここ** |
| `data/stacks.json`、`stacks/` | 構成例の説明と `compose.yaml` |
| `data/metrics.json` | GitHubのスター数・最新リリース（自動生成。手で編集しない） |
| `data/smoke.json` | 起動確認の結果（自動生成。手で編集しない） |
| `scripts/`、`tests/fixtures/` | 自動更新・検証のスクリプトと、検証用のサンプルファイル |

## ツールを追加・修正する

`data/catalog.json` の `tools` に1行追加します。並び順は表示に影響しません。

| 項目 | 内容 |
|---|---|
| `id` | 英小文字とハイフン。`docker` の場合は `--name` と揃える |
| `cat` | `categories` にある名前 |
| `desc` / `use` / `why` / `note` | 概要 / 使う場面 / 選ぶ目安 / 注意点 |
| `repo` | GitHubの `所有者/リポジトリ`。GitHubにない場合は空にして `src` にURLを書く |
| `kind` | `docker`（コマンド1つ）、`compose`（公式の構成）、`k8s`、`cli` |
| `cmd` / `open` / `login` | 起動コマンド / 開くURL / 初期ログイン |
| `lic` | `oss`、`mixed`（一部制限）、`source`（ソース公開型） |
| `status` | `ok`、`caution`（注意あり）、`avoid`（新規採用は非推奨） |
| `score` | 定番度、導入しやすさ、汎用性、拡張性、将来性（各1〜5） |
| `check` | 起動確認の方法。`http`（`open` のURLが応答）、`tcp`（30秒動き続ける）、`exit`（正常終了）、`skip`（対象外） |

コマンドは bash と PowerShell の両方で動く形にします。ポートは `127.0.0.1:` を付けて公開し、現在のフォルダは `"${PWD}:/x"` と書きます。

最新版の番号は `note` に書かず、自動取得に任せます。

## 手元で確認する

```sh
python scripts/check_catalog.py --offline   # データの整合性
python -m http.server 8000                  # http://localhost:8000/ で表示
```

`index.html` を直接開くとデータを読み込めないため、必ずサーバー経由で開きます。

## 自動処理（GitHub Actions）

| ワークフロー | 実行時期 | 内容 |
|---|---|---|
| Deploy to GitHub Pages | `main` へのpush、下の2つの完了後 | サイトを公開 |
| Update metrics | 毎週月曜、データ変更時 | GitHubの指標を取得し、イメージとリンクの有無を確認 |
| Verify commands | 毎月1日は全件、データ変更時は変更分と未合格分 | 掲載コマンドと構成例を実際に起動して確認 |

起動確認に失敗したツールは「起動確認済み」の表示が消えます。理由は `data/smoke.json` の `detail` に残ります。
