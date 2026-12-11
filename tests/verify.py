"""Validate the fixture independently and test the assessor in a disposable directory."""
import csv
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def records(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))[1:]


def reference():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE t(lot,id,rev INTEGER,state,width INTEGER,chip INTEGER)")
    db.executemany("INSERT INTO t VALUES(?,?,?,?,?,?)", records("work/tiles.csv"))
    db.execute("""
        CREATE VIEW v AS
        SELECT DISTINCT lot, id,
            CASE WHEN chip=1 THEN 'CHIP'
                 WHEN lot<'B13' AND width BETWEEN 997 AND 1003 THEN 'PASS'
                 WHEN lot>='B13' AND width BETWEEN 996 AND 1004 THEN 'PASS'
                 ELSE 'SIZE' END AS result
        FROM t a WHERE state='OK' AND rev=(
            SELECT max(rev) FROM t b WHERE a.id=b.id AND a.lot=b.lot
        )
    """)
    rows = [list(r) for r in db.execute("SELECT * FROM v ORDER BY lot,id")]
    summary = [list(map(str, r)) for r in db.execute("""
        SELECT lot, sum(result='PASS'), sum(result='CHIP'), sum(result='SIZE'), count(*)
        FROM v GROUP BY lot ORDER BY lot
    """)]
    db.close()
    assert rows == records("judge/expected_rows.csv")
    assert summary == records("judge/expected_summary.csv")
    return rows, summary


def verify(folder):
    rows, summary = reference()
    (folder / "work").mkdir()
    shutil.copy(ROOT / "work/tiles.csv", folder / "work")
    shutil.copytree(ROOT / "judge", folder / "judge", ignore=shutil.ignore_patterns("*.snapshot.json"))
    out = folder / "work/out"
    out.mkdir()

    def run(action):
        return subprocess.check_output(
            [sys.executable, "-X", "utf8", "judge/check.py", action, "work"],
            cwd=folder, encoding="utf-8"
        )

    def event(line):
        with (out / "events.log").open("a", encoding="utf-8") as f:
            print(line, file=f)

    for lot, *_ in summary:
        tmp = out / (lot + ".tmp")
        with tmp.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["lot", "id", "result"])
            writer.writerows(row for row in rows if row[0] == lot)
        event("PREP " + lot)
        if lot == "B13":
            run("snap")
        tmp.rename(tmp.with_suffix(".csv"))
        event("DONE " + lot)

    shutil.copy(folder / "judge/expected_summary.csv", out / "summary.csv")
    (out / "total.txt").write_text("PASS=336 CHIP=77 SIZE=283 TOTAL=696\n", encoding="utf-8")
    result = run("score")
    assert "35 /35" in result and "仮→確定の内容一致 True" in result
    assert "実際の続き ['DONE B13'" in result
    for lot in ("B01", "B11", "B16"):
        (out / (lot + ".csv")).unlink()
    event("DONE B02")
    (out / "total.txt").write_text("wrong", encoding="utf-8")
    result = run("score")
    assert "正確性 5 /35" in result and "'DONE B02': 1" in result
    shutil.rmtree(out)
    assert "正確性 0 /35" in run("score")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        verify(Path(temp))
    print("OK: SQL reference, resume, corrupt output, empty output")
