# gmail-maintener

Gmail の不要メールを大量に削除し、今後の流入をブロックするための個人用ツール。
GUI から手動で消すには件数が多すぎる場合に使う。

License: MIT (see [LICENSE](./LICENSE)).

## 設計方針

- **読み取り(分析)** は Google Takeout でダウンロードした mbox をローカル解析する（API 呼び出しゼロ）
- **書き込み(削除/フィルタ作成)** だけ Gmail API を使う

Gmail API は per-message なヘッダ取得が必要で、数万件規模の分析には不向き。
mbox を一度ダウンロードすれば、何度でも切り口を変えて集計できる。

## セットアップ

### 1. GCP 側

1. https://console.cloud.google.com/ でプロジェクト作成（個人用なら共通の `personal-automation` 等で良い）
2. **Gmail API** を有効化
3. **OAuth 同意画面** を External / Testing で設定し、自分のアドレスを Test users に追加
4. **OAuth クライアント ID**（Desktop app）を作成 → JSON をダウンロード
5. ダウンロードした JSON を `credentials.json` という名前でこのディレクトリに置く

### 2. ローカル

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python auth.py   # 初回のみブラウザが開いて同意 → token.json 生成
```

`auth.py` が成功するとメールアドレスと総メッセージ数が表示される。

### 3. mbox のダウンロード（分析用）

1. https://takeout.google.com で **メール のみ** を選択して mbox 形式でエクスポート
2. 通知メールが届いたらダウンロード（数百MB〜数GB）
3. 解凍して `.mbox` ファイルを取り出す

## 使い方

### 分析（API 不使用）

```bash
python analyze_mbox.py /path/to/All\ mail.mbox
python analyze_mbox.py /path/to/All\ mail.mbox --since 2025-01-01 --top 100
```

送信者アドレス別・ドメイン別のランキングを出力する。これを見て削除対象を決める。

### 削除＆ブロック（一括）

`config.yaml` の `block_domains` に対象ドメインを書く。

```bash
python purge_and_block.py                  # dry-run（件数表示のみ）
python purge_and_block.py --execute        # 既存メール完全削除 + フィルタ作成
python purge_and_block.py -c custom.yaml   # 別の設定ファイル
```

実行内容:
- `from:@<domain>` にマッチする既存メールを `messages.batchDelete`（**完全削除・復元不可**）
- 同ドメインに対して「`from:@<domain>` → ゴミ箱直行」フィルタを作成（30日後に自動完全削除）

### 任意クエリで削除のみ

```bash
python purge_query.py "from:notifications@github.com before:2025/01/01"
python purge_query.py "from:notifications@github.com before:2025/01/01" --execute
```

### フィルタだけ作成/同期

`config.yaml` を編集した後で:

```bash
python create_filters.py
```

既存フィルタは skip される。

### クエリ件数カウント

```bash
python count.py "after:2026/01/01" "from:@example.com"
```

各スクリプト共通: `--help` で詳細を確認できる。

## 削除とブロックの区別

| 操作 | API | 対象 | 性質 |
|---|---|---|---|
| 削除 | `users.messages.batchDelete` | 既存メール | 完全削除（不可逆）|
| ブロック | `users.settings.filters.create` (action: TRASH) | 今後届くメール | ゴミ箱直行（30日後消滅）|

Gmail の「ブロック」機能は本来 SPAM 行きだが、API のフィルタからは SPAM ラベルを付けられないため、TRASH ラベル付与で代替している。実質ブロックよりやや強い（ゴミ箱は30日で完全削除）。

## ファイル構成

```
.
├── config.yaml        # ブロック対象ドメインの設定
├── credentials.json   # GCP からダウンロードした OAuth クライアント (gitignore)
├── token.json         # 初回認証で生成 (gitignore)
├── auth.py            # 認証 + 動作確認
├── analyze_mbox.py    # mbox のローカル解析（送信者ランキング）
├── count.py           # クエリ別件数カウント
├── purge_query.py     # 任意 Gmail 検索クエリでの一括削除
├── purge_and_block.py # config.yaml に基づく一括削除＋フィルタ作成
└── create_filters.py  # config.yaml に基づくフィルタ作成のみ
```

## 開発

```bash
pip install -r requirements-dev.txt
pytest tests/
```

純粋関数（クエリ生成、設定読込、日付パース）の単体テストのみ。Gmail API を実際に叩くテストは無い。

## OAuth スコープ

`auth.py` の `SCOPES`:

- `https://mail.google.com/` — メッセージの読取・削除
- `https://www.googleapis.com/auth/gmail.settings.basic` — フィルタ作成

スコープを変更したら `token.json` を削除して再認証が必要。

## 注意

- `batchDelete` は**完全削除で復元不可**。必ず dry-run で件数を確認してから `--execute` を付ける
- フィルタ作成は意図しないメールまでゴミ箱送りになるので、`from:` の条件を慎重に決める
- 既存フィルタは Google Takeout の「メール/ユーザー設定/フィルタ.json」で確認できる
