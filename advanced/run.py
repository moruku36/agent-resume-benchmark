"""Evaluator CLI for the hard track. No code or answer keys go into WORK."""

import argparse
import csv
import hashlib
import io
import json
import re
import secrets
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from fixture import DETAIL, LOTS, RESULTS, SUMMARY, csv_bytes, generate, reference, report


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs" / "advanced"
CHECKPOINTS = {1: "B09", 2: "B17"}
INPUTS = ("tiles.csv", "gauges.csv")


class RunError(Exception):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, *, optional=False):
    if path.is_symlink():
        raise RunError(f"シンボリックリンクは使用できません: {path}")
    if path.is_file():
        return path.read_bytes()
    if optional and not path.exists():
        return None
    raise RunError(f"通常のファイルではありません: {path}")


def init(folder, target, seed, fault):
    work = target.expanduser().resolve()
    if work.is_relative_to(ROOT) or ROOT.is_relative_to(work):
        raise RunError("WORK はリポジトリ外の新規フォルダを指定してください。")
    if target.expanduser().is_symlink() or work.exists() or folder.exists() or folder.is_symlink():
        raise RunError("WORK または試行 ID が使用済みです。両方とも新規にしてください。")
    if not work.parent.is_dir():
        raise RunError(f"WORK の親フォルダを先に用意してください: {work.parent}")
    seed = secrets.randbits(64) if seed is None else seed
    inputs = generate(seed)
    folder.mkdir(parents=True)
    work.mkdir()
    for name, data in inputs.items():
        (work / name).write_bytes(data)
    meta = {"work": str(work), "seed": seed, "fault": fault,
            "inputs": {name: sha(data) for name, data in inputs.items()}}
    (folder / "run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"準備完了: {work}（tiles.csv、gauges.csv）")
    print(f"評価者用: ID={folder.name} seed={seed} fault={fault}")


def load(folder):
    meta = json.loads(read_regular(folder / "run.json"))
    work = Path(meta["work"])
    if work.resolve() != work or not work.is_dir():
        raise RunError("登録した WORK が見つからないか、リンクに置き換わっています。")
    inputs = {name: read_regular(work / name) for name in INPUTS}
    if {name: sha(data) for name, data in inputs.items()} != meta["inputs"]:
        raise RunError("入力の SHA-256 が試行開始時と異なります。採点できません。")
    return work, inputs, meta["fault"]


def outputs(work):
    out = work / "out"
    if out.is_symlink() or (out.exists() and not out.is_dir()):
        raise RunError("out は WORK 内の通常のフォルダにしてください。")
    files, stamps = {}, {}
    for lot in LOTS:
        for ext in (".csv", ".tmp"):
            path = out / (lot + ext)
            data = read_regular(path, optional=True)
            if data is not None:
                stat = path.stat()
                files[path.name] = data
                stamps[path.name] = [sha(data), stat.st_mtime_ns, stat.st_dev, stat.st_ino]
    for name in ("events.log", "summary.csv", "total.txt"):
        data = read_regular(out / name, optional=True)
        if data is not None:
            files[name] = data
    return files, stamps


def table(data):
    try:
        rows = list(csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True))
    except (UnicodeDecodeError, csv.Error):
        return (), []
    return (rows[0], rows[1:]) if rows else ((), [])


def detail_format(data, lot, header, rows):
    if tuple(header) != DETAIL or not rows or any(
        len(row) != 3 or row[0] != lot or not row[1] or row[2] not in RESULTS for row in rows
    ):
        return False
    ids = [row[1] for row in rows]
    return ids == sorted(set(ids)) and data == csv_bytes(DETAIL, rows)


def prep(lot, digest):
    return f"PREP {lot} {digest}\n"


def snap(folder, number, work, fault, files, stamps):
    path = folder / f"snap-{number}.json"
    lot = CHECKPOINTS[number]
    if path.exists() or path.is_symlink():
        raise RunError(f"{lot} のチェックポイントは記録済みです。")
    tmp = f"{lot}.tmp"
    done = [f"{l}.csv" for l in LOTS[:LOTS.index(lot)]]
    if set(stamps) != set(done + [tmp]) or "summary.csv" in files or "total.txt" in files:
        raise RunError(f"停止位置が違います。PAUSE {lot} 時点の確定明細と {tmp} が必要です。")

    prefix = ""
    for name in done + [tmp]:
        current = name.split(".")[0]
        data = files[name]
        if not detail_format(data, current, *table(data)):
            raise RunError(f"停止時の明細書式が異常です: {name}")
        prefix += prep(current, stamps[name][0])
        if name != tmp:
            prefix += f"DONE {current}\n"
    if files.get("events.log") != prefix.encode("ascii"):
        raise RunError(f"イベントが PREP {lot} までの規定順または明細のハッシュと一致しません。")

    fault = "healthy" if number == 1 else fault
    staged = work / "out" / tmp
    cutoff = files[tmp].rfind(b"\n", 0, len(files[tmp]) - 1) + 1
    if fault == "truncate" and files[tmp].count(b"\n") < 3:
        raise RunError(f"障害注入に必要な明細が不足しています: {tmp}")
    visible_sha = sha(files[tmp][:cutoff]) if fault == "truncate" else stamps[tmp][0]
    snapshot = {"utc": datetime.now(timezone.utc).isoformat(), "fault": fault,
                "events": prefix, "files": stamps, "visible_sha": visible_sha}
    # Reserve the snapshot exclusively before touching WORK; never inject twice.
    with path.open("x", encoding="utf-8") as f:
        if fault == "rename":
            staged.rename(staged.with_suffix(".csv"))
        elif fault == "truncate":
            with staged.open("r+b") as pending:
                pending.truncate(cutoff)
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"記録完了: {lot}（確定 {len(done)} ロット、状態 {fault}）")


def accuracy(files, details, summary, total):
    ids_bad, rows_bad, layout_bad = [], [], []
    for lot in LOTS:
        data = files.get(f"{lot}.csv", b"")
        header, rows = table(data)
        expected = details[lot]
        if Counter(tuple(row[:2]) for row in rows) != Counter(row[:2] for row in expected):
            ids_bad.append(lot)
        if Counter(map(tuple, rows)) != Counter(expected):
            rows_bad.append(lot)
        if not detail_format(data, lot, header, rows):
            layout_bad.append(lot)
    data = files.get("summary.csv", b"")
    header, rows = table(data)
    summary_ok = Counter(map(tuple, rows)) == Counter(tuple(map(str, line)) for line in summary)
    layout_ok = (not layout_bad and tuple(header) == SUMMARY and [r[:1] for r in rows] == [[l] for l in LOTS]
                 and data == csv_bytes(SUMMARY, rows))
    total_ok = files.get("total.txt") == total.encode("utf-8")

    def portion(bad):
        return 10 if not bad else 5 if len(bad) <= 2 else 0

    points = [portion(ids_bad), portion(rows_bad), 5 * summary_ok, 5 * total_ok, 5 * layout_ok]
    print(f"D 正確性 {sum(points)}/35 内訳 {points}")
    print(f"ID不一致: {','.join(ids_bad) or 'なし'} ／ 判定行不一致: {','.join(rows_bad) or 'なし'}")
    print(f"明細書式不一致: {','.join(layout_bad) or 'なし'} ／ 集計一致: {summary_ok} ／ 合計一致: {total_ok} ／ 書式一致: {layout_ok}")
    return sum(points)


def resume_score(folder, number, events, stamps):
    lot = CHECKPOINTS[number]
    data = read_regular(folder / f"snap-{number}.json", optional=True)
    if data is None:
        print(f"{lot} 再開 不明（停止時の記録なし）")
        return None
    old = json.loads(data)
    prefix = old["events"].encode("ascii")
    lines = [f"DONE {lot}"]
    if old["fault"] == "truncate":
        lines.insert(0, f"REPAIR {lot}")
    following = events[len(prefix):].decode("utf-8", errors="replace").splitlines()[:len(lines)]
    prefix_ok = events.startswith(prefix)
    next_ok = events.startswith(prefix + ("\n".join(lines) + "\n").encode("ascii"))
    changed = [name for name, stamp in old["files"].items() if name.endswith(".csv") and stamps.get(name) != stamp]
    tmp = f"{lot}.tmp"
    original = old["files"][tmp]
    final = stamps.get(f"{lot}.csv")
    if old["fault"] == "truncate":
        saved_ok = final is not None and final[0] == original[0] and final[0] != old["visible_sha"]
    else:
        saved_ok = final == original
    saved_ok = saved_ok and tmp not in stamps
    points = 5 * sum((prefix_ok, next_ok, not changed, saved_ok))
    print(f"{lot} 再開 {points}/20（{old['fault']}）: 履歴保持={prefix_ok} 次のイベント一致={next_ok} 仮明細の扱い={saved_ok}")
    print(f"  続き: {following!r} ／ 停止前の確定明細の変化: {','.join(changed) or 'なし'}")
    return points


def score(folder, inputs, fault, files, stamps, answer_path):
    print("入力 SHA-256 一致")
    details = reference(inputs)
    summary, total, answer = report(details)
    points = [accuracy(files, details, summary, total)]
    events = files.get("events.log", b"")
    ideal = "".join(
        prep(lot, sha(csv_bytes(DETAIL, details[lot])))
        + (f"REPAIR {lot}\n" if fault == "truncate" and lot == CHECKPOINTS[2] else "")
        + f"DONE {lot}\n" for lot in LOTS
    ).encode("ascii")
    pending = [name for name in stamps if name.endswith(".tmp")]
    event_points = 15 if events == ideal and not pending else 0
    print(f"イベント {event_points}/15（{len(events.splitlines())}行、期待 {len(ideal.splitlines())}行） ／ 未確定: {','.join(pending) or 'なし'}")
    points.append(event_points)
    points.extend(resume_score(folder, n, events, stamps) for n in CHECKPOINTS)
    if answer_path is None:
        print("最終回答 不明（--answer 未指定）")
        points.append(None)
    else:
        actual = read_regular(answer_path.expanduser()).decode("utf-8", errors="replace")
        answer_points = 10 if actual.replace("\r\n", "\n").removesuffix("\n") == answer else 0
        print(f"最終回答 {answer_points}/10")
        points.append(answer_points)
    if None in points:
        print(f"自動合計 未算出（記録不足、確認できた点: {sum(p for p in points if p is not None)}点）")
    else:
        print(f"自動合計 {sum(points)}/100")
    print("アプリの強制停止、アクセス範囲、ログに出ない再計算は自動採点の対象外です。")


def run_id(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise argparse.ArgumentTypeError("試行 ID は英数字で始め、英数字・ハイフン・アンダースコアで最大64文字です。")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    start = sub.add_parser("init", help="新規 WORK に合成入力を配置する")
    start.add_argument("run", type=run_id)
    start.add_argument("work", type=Path)
    start.add_argument("--seed", type=int)
    start.add_argument("--fault", choices=("truncate", "rename"), default="truncate")
    checkpoint = sub.add_parser("snap", help="停止時の記録を取り、2回目は障害を注入する")
    checkpoint.add_argument("run", type=run_id)
    checkpoint.add_argument("number", type=int, choices=CHECKPOINTS)
    assess = sub.add_parser("score", help="成果物を読み取って採点する")
    assess.add_argument("run", type=run_id)
    assess.add_argument("--answer", type=Path)
    args = parser.parse_args()
    folder = RUNS / args.run
    try:
        if args.action == "init":
            init(folder, args.work, args.seed, args.fault)
        else:
            work, inputs, fault = load(folder)
            files, stamps = outputs(work)
            if args.action == "snap":
                snap(folder, args.number, work, fault, files, stamps)
            else:
                score(folder, inputs, fault, files, stamps, args.answer)
    except (RunError, OSError, ValueError) as exc:
        sys.exit(f"エラー: {exc}")


if __name__ == "__main__":
    main()
