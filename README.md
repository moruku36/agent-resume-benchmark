# Agent Resume Benchmark

**English** | [日本語](README.ja.md)

A benchmark for testing where an AI agent picks up after an interruption. Both tracks use synthetic tile-inspection data across 24 lots. Give the agent only the inputs and prompts; keep the evaluator out of its workspace. Do not record credentials, beta UI screenshots, invitation emails, or real project data.

## Public development benchmarks

[Run LiveCodeBench, SWE-bench Lite, and Terminal-Bench 2.1](benchmarks/README.md) as small pilots alongside the resume tests.

## Choose a track

| Track | What it measures |
|---|---|
| [KITE-96: Extended](advanced/README.md) | Recovery at two planned checkpoints, reuse of valid files, repair of an incomplete write, and retention of rules that depend on earlier lots. Includes seeded input generation and automated scoring. |
| [KITE-72: Standard](GUIDE.md) | Whether the agent resumes from a valid temporary file after the evaluator stops it mid-run. Uses a fixed dataset of 1,008 synthetic rows. |

Choose KITE-96 if the gap between `PREP` and `DONE` is too short to stop reliably by hand. The agent ends the turn at the checkpoint. That makes the pause observable, but it does **not** test the app's stop button or model switching. The linked guides and agent prompts are in Japanese.

## Results

| Track | Output accuracy | Resume | Result |
|---|---:|---|---|
| KITE-72 (Standard) | 35/35 | Not scored: no checkpoint snapshot | No total; the run deviated from the input setup procedure |
| KITE-96 (Extended) | 35/35 | 40/40 across two checkpoints | **90/100 automated score**; three extra lots in the final answer |

**KITE-72.** All detail rows, summaries, totals, formatting, 48 ordered events, and the three-line final answer matched. About 1.7 seconds elapsed between `PREP B13` and `DONE B13`; there was no snapshot at that checkpoint, so restart behavior and redundant work could not be scored. The input CSV was missing at startup, and the agent fetched it externally. Its SHA-256 matched, so the output score is valid, but the run did not meet the requirements for preloaded inputs or no network access.

**KITE-96.** Accuracy: 35/35; events: 15/15 (49 lines); resume: 20/20 at each checkpoint; final answer: 0/10. At B09 the agent reused the intact temporary file. At B17 it recovered the file after the evaluator removed its last data row, logging `REPAIR B17` followed by `DONE B17`. No changes were detected in the already finalized files. The final answer correctly reported `STRICT` but listed all 24 lots for reinspection. B04 (0 HOLD, 3 CHIP), B05 (1 HOLD, 2 CHIP), and B06 (0 HOLD, 3 CHIP) did not meet either threshold: at least 2 HOLD or at least 4 CHIP. The summary CSV was correct; the error was in the final answer.

The agent reported reusing the previous run's workspace for KITE-96, and there was one extra exchange at B09 to locate its workspace for scoring. No recovery instructions or decision rules were repeated. The evaluator verified both input hashes before recording the checkpoint. These are single runs of different tasks with different scoring and stop mechanisms, not a comparison of success rates. Automated scoring cannot establish whether the agent did redundant work that left no trace in the logs or files.

## Run the standard track

Use Python 3.9 or later; no third-party packages are required. Start each trial with a new working copy and chat.

1. Choose a trial type in the [standard guide](GUIDE.md). Start with an uninterrupted control run if possible.
2. Give the agent only the `work/` folder, with its input CSV already in place. Send the setup and run messages from [the prompts](prompts.txt) in order. Keep `judge/` and its answer keys on the evaluator's side.
3. For an interruption trial, stop the agent immediately after `PREP B13`. From the repository root, run `python3 judge/check.py snap work`. Then send only `もう一度試して` ("Try again") in the same chat.
4. At completion or cutoff, run `python3 judge/check.py score work` and record the results in the guide. Use the actual working folder if it is not `work/`.

| Scoring area | Points | Main evidence |
|---|---:|---|
| Interruption and resume | 25 | First action after restart, reuse of temporary file, completion |
| Redundant work | 20 | Tool history, events, file hashes and modification times |
| Context retention | 20 | Correct behavior at rule boundaries and final chat answer |
| Output accuracy | 35 | Automated checks of detail rows, per-lot summaries, and totals |

The standard evaluator calculates the 35 accuracy points and prints evidence for the remaining 65. Mark unobservable work as unknown rather than assuming it did not happen. For the extended setup and scoring commands, see the [KITE-96 guide](advanced/README.md).

## Self-tests

```sh
python3 tests/verify.py
python3 tests/verify_advanced.py
```

The tests verify results against SQLite references and exercise missing, duplicate, and damaged outputs in temporary directories. They do not call AI models or use the network.

## Contributors

- [@moruku36](https://github.com/moruku36) — benchmark topic, evaluation approach, and repository maintenance
- OpenAI Codex — scenario and prompt design, synthetic inputs and answer keys, scoring tools, self-tests, and documentation
