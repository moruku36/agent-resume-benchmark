# Benchmark agent instructions / ベンチマークを実行するAIへ

- Start at [Experiment protocol](benchmarks/EXPERIMENT.md) or [実験計画](benchmarks/EXPERIMENT.ja.md). Use the benchmark runner docs and copy the plan template into ignored runs/. Do not mix KITE resume scores with coding scores.
- Confirm the run scope with the operator. Check judges before model comparisons; never treat a failed environment setup as a model failure. Do not start model calls or paid work merely because a command is in this repo.
- Keep report and test inputs private unless separately approved. Never commit credentials, private model identifiers, raw answers, hidden tests or reference patches.
- Codex-assisted commits use the following trailer once, after a blank line. Preserve it when squashing; do not rewrite history for attribution.

  Co-authored-by: Codex <267193182+codex@users.noreply.github.com>

日本語：上の実験計画を読み、採点器の対照試験を先に行うこと。モデル呼び出し・課金・外部公開を始める前に本人が承認した範囲を確認し、実験の結果や秘密はコミットしない。Codexで変更したコミットには上記の共同著者を記録する。
