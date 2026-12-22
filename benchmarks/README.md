# Development benchmarks: small public pilots

**English** | [日本語・実行コマンド](README.ja.md)

Start with the **[experiment protocol](EXPERIMENT.md)** for the architecture, comparison conditions and stop rules.

These runners are the active benchmarks. The original interruption and resume tests are [archived](../archive/README.md). Use an x86_64 Linux host with Docker for grading; generation may run on another machine. See the [command-by-command setup](README.ja.md).

| Benchmark | Commands | What it measures |
|---|---|---|
| [LiveCodeBench](https://github.com/LiveCodeBench/LiveCodeBench) | `lcb-prepare`, optionally `lcb-generate`, then `lcb-score` | One Python answer for each fixed problem, graded by the official evaluator inside a network-disabled container. Supply answers manually or via a loopback OpenAI-compatible endpoint. |
| [SWE-bench Lite](https://www.swebench.com/SWE-bench/guides/evaluation/) | `swe-tasks`, then `swe-score` | Export issue statements and base commits without the reference patches; score submitted diffs using the official Docker harness. |
| [Terminal-Bench 2.1](https://github.com/harbor-framework/terminal-bench-2-1) | `terminal --checkout PATH` | Run one pinned development task through Harbor and Docker. Default to the reference solution; live agent calls require an explicit opt-in and a supported connection. |

For inference speed on a Windows Strata host, use the separate [Strata community benchmark runbook](strata/README.md); do not mix these rates with the coding scores.

Store outputs in ignored `runs/` or outside this repository. Do not commit credentials, private provider details, transcripts, benchmark data or results. Record exact task IDs, versions and budgets; report infrastructure failures separately from task failures. Subset results are not official leaderboard scores, and an Oracle run is not a model result. No leaderboard uploads are performed by these commands.
