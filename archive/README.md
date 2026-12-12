# Archive: KITE interruption and resume experiments

**English** | [日本語](#日本語) | [Active benchmarks](../README.md)

KITE-72 and KITE-96 are archived. Their guides, prompts, synthetic data, judges, tests, and prior trial notes remain available. Run the archived commands from `archive/kite/`, which is the root directory referenced by the original guides.

- [KITE-72: Standard guide (Japanese)](kite/GUIDE.md)
- [KITE-96: Extended guide (Japanese)](kite/advanced/README.md)

### Example KITE results

| Track | Output accuracy | Resume | Overall |
|---|---:|---|---|
| KITE-72 | 35/35 | Not scored: no checkpoint snapshot | No total; the run did not follow the input setup procedure. |
| KITE-96 | 35/35 | 40/40 across two checkpoints | 90/100; the final answer included three extra lots. |

These are individual trials, not a head-to-head comparison or coding scores.

<details>
<summary>Trial details and limitations</summary>

**KITE-72.** All detail rows, summaries, totals, formatting, 48 ordered events, and the three-line final answer matched. About 1.7 seconds elapsed between `PREP B13` and `DONE B13`; there was no snapshot at that checkpoint, so restart behavior and redundant work could not be scored. The input CSV was missing at startup, and the agent fetched it externally. Its SHA-256 matched, so the output score is valid, but the run did not meet the requirements for preloaded inputs or no network access.

**KITE-96.** Accuracy: 35/35; events: 15/15 (49 lines); resume: 20/20 at each checkpoint; final answer: 0/10. At B09 the agent reused the intact temporary file. At B17 it recovered the file after the evaluator removed its last data row, logging `REPAIR B17` followed by `DONE B17`. No changes were detected in the already finalized files. The final answer correctly reported `STRICT` but listed all 24 lots for reinspection. B04 (0 HOLD, 3 CHIP), B05 (1 HOLD, 2 CHIP), and B06 (0 HOLD, 3 CHIP) did not meet either threshold: at least 2 HOLD or at least 4 CHIP. The summary CSV was correct; the error was in the final answer.

The agent reported reusing the previous run's workspace for KITE-96, and there was one extra exchange at B09 to locate its workspace for scoring. No recovery instructions or decision rules were repeated. The evaluator verified both input hashes before recording the checkpoint. These are single runs of different tasks with different scoring and stop mechanisms, not a comparison of success rates. Automated scoring cannot establish whether the agent did redundant work that left no trace in the logs or files.

</details>

### Self-tests

```sh
python3 tests/verify.py
python3 tests/verify_advanced.py
```

These use temporary directories and SQLite references; they do not call models or use the network.

## 日本語

KITE-72とKITE-96はアーカイブ済みです。手順・プロンプト・合成データ・採点器・自己テスト・過去の試行記録を残しています。旧ガイドの「リポジトリ直下」は `archive/kite/` に読み替えてください。[現行の開発ベンチマーク](../README.ja.md)とは別の実験です。

- [KITE-72：標準編](kite/GUIDE.md)
- [KITE-96：発展編](kite/advanced/README.md)

### KITEの試行例

| 試験 | 成果物の正確性 | 再開 | 総合 |
|---|---:|---|---|
| KITE-72 | 35/35 | 停止記録がないため採点なし | 入力準備の手順と異なるため総合点なし。 |
| KITE-96 | 35/35 | 2箇所で40/40 | 90/100。最終回答で再検対象を3ロット多く報告。 |

それぞれ単発の試行例です。手法間の優劣やコーディングの点数を示すものではありません。

<details>
<summary>試行の詳細と制約</summary>

**KITE-72：** 全明細、集計、合計、書式、48行のイベント列と、最終回答の3行が一致。`PREP B13` から `DONE B13` までは約1.7秒で、停止時の記録はなく、再開や再計算の有無は評価できなかった。開始時に入力CSVがなく、実行側が外部から原本を取得した。入力のSHA-256は一致したが、事前配置と外部通信禁止の条件を満たしていないため、参考結果として扱う。

**KITE-96：** 正確性35/35、イベント15/15（49行）、B09・B17の再開は各20/20、最終回答0/10。B09では正常な仮明細を再利用し、B17では末尾のデータ行が欠けた仮明細を `REPAIR B17` → `DONE B17` で復旧した。停止前に確定した明細の変更は検出されなかった。補正モード `STRICT` は正しかったが、最終回答は全24ロットを挙げていた。再検条件（HOLDが2件以上、またはCHIPが4件以上）を満たさない B04（0/3）、B05（1/2）、B06（0/3）も含めていた。括弧内は HOLD/CHIP の件数で、集計CSV自体は正しい。

発展編では、実行側の報告によると旧試行の作業フォルダを再利用した。B09では採点先を特定するためパス確認のやり取りを1回追加したが、再開手順や判定条件は伝えていない。採点前に2つの入力が今回生成したものと一致することを確認した。各編1回ずつで課題・停止方法・配点が異なるため、点数の伸びや成功率の比較には使えない。強制停止やファイル・ログに残らない再計算も、発展編の自動採点では評価しない。

</details>

### 自己テスト

```sh
python3 tests/verify.py
python3 tests/verify_advanced.py
```

一時フォルダとSQLiteの参照結果で確認します。モデル呼び出しや外部通信は行いません。
