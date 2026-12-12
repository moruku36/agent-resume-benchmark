"""Offline contract tests for the public benchmark runner."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "benchmark_runner", Path(__file__).resolve().parents[1] / "benchmarks/run.py"
)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class PublicBenchmarkTests(unittest.TestCase):
    def test_endpoint_never_routes_to_external_hosts(self):
        self.assertEqual(runner.endpoint("http://127.0.0.1:8080/v1"),
                         "http://127.0.0.1:8080/v1/chat/completions")
        for url in ("https://api.example.org/v1", "http://local@127.0.0.1:3/v1",
                    "http://localhost:8080/v1?key=token", "http://127.0.0.1:8080/admin"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                runner.endpoint(url)

    def test_no_overwrite_or_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.json"
            runner.save(path, [{"id": "one"}])
            with self.assertRaises(FileExistsError):
                runner.save(path, [])
            self.assertEqual(runner.load(path), [{"id": "one"}])
        with self.assertRaises(ValueError):
            runner.indexed([{"id": "one"}, {"id": "one"}], "id")

    def test_lcb_code_extraction(self):
        self.assertEqual(runner.extract_code("```python\nprint(1)\n```"), "print(1)")
        self.assertEqual(runner.extract_code("print(1)"), "print(1)")

    def test_swe_command_targets_matching_predictions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner.save(root / "tasks.json", [{"instance_id": "sample"}])
            pred = root / "pred.jsonl"
            row = {"instance_id": "sample", "model_name_or_path": "local", "model_patch": ""}
            pred.write_text(json.dumps(row) + "\n", encoding="utf-8")
            args = runner.parser().parse_args(["swe-score", "--tasks", str(root / "tasks.json"),
                                               "--predictions", str(pred), "--run-id", "pilot-one"])
            with patch.object(runner, "docker_check"), patch.object(runner.subprocess, "call", return_value=0) as call:
                self.assertEqual(runner.swe_score(args), 0)
                cmd = call.call_args.args[0]
                self.assertIn("swebench.harness.run_evaluation", cmd)
                self.assertEqual(cmd[cmd.index("--instance_ids") + 1], "sample")
                self.assertEqual(cmd[cmd.index("--max_workers") + 1], "1")
                self.assertEqual(call.call_args.kwargs["cwd"], root)
                row["instance_id"] = "not-requested"
                pred.write_text(json.dumps(row) + "\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.swe_score(args)
                self.assertEqual(call.call_count, 1)

    def test_terminal_defaults_to_oracle_and_gates_live_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "tasks" / runner.TB_TASK
            task.mkdir(parents=True)
            (task / "task.toml").touch()
            base = ["terminal", "--checkout", tmp]
            with patch.object(runner.subprocess, "check_output",
                              side_effect=[runner.TB_REVISION, "", runner.TB_REVISION, ""]), \
                 patch.object(runner.shutil, "which", return_value="/bin/harbor"), \
                 patch.object(runner, "docker_check"), \
                 patch.object(runner.subprocess, "call", return_value=0) as call:
                self.assertEqual(runner.terminal(runner.parser().parse_args(base)), 0)
                cmd = call.call_args.args[0]
                self.assertEqual(cmd[cmd.index("--agent") + 1], "oracle")
                self.assertNotIn("--model", cmd)
                self.assertEqual(cmd[cmd.index("--env") + 1], "docker")
                with self.assertRaises(ValueError):
                    runner.terminal(runner.parser().parse_args(base + [
                        "--agent", "opencode", "--model", "custom/local",
                    ]))
                self.assertEqual(call.call_count, 1)

    def test_terminal_nop_refuses_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / "tasks" / runner.TB_TASK
            task.mkdir(parents=True)
            (task / "task.toml").touch()
            args = runner.parser().parse_args(["terminal", "--checkout", tmp, "--agent", "nop"])
            with patch.object(runner.subprocess, "check_output", side_effect=[runner.TB_REVISION, "", runner.TB_REVISION, ""]), patch.object(runner.shutil, "which", return_value="/bin/harbor"), patch.object(runner, "docker_check"), patch.object(runner.subprocess, "call", return_value=0) as call:
                self.assertEqual(runner.terminal(args), 0)
                self.assertIn("nop", call.call_args.args[0])
                args.model = "custom/local"
                with self.assertRaises(ValueError):
                    runner.terminal(args)

    def test_lcb_refuses_host_scoring(self):
        with patch.object(runner.Path, "is_file", return_value=False), self.assertRaises(ValueError):
            runner.lcb_score(None)


if __name__ == "__main__":
    unittest.main()
