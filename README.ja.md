<p align="center">
  <img src="docs/assets/logo.png" alt="MA-PMOのロゴ：チェックマークを囲んで手をつなぐ7人の笑顔のエージェント" width="160">
</p>

<h1 align="center">MA-PMO — Multi-Agent Project Management Office</h1>

<p align="center"><i>PMOの仕事を進める7人の小さなAIエージェント。大事な決定は必ず人に確認します。</i></p>

<p align="center"><a href="https://huggingface.co/spaces/ma-pmo/demo"><b>▶ ライブデモ</b></a> · 読み取り専用、インストール不要</p>

<p align="center"><a href="README.md">English</a> | <a href="README.ko.md">한국어</a> | <a href="README.zh.md">简体中文</a> | <b>日本語</b></p>

[![CI](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml/badge.svg)](https://github.com/ma-pmo/ma-pmo-ext/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ma-pmo.svg)](https://pypi.org/project/ma-pmo/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25689774.svg)](https://doi.org/10.5281/zenodo.25689774)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial license available](https://img.shields.io/badge/Commercial_license-available-green.svg)](COMMERCIAL_LICENSE.md)

> 正式な文書は英語の [README.md](README.md) で、これは主な内容の日本語版です。ネイティブスピーカーによる確認はまだ受けていません。誤りは [Issue](https://github.com/ma-pmo/ma-pmo-ext/issues) でお知らせください。ほかの文書は今のところ英語と韓国語だけです。

MA-PMOは、ポートフォリオ管理とプロジェクト管理のための**LLMを使ったスーパーバイザー・ワーカー型マルチエージェントシステム**です。7つのエージェント（A1〜A7）が、日程の作成、リソースの割り当て、リスクの早期発見、ゲート審査、教訓の検索、経営層向け報告書の作成を行います。エージェント同士はバージョン付きでスキーマ検証済みのメッセージでやり取りし、リスクの高い決定はすべて人が承認します。

![今日：決定を待つ2件と、ほかの人が果たすべきコミットメント](docs/assets/today-ja.png)

## 主な特長

- **協力する7つのエージェント**：A1オーケストレーターが目標をA2計画（CPM）、A3リソース、A4リスク、A5報告、A6ガバナンス、A7ナレッジ（引用必須のRAG）に割り当て、A8監査がそれぞれの決定を照合します。
- **オフラインで動作**：APIキーがなくても、すべてのエージェントが決定論的な処理に切り替わり、全体が最初から最後まで動きます。Anthropicのキーかローカルの**Ollama**モデルを設定するとLLMを使います。
- **決めるのは人**：深刻度の高いリスク、不合格のゲート、確信度の低いメッセージは承認キューで待機します。
- **すべての決定を記録**：根拠、選択肢、結果、誰が決め、誰に知らせたかを残し、W3C PROV-JSONで書き出せます。
- **ガバナンスのガードレール**：許容範囲、職務分離、通知先の許可リスト、入力の確認、停止スイッチを、バージョン付きのポリシーで管理します。
- **そのまま送れるPMO報告書**：状況、経営層向け、例外、ゲート、終結の報告書。数値は計画から計算し、LLMの文章は数値と照合します。
- **PMOの仕事のための管理画面**：今日、プロジェクト、エージェント、記録、設定の5画面。デモの承認依頼113件は2件の決定にまとまります。
- **連携**：SlackとWebhookの通知、データソースとしてのJira Cloud・GitHub・Linear、.icsのリソースカレンダー、MCPサーバー。

| 1件の決定：確認したこと、意見の違い、回答 |
|---|
| ![1件の決定：日程・要員・リスクのエージェントが確認したこと、賛成と反対のエージェント、決定欄](docs/assets/case-ja.png) |

## クイックスタート

### PyPIからインストール（API、エージェント、CLI）

```bash
pip install ma-pmo
ma-pmo init-db                 # SQLiteのスキーマを作成し、デモのポートフォリオを読み込む
MA_PMO_LANG=ja ma-pmo serve    # API：http://127.0.0.1:8000（ドキュメントは /docs）
ma-pmo eval                    # H1〜H5の評価の要約。APIキー不要
```

### ソースから実行（管理画面を含む）

```bash
git clone https://github.com/ma-pmo/ma-pmo-ext.git && cd ma-pmo-ext
make dev          # 依存パッケージのインストールと .env の作成
make db-init      # SQLiteのスキーマとデモデータ
make api          # FastAPI：http://localhost:8000/docs
make web          # 管理画面：http://localhost:3000
```

### Docker

```bash
docker run -d -p 8000:8000 -e MA_PMO_LANG=ja -v ma-pmo-data:/app/data ghcr.io/ma-pmo/ma-pmo-api:latest
docker run -d -p 3000:3000 -e MA_PMO_API_BASE=http://localhost:8000 ghcr.io/ma-pmo/ma-pmo-web:latest
```

ブラウザで `http://localhost:3000` を開き、右上の言語メニューで**日本語**を選びます。

### LLMを使う（任意）

| 方法 | 設定 |
|---|---|
| オフライン | 設定不要 |
| ローカルのOllama（無料） | `ollama pull llama3.1:8b` のあと `make api-ollama` |
| Anthropic Claude | `.env` に `ANTHROPIC_API_KEY` を設定し、`make api` |

### 言語

| 場所 | 方法 |
|---|---|
| 管理画面 | 右上の言語メニュー（選択は保存されます）、またはURLに `?lang=ja` |
| API | クエリパラメーター `?lang=ja` またはヘッダー `Accept-Language: ja` |
| CLI、報告書、LLM出力の既定値 | `MA_PMO_LANG=ja`（既定は `en`） |

エージェントが書いた内容は作成時の言語で保存されます。あとで言語を切り替えても、保存済みの記録は翻訳されません。講座の実習（`ma-pmo learn`）と論文の実験は英語と韓国語だけで、日本語を選ぶと英語で表示されます。

### ほかの人がアクセスする前に

APIはローカルでの利用を想定し、最初は**認証がオフ**です。公開する前にAPIキーかOIDCログインを有効にしてください：[docs/AUTH.md](docs/AUTH.md)（英語）。

## そのほかの文書（英語）

[管理画面の概要](docs/OVERVIEW.md) · [報告書](docs/REPORTS.md) · [決定のレビュー](docs/REVIEW.md) · [ガードレール](docs/GUARDRAILS.md) · [連携](docs/INTEGRATIONS.md) · [MCP](docs/MCP.md) · [複数チームでの利用](docs/MULTI-TEAM.md) · [デプロイ](deploy/README.md) · [READMEの全文](README.md)

## ライセンス

MA-PMOはデュアルライセンスです。[GNU AGPL-3.0-or-later](LICENSE)（[追加条項](ADDITIONAL_TERMS.md)付き）または[商用ライセンス](COMMERCIAL_LICENSE.md)で利用できます。ライセンス文書の日本語訳はなく、英語の原文が適用されます。商用ライセンスとお問い合わせ：[mjinttt@gmail.com](mailto:mjinttt@gmail.com)。

「MA-PMO」とロゴはmyeongjin.jiの商標です。[TRADEMARKS.md](TRADEMARKS.md) を参照してください。Copyright © 2026 myeongjin.ji.
