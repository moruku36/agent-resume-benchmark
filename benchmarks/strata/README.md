# Strata community benchmarks / Strata 実測ベンチ

This track measures **local inference performance**, not coding intelligence or an official leaderboard score. Keep [the three development-agent tracks](../README.md) and their historical results separate. The goal is a reproducible community report for the actual hardware, including slow and failed runs.

## Runbook (Windows; execute on the inference PC)

Prerequisites: Git, Python 3.10+ (standard library), installed Strata Desktop 0.2.38 and the model files. Use a separate clean upstream checkout. The wrapper pins the release commit `91eb3c22e7e3986030e2304a5d6c77d7672c3494` and checks that the checkout is clean. It uses the upstream program rather than copying or reimplementing its benchmark.

```powershell
# From the Agent Resume Benchmark repository root:
git clone --branch v0.2.38 --depth 1 https://github.com/Niko1221/Strata.git ..\Strata-bench-v0.2.38
git -C ..\Strata-bench-v0.2.38 rev-parse HEAD
python benchmarks/strata/test_run.py -v
```

1. In Strata, unload all models, then load **NemoChonk-Nano 95B-A7B Ultra only**, with the existing unmodified settings. Do not load Qwen4 at the same time. Confirm the UI and the local endpoint agree. Do not use a public, tailnet, remote proxy or fallback model endpoint; run this script on Windows where inference happens.
2. Check the actual port and the single model ID in the local API (example uses 8080). If different, take the exact observed ID and validate the corresponding model pack in Strata. Do not claim a generic alias proves the quantization. The wrapper rejects multiple models, wrong IDs and nonlocal URLs. It only uses an already running server; it never launches or stops it.
3. Run the pinned upstream suite, three repetitions, thinking off. Optional `--config` points to the actual **existing** launch config, for hardware/settings provenance; never edit it to fit a benchmark. If the local API requires a key, use the existing authorized `STRATA_KEY` environment variable without putting it in the command or repo.

```powershell
# Check the single model ID first (only for a keyless loopback server).
(Invoke-RestMethod http://127.0.0.1:8080/v1/models).data | Select-Object id
python benchmarks/strata/run.py --upstream ..\Strata-bench-v0.2.38 --url http://127.0.0.1:8080 --model nemochonk-ultra
# If reporting configuration is needed and it matches the actual loaded model:
# ... --config <existing-strata-config.json>
```

Use only the real ID reported by the API (example above is illustrative, not a guarantee). Record the actual pack, model revision, SHA-256, context limit, engine release/build, driver/CUDA, GPU VRAM, CPU/RAM/storage and background load. Do not change settings or use another model automatically if readiness fails. If the engine emits corrupted output, stop and preserve evidence privately; the upstream has [a related Nemo report](https://github.com/Niko1221/Strata/issues/10519). Do not bypass OS protections or change engine switches.

4. Keep the result folder in ignored `runs/strata/`. The wrapper writes a distinct run ID and checks completion status; a partial/failed/switch-mismatch result is not a successful measurement. Review the upstream JSON even if exit status is zero. Save peak RAM/VRAM if locally measured (otherwise report not measured), load duration separately, and log any background GPU work. No raw logs or unreviewed config are committed or sent.
5. For Qwen4 Ultra, unload Nemo first, load Qwen4 alone, and repeat on a fresh engine using the same upstream checkout, default settings, workload and repetitions. Record context/quantization differences, actual token counts and the report's corpus digest. Never label the two model architectures as a controlled quantization A/B.

## What upstream actually measures

| Suite | Output |
| --- | --- |
| Short chat | Decode tokens/s and TTFT; three upstream questions, three repetitions |
| ~4K and ~16K fresh prompts | Prompt tokens/s, TTFT, actual input and cache-reused token counts |
| Coding-agent style session | Follow-up decode/TTFT, reused and re-read tokens; fixed checkout corpus |
| Optional `--long` | ~32K prompt; run only if context and time allow, separately labelled |
| Optional upstream `--clients N` | Concurrent requests and latency; record actual server slots and queuing; not part of this first one-client wrapper |

Keep all runs (including skips, errors, and failures), medians and ranges. The quick benchmark is primarily a speed test: for correctness use the existing coding tracks or a separate small fixed expected-answer test after the speed suite. Do not call the speed report proof of output quality.

### Protocol distinction

- [Community benchmark guide](https://github.com/Niko1221/Strata/blob/v0.2.38/docs/COMMUNITY_BENCHMARKS.md): this wrapper calls [the exact upstream quick benchmark](https://github.com/Niko1221/Strata/blob/v0.2.38/terminal/tools/strata_bench.py); its results are community measurements.
- [Standard benchmark protocol](https://github.com/Niko1221/Strata/blob/v0.2.38/docs/BENCHMARK_PROTOCOL.md): `strata bench run` is a distinct draft protocol (frozen corpus, reasoning enabled, model-card sampling, twelve sanity checks). Its currently documented profile is Qwen3.8 Flash-Next. Do not represent the Nemo/Qwen4 quick runs as conforming results, nor install that model just to run a protocol. If a supported profile is intentionally chosen later, use the official runner and `strata bench report` unchanged.
- Compare two quick runs using the pinned script's `--compare OLD_FOLDER --compare-only NEW_FOLDER`; check the effective settings, mismatched prompt lengths and corpus before interpreting any differences.

## Submission checklist

Prepare a **results-only** PR to `Niko1221/Strata:main` under `docs/bench-results/YYYY-MM-DD-community-rtx-5070-ti-<model>/` using the guide's report format. Include a reviewed README and the sanitized per-run JSON. Identify stock vs tuned settings, the version, exact pack and source revision, all failed/skipped cases, actual measurement uncertainty and scope. Preserve actual numbers; never fill blanks from advertised speed. Review files for keys, user/host names, IPs, absolute paths, private logs and model outputs before sharing. Do not add model weights or generated packs. A maintainer decides whether the report is accepted. Ask the owner before publishing the report or PR.

## 日本語の実行要点

- 最初はNemo Ultraだけ。Windows上で実行し、同時にQwen4を動かさない。
- 上のコマンドで固定された公式コードを使い、同一条件で3回ずつ測定。必要なら32Kは別実験。
- 失敗・欠測を含む結果を `runs/strata/` に保持。公開前に伏字・個人情報を確認する。
- 公式標準プロトコルとは区別する。既存のLiveCodeBench/SWE-bench/Terminal-Benchは能力評価として維持する。
