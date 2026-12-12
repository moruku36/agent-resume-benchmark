# Anonymous model pilot: coding and development benchmarks

[日本語](#日本語)

An anonymous model passed **5 of 5 tasks** and **164 of 164 test cases** in this fixed, five-task pilot. This is not a full LiveCodeBench score or a leaderboard result.

| Task | Cases passed |
| --- | ---: |
| `arc196_a` | 43 / 43 |
| `arc196_b` | 2 / 2 |
| `arc196_c` | 43 / 43 |
| `3773` | 33 / 33 |
| `3777` | 43 / 43 |
| **Total** | **164 / 164** |

Five tasks were attempted and all five were graded. Only one answer per task counted; a duplicate paste was excluded. The submitted Python was graded without code changes. The first task used the same prepared statement as the [Qwen4 Ultra pilot](2026-12-12-qwen4-ultra.md); the remaining task instructions linked to the original problem statements. The task IDs and test cases match that pilot, but the input delivery and execution setups differ, so this is not a controlled model comparison. Generation time and settings were not independently measured.

### Follow-up: SWE-bench Lite and Terminal-Bench 2.1

**SWE-bench Lite: 1 of 3 resolved (33.3%); Terminal-Bench 2.1: 0 of 1 passed.** All four follow-up tasks were graded. These are fixed samples, not full-suite scores.

SWE-bench 5.0.2 graded the three patches. All applied to their specified base commits and passed every `PASS_TO_PASS` test. Only Astropy passed every `FAIL_TO_PASS` test.

| Task | Result / 判定 | FAIL_TO_PASS | PASS_TO_PASS | Grading / 採点 |
| --- | --- | ---: | ---: | ---: |
| `astropy__astropy-12907` | Resolved / 解決 | 2 / 2 | 13 / 13 | 19.449 s |
| `django__django-11019` | Unresolved / 未解決 | 2 / 16 | 58 / 58 | 22.876 s |
| `sympy__sympy-11400` | Unresolved / 未解決 | 0 / 2 | 29 / 29 | 19.014 s |

Harbor 0.28.0 graded `cancel-async-tasks`: **5/6 tests passed**, but the official reward was **0.0** (`reward_valid=true`; grading time **13.950 s**). The failing test covered cancellation when the number of tasks exceeded the concurrency limit.

The follow-up grading report records the same pinned benchmark data, container images and isolated grading setup as the Qwen4 run. Input hashes matched; no regeneration or code changes were made during grading. Local smoke tests are not included, and model execution time was not measured. The model execution setups differed, so the results are not a controlled head-to-head comparison.

## 日本語

匿名モデルは、LiveCodeBench v6の固定5問で **5問中5問、テストケース164件中164件に合格**しました。上の表は問題別の内訳です。LiveCodeBench全体のスコアや公式ランキングの結果ではありません。

5問すべてを試行・採点しました。各問題の回答は1件だけ採点対象とし、同じ回答の再貼り付けは除外しました。提出されたPythonコードは修正せずに採点しています。初回の1問は[Qwen4 Ultraの試行](2026-12-12-qwen4-ultra.md#日本語)と同じ問題文を渡し、残りの4問は公式問題文へのリンクを渡す方式でした。問題IDと採点用テストは同じですが、入力の渡し方や実行環境が異なるので、同条件のモデル比較ではありません。生成時間や設定は独立に計測・確認していません。匿名モデルでのSWE-bench LiteとTerminal-Bench 2.1は未実施です。

### 追加採点：SWE-bench LiteとTerminal-Bench 2.1

**SWE-bench Liteは3件中1件解決（33.3%）、Terminal-Bench 2.1は1件中0件合格**。追加4件はすべて採点済みです。いずれも固定サンプルの結果で、ベンチマーク全体のスコアではありません。

SWE-bench 5.0.2では、3件とも指定ベースコミットにパッチを適用でき、既存の動作を確認する `PASS_TO_PASS` は全件通過しました。修正対象の `FAIL_TO_PASS` をすべて通過したのはAstropyのみです。

| Task | Result / 判定 | FAIL_TO_PASS | PASS_TO_PASS | Grading / 採点 |
| --- | --- | ---: | ---: | ---: |
| `astropy__astropy-12907` | Resolved / 解決 | 2 / 2 | 13 / 13 | 19.449 s |
| `django__django-11019` | Unresolved / 未解決 | 2 / 16 | 58 / 58 | 22.876 s |
| `sympy__sympy-11400` | Unresolved / 未解決 | 0 / 2 | 29 / 29 | 19.014 s |

Harbor 0.28.0で `cancel-async-tasks` を採点しました。**6テスト中5件合格**でしたが、公式報酬は **0.0**（`reward_valid=true`、採点 **13.950秒**）です。最大同時実行数を超える場合のキャンセルテストが不合格でした。

追加採点の報告では、Qwen4の試行と同じ固定データ・コンテナイメージ・隔離採点環境を使用し、入力ファイルのハッシュ一致を確認しています。採点時の再生成・コード修正はありません。手元の動作確認は集計に含めず、モデルの実行時間は未計測です。モデルの実行環境が異なるため、同条件のモデル比較ではありません。
