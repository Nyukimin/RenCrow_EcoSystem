from __future__ import annotations

import copy
import http.client
import json
import ssl
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPOSITORY_ROOT / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_runtime_builds
import validate_ecosystem


class FakeIdentityAPI:
    @staticmethod
    def validate_runtime_identity(value: Any) -> tuple[dict[str, Any] | None, str | None]:
        if not isinstance(value, dict):
            return None, "identity is not an object"
        for field in (
            "schema_version",
            "module",
            "main_package",
            "source_revision",
            "source_modified",
            "build_id",
            "built_at",
            "goos",
            "goarch",
            "instance_id",
            "started_at",
        ):
            if field not in value:
                return None, f"missing {field}"
        if value["source_modified"] is not False:
            return None, "source_modified must be false"
        return value, None

    @staticmethod
    def compare_identities(expected: dict[str, Any], live: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        fields = (
            "module",
            "main_package",
            "source_revision",
            "build_id",
            "built_at",
            "goos",
            "goarch",
        )
        differences = {
            field: {"expected": expected.get(field), "live": live.get(field)}
            for field in fields
            if expected.get(field) != live.get(field)
        }
        return ("MISMATCH", {"differences": differences}) if differences else (
            "MATCH",
            {"compared_fields": list(fields)},
        )


class RuntimeBuildCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = validate_ecosystem.load_manifest(REPOSITORY_ROOT / "ecosystem.yaml")
        for component in self.manifest["components"].values():
            for binary in component.get("deployment", {}).get("go_binaries", []):
                identity = binary.get("runtime_identity")
                if not isinstance(identity, dict):
                    continue
                for field in ("auth_file", "auth_env", "ca_file"):
                    identity.pop(field, None)
                for endpoint in identity.get("endpoints", []):
                    for field in ("auth_file", "auth_env", "ca_file"):
                        endpoint.pop(field, None)
        self.component_id = "core"
        self.component = self.manifest["components"][self.component_id]
        self.binary = self.component["deployment"]["go_binaries"][0]
        self.revision = self.binary["version"]
        self.candidate = {
            "schema_version": 1,
            "component": self.component_id,
            "repository": self.component["repository"],
            "module": self.binary["module"],
            "main_package": self.binary["main_package"],
            "identity_package": self.binary["module"] + "/internal/buildidentity",
            "source_revision": self.revision,
            "source_modified": False,
            "build_id": "core-build-1",
            "built_at": "2026-12-01T01:02:03Z",
            "goos": "linux",
            "goarch": "amd64",
            "artifact": {"name": "rencrow", "sha256": "b" * 64, "size": 42},
            "ci": {"run_id": None, "run_attempt": None, "url": None},
        }
        self.binary["adopted_builds"] = {
            "linux-amd64": {
                "candidate": copy.deepcopy(self.candidate),
                "adopted_at": "2026-12-01T02:00:00Z",
                "acceptance_ref": "accepted",
            }
        }
        self.runtime = {
            "schema_version": 1,
            "module": self.binary["module"],
            "main_package": self.binary["main_package"],
            "source_revision": self.revision,
            "source_modified": False,
            "build_id": "core-build-1",
            "built_at": "2026-12-01T01:02:03Z",
            "goos": "linux",
            "goarch": "amd64",
            "instance_id": "instance-1",
            "started_at": "2026-12-01T02:02:00Z",
        }

    def test_checker_manifest_fixture_has_no_host_credential_or_ca_references(self) -> None:
        for component in self.manifest["components"].values():
            for binary in component.get("deployment", {}).get("go_binaries", []):
                identity = binary.get("runtime_identity")
                if not isinstance(identity, dict):
                    continue
                for field in ("auth_file", "auth_env", "ca_file"):
                    self.assertNotIn(field, identity)
                for endpoint in identity.get("endpoints", []):
                    for field in ("auth_file", "auth_env", "ca_file"):
                        self.assertNotIn(field, endpoint)

    def test_match_reports_owner_identity_and_http_status(self) -> None:
        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            self.component_id,
            fetcher=lambda url, options: (200, {"build": self.runtime}, None),
            main_package_filter=self.binary["main_package"],
        )
        self.assertEqual(result[0]["status"], "MATCH")
        instance = result[0]["instances"][0]
        self.assertEqual(instance["identity_status"], "MATCH")
        self.assertEqual(instance["http_status"], 200)
        self.assertEqual(instance["health_status"], "HTTP_OK")
        self.assertEqual(instance["instance_id"], "instance-1")
        self.assertEqual(instance["expected_build_id"], "core-build-1")
        self.assertEqual(instance["expected_source_revision"], self.revision)
        self.assertEqual(instance["adopted_at"], "2026-12-01T02:00:00Z")
        self.assertEqual(instance["live_started_at"], "2026-12-01T02:02:00Z")

    def test_http_error_body_can_prove_identity_without_claiming_health(self) -> None:
        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            self.component_id,
            fetcher=lambda url, options: (503, {"build": self.runtime}, None),
            main_package_filter=self.binary["main_package"],
        )
        instance = result[0]["instances"][0]
        self.assertEqual(instance["http_status"], 503)
        self.assertEqual(instance["health_status"], "HTTP_ERROR")
        self.assertEqual(instance["identity_status"], "MATCH")

    def test_multiple_instances_aggregate_mismatch_before_unknown_before_match(self) -> None:
        board = self.manifest["components"]["board"]
        binary = next(
            item for item in board["deployment"]["go_binaries"]
            if item["main_package"] == "github.com/Nyukimin/RenCrow_BOARD"
        )
        # Test the original shared-build, multiple-endpoint contract independently
        # of whether the production catalog now has separate explicit pins.
        binary = copy.deepcopy(binary)
        binary.pop("deployment_instance", None)
        binary.pop("observed_path", None)
        binary.pop("installed_path", None)
        binary["runtime_identity"] = {
            "kind": "http_json", "urls": [
                "http://127.0.0.1:19303/health",
                "http://127.0.0.1:19304/health",
            ], "build_path": "build",
        }
        binaries = board["deployment"]["go_binaries"]
        index = next(i for i, item in enumerate(binaries) if item["main_package"] == binary["main_package"])
        binaries[:] = [item for item in binaries if item["main_package"] != binary["main_package"]]
        binaries.insert(index, binary)
        candidate = copy.deepcopy(self.candidate)
        candidate.update(
            component="board",
            repository=board["repository"],
            module=binary["module"],
            main_package=binary["main_package"],
            identity_package=binary["module"] + "/internal/buildidentity",
            source_revision=binary["version"],
            build_id="board-build-1",
        )
        binary["adopted_builds"] = {
            "linux-amd64": {
                "candidate": candidate,
                "adopted_at": "2026-12-01T02:00:00Z",
                "acceptance_ref": "accepted",
            }
        }
        runtime = copy.deepcopy(self.runtime)
        runtime.update(
            module=binary["module"],
            main_package=binary["main_package"],
            source_revision=binary["version"],
            build_id="different-build",
        )
        urls = binary["runtime_identity"]["urls"]

        def fetch(url: str, options: check_runtime_builds.RequestOptions) -> tuple[int, dict[str, Any], None]:
            if url == urls[0]:
                return 200, {"build": runtime}, None
            return 503, {"build": {**runtime, "build_id": "board-build-1"}}, None

        results = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            "board",
            fetcher=fetch,
            main_package_filter="github.com/Nyukimin/RenCrow_BOARD",
        )
        result = next(
            item for item in results
            if item["main_package"] == "github.com/Nyukimin/RenCrow_BOARD"
        )
        self.assertEqual(len(result["instances"]), 2)
        self.assertEqual(result["instances"][0]["identity_status"], "MISMATCH")
        self.assertEqual(result["instances"][1]["identity_status"], "MATCH")
        self.assertEqual(result["status"], "MISMATCH")

    def test_missing_adoption_and_unreachable_endpoint_are_unknown(self) -> None:
        del self.binary["adopted_builds"]
        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            self.component_id,
            fetcher=lambda url, options: (None, None, "request failed: TimeoutError"),
            main_package_filter=self.binary["main_package"],
        )[0]
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["instances"][0]["identity_status"], "UNKNOWN")

    def test_live_identity_is_reported_before_any_candidate_is_adopted(self) -> None:
        del self.binary["adopted_builds"]
        calls: list[str] = []

        def fetch(url: str, options: check_runtime_builds.RequestOptions) -> tuple[int, dict[str, Any], None]:
            calls.append(url)
            return 200, {"build": self.runtime}, None

        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            self.component_id,
            fetcher=fetch,
            main_package_filter=self.binary["main_package"],
        )[0]
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["instances"][0]["identity_status"], "UNKNOWN")
        self.assertEqual(result["instances"][0]["build_id"], "core-build-1")
        self.assertEqual(result["instances"][0]["source_revision"], self.revision)
        self.assertEqual(result["instances"][0]["http_status"], 200)
        self.assertEqual(result["instances"][0]["health_status"], "HTTP_OK")

    def test_dirty_live_identity_remains_unknown_but_reports_observed_source_and_build(self) -> None:
        dirty_runtime = {**self.runtime, "source_modified": True}
        del self.binary["adopted_builds"]
        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            self.component_id,
            fetcher=lambda url, options: (200, {"build": dirty_runtime}, None),
            main_package_filter=self.binary["main_package"],
        )[0]
        instance = result["instances"][0]
        self.assertEqual(instance["identity_status"], "UNKNOWN")
        self.assertEqual(instance["source_revision"], self.revision)
        self.assertEqual(instance["build_id"], "core-build-1")
        self.assertTrue(instance["source_modified"])

    def test_legacy_without_endpoint_is_unknown_and_not_queried(self) -> None:
        del self.binary["runtime_identity"]
        calls: list[str] = []
        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            self.component_id,
            fetcher=lambda url, options: calls.append(url) or (200, {}, None),
            main_package_filter=self.binary["main_package"],
        )[0]
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(calls, [])

    def test_planned_component_without_runtime_is_not_applicable(self) -> None:
        planned = {
            "version": "planned",
            "runtime": {"primary": {"status": "planned"}},
        }
        self.assertTrue(check_runtime_builds._planned_without_runtime(planned))

    def test_aggregate_priority_is_mismatch_then_unknown_then_match(self) -> None:
        self.assertEqual(check_runtime_builds.aggregate_status(["MATCH", "UNKNOWN"]), "UNKNOWN")
        self.assertEqual(
            check_runtime_builds.aggregate_status(["MATCH", "UNKNOWN", "MISMATCH"]),
            "MISMATCH",
        )

    def test_core_match_with_cli_tools_yields_component_match_and_one_get(self) -> None:
        core = self.manifest["components"]["core"]
        core["deployment"]["go_binaries"] = [
            item for item in core["deployment"]["go_binaries"]
            if item["main_package"] != "github.com/Nyukimin/RenCrow_CORE/cmd/rencrow-board-studio"
        ]
        calls: list[str] = []

        def fetch(url: str, options: check_runtime_builds.RequestOptions) -> tuple[int, dict[str, Any], None]:
            calls.append(url)
            return 200, {"build": self.runtime}, None

        results = check_runtime_builds.check_manifest(
            self.manifest, FakeIdentityAPI, "core", fetcher=fetch
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual([item["status"] for item in results], ["MATCH", "N/A", "N/A"])
        self.assertTrue(all(item["component_status"] == "MATCH" for item in results))
        self.assertTrue(all(item["observation_scope"] == "cli_artifact" for item in results[1:]))

    def test_main_package_filter_is_exact_and_must_be_declared(self) -> None:
        calls: list[str] = []
        results = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            "core",
            fetcher=lambda url, options: calls.append(url) or (200, {"build": self.runtime}, None),
            main_package_filter=self.binary["main_package"],
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(len(calls), 1)
        with self.assertRaisesRegex(validate_ecosystem.ManifestError, "exactly one declared"):
            check_runtime_builds.check_manifest(
                self.manifest,
                FakeIdentityAPI,
                "core",
                main_package_filter="github.com/unknown/package",
            )

    def test_source_only_scope_is_na_without_claiming_process_absence(self) -> None:
        result = check_runtime_builds.check_manifest(
            self.manifest, FakeIdentityAPI, "switch_core"
        )[0]
        self.assertEqual(result["status"], "N/A")
        self.assertEqual(result["observation_scope"], "source_only")
        self.assertIn("process absence is not established", result["detail"]["reason"])

    def test_unknown_exit_code_is_distinct_from_mismatch(self) -> None:
        self.assertEqual(check_runtime_builds.status_exit_code("MATCH"), 0)
        self.assertEqual(check_runtime_builds.status_exit_code("N/A"), 0)
        self.assertEqual(check_runtime_builds.status_exit_code("MISMATCH"), 1)
        self.assertEqual(check_runtime_builds.status_exit_code("UNKNOWN"), 2)

    def test_auth_file_is_read_for_bearer_request_but_never_emitted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            token_path = Path(directory) / "owner.token"
            token_path.write_text("catalog-smoke-secret\n", encoding="utf-8")
            token_path.chmod(0o600)
            self.binary["runtime_identity"]["auth_file"] = str(token_path)
            seen: list[check_runtime_builds.RequestOptions] = []

            def unauthorized(url: str, options: check_runtime_builds.RequestOptions) -> tuple[int, dict[str, Any], None]:
                seen.append(options)
                return 401, {"error": "catalog-smoke-secret"}, None

            results = check_runtime_builds.check_manifest(
                self.manifest,
                FakeIdentityAPI,
                "core",
                fetcher=unauthorized,
                main_package_filter=self.binary["main_package"],
            )
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0].authorization, "Bearer catalog-smoke-secret")
        output = json.dumps(results)
        self.assertNotIn("catalog-smoke-secret", output)
        self.assertEqual(results[0]["instances"][0]["health_status"], "HTTP_ERROR")
        self.assertEqual(results[0]["status"], "UNKNOWN")

    def test_all_endpoint_authorizations_are_redacted_longest_first_in_one_pass(self) -> None:
        short_name = "REN_CATALOG_SHORT_TOKEN"
        long_name = "REN_CATALOG_LONG_TOKEN"
        short_token = "synthetic-prefix"
        long_token = "synthetic-prefix-long"
        first_url = "http://127.0.0.1:18793/health/live?include_build=1"
        second_url = "http://127.0.0.1:18794/health/live?include_build=1"
        self.binary["runtime_identity"] = {
            "kind": "http_json",
            "build_path": "build",
            "endpoints": [
                {"url": first_url, "auth_env": short_name},
                {"url": second_url, "auth_env": long_name},
            ],
        }
        self.runtime["build_id"] = f"{long_token} then {short_token}"

        with mock.patch.dict(
            check_runtime_builds.os.environ,
            {short_name: short_token, long_name: long_token},
        ):
            results = check_runtime_builds.check_manifest(
                self.manifest,
                FakeIdentityAPI,
                "core",
                fetcher=lambda url, options: (200, {"build": self.runtime}, None),
                main_package_filter=self.binary["main_package"],
            )

        output = json.dumps(results)
        self.assertNotIn(short_token, output)
        self.assertNotIn(long_token, output)
        self.assertNotIn("Bearer " + short_token, output)
        self.assertNotIn("Bearer " + long_token, output)
        self.assertNotIn("[REDACTED]-long", output)
        self.assertEqual(results[0]["status"], "MISMATCH")
        for instance in results[0]["instances"]:
            self.assertEqual(
                instance["detail"]["differences"]["build_id"]["live"],
                "[REDACTED] then [REDACTED]",
            )

    def test_missing_auth_file_is_unknown_without_network_fetch(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.binary["runtime_identity"]["auth_file"] = str(Path(directory.name) / "missing.token")
        calls: list[str] = []
        result = check_runtime_builds.check_manifest(
            self.manifest,
            FakeIdentityAPI,
            "core",
            fetcher=lambda url, options: calls.append(url) or (200, {"build": self.runtime}, None),
            main_package_filter=self.binary["main_package"],
        )[0]
        self.assertEqual(calls, [])
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["instances"][0]["health_status"], "UNOBSERVED")

    def test_http_fetch_uses_host_sni_auth_timeout_and_parses_503(self) -> None:
        class Response:
            status = 503

            def read(self, limit: int) -> bytes:
                self.limit = limit
                return json.dumps({"build": self.runtime}).encode("utf-8")

            def __init__(self, runtime: dict[str, Any]) -> None:
                self.runtime = runtime

        class Connection:
            def __init__(self) -> None:
                self.requests: list[tuple[str, str, dict[str, str]]] = []
                self.closed = False

            def request(self, method: str, target: str, headers: dict[str, str]) -> None:
                self.requests.append((method, target, headers))

            def getresponse(self) -> Response:
                return Response(self_runtime)

            def close(self) -> None:
                self.closed = True

        class TLSContext:
            def __init__(self) -> None:
                self.server_hostname: str | None = None

            def wrap_socket(self, raw: object, *, server_hostname: str) -> object:
                self.server_hostname = server_hostname
                return object()

        self_runtime = self.runtime
        connection = Connection()
        tls_context = TLSContext()
        raw_socket = object()
        options = check_runtime_builds.RequestOptions(
            authorization="Bearer test-only-token",
            request_host="owner.example:8443",
            ssl_context=tls_context,  # type: ignore[arg-type]
        )
        with mock.patch.object(
            check_runtime_builds.http.client, "HTTPConnection", return_value=connection
        ) as connection_factory, mock.patch.object(
            check_runtime_builds.socket, "create_connection", return_value=raw_socket
        ) as socket_factory:
            status, document, error = check_runtime_builds._fetch_json(
                "https://127.0.0.1:8443/health/live?include_build=1", options
            )
        self.assertEqual(status, 503)
        self.assertEqual(document, {"build": self.runtime})
        self.assertIsNone(error)
        self.assertEqual(tls_context.server_hostname, "owner.example")
        self.assertEqual(connection.requests[0][0:2], ("GET", "/health/live?include_build=1"))
        self.assertEqual(connection.requests[0][2]["Host"], "owner.example:8443")
        self.assertEqual(connection.requests[0][2]["Authorization"], "Bearer test-only-token")
        self.assertEqual(socket_factory.call_args.kwargs["timeout"], 3.0)
        self.assertEqual(connection_factory.call_args.kwargs["timeout"], 3.0)
        self.assertTrue(connection.closed)

    def test_custom_ca_is_added_to_default_verifying_tls_context(self) -> None:
        class TLSContext:
            verify_mode = ssl.CERT_REQUIRED
            check_hostname = True

            def __init__(self) -> None:
                self.loaded_cas: list[str] = []

            def load_verify_locations(self, *, cafile: str) -> None:
                self.loaded_cas.append(cafile)

        context = TLSContext()
        ca_path = str(REPOSITORY_ROOT / "fixture-ca.pem")
        with mock.patch.object(
            check_runtime_builds.ssl, "create_default_context", return_value=context
        ) as create_context:
            options, error = check_runtime_builds._prepare_request_options(
                "https://owner.example.test/health/live?include_build=1",
                {"ca_file": ca_path},
            )

        self.assertIsNone(error)
        self.assertIsNotNone(options)
        self.assertIs(options.ssl_context, context)
        create_context.assert_called_once_with()
        self.assertEqual(context.loaded_cas, [ca_path])
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_http_redirect_is_refused_after_one_request(self) -> None:
        class Response:
            status = 302

            def read(self, limit: int) -> bytes:
                raise AssertionError("redirect body must not be read")

        class Connection:
            def __init__(self) -> None:
                self.request_count = 0

            def request(self, method: str, target: str, headers: dict[str, str]) -> None:
                self.request_count += 1

            def getresponse(self) -> Response:
                return Response()

            def close(self) -> None:
                pass

        connection = Connection()
        with mock.patch.object(check_runtime_builds.http.client, "HTTPConnection", return_value=connection):
            status, document, error = check_runtime_builds._fetch_json(
                "http://127.0.0.1:18790/health/live?include_build=1"
            )
        self.assertEqual(status, 302)
        self.assertIsNone(document)
        self.assertEqual(error, "redirect refused")
        self.assertEqual(connection.request_count, 1)

    def test_endpoint_tuples_keep_auth_and_host_per_instance_and_aggregate_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first_path = Path(directory) / "first.token"
            second_path = Path(directory) / "second.token"
            first_path.write_text("first-test-token\n", encoding="utf-8")
            second_path.write_text("second-test-token\n", encoding="utf-8")
            first_path.chmod(0o600)
            second_path.chmod(0o600)
            first_url = "https://192.0.2.10:18793/health/live?include_build=1"
            second_url = "http://127.0.0.1:18794/health/live?include_build=1"
            self.binary["runtime_identity"] = {
                "kind": "http_json",
                "build_path": "build",
                "endpoints": [
                    {
                        "url": first_url,
                        "auth_file": str(first_path),
                        "request_host": "first.example.test",
                    },
                    {
                        "url": second_url,
                        "auth_file": str(second_path),
                        "request_host": "second.example.test",
                    },
                ],
            }
            seen: list[tuple[str, str | None, str | None]] = []

            def fetch(url: str, options: check_runtime_builds.RequestOptions) -> tuple[int, dict[str, Any], None]:
                seen.append((url, options.authorization, options.request_host))
                live = self.runtime
                if url == first_url:
                    live = {**self.runtime, "build_id": "different-build"}
                return 200, {"build": live}, None

            result = check_runtime_builds.check_manifest(
                self.manifest,
                FakeIdentityAPI,
                "core",
                fetcher=fetch,
                main_package_filter=self.binary["main_package"],
            )[0]

        self.assertEqual(
            seen,
            [
                (first_url, "Bearer first-test-token", "first.example.test"),
                (second_url, "Bearer second-test-token", "second.example.test"),
            ],
        )
        self.assertEqual(
            [instance["identity_status"] for instance in result["instances"]],
            ["MISMATCH", "MATCH"],
        )
        self.assertEqual(result["status"], "MISMATCH")

    def test_endpoint_auth_unavailable_is_unknown_and_secrets_are_redacted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            token_path = Path(directory) / "second.token"
            token_path.write_text("endpoint-two-test-secret\n", encoding="utf-8")
            token_path.chmod(0o600)
            missing_url = "http://127.0.0.1:18793/health/live?include_build=1"
            second_url = "http://127.0.0.1:18794/health/live?include_build=1"
            self.binary["runtime_identity"] = {
                "kind": "http_json",
                "build_path": "build",
                "endpoints": [
                    {
                        "url": missing_url,
                        "auth_file": str(Path(directory) / "missing.token"),
                    },
                    {"url": second_url, "auth_file": str(token_path)},
                ],
            }
            calls: list[str] = []

            def fetch(url: str, options: check_runtime_builds.RequestOptions) -> tuple[None, None, str]:
                calls.append(url)
                return None, None, f"request failed with {options.authorization}"

            result = check_runtime_builds.check_manifest(
                self.manifest,
                FakeIdentityAPI,
                "core",
                fetcher=fetch,
                main_package_filter=self.binary["main_package"],
            )[0]

        self.assertEqual(calls, [second_url])
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(
            [instance["identity_status"] for instance in result["instances"]],
            ["UNKNOWN", "UNKNOWN"],
        )
        self.assertEqual(result["instances"][0]["health_status"], "UNOBSERVED")
        self.assertNotIn("endpoint-two-test-secret", json.dumps(result))
        self.assertNotIn("Bearer endpoint-two-test-secret", json.dumps(result))

    def test_fetcher_never_sends_auth_over_remote_http(self) -> None:
        authorization = "Bearer fetcher-test-secret"
        options = check_runtime_builds.RequestOptions(authorization=authorization)
        with mock.patch.object(check_runtime_builds.http.client, "HTTPConnection") as connection_factory:
            status, document, error = check_runtime_builds._fetch_json(
                "http://api.example.test:18790/health/live?include_build=1", options
            )
        self.assertIsNone(status)
        self.assertIsNone(document)
        self.assertEqual(error, "authenticated request requires HTTPS or HTTP loopback")
        connection_factory.assert_not_called()

    def test_fetcher_accepts_auth_over_loopback_http(self) -> None:
        class Response:
            status = 200

            def read(self, limit: int) -> bytes:
                self.limit = limit
                return b"{}"

        class Connection:
            def __init__(self) -> None:
                self.headers: dict[str, str] = {}

            def request(self, method: str, target: str, headers: dict[str, str]) -> None:
                self.headers = headers

            def getresponse(self) -> Response:
                return Response()

            def close(self) -> None:
                pass

        connection = Connection()
        with mock.patch.object(
            check_runtime_builds.http.client, "HTTPConnection", return_value=connection
        ):
            status, document, error = check_runtime_builds._fetch_json(
                "http://127.0.0.1:18790/health/live?include_build=1",
                check_runtime_builds.RequestOptions(authorization="Bearer loopback-test-token"),
            )
        self.assertEqual(status, 200)
        self.assertEqual(document, {})
        self.assertIsNone(error)
        self.assertEqual(connection.headers["Authorization"], "Bearer loopback-test-token")


if __name__ == "__main__":
    unittest.main()
