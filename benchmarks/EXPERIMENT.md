# Experiment protocol: coding and development systems

**English** | [日本語](EXPERIMENT.ja.md) | [Runner commands](README.md)

Compare local Qwen4 and an approved second candidate on three distinct development skills. Different tool access means a comparison of systems, not of underlying models alone. Keep the three scores separate. The original KITE interruption and resume tests are [archived](../archive/README.md).

## Architecture

```mermaid
flowchart LR
    A["Public tasks + frozen run plan"] --> B["Task prompt / base checkout"]
    B --> C["Qwen4: local API or coding agent"]
    B --> D["Candidate B: approved interface"]
    C --> E["Python answer / patch / sandbox edits"]
    D --> E
    H["Reference answers and tests: judge only"] --> F["Official evaluators"]
    E --> F
    F --> G["Private matched results and evidence"]
```

## 1. Prepare without calling either model

1. Clone this repo and follow the [runner commands](README.ja.md). Copy the [plan template](experiment.example.json) into ignored `runs/pilot-001/plan.json`. Before seeing any answers, fix the commit, exact task IDs, dataset and client versions, prompt language, tool access, time and token limits. Use one attempt per model/task and one task at a time. The template records decisions; it does not grant permission. Do not call an external candidate without an approved route and budget.
2. Prove the judges on a separate set. **LiveCodeBench:** known correct and intentionally wrong Python answers should actually be graded and disagree. **SWE-bench Lite:** use `sympy__sympy-20590` only for setup (the official guide publishes a patch for it); run gold and a valid nonempty, semantically inert patch under different run IDs. Both must apply and run tests; expect resolved vs unresolved. **Terminal-Bench:** run `query-optimize` once with `oracle` and once with `nop`; expect rewards 1 and 0 with completed verification. Failed setup is not a model score.
3. Confirm Qwen4's effective local model and quantization. Verify the second candidate's authorized client, effective model, supported input and output. If only interactive chat is available, save its one code answer per task manually for LiveCodeBench. Never copy credentials to the repo, bypass sign-in or infer that a public API is the same as the approved interface.

## 2. Run the pilot

| Track | Comparison | Judge |
|---|---|---|
| LiveCodeBench | Same five Python prompts; new conversation for every task; no terminal or test feedback. | First-attempt official passes out of 5. |
| SWE-bench Lite | Preselect three ordinary bug fixes outside setup. Give the same issue and base commit; start each run in a fresh checkout with matched editing/testing access. | Grade unified diffs in Docker; report resolved out of 3, plus apply errors and empty answers separately. |
| Terminal-Bench 2.1 | After oracle/nop, choose a separate benign development task from the same pinned checkout. The wrapper is for the setup task only; use stock Harbor for the comparison task. Match tool access and limits. | Compare verifier rewards. If one candidate cannot use a comparable terminal, record **not comparable**, not zero. |

Keep reference patches, oracle solutions and judge-only tests out of both candidates' contexts. Never reuse workspaces or previous answers between candidates. To test a particular public repo, use a **separate** track with a fixed base commit, a self-contained issue, and acceptance tests; compare the tests before and after each candidate's change. Do not combine that score with the benchmark subsets.

## 3. Record and stop

One private row per candidate/task: benchmark, task ID, alias, model/client version, execution mode, attempt, outcome, wall time, actual cost if known, intervention count, and evidence reference. Distinguish pass, fail, no answer, timeout, infrastructure error, not run, and not comparable. Keep all planned IDs in the report; don't silently remove failed cases. Publish no transcripts, credentials or benchmark data, and do not submit to leaderboards. Stop at the agreed sample or limit. Results are directional, not official rankings.
