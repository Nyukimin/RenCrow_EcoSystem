from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPOSITORY_ROOT / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import register_build
import validate_ecosystem


class BuildIdentityCatalogTest(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = validate_ecosystem.load_manifest(REPOSITORY_ROOT / "ecosystem.yaml")
        self.component_id = "core"
        self.component = self.manifest["components"][self.component_id]
        self.binary = self.component["deployment"]["go_binaries"][0]
        self.revision = "a" * 40
        self.candidate = self._candidate()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.manifest_path = self.root / "ecosystem.yaml"
        self.candidate_path = self.root / "candidate.json"
        self._write_manifest(self.manifest)
        self._write_candidate(self.candidate)

    def _candidate(self, **overrides: object) -> dict:
        candidate = {
            "schema_version": 1,
            "component": self.component_id,
            "repository": self.component["repository"],
            "module": self.binary["module"],
            "main_package": self.binary["main_package"],
            "identity_package": self.binary["module"] + "/internal/buildidentity",
            "source_revision": self.revision,
            "source_modified": False,
            "build_id": "build-001",
            "built_at": "2026-12-01T01:02:03Z",
            "goos": "linux",
            "goarch": "amd64",
            "artifact": {"name": "rencrow", "sha256": "b" * 64, "size": 42},
            "ci": {"run_id": None, "run_attempt": None, "url": None},
        }
        candidate.update(overrides)
        return candidate

    def _write_manifest(self, data: dict) -> None:
        self.manifest_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def _write_candidate(self, data: dict) -> None:
        self.candidate_path.write_text(json.dumps(data), encoding="utf-8")

    def _manifest_hash(self) -> str:
        return hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()

    def _register(self, *, apply: bool = False, candidate: dict | None = None, **overrides: object) -> dict:
        if candidate is not None:
            self._write_candidate(candidate)
        args = {
            "manifest_path": self.manifest_path,
            "candidate_path": self.candidate_path,
            "expected_catalog_sha256": self._manifest_hash(),
            "adopted_at": "2026-12-01T02:00:00Z",
            "acceptance_ref": "CI run 123 accepted by operator",
            "apply": apply,
        }
        args.update(overrides)
        return register_build.register_build(**args)

    def _old_candidate(self, build_id: str, revision: str, goos: str, goarch: str) -> dict:
        candidate = self._candidate(
            source_revision=revision,
            build_id=build_id,
            goos=goos,
            goarch=goarch,
        )
        return candidate

    def test_plan_is_read_only_and_keeps_component_source_pin(self) -> None:
        before = self.manifest_path.read_bytes()
        component_pin = self.component["version"]
        result = self._register()
        self.assertEqual(result["mode"], "plan")
        self.assertFalse(result["writes_performed"])
        self.assertEqual(self.manifest_path.read_bytes(), before)
        self.assertEqual(self.manifest["components"][self.component_id]["version"], component_pin)
        self.assertEqual(result["previous_binary_version"], self.binary["version"])

    def test_apply_updates_only_binary_pin_and_drops_old_platforms(self) -> None:
        previous_pin = self.binary["version"]
        self.binary["adopted_builds"] = {
            "darwin-arm64": {
                "candidate": self._old_candidate("old-build", previous_pin, "darwin", "arm64"),
                "adopted_at": "2026-11-01T00:00:00Z",
                "acceptance_ref": "older acceptance",
            }
        }
        self._write_manifest(self.manifest)
        old_component_pin = self.component["version"]
        result = self._register(apply=True)
        saved = validate_ecosystem.load_manifest(self.manifest_path)
        saved_component = saved["components"][self.component_id]
        saved_binary = saved_component["deployment"]["go_binaries"][0]
        self.assertEqual(result["action"], "adopted")
        self.assertEqual(result["invalidated_platforms"], ["darwin-arm64"])
        self.assertEqual(saved_component["version"], old_component_pin)
        self.assertEqual(saved_binary["version"], self.revision)
        self.assertEqual(set(saved_binary["adopted_builds"]), {"linux-amd64"})
        validate_ecosystem.validate_manifest(saved)

    def test_same_build_retry_preserves_original_acceptance(self) -> None:
        self.binary["version"] = self.revision
        self._write_manifest(self.manifest)
        first = self._register(apply=True)
        first_manifest_hash = self._manifest_hash()
        retry = self._register(
            apply=True,
            adopted_at="2026-12-03T00:00:00Z",
            acceptance_ref="different retry note",
        )
        self.assertEqual(first["action"], "adopted")
        self.assertEqual(retry["action"], "already_adopted")
        self.assertEqual(retry["adopted_at"], "2026-12-01T02:00:00Z")
        self.assertEqual(retry["acceptance_ref"], "CI run 123 accepted by operator")
        self.assertEqual(self._manifest_hash(), first_manifest_hash)

    def test_same_build_id_with_different_candidate_content_is_rejected(self) -> None:
        self.binary["version"] = self.revision
        self._write_manifest(self.manifest)
        self._register(apply=True)
        changed = copy.deepcopy(self.candidate)
        changed["artifact"]["sha256"] = "c" * 64
        with self.assertRaisesRegex(register_build.AdoptionError, "different candidate content"):
            self._register(candidate=changed)

    def test_compare_and_swap_rejects_changed_catalog(self) -> None:
        with self.assertRaisesRegex(register_build.AdoptionError, "compare-and-swap"):
            self._register(expected_catalog_sha256="0" * 64)

    def test_candidate_must_match_declared_binary_and_repository(self) -> None:
        with self.assertRaisesRegex(register_build.AdoptionError, "exactly one declared"):
            self._register(candidate=self._candidate(main_package="github.com/other/app"))
        with self.assertRaisesRegex(register_build.AdoptionError, "repository"):
            self._register(candidate=self._candidate(repository="other/repo"))

    def test_dirty_candidate_is_rejected_without_write(self) -> None:
        before = self.manifest_path.read_bytes()
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "source_modified"):
            self._register(candidate=self._candidate(source_modified=True), apply=True)
        self.assertEqual(self.manifest_path.read_bytes(), before)

    def test_adopted_build_schema_requires_pin_identity_and_utc(self) -> None:
        candidate = copy.deepcopy(self.manifest)
        binary = candidate["components"][self.component_id]["deployment"]["go_binaries"][0]
        binary["version"] = self.revision
        identity = self._candidate()
        binary["adopted_builds"] = {
            "linux-amd64": {
                "candidate": identity,
                "adopted_at": "2026-12-01T02:00:00Z",
                "acceptance_ref": "accepted",
            }
        }
        validate_ecosystem.validate_manifest(candidate)

        invalid = copy.deepcopy(candidate)
        invalid["components"][self.component_id]["deployment"]["go_binaries"][0][
            "adopted_builds"
        ]["linux-amd64"]["adopted_at"] = "2026-12-01T02:00:00+09:00"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "UTC RFC3339"):
            validate_ecosystem.validate_manifest(invalid)

        invalid = copy.deepcopy(candidate)
        invalid["components"][self.component_id]["deployment"]["go_binaries"][0][
            "adopted_builds"
        ]["linux-amd64"]["candidate"]["source_revision"] = "c" * 40
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "binary version pin"):
            validate_ecosystem.validate_manifest(invalid)

        invalid = copy.deepcopy(candidate)
        second = copy.deepcopy(identity)
        second.update(goos="darwin", goarch="arm64")
        invalid["components"][self.component_id]["deployment"]["go_binaries"][0][
            "adopted_builds"
        ]["darwin-arm64"] = {
            "candidate": second,
            "adopted_at": "2026-12-01T02:00:00Z",
            "acceptance_ref": "accepted",
        }
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "duplicates adopted build_id"):
            validate_ecosystem.validate_manifest(invalid)

    def test_runtime_identity_declaration_is_explicit_and_validated(self) -> None:
        candidate = copy.deepcopy(self.manifest)
        binary = candidate["components"][self.component_id]["deployment"]["go_binaries"][0]
        binary["runtime_identity"] = {
            "kind": "http_json",
            "url": "http://127.0.0.1:18790/health/live",
            "build_path": "build",
        }
        validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["url"] += "?mode=debug"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "include_build=1"):
            validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["url"] = "http://127.0.0.1:18790/health/live?include_build=1"
        validate_ecosystem.validate_manifest(candidate)
        binary["runtime_identity"]["url"] += "&include_build=1"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "exactly include_build=1"):
            validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"] = {
            "kind": "http_json",
            "url": "http://127.0.0.1:18804/health/live?include_build=1",
            "build_path": "build",
            "auth_file": "%h/.rencrow/owner/read.token",
            "request_host": "projection.local:18804",
            "ca_file": "/etc/ssl/certs/owner-ca.pem",
        }
        validate_ecosystem.validate_manifest(candidate)
        binary["runtime_identity"]["auth_env"] = "OWNER_READ_TOKEN"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "not both"):
            validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"] = {"kind": "cli"}
        validate_ecosystem.validate_manifest(candidate)
        binary["runtime_identity"]["url"] = "http://127.0.0.1/health/live"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "only accepts kind"):
            validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"] = None
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "supported kind"):
            validate_ecosystem.validate_manifest(candidate)

    def test_runtime_identity_supports_explicit_multiple_instances(self) -> None:
        candidate = copy.deepcopy(self.manifest)
        binary = candidate["components"][self.component_id]["deployment"]["go_binaries"][0]
        binary["runtime_identity"] = {
            "kind": "http_json",
            "urls": [
                "http://127.0.0.1:18790/health/live?include_build=1",
                "http://127.0.0.1:18890/health/live?include_build=1",
            ],
            "build_path": "build",
        }
        validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["urls"].append(binary["runtime_identity"]["urls"][0])
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "duplicates"):
            validate_ecosystem.validate_manifest(candidate)

    def test_authentication_requires_tls_or_loopback_http(self) -> None:
        candidate = copy.deepcopy(self.manifest)
        binary = candidate["components"][self.component_id]["deployment"]["go_binaries"][0]
        binary["runtime_identity"] = {
            "kind": "http_json",
            "url": "http://api.example.test/health/live?include_build=1",
            "build_path": "build",
            "auth_env": "OWNER_TOKEN",
        }
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "authentication requires"):
            validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["url"] = "http://127.0.0.1:18790/health/live?include_build=1"
        validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["url"] = "https://api.example.test/health/live?include_build=1"
        validate_ecosystem.validate_manifest(candidate)

    def test_runtime_identity_endpoint_tuples_keep_per_instance_options(self) -> None:
        candidate = copy.deepcopy(self.manifest)
        binary = candidate["components"][self.component_id]["deployment"]["go_binaries"][0]
        binary["runtime_identity"] = {
            "kind": "http_json",
            "build_path": "build",
            "endpoints": [
                {
                    "url": "https://192.0.2.10:18793/health/live?include_build=1",
                    "auth_file": "%h/.rencrow/owner/one.token",
                    "ca_file": "%h/.rencrow/owner/ca.pem",
                },
                {
                    "url": "http://127.0.0.1:18794/health/live?include_build=1",
                    "auth_env": "OWNER_TOKEN_TWO",
                    "request_host": "owner.example.test",
                },
            ],
        }
        validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["auth_file"] = "%h/.rencrow/owner/global.token"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "belong inside endpoints"):
            validate_ecosystem.validate_manifest(candidate)

        del binary["runtime_identity"]["auth_file"]
        binary["runtime_identity"]["endpoints"][1]["extra"] = "not allowed"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "only supported endpoint options"):
            validate_ecosystem.validate_manifest(candidate)

        del binary["runtime_identity"]["endpoints"][1]["extra"]
        binary["runtime_identity"]["endpoints"].append(
            copy.deepcopy(binary["runtime_identity"]["endpoints"][0])
        )
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "duplicates"):
            validate_ecosystem.validate_manifest(candidate)

        binary["runtime_identity"]["endpoints"].pop()
        binary["runtime_identity"]["url"] = "http://127.0.0.1:18790/health/live?include_build=1"
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "exactly one"):
            validate_ecosystem.validate_manifest(candidate)


if __name__ == "__main__":
    unittest.main()
