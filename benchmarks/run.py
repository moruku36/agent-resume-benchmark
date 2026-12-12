#!/usr/bin/env python3
"""Small, explicit runs with upstream evaluators; no provider calls by default."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

LCB_RELEASE = "release_v6/test6.jsonl"
LCB_REVISION = "0fe84c3912ea0c4d4a78037083943e8f0c4dd505"
LCB_DIGEST = "bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5"
LCB_URL = f"https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/{LCB_REVISION}/test6.jsonl"
SWE_DATASET = "princeton-nlp/SWE-bench_Lite"
TB_REVISION = "12b7565679ce5006230b820666353673a133db93"
TB_TASK = "query-optimize"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, ensure_ascii=False, indent=2)
        out.write("\n")


def indexed(rows, key):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty JSON array")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key]:
            raise ValueError(f"Each row needs a non-empty {key}")
        if row[key] in result:
            raise ValueError(f"Duplicate {key}: {row[key]}")
        result[row[key]] = row
    return result


def lcb_prepare(args):
    from lcb_runner.benchmarks.code_generation import CodeGenerationProblem

    root = Path(args.output)
    if root.exists():
        raise ValueError("Output already exists; choose a new run")
    # Read only the newest shard, not the 4+ GB combined release. Verify
    # identity before the upstream loader decodes any reference test cases.
    with tempfile.TemporaryFile() as shard:
        digest = hashlib.sha256()
        size = 0
        with urllib.request.urlopen(LCB_URL, timeout=60) as response:
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > 160_000_000:
                    raise ValueError("Unexpected LiveCodeBench shard size")
                digest.update(chunk)
                shard.write(chunk)
        if digest.hexdigest() != LCB_DIGEST:
            raise ValueError("Official LiveCodeBench shard digest mismatch")
        shard.seek(0)
        rows = sorted((json.loads(line) for line in shard if line.strip()),
                      key=lambda row: (row["contest_date"], row["platform"], row["question_id"]),
                      reverse=True)
        selected = [CodeGenerationProblem(**row) for row in rows[:args.limit]]
        if len(selected) != args.limit:
            raise ValueError("Too few problems in the verified shard")
    root.mkdir(parents=True, exist_ok=False)
    prompts, judge = [], []
    for problem in selected:
        prompt = problem.question_content + "\n\n"
        if problem.starter_code:
            prompt += "Use this Python starter code:\n" + problem.starter_code
        else:
            prompt += "Read from standard input and write to standard output."
        prompt += "\nReturn Python 3 code only."
        prompts.append({"question_id": problem.question_id, "prompt": prompt})
        judge.append({"question_id": problem.question_id, "sample": problem.get_evaluation_sample()})
    indexed(prompts, "question_id")
    save(root / "prompts.json", prompts)
    save(root / "judge.json", judge)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def endpoint(raw):
    url = urllib.parse.urlsplit(raw)
    if (url.scheme != "http" or url.hostname not in ("127.0.0.1", "::1", "localhost")
            or url.port is None or url.username is not None or url.password is not None
            or url.query or url.fragment or url.path.rstrip("/") != "/v1"):
        raise ValueError("Use a loopback HTTP endpoint such as http://127.0.0.1:PORT/v1")
    return raw.rstrip("/") + "/chat/completions"


def extract_code(answer):
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("No Python content returned")
    fenced = re.fullmatch(r"\s*```(?:python|py)?[ \t]*\r?\n(.*?)\r?\n```\s*", answer, re.S | re.I)
    return (fenced.group(1) if fenced else answer).strip()


def lcb_generate(args):
    url = endpoint(args.base_url)
    prompts = indexed(load(args.prompts), "question_id")
    if len(prompts) > 20:
        raise ValueError("Pilot runner accepts at most 20 problems")
    if Path(args.output).exists():
        raise ValueError("Output already exists; choose a new run")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("BENCH_LOCAL_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    rows = []
    for question_id, row in prompts.items():
        payload = {"model": args.model, "temperature": 0, "max_tokens": args.max_tokens,
                   "messages": [{"role": "user", "content": row["prompt"]}]}
        req = urllib.request.Request(url, json.dumps(payload).encode(), headers=headers)
        with opener.open(req, timeout=180) as response:
            data = json.load(response)
        choice = data["choices"][0]
        text = "" if choice.get("finish_reason") == "length" else choice["message"].get("content") or ""
        rows.append({"question_id": question_id, "code": extract_code(text) if text.strip() else "",
                     "finish_reason": choice.get("finish_reason")})
    save(args.output, rows)


def lcb_score(args):
    # Execute generated code only inside the documented disposable, offline container.
    if not Path("/.dockerenv").is_file():
        raise ValueError("Run scoring with the documented isolated Docker command, not on the host")
    from lcb_runner.evaluation.compute_code_generation_metrics import evaluate_generations

    judge = indexed(load(args.judge), "question_id")
    answers = indexed(load(args.answers), "question_id")
    if judge.keys() != answers.keys():
        raise ValueError("Answer IDs must match the prepared subset exactly")
    code = []
    for key in judge:
        value = answers[key].get("code")
        if not isinstance(value, str):
            raise ValueError(f"Code must be a string: {key}")
        code.append([value if value else "raise RuntimeError('No answer')"])
    raw, metadata = evaluate_generations([row["sample"] for row in judge.values()], code,
                                         num_process_evaluate=1, timeout=6)
    rows = []
    for i, key in enumerate(judge):
        checks = raw[i][0]
        err = metadata[i][0].get("error_message")
        status = ("judge_error" if err == "TestRunnerError" else
                  "pass" if checks and all(x == 1 for x in checks) else "fail")
        rows.append({"question_id": key, "status": status})
    valid = all(r["status"] != "judge_error" for r in rows)
    print(json.dumps({"subset_only": True, "release": LCB_RELEASE, "total": len(rows),
                      "passed": sum(r["status"] == "pass" for r in rows) if valid else None,
                      "tasks": rows}, indent=2))
    return 0 if valid else 2


def docker_check():
    if not shutil.which("docker"):
        raise ValueError("Docker CLI not found; use a Linux host with Docker")
    subprocess.run(["docker", "info", "--format", "{{.OSType}}/{{.Architecture}}"], check=True)


def swe_tasks(args):
    from datasets import load_dataset

    tasks = indexed(list(load_dataset(SWE_DATASET, split="test")), "instance_id")
    ids = args.id
    if len(set(ids)) != len(ids) or any(i not in tasks for i in ids):
        raise ValueError("Choose unique IDs from the SWE-bench Lite test set")
    # Never provide the reference patch, test patch or benchmark test IDs to the agent.
    fields = ("instance_id", "repo", "base_commit", "problem_statement")
    save(args.output, [{k: tasks[i][k] for k in fields} for i in ids])


def swe_score(args):
    allowed = indexed(load(args.tasks), "instance_id")
    source = Path(args.predictions).resolve(strict=True)
    rows = indexed([json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()
                    if line.strip()], "instance_id")
    if rows.keys() != allowed.keys():
        raise ValueError("Predictions must contain exactly one row per prepared SWE task")
    labels = {row.get("model_name_or_path") for row in rows.values()}
    if len(labels) != 1 or not all(isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", v)
                                  for v in labels):
        raise ValueError("Use a single simple, non-secret model label for this run")
    if any(not isinstance(row.get("model_patch"), str) for row in rows.values()):
        raise ValueError("Each prediction needs a model_patch string (empty for an unsolved task)")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        raise ValueError("Invalid run ID")
    docker_check()
    return subprocess.call([sys.executable, "-m", "swebench.harness.run_evaluation",
                            "--dataset_name", SWE_DATASET, "--split", "test",
                            "--predictions_path", str(source), "--instance_ids", *allowed,
                            "--max_workers", "1", "--run_id", args.run_id], cwd=source.parent)


def terminal(args):
    root = Path(args.checkout).resolve(strict=True)
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"],
                                       text=True).strip()
    if revision != TB_REVISION:
        raise ValueError(f"Use the documented Terminal-Bench 2.1 revision: {TB_REVISION}")
    if subprocess.check_output(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
                               text=True).strip():
        raise ValueError("Use a clean upstream Terminal-Bench checkout")
    task = root / "tasks" / TB_TASK
    if not (task / "task.toml").is_file():
        raise ValueError(f"Missing task: {task}")
    if args.agent in ("oracle", "nop"):
        if args.model:
            raise ValueError("Oracle and nop do not call a model")
    elif not args.model or not args.allow_model_calls:
        raise ValueError("An agent run requires --model and explicit --allow-model-calls")
    if not shutil.which("harbor"):
        raise ValueError("Harbor CLI not found; install it as documented")
    docker_check()
    cmd = ["harbor", "run", "--path", str(task), "--env", "docker",
           "--agent", args.agent, "--n-concurrent", "1"]
    if args.model:
        cmd += ["--model", args.model]
    return subprocess.call(cmd)


def bounded(n):
    n = int(n)
    if not 1 <= n <= 20:
        raise argparse.ArgumentTypeError("choose 1–20 problems")
    return n


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="command", required=True)

    def command(fn, help_text):
        s = subs.add_parser(fn.__name__.replace("_", "-"), help=help_text)
        s.set_defaults(fn=fn)
        return s

    s = command(lcb_prepare, "download the official dataset and split prompts from judge data")
    s.add_argument("--limit", type=bounded, default=5)
    s.add_argument("--output", required=True)
    s = command(lcb_generate, "generate answers through a loopback-only OpenAI-compatible API")
    for flag in ("base-url", "model", "prompts", "output"):
        s.add_argument("--" + flag, required=True)
    s.add_argument("--max-tokens", type=int, default=4096)
    s = command(lcb_score, "grade exact matching IDs inside a disposable Docker container")
    for flag in ("judge", "answers"):
        s.add_argument("--" + flag, required=True)
    s = command(swe_tasks, "export public issue and checkout information (never the solution)")
    s.add_argument("--id", action="append", required=True)
    s.add_argument("--output", required=True)
    s = command(swe_score, "score model patches with the SWE-bench Lite Docker evaluator")
    for flag in ("tasks", "predictions", "run-id"):
        s.add_argument("--" + flag, required=True)
    s = command(terminal, "run a fixed benign Terminal-Bench 2.1 task with Harbor and Docker")
    s.add_argument("--checkout", required=True)
    s.add_argument("--agent", choices=("oracle", "nop", "terminus-2", "opencode"), default="oracle")
    s.add_argument("--model")
    s.add_argument("--allow-model-calls", action="store_true")
    return p


def main():
    args = parser().parse_args()
    try:
        return args.fn(args) or 0
    except (ValueError, OSError, KeyError, ModuleNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"Benchmark stopped: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
