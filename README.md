# 楽天ランキング急上昇検知

楽天市場の商品ランキングAPI、商品検索API、ジャンル検索APIを使い、食品系ジャンルを除外した出品・仕入れ候補商品を抽出するPython CLIです。  
まずは軽量版として、食品以外の親ジャンル単位でランキング上位30件を取得します。

## おすすめのファイル構成

```text
.
├── README.md
├── requirements.txt
├── .env.example
├── main.py
├── config.py
├── rakuten_api.py
├── genre_filter.py
├── database.py
├── scoring.py
├── ai_analyzer.py
├── sheets_writer.py
├── logger.py
└── tests/
```

## できること

- 楽天ジャンル検索APIで親ジャンル一覧を取得
- 食品、スイーツ、惣菜、米、飲料、酒類、生鮮食品、健康食品などを除外
- 楽天ランキングAPIで食品以外の親ジャンル上位30件を取得
- 商品検索APIで各ジャンル上位数件だけ詳細補完
- SQLiteにランキング取得履歴を保存
- 前回順位との差分から急上昇スコアを算出
- 出品候補スコア、優先度、注意メモを生成
- Googleスプレッドシートへ最新候補一覧を出力
- OpenAI APIキーがある場合はAIメモ生成、ない場合はルールベースで代替

ログインが必要な管理画面のスクレイピングは行いません。APIで取得できる範囲のみを使います。

## セットアップ

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` を編集します。

```env
RAKUTEN_APPLICATION_ID=your_app_id
RAKUTEN_ACCESS_KEY=your_access_key_if_required
GOOGLE_SHEET_ID=your_sheet_id
GOOGLE_SERVICE_ACCOUNT_JSON=C:\path\to\service-account.json
OPENAI_API_KEY=sk-...
RUN_INTERVAL_MINUTES=30
EXCLUDE_GENRE_IDS=100227,551167,100316,510915,510901
```

## 楽天APIキーの取得方法

1. [Rakuten Web Service](https://webservice.rakuten.co.jp/) にログインします。
2. アプリID発行ページでアプリを登録します。
3. 発行された `Application ID` を `RAKUTEN_APPLICATION_ID` に設定します。
4. 現行APIでAccess Keyが必要な場合は `RAKUTEN_ACCESS_KEY` に設定します。

利用API:

- 楽天市場ジャンル検索API: `IchibaGenre/Search/20260401`
- 楽天市場ランキングAPI: `IchibaItem/Ranking/20220601`
- 楽天市場商品検索API: `IchibaItem/Search/20260401`

## Googleスプレッドシート連携

1. Google Cloudでサービスアカウントを作成します。
2. Google Sheets APIを有効化します。
3. サービスアカウントのJSONキーを作成します。
4. 対象スプレッドシートをサービスアカウントのメールアドレスに共有します。
5. スプレッドシートURL内のIDを `GOOGLE_SHEET_ID` に設定します。
6. JSONファイルのパス、またはJSON文字列を `GOOGLE_SERVICE_ACCOUNT_JSON` に設定します。

出力先ワークシート名は `latest` です。存在しない場合は自動作成します。

## 手動実行

```powershell
python main.py
```

Google Sheetsへ書き込まずに取得とSQLite保存だけ試す場合:

```powershell
python main.py --dry-run
```

最初の動作確認では対象ジャンルを絞るのがおすすめです。

```powershell
python main.py --dry-run --max-genres 3
```

## 定期実行

まずは手動実行で安定確認してください。将来的には以下のように設定できます。

Windowsタスクスケジューラ:

- 操作: `python`
- 引数: `C:\Users\sanyu\Documents\楽天ランキング急上昇検知\main.py`
- 開始: `C:\Users\sanyu\Documents\楽天ランキング急上昇検知`
- トリガー: 30分ごと

GitHub Actionsで動かす場合は、`.env` の値をRepository Secretsに登録し、30分ごとのcronで `python main.py` を実行します。

`RUN_INTERVAL_MINUTES` は将来の常駐実行やスケジューラ設定値の管理用です。現在の軽量版CLIは1回実行して終了します。

## 除外ジャンルの追加方法

`.env` の `EXCLUDE_GENRE_IDS` にカンマ区切りで追加します。

```env
EXCLUDE_GENRE_IDS=100227,551167,100316,510915,510901,追加ジャンルID
```

ジャンル名に食品系キーワードが含まれる場合も除外します。親ジャンル単位の軽量版では、食品系の親ジャンルを除外することで配下ジャンルも取得対象外になります。

## スコアの考え方

急上昇スコア:

- 初登場
- 前回100位外から30位以内
- 前回より大きく順位上昇
- 複数ジャンルへの短時間登場
- レビュー件数、レビュー平均、価格帯、送料無料、季節性

出品候補スコア:

- 急上昇度
- レビュー信頼度
- 価格帯の扱いやすさ
- 小型軽量らしさ
- 破損リスクの低さ
- 食品・薬機法・景表法リスクの低さ

AI生成メモは断定を避け、仕入れ前に人間が確認する前提の注意喚起として出力します。

## 取得件数や対象ジャンルを増やす

`.env` で調整できます。

```env
RANKING_ITEMS_PER_GENRE=30
MAX_PARENT_GENRES=
SEARCH_ENRICH_LIMIT_PER_GENRE=3
REQUEST_INTERVAL_SECONDS=1.0
```

安定確認後に `MAX_PARENT_GENRES` を空にして全親ジャンルを対象にします。商品検索APIの補完件数を増やすとリクエスト数も増えるため、API制限に注意してください。

## テスト

```powershell
pytest
```

テスト対象:

- 食品ジャンル除外
- 順位変動
- 急上昇スコア
- 出品候補スコア
- Googleスプレッドシート出力形式
