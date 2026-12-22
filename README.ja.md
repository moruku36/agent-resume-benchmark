# Agent Resume Benchmark

[English](README.md) | **日本語**

AIモデルや開発エージェントの実力を、固定した公開課題で測るリポジトリです。開発能力を測る3種類のベンチマークと、独立したローカル推論性能の測定を収録します。

| ベンチマーク | 測る力 |
| --- | --- |
| LiveCodeBench v6 | プログラミングの問題を読み、実行できるPython解答を書く。 |
| SWE-bench Lite | 既存リポジトリの不具合を修正し、別の機能を壊していないか確かめる。 |
| Terminal-Bench 2.1 | 隔離されたターミナル環境で開発タスクを完了する。 |
| [Strata community benchmark](benchmarks/strata/README.md) | 公式固定版でGPUの速度、初回応答時間、キャッシュ性能を測定する。 |

## 実験結果

| モデル | LiveCodeBench v6 | SWE-bench Lite | Terminal-Bench 2.1 | 詳細レポート |
| --- | --- | --- | --- | --- |
| Qwen4 Ultra | 初回は4問採点で合格0・1問未採点、別枠の再試行は0/1合格 | 採点できた1件は解決、残り2件は未採点 | 1件中1件合格（報酬1.0） | [Qwen4 Ultra](benchmarks/results/2026-12-12-qwen4-ultra.md#日本語) |
| 匿名モデル | 5問中5問合格（164/164ケース） | 3件中1件解決 | 1件中0件合格（テスト5/6、報酬0.0） | [匿名モデル](benchmarks/results/2026-12-12-anonymous-livecodebench-v6.md#日本語) |

固定した少数課題の結果で、ベンチマーク全体の成績ではありません。モデルの実行条件にも差があるため、同条件での比較ではありません。再試行・未採点・実行条件は詳細レポートで区別しています。

## Strataの実行（Windows）

[Nemo Ultra・Qwen4 Ultraの測定手順](benchmarks/strata/README.md)を参照してください。両モデルを同時起動せず、公式コミュニティ測定を実施し、結果を個別に保存します。新規実測はまだありません。

## 開発能力ベンチマークを実行する

1. [実験計画・構成図](benchmarks/EXPERIMENT.ja.md)を読み、課題ID・バージョン・使用モデルとツール・上限を[試行計画のひな形](benchmarks/experiment.example.json)に記録します。
2. [実行環境の準備とコマンド](benchmarks/README.ja.md)に従い、モデルの成果物を採点する前に正解・不正解の対照で公式採点器を確認します。
3. 試行数・採点数・合格数を分け、環境エラーは未採点として記録します。認証情報・非公開モデルの詳細・生の回答・非公開ログはコミットしません。

## アーカイブ

- [KITE-72・KITE-96：中断・再開実験](archive/README.md#日本語)。旧実験の手順・実装・試行記録は、現行ベンチマークと分けて保存しています。

## Contributors

- [@moruku36](https://github.com/moruku36)：検証テーマ・評価方針の策定、リポジトリ管理。
- [OpenAI Codex](https://github.com/codex)：シナリオ、採点ツール、テスト、ドキュメント。
