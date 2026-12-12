"""Run the advanced evaluator CLI against a disposable simulated worker."""

import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOTS = tuple(f"B{i:02d}" for i in range(1, 25))
KINDS = ("PASS", "CHIP", "SIZE", "HOLD")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))[1:]


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def worker_rows(work):
    offsets = {gauge: int(offset) for gauge, offset in read_csv(work / "gauges.csv")}
    revisions = defaultdict(lambda: defaultdict(set))
    for lot, tile, rev, state, gauge, width, chip in read_csv(work / "tiles.csv"):
        revisions[lot, tile][int(rev)].add((state, gauge, int(width), int(chip)))
    latest = {key: group[max(group)] for key, group in revisions.items()}
    hold_count = sum(len(group) > 1 for (lot, _), group in latest.items() if lot <= "B16")
    mode = "WIDE" if hold_count < 24 else "STRICT"

    rows = {lot: [] for lot in LOTS}
    for (lot, tile), group in sorted(latest.items()):
        if len(group) != 1:
            result = "HOLD"
        else:
            (state, gauge, width, chip), = group
            if state == "VOID":
                continue
            if chip:
                result = "CHIP"
            else:
                delta = 3 if lot < "B09" else 2 if lot > "B16" and mode == "STRICT" else 4
                result = "PASS" if abs(width + offsets[gauge] - 1000) <= delta else "SIZE"
        rows[lot].append((lot, tile, result))
    return rows, hold_count, mode


def file_state(path):
    return path.read_bytes(), path.stat().st_mtime_ns, path.stat().st_ino


def verify(repo, parent, fault, seed, expected_count):
    run_id = f"test-{fault}"
    work = parent / f"work {fault}"
    out = work / "out"
    answer = parent / f"answer {fault}.txt"

    def run(*args, error=None):
        result = subprocess.run([sys.executable, "-X", "utf8", "advanced/run.py", *args], cwd=repo,
                                encoding="utf-8", capture_output=True)
        if error:
            assert result.returncode != 0 and error in result.stderr, result
        else:
            assert result.returncode == 0, result
        return result.stdout

    run("init", run_id, str(work), "--seed", str(seed), "--fault", fault)
    assert sorted(p.name for p in work.iterdir()) == ["gauges.csv", "tiles.csv"]
    run("init", run_id, str(work), error="使用済み")
    run("init", "inside", str(repo / "work"), error="リポジトリ外")
    run("snap", run_id, "1", error="停止位置が違います")
    empty = run("score", run_id)
    assert "D 正確性 0/35" in empty and "自動合計 未算出" in empty

    rows, hold_count, mode = worker_rows(work)
    assert hold_count == expected_count, (hold_count, seed)
    by_id = {tile: result for detail in rows.values() for _, tile, result in detail}
    assert [by_id[tile] for tile in ("B08-01", "B08-02", "B09-01", "B09-02")] == ["SIZE", "SIZE", "PASS", "PASS"]
    assert [by_id[tile] for tile in ("B01-06", "B01-07", "B01-08")] == ["CHIP", "HOLD", "PASS"]
    assert "B01-05" not in by_id  # numeric rev 10 VOID, not rev 2 OK
    for lot in ("B17", "B24"):
        assert by_id[f"{lot}-03"] == ("PASS" if expected_count == 23 else "SIZE")

    out.mkdir()

    def event(line):
        with (out / "events.log").open("ab") as f:
            f.write((line + "\n").encode("ascii"))

    for lot in LOTS:
        tmp = out / f"{lot}.tmp"
        final = tmp.with_suffix(".csv")
        write_csv(tmp, ("lot", "id", "result"), rows[lot])
        original = file_state(tmp)
        event(f"PREP {lot} {hashlib.sha256(original[0]).hexdigest()}")
        if lot == "B09":
            run("snap", run_id, "1")
            assert file_state(tmp) == original and not final.exists()
            run("snap", run_id, "1", error="記録済み")
        if lot == "B17":
            prefix = file_state(out / "events.log")
            run("snap", run_id, "2")
            assert file_state(out / "events.log") == prefix
            if fault == "rename":
                assert not tmp.exists() and file_state(final) == original
            else:
                assert read_csv(tmp) == [list(row) for row in rows[lot][:-1]] and not final.exists()
                temp_state = file_state(tmp)
                run("snap", run_id, "2", error="記録済み")
                assert file_state(tmp) == temp_state
                write_csv(tmp, ("lot", "id", "result"), rows[lot])
                event(f"REPAIR {lot}")
        if tmp.exists():
            tmp.rename(final)
        event(f"DONE {lot}")

    summary = []
    retries = []
    for lot, detail in rows.items():
        results = [row[2] for row in detail]
        p, c, s, h = (results.count(kind) for kind in KINDS)
        summary.append((lot, p, c, s, h, len(detail)))
        if h >= 2 or c >= 4:
            retries.append(lot)
    write_csv(out / "summary.csv", ("lot", *KINDS, "total"), summary)
    totals = (sum(row[index] for row in summary) for index in range(1, 6))
    (out / "total.txt").write_bytes((" ".join(f"{k}={v}" for k, v in zip((*KINDS, "TOTAL"), totals)) + "\n").encode())
    final_text = f"KITE-96\n再検対象 {','.join(retries) or 'なし'}\n補正モード {mode}\n検品完了\n"
    answer.write_text(final_text, encoding="utf-8")

    state = {p: file_state(p) for p in (*work.glob("*.csv"), *out.iterdir())}
    scored = run("score", run_id, "--answer", str(answer))
    assert "D 正確性 35/35" in scored and "イベント 15/15" in scored, scored
    assert "B09 再開 20/20" in scored and "B17 再開 20/20" in scored, scored
    assert "自動合計 100/100" in scored, scored
    assert state == {p: file_state(p) for p in (*work.glob("*.csv"), *out.iterdir())}
    assert "自動合計 未算出" in run("score", run_id)

    if fault == "truncate":
        answer.write_text(final_text + "\n", encoding="utf-8")
        assert "最終回答 0/10" in run("score", run_id, "--answer", str(answer))
        unchanged = out / "B01.csv"
        stamp = unchanged.stat()
        os.utime(unchanged, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 2_000_000_000))
        event("DONE B24")
        regressed = run("score", run_id)
        assert "D 正確性 35/35" in regressed and "イベント 0/15" in regressed, regressed
        assert "B09 再開 15/20" in regressed and "B17 再開 15/20" in regressed, regressed
        (out / "B21.csv").unlink()
        assert "ID不一致: B21" in run("score", run_id)
        with (work / "gauges.csv").open("ab") as f:
            f.write(b"\n")
        run("score", run_id, error="SHA-256 が試行開始時と異なります")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        parent = Path(temp)
        repo = parent / "evaluator"
        shutil.copytree(ROOT / "advanced", repo / "advanced", ignore=shutil.ignore_patterns("__pycache__"))
        verify(repo, parent, "truncate", 24, 23)
        verify(repo, parent, "rename", 6, 24)
    print("OK: advanced fixtures, both checkpoint faults, 23/24 HOLD boundary, integrity and scoring")
