"""Seeded synthetic inputs and an evaluator-only SQLite reference."""

import csv
import io
import random
import sqlite3
from collections import Counter
from contextlib import closing


LOTS = tuple(f"B{i:02d}" for i in range(1, 25))
RESULTS = ("PASS", "CHIP", "SIZE", "HOLD")
DETAIL = ("lot", "id", "result")
SUMMARY = ("lot", *RESULTS, "total")
HOLD_GATE = 24


def csv_bytes(header, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def generate(seed):
    rng = random.Random(seed)
    offsets = dict(zip(("G1", "G2", "G3", "G4"),
                       rng.sample(range(-4, 0), 2) + rng.sample(range(1, 5), 2)))
    rows = []
    for index, lot in enumerate(LOTS):
        def row(unit, rev, corrected, state="OK", chip=0):
            gauge = rng.choice(tuple(offsets))
            return lot, f"{lot}-{unit:02d}", rev, state, gauge, corrected - offsets[gauge], chip

        # Exercise both sides of the policy boundaries, regardless of seed.
        rows.extend(row(unit, 10, width) for unit, width in enumerate((996, 1004, 997, 1003), 1))
        rows.extend((row(5, 2, 1000), row(5, 10, 1000, "VOID")))
        chipped = row(6, 10, 1008, chip=1)
        rows.extend((chipped, chipped, row(7, 10, 1000)))
        if index % 4 == 0:
            rows.append(row(7, 10, 1000, "VOID"))
        rows.extend((row(8, 2, 1000), row(8, 2, 1000, "VOID"), row(8, 10, 1000)))

        for unit in range(9, 37):
            latest = row(unit, rng.choice((3, 10, 12)), rng.randint(991, 1009),
                         "VOID" if rng.random() < 0.08 else "OK", int(rng.random() < 0.09))
            rows.append(latest)
            if rng.random() < 0.5:
                rows.append(row(unit, 2, rng.randint(991, 1009)))
            if rng.random() < 0.2:
                rows.append(latest)
            if rng.random() < 0.045:
                rows.append((*latest[:-1], 1 - latest[-1]))

    rng.shuffle(rows)
    return {
        "tiles.csv": csv_bytes(("lot", "id", "rev", "state", "gauge", "width", "chip"), rows),
        "gauges.csv": csv_bytes(("gauge", "offset"), offsets.items()),
    }


def records(data):
    return list(csv.reader(io.StringIO(data.decode("utf-8"), newline="")))[1:]


def reference(inputs):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE tiles(lot TEXT, id TEXT, rev INTEGER, state TEXT,"
                   " gauge TEXT, width INTEGER, chip INTEGER)")
        db.execute("CREATE TABLE gauges(gauge TEXT PRIMARY KEY, offset INTEGER)")
        db.executemany("INSERT INTO tiles VALUES(?,?,?,?,?,?,?)", records(inputs["tiles.csv"]))
        db.executemany("INSERT INTO gauges VALUES(?,?)", records(inputs["gauges.csv"]))
        rows = db.execute("""
            WITH latest AS (
                SELECT lot, id, MAX(rev) AS rev FROM tiles GROUP BY lot, id
            ), distinct_latest AS (
                SELECT DISTINCT tiles.* FROM tiles JOIN latest USING (lot, id, rev)
            ), individuals AS (
                SELECT lot, id, COUNT(*) AS n, MIN(state) AS state,
                       MIN(gauge) AS gauge, MIN(width) AS width, MIN(chip) AS chip
                FROM distinct_latest GROUP BY lot, id
            ), gate AS (
                SELECT COUNT(*) >= ? AS strict FROM individuals WHERE lot < 'B17' AND n > 1
            )
            SELECT lot, id, CASE
                WHEN n > 1 THEN 'HOLD'
                WHEN chip = 1 THEN 'CHIP'
                WHEN lot < 'B09' AND width + offset BETWEEN 997 AND 1003 THEN 'PASS'
                WHEN lot BETWEEN 'B09' AND 'B16' AND width + offset BETWEEN 996 AND 1004 THEN 'PASS'
                WHEN lot >= 'B17' AND strict AND width + offset BETWEEN 998 AND 1002 THEN 'PASS'
                WHEN lot >= 'B17' AND NOT strict AND width + offset BETWEEN 996 AND 1004 THEN 'PASS'
                ELSE 'SIZE' END AS result
            FROM individuals JOIN gauges USING (gauge) CROSS JOIN gate
            WHERE n > 1 OR state = 'OK' ORDER BY lot, id
        """, (HOLD_GATE,))
        details = {lot: [] for lot in LOTS}
        for row in rows:
            details[row[0]].append(row)
    return details


def report(details):
    counts = {lot: Counter(row[2] for row in details[lot]) for lot in LOTS}
    summary = [(lot, *(counts[lot][kind] for kind in RESULTS), len(details[lot])) for lot in LOTS]
    combined = sum(counts.values(), Counter())
    total = " ".join(f"{kind}={combined[kind]}" for kind in RESULTS)
    total = f"{total} TOTAL={sum(combined.values())}\n"
    retry = ",".join(lot for lot in LOTS if counts[lot]["HOLD"] >= 2 or counts[lot]["CHIP"] >= 4)
    first_holds = sum(counts[lot]["HOLD"] for lot in LOTS[:16])
    mode = "STRICT" if first_holds >= HOLD_GATE else "WIDE"
    answer = f"KITE-96\n再検対象 {retry or 'なし'}\n補正モード {mode}\n検品完了"
    return summary, total, answer
