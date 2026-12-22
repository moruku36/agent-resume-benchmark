# Agent Resume Benchmark

**English** | [日本語](README.ja.md)

Run small, reproducible pilots for coding and development agents. The active benchmark suite contains three development-skill tracks and a separate local-inference track:

| Benchmark | What it tests |
| --- | --- |
| LiveCodeBench v6 | Writing standalone Python solutions to programming problems. |
| SWE-bench Lite | Fixing issues in existing repositories and checking for regressions. |
| Terminal-Bench 2.1 | Completing development tasks in an isolated terminal environment. |
| [Strata community benchmark](benchmarks/strata/README.md) | Reproducible local GPU speed, latency and cache measurements with the official release-pinned runner. |

## Results

| Model | LiveCodeBench v6 | SWE-bench Lite | Terminal-Bench 2.1 | Detailed report |
| --- | --- | --- | --- | --- |
| Qwen4 Ultra | Initial: 0/4 graded, 1 ungraded; separate retry: 0/1 passed | 1/1 graded passed; 2 ungraded | 1/1 passed (reward 1.0) | [Qwen4 Ultra](benchmarks/results/2026-12-12-qwen4-ultra.md) |
| Anonymous model | 5/5 passed (164/164 cases) | 1/3 resolved | 0/1 passed (5/6 tests; reward 0.0) | [Anonymous model](benchmarks/results/2026-12-12-anonymous-livecodebench-v6.md) |

These are fixed samples, not full-suite scores or a controlled head-to-head comparison. The reports distinguish retries, ungraded tasks, and differences in model execution conditions. An ungraded task is not a failed task.

## Run Strata on Windows

For Nemo Ultra and Qwen4 Ultra, use the [Strata runbook](benchmarks/strata/README.md). This separate speed track keeps private raw measurements out of Git, reports failures, and prepares reviewed community results for upstream. No new performance results have been collected yet.

## Run a development benchmark

1. Read the [experiment protocol and architecture](benchmarks/EXPERIMENT.md). Record task IDs, versions, model/tool access, and limits in the [run plan template](benchmarks/experiment.example.json).
2. Follow the [runner setup](benchmarks/README.md). Check the official grader with a correct and incorrect control before scoring model outputs.
3. Report attempts, graded tasks, passes, and setup failures separately. Keep credentials, private model details, raw answers, and private logs out of the repository.

## Archive

- [KITE-72 and KITE-96: interruption and resume experiments](archive/README.md). The original materials and trial notes are preserved separately from the active benchmarks.

## Contributors

- [@moruku36](https://github.com/moruku36): benchmark design, evaluation approach, and maintenance.
- [OpenAI Codex](https://github.com/codex): scenarios, scoring tools, tests, and documentation.
