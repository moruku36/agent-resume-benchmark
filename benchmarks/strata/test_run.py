"""CPU-only tests; no live model, benchmark requests, or credentials."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("strata_run", Path(__file__).with_name("run.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class GuardTests(unittest.TestCase):
    def test_local_url(self):
        self.assertEqual(mod.loopback_url("http://127.0.0.1:8080/"), "http://127.0.0.1:8080")

    def test_nonlocal_or_ambiguous_url(self):
        for value in ("https://127.0.0.1:8080", "http://localhost:8080",
                      "http://127.0.0.1:8080/v1", "http://127.0.0.1:8080?x=1",
                      "http://x@127.0.0.1:8080", "http://192.168.1.5:8080",
                      "http://127.0.0.1:8080#fragment", "http://127.0.0.1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                mod.loopback_url(value)

    def test_models(self):
        health = {"service": "strata", "loaded": True}
        models = {"data": [{"id": "nemochonk-ultra"}]}
        mod.check_model(health, models, "nemochonk-ultra")
        mod.check_model({"status": "ok", "arch": "nemochonk", "model": "Nemo"}, models, "nemochonk-ultra")
        for bad in ({"data": []}, {"data": [{"id": "qwen4-35b-a3b-ultra"}]},
                    {"data": [{"id": "nemochonk-ultra"}, {"id": "other"}]}):
            with self.assertRaises(ValueError):
                mod.check_model(health, bad, "nemochonk-ultra")
        with self.assertRaises(ValueError):
            mod.check_model({"service": "strata", "loaded": False}, models, "nemochonk-ultra")

    def test_pinned_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / mod.RUNNER).parent.mkdir(parents=True)
            (root / mod.RUNNER).touch()
            with patch.object(mod, "git", side_effect=[mod.UPSTREAM, ""]):
                mod.verify_checkout(root)
            with patch.object(mod, "git", return_value="wrong"):
                with self.assertRaises(ValueError):
                    mod.verify_checkout(root)
            with patch.object(mod, "git", side_effect=[mod.UPSTREAM, " M README.md"]):
                with self.assertRaises(ValueError):
                    mod.verify_checkout(root)

    def test_only_existing_server(self):
        command = mod.command(Path("upstream"), "http://127.0.0.1:8080", Path("out"), None, True)
        self.assertIn("--url", command)
        self.assertIn("--long", command)
        self.assertNotIn("--api-key", command)
        self.assertNotIn("--port", command)
        self.assertEqual(command[command.index("--runs") + 1], "3")

    def test_result_states(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(mod.classification(root, "nemo", 0, False), "failed_no_unique_result")
            output = root / "run"
            output.mkdir()
            doc = {"params": {"started_server": False}, "machine": {"model": "nemo"},
                   "results": {"chat": {"requests": [{"ok": True}] * 9},
                               "agent": {"sessions": [[{"ok": True}] * 6 for _ in range(3)]},
                               "prompts": {k: {"requests": [{"ok": True}] * 3} for k in ("4K", "16K")},
                               "failures": [], "skipped": []}}
            def classify(rc=0, long=False):
                (output / "results.json").write_text(json.dumps(doc))
                return mod.classification(root, "nemo", rc, long)
            self.assertEqual(classify(), "completed_community")
            self.assertEqual(classify(long=True), "partial_or_failed")
            self.assertEqual(classify(rc=1), "partial_or_failed")
            doc["results"]["chat"]["requests"].pop()
            self.assertEqual(classify(), "partial_or_failed")
            doc["results"]["chat"]["requests"].append({"ok": True})
            doc["results"]["failures"] = ["timeout"]
            self.assertEqual(classify(), "partial_or_failed")
            doc["machine"]["model"] = "qwen"
            self.assertEqual(classify(), "invalid_model_identity")
            doc["params"]["started_server"] = True
            self.assertEqual(classify(), "invalid_server_lifecycle")


if __name__ == "__main__":
    unittest.main()
