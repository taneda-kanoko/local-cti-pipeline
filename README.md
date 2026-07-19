# local-cti-pipeline

外部APIにもクラウドにも一切依存しない、完全ローカル完結の脅威インテリジェンス処理パイプライン。公開セキュリティ情報の収集・要約・付加分析を、すべてマシン内で完結させる — ローカルLLM推論、SQLite、Flask。外部APIコストゼロ、データがホストの外に出ない。

インフラエンジニアからセキュリティへの転換に向けた個人研究として設計・構築している。

---

## なぜ作ったか（設計の動機）

- **ローカル完結** — 扱う情報を外部APIに送らない。オフラインでも動作する
- **ゼロコスト運用** — LLM推論を含めて従量課金が一切発生しない
- **可用性** — 外部サービスの停止に依存しない、自己完結した基盤
- **日常への組み込み** — 収集から可視化までを一連のパイプラインとして自動化する

---

## アーキテクチャ

```
Data sources        Pipeline                      Output
────────────        ──────────────────            ──────────────
RSS feeds     ─▶    collect  (取得・重複除去)
                    summarize(ローカルLLM要約)  ─▶  SQLite (articles / cves)
                    enrich   (CVE抽出・KEV照合)         │
                                                        ▼
                                                   Flask dashboard
                                                   (記事一覧 API + UI)

              すべてローカルマシンで処理 · 外部にデータを出さない
```

`pipeline.run` が collect → summarize → enrich → store を1サイクルで実行し、Flask ダッシュボードが蓄積結果を記事一覧として表示する。

---

## 技術スタック

| レイヤー | 技術 |
|---------|------|
| 言語 | Python 3.12 |
| LLM | Ollama（ローカル実行 — 推論コスト0） |
| DB | SQLite |
| Web | Flask |
| 収集 | feedparser |
| 脅威データ源 | RSS feeds, CISA KEV |

---

## 主な機能

- 複数の公開RSSフィードの収集と、タイトル類似度による重複除去
- ローカルLLM（Ollama）による記事の日本語要約
- CVE の自動抽出と、CISA KEV（既知悪用脆弱性リスト）との照合
- SQLite への蓄積（記事とCVEを関連付けて保存）
- 蓄積結果を記事一覧として表示する Flask ダッシュボード（`/api/articles` / `/api/health`）

---

## 設計原則

**Zero cost** · **Local-first** · **Privacy by default**

すべての処理をローカルマシンで完結させ、機密性のある情報をホストの外に出さない。

---

## 構成

```
local-cti-pipeline/
├── pipeline/
│   ├── collect.py      # RSS取得・重複除去
│   ├── summarize.py    # ローカルLLM要約
│   ├── enrich.py       # CVE抽出・KEV照合
│   ├── storage.py      # SQLite（articles / cves）
│   └── run.py          # オーケストレーション
├── dashboard/
│   ├── app.py          # Flask（記事一覧API + 静的配信）
│   └── index.html      # 記事一覧UI
├── config.example.yaml
└── feeds.example.yaml
```

---

## ローカルでの実行

```bash
# 1. Ollama をインストールし、モデルを取得
ollama pull <model>

# 2. 依存関係
pip install -r requirements.txt

# 3. 設定（見本をコピーして各自の環境に合わせて編集）
cp config.example.yaml config.yaml
cp feeds.example.yaml feeds.yaml

# 4. パイプライン実行（収集 → 要約 → CVE照合 → 蓄積）
python -m pipeline.run

# 5. ダッシュボード起動（既定ポートは環境変数 CTI_DASHBOARD_PORT で変更可）
python dashboard/app.py
```

---

## スコープについて

本リポジトリは、収集・分析・可視化のコア部分を公開している。運用しているシステムには他の分析機能も含まれるが、その一部は意図的に公開ツリーの外に置いている — 自分が扱う情報の何を出して何を伏せるかを判断すること自体を、運用の一部として実践している。

---

## 免責事項

本リポジトリで扱う情報はすべて公開情報のみを使用し、防御目的での分析を目的としている。実際の攻撃への転用や、外部システムへの不正アクセスは一切行っていない。
