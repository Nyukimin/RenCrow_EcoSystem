import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_irodori_pronunciation_config.py"
MANIFEST = json.loads((ROOT / "ecosystem.yaml").read_text(encoding="utf-8"))

class IrodoriPlacementTests(unittest.TestCase):
    def run_candidate(self, node, source=None, *, overwrite=False, core_host="207"):
        manifest = copy.deepcopy(MANIFEST)
        profile = manifest["runtime_profiles"]["irodori"]
        if node == "missing":
            profile.pop("pronunciation_check_host", None)
        else:
            profile["pronunciation_check_host"] = node
        if source is None:
            source = '{"tts":{"gateway_base_url":"http://127.0.0.1:7870","pronunciation_check":{"enabled":false,"schedule":"every 24h","tool_base_url":"http://old.local:7892","gpu_match":"keep"}},"other":{"api_key":"fixture-secret"}}'
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path = Path(tmp) / "ecosystem.yaml"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            src = Path(tmp) / "core.yaml"
            dest = src if overwrite else Path(tmp) / "candidate.json"
            src.write_text(source, encoding="utf-8")
            argv = [sys.executable, str(SCRIPT), str(manifest_path), "--core-host", core_host, "--source", str(src), "--output", str(dest)]
            completed = subprocess.run(argv, text=True, capture_output=True, check=False)
            self.assertEqual(src.read_text(encoding="utf-8"), source)
            self.assertNotIn("fixture-secret", completed.stdout + completed.stderr)
            return completed, dest.read_text(encoding="utf-8") if dest.exists() and not overwrite else None

    def test_205_and_207_only_change_dedicated_tool_url(self):
        for node, url in [("205", "http://192.168.1.205:7892"), ("207", "http://127.0.0.1:7892")]:
            with self.subTest(node=node):
                result, body = self.run_candidate(node)
                self.assertEqual(result.returncode, 0, result.stderr)
                config = json.loads(body)
                self.assertEqual(config["tts"]["gateway_base_url"], "http://127.0.0.1:7870")
                self.assertEqual(config["tts"]["pronunciation_check"], {"enabled": False, "schedule": "every 24h", "tool_base_url": url, "gpu_match": "keep"})
                self.assertEqual(config["other"]["api_key"], "fixture-secret")

    def test_unset_preserves_existing_route(self):
        for node in ("missing", None):
            result, body = self.run_candidate(node)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(body)["tts"]["pronunciation_check"]["tool_base_url"], "http://old.local:7892")

    def test_only_named_hosts_and_core_207_are_supported(self):
        for node in ("206", "http://arbitrary.local", 205, True, "", " 205 "):
            result, body = self.run_candidate(node)
            self.assertNotEqual(result.returncode, 0)
            self.assertIsNone(body)
        result, body = self.run_candidate("207", core_host="205")
        self.assertNotEqual(result.returncode, 0)
        self.assertIsNone(body)

    def test_invalid_or_ambiguous_core_config_has_no_output(self):
        for source in ("tts:", '{"tts":false}', '{"tts":{"pronunciation_check":[]}}', '{"tts":{},"tts":{}}', '{"v":NaN}'):
            result, body = self.run_candidate("205", source)
            self.assertNotEqual(result.returncode, 0)
            self.assertIsNone(body)

    def test_never_overwrites_input(self):
        result, _ = self.run_candidate("205", overwrite=True)
        self.assertNotEqual(result.returncode, 0)
