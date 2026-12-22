#!/usr/bin/env python3
"""Run Strata's pinned community speed benchmark against one local model.

This is the upstream quick benchmark, NOT the Flash-Next standard protocol.
Never starts, stops, downloads, or switches a model or publishes a result.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse
import urllib.request

UPSTREAM = "91eb3c22e7e3986030e2304a5d6c77d7672c3494"  # v0.2.38
ROOT = Path(__file__).resolve().parents[2]
RUNNER = Path("terminal/tools/strata_bench.py")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def loopback_url(value: str) -> str:
    u = urllib.parse.urlsplit(value)
    if (
        u.scheme != "http" or u.hostname != "127.0.0.1"
        or u.username is not None or u.password is not None
        or u.path not in ("", "/") or u.query or u.fragment
        or u.port is None or not 1 <= u.port <= 65535
    ):
        raise ValueError("Use http://127.0.0.1:PORT (no /v1, credentials or proxy).")
    return f"http://127.0.0.1:{u.port}"


def read_json(base: str, path: str) -> dict:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    headers = {"Accept": "application/json"}
    key = os.environ.get("STRATA_KEY", "").strip()
    if key and key.lower() != "none":
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + path, headers=headers)
    with opener.open(req, timeout=10) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object from {path}")
    return payload


def check_model(health: dict, models: dict, expected: str) -> None:
    ready = (
        health.get("service") == "strata" and health.get("loaded") is True
    ) or (
        health.get("status") == "ok" and health.get("arch") == "nemochonk"
        and isinstance(health.get("model"), str) and bool(health["model"].strip())
    )
    if not ready:
        raise ValueError("Strata is not ready; load exactly the target model first.")
    rows = models.get("data")
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError("Expected exactly one model in /v1/models.")
    if rows[0].get("id") != expected:
        raise ValueError("Local API model does not match --model; do not benchmark an alias blindly.")


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT
    ).strip()


def verify_checkout(root: Path) -> None:
    if git(root, "rev-parse", "HEAD") != UPSTREAM:
        raise ValueError("Use the pinned upstream Strata v0.2.38 checkout.")
    # Public prompt corpus and imported helper modules must be unchanged.
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Use a fresh, clean upstream checkout, not your working project.")
    if not (root / RUNNER).is_file():
        raise ValueError("Official benchmark runner is missing.")


def command(upstream: Path, base: str, out: Path, config: Path | None, long: bool) -> list[str]:
    args = [
        sys.executable, str(upstream / RUNNER), "--url", base,
        "--runs", "3", "--out", str(out),
    ]
    if config is not None:
        args += ["--config", str(config)]
    if long:
        args.append("--long")
    return args


def classification(parent: Path, model: str, rc: int, long: bool) -> str:
    files = list(parent.glob("*/results.json"))
    if len(files) != 1:
        return "failed_no_unique_result"
    data = json.loads(files[0].read_text(encoding="utf-8"))
    if data.get("params", {}).get("started_server") is not False:
        return "invalid_server_lifecycle"
    if data.get("machine", {}).get("model") != model:
        return "invalid_model_identity"
    result = data.get("results", {})
    prompts = result.get("prompts", {})
    expected_lengths = {"4K", "16K"} | ({"32K"} if long else set())
    if rc or result.get("failures") or result.get("skipped"):
        return "partial_or_failed"
    def valid_rows(rows, count):
        return isinstance(rows, list) and len(rows) == count and all(
            isinstance(row, dict) and row.get("ok") is True for row in rows
        )
    chat = result.get("chat") or {}
    agent = result.get("agent") or {}
    sessions = agent.get("sessions")
    if (
        not valid_rows(chat.get("requests"), 9)
        or not expected_lengths.issubset(prompts)
        or not all(valid_rows(prompts[k].get("requests"), 3) for k in expected_lengths)
        or not isinstance(sessions, list) or len(sessions) != 3
        or not all(valid_rows(session, 6) for session in sessions)
    ):
        return "partial_or_failed"
    return "completed_community"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", required=True, type=Path, help="clean Strata v0.2.38 checkout")
    p.add_argument("--url", default="http://127.0.0.1:8080")
    p.add_argument("--model", required=True, help="exact sole /v1/models ID")
    p.add_argument("--config", type=Path, help="optional existing local config for report metadata")
    p.add_argument("--long", action="store_true", help="also run 32K prompt")
    a = p.parse_args()
    try:
        base = loopback_url(a.url)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", a.model):
            raise ValueError("Use a plain model ID, no path.")
        upstream = a.upstream.resolve(strict=True)
        verify_checkout(upstream)
        check_model(read_json(base, "/health"), read_json(base, "/v1/models"), a.model)
        config = a.config.resolve(strict=True) if a.config else None
        if config:
            c = json.loads(config.read_text(encoding="utf-8-sig"))
            if c.get("model_name") != a.model:
                raise ValueError("Config's model_name must match --model.")
        # A unique output directory; never overwrite earlier evidence.
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        parent = ROOT / "runs" / "strata" / f"{stamp}-{a.model}"
        parent.mkdir(parents=True, exist_ok=False)
        env = {k: v for k, v in os.environ.items()
               if k.lower() not in {"http_proxy", "https_proxy", "all_proxy", "no_proxy", "pythonpath", "pythonhome"}}
        env["NO_PROXY"] = "127.0.0.1"
        rc = subprocess.run(command(upstream, base, parent, config, a.long),
                            cwd=upstream, env=env, check=False).returncode
        check_model(read_json(base, "/health"), read_json(base, "/v1/models"), a.model)
        state = classification(parent, a.model, rc, a.long)
        (parent / "run-status.json").write_text(json.dumps({
            "track": "upstream-community-quick", "upstream_commit": UPSTREAM,
            "model_id": a.model, "returncode": rc, "status": state,
            "long": a.long, "thinking": "off", "repetitions": 3,
        }, indent=2) + "\n", encoding="utf-8")
        print(f"{state}: {parent}")
        return 0 if state == "completed_community" else 1
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Stopped: {type(exc).__name__}. Check local configuration and private output; no retry.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
