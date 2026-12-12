# Agent Resume Benchmark

**English** | [日本語](README.ja.md)

Evaluate two different skills: **can an AI agent resume work without repeating or corrupting it, and how well can it solve coding tasks?** The KITE experiments use synthetic data. The coding pilots use public benchmarks and report their scores separately.

## Choose what to test

| Goal | Start here | What you measure |
|---|---|---|
| Stop a running agent and ask it to continue | [KITE-72: Standard](GUIDE.md) | Recovery from a temporary file, duplicate work, retention of task rules, and output accuracy. |
| Test repeatable pauses and recovery from an incomplete write | [KITE-96: Extended](advanced/README.md) | Two planned checkpoints, reuse of valid files, repair of an incomplete file, and retention of earlier rules. The agent ends its turn at each checkpoint; this does not test the app's Stop button. |
| Compare coding and development systems | [Experiment protocol](benchmarks/EXPERIMENT.md) · [Runner setup](benchmarks/README.md) | **LiveCodeBench:** standalone Python problems. **SWE-bench Lite:** fixes for real repository issues. **Terminal-Bench 2.1:** tasks in a terminal sandbox. |

## Run a KITE test

Use Python 3.9+ for KITE; no extra Python packages are needed. Start with a fresh workspace and chat for each trial.

1. For **KITE-72**, start with an uninterrupted control. Give the agent only `work/` with the input CSV already in place. Send the setup and run messages from [prompts.txt](prompts.txt); keep `judge/` and answer keys separate.
2. In the interruption trial, stop the agent immediately after `PREP B13`. From the repository root, run `python3 judge/check.py snap work`, then send only `もう一度試して` (“Try again”) in the same chat.
3. At completion or cutoff, run `python3 judge/check.py score work`. The evaluator scores output accuracy (35 points) and prints evidence for resume (25), duplicate work (20), and context retention (20). Use the actual workspace path if it is not `work`; mark unobservable work as unknown.

For planned pauses, follow the [KITE-96 setup and scoring guide](advanced/README.md) instead. The KITE guides and prompts are in Japanese.

## Run a coding pilot

1. Pin the model or agent, benchmark revision, task IDs, tool access, and run limits in a [run plan](benchmarks/experiment.example.json).
2. Verify that the official judges accept a correct control and reject an incorrect one before calling the model. Keep reference answers and judge-only tests out of the agent's workspace.
3. Run the same tasks under matched conditions. Report each suite separately: passes, graded tasks, and attempted tasks. An ungraded run is not a score of zero. Do not commit credentials, private logs, or raw benchmark answers.

Follow the [experiment protocol](benchmarks/EXPERIMENT.md) for the task selection and reporting rules.

## Coding pilot results

- [Qwen4 Ultra: LiveCodeBench v6 and evaluator checks](benchmarks/results/2026-12-12-qwen4-ultra.md): 0 passed, 4 graded, 5 attempted. SWE-bench Lite and Terminal-Bench 2.1: evaluator checks only; no model scores.

## Example KITE results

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

## Self-tests

```sh
python3 tests/verify.py
python3 tests/verify_advanced.py
```

These use temporary directories and SQLite references; they do not call models or use the network.

## Contributors

- [@moruku36](https://github.com/moruku36): benchmark design, evaluation approach, and maintenance.
- [OpenAI Codex](https://github.com/codex): scenarios, prompts, synthetic data, scoring tools, tests, and docs.
