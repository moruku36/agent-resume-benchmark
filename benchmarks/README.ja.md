# 開発ベンチマーク：公開課題の少数試行

[English](README.md) | **日本語**

初めて回す場合は **[実験計画・構成図](EXPERIMENT.ja.md)** から。比較条件、準備確認、停止基準をまとめています。

公式課題を少数だけ採点する、現行ベンチマークの入口です。以前の中断・再開試験は[アーカイブ](../archive/README.md#日本語)に移しました。Linux x86_64（NUCなど）＋Dockerを推奨。推論と採点は別のPCでも構いません。以下はリポジトリ直下から実行します。クラウド実行、結果アップロード、ランキング提出は行いません。公開リポジトリに認証情報・非公開モデル名・応答・課題データを追加しないでください。生成物は Git 対象外の `runs/` に置きます。

## 1. LiveCodeBench：コード生成

公式リリース v6 の最新シャード（約134 MB、SHA-256固定）から固定順で5問を取り出し、課題文と採点データを分けます。回答は1問につき一つ。公式採点器で全テスト通過を判定し、母集団全体のスコアとは区別します。

```sh
git clone https://github.com/LiveCodeBench/LiveCodeBench.git benchmarks/.lcb-upstream
git -C benchmarks/.lcb-upstream checkout --detach 28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24
docker build -f benchmarks/Dockerfile.lcb -t local-lcb-pilot:1 benchmarks
mkdir -p runs
docker run --rm --user "$(id -u):$(id -g)" \
  -v "$(pwd)/runs:/data" local-lcb-pilot:1 \
  lcb-prepare --limit 5 --output /data/lcb-01
```

エージェントに渡すのは `prompts.json` のみ。手動の場合は `answers.json` を `[{"question_id":"課題ID","code":"Pythonコード"}]` 形式で作り、全IDを重複なく入れます。未回答は空文字。ローカルAPIを使う場合は、Strataが稼働するPCへ `prompts.json` を持っていき、PowerShellなどで実行します。PORTとモデルIDは実際の設定に置き換え、認証が必要な場合のみ `BENCH_LOCAL_TOKEN` をシェルの環境変数に設定します。

```sh
python3 benchmarks/run.py lcb-generate --base-url http://127.0.0.1:PORT/v1 \
  --model MODEL_ID --prompts runs/lcb-01/prompts.json --output runs/lcb-01/answers.json
```

採点はLinux側のネットワークなし・読み取り専用コンテナ。採点フォルダにはその回の必要ファイル以外を置かないでください。

```sh
docker run --rm --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --memory 1g --cpus 2 --pids-limit 64 \
  --tmpfs /tmp:rw,nosuid,nodev,size=128m \
  -v "$(pwd)/runs/lcb-01:/data:ro" local-lcb-pilot:1 \
  lcb-score --judge /data/judge.json --answers /data/answers.json
```

[公式リポジトリ](https://github.com/LiveCodeBench/LiveCodeBench)。準備時のみ公式データを取得します。

## 2. SWE-bench Lite：既存リポジトリの修正

```sh
python3 -m venv benchmarks/.venv
. benchmarks/.venv/bin/activate
python -m pip install swebench==5.0.2
python benchmarks/run.py swe-tasks --id sympy__sympy-20590 --output runs/swe-01/tasks.json
```

`tasks.json` にある課題文と指定コミットを使います。1試行ごとに新しいチェックアウトで作業し、変更したファイルをステージしたうえで `git diff --cached --binary BASE_COMMIT` を取得。JSONLには1課題1行で `instance_id`、`model_name_or_path`（機密でない短い名前）、`model_patch`（差分文字列、未解決時は空）を入れます。この例のIDは公式ガイドに差分が載るため、準備確認専用です。同じ課題で比べるために `--id` は繰り返し指定できます。正解パッチはエージェントへ渡しません。

```sh
python benchmarks/run.py swe-score --tasks runs/swe-01/tasks.json \
  --predictions runs/swe-01/predictions.jsonl --run-id pilot-01
```

Dockerによる採点は1並列。ログと集計は予測ファイルと同じディレクトリ以下に出力します。変更した予測には新しい run ID を使います。Dockerの起動・依存取得エラーはモデルの失敗と分けて記録します。[公式の採点手順](https://www.swebench.com/SWE-bench/guides/evaluation/)。

## 3. Terminal-Bench 2.1：端末を使う開発

```sh
python -m pip install harbor==0.28.0
git clone https://github.com/harbor-framework/terminal-bench-2-1.git runs/terminal-bench-2-1
git -C runs/terminal-bench-2-1 checkout --detach 12b7565679ce5006230b820666353673a133db93
python benchmarks/run.py terminal --checkout runs/terminal-bench-2-1
```

このコマンドは `query-optimize` だけを公式の参照解（`oracle`）で実行します。同じコマンドに `--agent nop` を追加するとモデルを使わない負の対照になります。これらはモデルスコアではありません。モデルを試す場合のみ、許可済みの接続を使えるエージェントを確認し、`--agent terminus-2 --model PROVIDER/MODEL --allow-model-calls` を追加します。Docker内の localhost はホストとは別なので、Qwenに到達できることを別途確認してください。クローズドβがチャット専用なら、Terminal-Benchの同条件比較は未対応。βの認証設定を回避して接続しないでください。[2.1公式手順](https://github.com/harbor-framework/terminal-bench-docs/blob/main/content/docs/run-terminal-bench-2-1.mdx)。

3つとも、比較する回は課題ID・バージョン・時間制限を合わせ、合格数、所要時間、分かる範囲の実費、環境エラーを別々に記録します。
