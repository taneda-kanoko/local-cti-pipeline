# local-cti-pipeline

公開されているセキュリティ情報を集めて、要約し、CVE を照合する小さなパイプライン。要約はローカル LLM（Ollama）で行い、有料の外部 API は使わない。外部への接続は、公開情報（RSS・CISA KEV）の取得だけ。

インフラエンジニアの業務外の学習として作っている。何を集めてどう処理するかは自分で決め、実装は AI に書かせて、動作の理由を確かめながら進めた。

---

## なぜ作ったか（設計の動機）

- **処理はローカル** — 集めた記事の要約・照合・保存は手元のマシンで行い、外部の LLM サービスには送らない
- **ゼロコスト運用** — LLM推論を含めて従量課金が一切発生しない
- **止まりにくさ** — 要約は、外部の LLM サービスの停止に影響されない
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

              処理と保存はローカルマシン · 外部への接続は RSS と CISA KEV の取得だけ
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

集めた記事の要約・照合・保存をローカルマシンで行い、外部の LLM サービスには送らない。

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
