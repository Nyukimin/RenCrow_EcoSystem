#!/usr/bin/env python3
"""Compare explicitly declared resident builds with adopted candidates."""

from __future__ import annotations

import argparse
import http.client
import importlib.util
import json
import os
import re
import socket
import ssl
import stat
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urlsplit

import validate_ecosystem as validator


REQUEST_TIMEOUT_SECONDS = 3.0
MAX_RESPONSE_BYTES = 64 * 1024


@dataclass(frozen=True)
class RequestOptions:
    authorization: str | None = field(default=None, repr=False)
    request_host: str | None = None
    ssl_context: ssl.SSLContext | None = field(default=None, repr=False)


FetchResult = tuple[int | None, dict[str, Any] | None, str | None]
Fetcher = Callable[[str, RequestOptions], FetchResult]


def load_identity_api(workspace: Path) -> Any:
    """Load the shared public API from the declared RenCrow_Tools checkout."""
    package = workspace / "tools" / "observability" / "build_identity"
    init_path = package / "__init__.py"
    if not init_path.is_file():
        raise ValueError(f"shared build identity API is missing: {init_path}")
    module_name = "_rencrow_build_identity_catalog_api"
    spec = importlib.util.spec_from_file_location(
        module_name, init_path, submodule_search_locations=[str(package)]
    )
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load shared build identity API: {init_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    for name in (
        "validate_runtime_identity",
        "validate_build_metadata",
        "compare_identities",
        "load_json",
    ):
        if not callable(getattr(module, name, None)):
            raise ValueError(f"shared build identity API is missing {name}")
    return module


def _resolve_source_ref(value: str) -> Path:
    if value.startswith("%h/"):
        return Path.home() / value[3:]
    return Path(value)


def _read_token_file(path: Path) -> str:
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 256:
        raise ValueError("invalid token file")
    if os.name != "nt" and info.st_mode & 0o077:
        raise ValueError("token file permissions are not private")
    with path.open("rb") as stream:
        raw = stream.read(257)
    if len(raw) > 256:
        raise ValueError("invalid token file")
    return _validate_token(raw.decode("utf-8").strip())


def _validate_token(value: str) -> str:
    if not value or len(value) > 4096 or not value.isascii() or any(
        ord(character) < 33 or ord(character) > 126 for character in value
    ):
        raise ValueError("invalid token")
    return value


def _prepare_request_options(
    url: str, declaration: dict[str, Any]
) -> tuple[RequestOptions | None, str | None]:
    if (
        ("auth_file" in declaration or "auth_env" in declaration)
        and not validator.runtime_endpoint_allows_authentication(url)
    ):
        return None, "authentication requires HTTPS or HTTP loopback"
    try:
        token: str | None = None
        if "auth_file" in declaration:
            token = _read_token_file(_resolve_source_ref(declaration["auth_file"]))
        elif "auth_env" in declaration:
            token = _validate_token(os.environ.get(declaration["auth_env"], ""))
        context = None
        if "ca_file" in declaration:
            ca_path = _resolve_source_ref(declaration["ca_file"])
            context = ssl.create_default_context()
            context.load_verify_locations(cafile=str(ca_path))
        return RequestOptions(
            authorization=f"Bearer {token}" if token is not None else None,
            request_host=declaration.get("request_host"),
            ssl_context=context,
        ), None
    except (OSError, UnicodeError, ValueError, ssl.SSLError):
        return None, "credential or TLS source is unavailable or invalid"


def _request_host_parts(value: str) -> tuple[str, int | None]:
    parsed = urlsplit("//" + value)
    return parsed.hostname or "", parsed.port


def _request_target(parsed: Any) -> str:
    target = parsed.path or "/"
    return target + ("?" + parsed.query if parsed.query else "")


def _open_connection(parsed: Any, options: RequestOptions) -> http.client.HTTPConnection:
    host = parsed.hostname
    if host is None:
        raise ValueError("runtime endpoint has no host")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    connection = http.client.HTTPConnection(host, port, timeout=REQUEST_TIMEOUT_SECONDS)
    if parsed.scheme == "https":
        context = options.ssl_context or ssl.create_default_context()
        raw_socket = socket.create_connection((host, port), timeout=REQUEST_TIMEOUT_SECONDS)
        sni_host = _request_host_parts(options.request_host)[0] if options.request_host else host
        try:
            connection.sock = context.wrap_socket(raw_socket, server_hostname=sni_host)
        except Exception:
            raw_socket.close()
            connection.close()
            raise
    return connection


def _fetch_json(url: str, options: RequestOptions | None = None) -> FetchResult:
    options = options or RequestOptions()
    if options.authorization and not validator.runtime_endpoint_allows_authentication(url):
        return None, None, "authenticated request requires HTTPS or HTTP loopback"
    connection: http.client.HTTPConnection | None = None
    http_status: int | None = None
    try:
        parsed = urlsplit(url)
        connection = _open_connection(parsed, options)
        headers = {"Accept": "application/json"}
        headers["Host"] = options.request_host or parsed.netloc
        if options.authorization:
            headers["Authorization"] = options.authorization
        connection.request("GET", _request_target(parsed), headers=headers)
        response = connection.getresponse()
        http_status = response.status
        if 300 <= http_status < 400:
            return http_status, None, "redirect refused"
        body = response.read(MAX_RESPONSE_BYTES + 1)
    except (http.client.HTTPException, OSError, TimeoutError, ValueError, ssl.SSLError) as exc:
        return http_status, None, f"request failed: {exc.__class__.__name__}"
    finally:
        if connection is not None:
            connection.close()
    if len(body) > MAX_RESPONSE_BYTES:
        return http_status, None, "response exceeds 64 KiB limit"
    try:
        document = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return http_status, None, "response is not valid UTF-8 JSON"
    if not isinstance(document, dict):
        return http_status, None, "response JSON root is not an object"
    return http_status, document, None


def _dotted_value(document: dict[str, Any], path: str) -> Any:
    value: Any = document
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _planned_without_runtime(component: dict[str, Any]) -> bool:
    runtime = component.get("runtime")
    primary = runtime.get("primary") if isinstance(runtime, dict) else None
    deployment = component.get("deployment")
    if not isinstance(primary, dict) or primary.get("status") != "planned":
        return False
    if component.get("version") != "planned":
        return False
    return not isinstance(deployment, dict) or not (
        deployment.get("go_binaries") or deployment.get("user_systemd")
    )


def aggregate_status(statuses: list[str]) -> str:
    for status in ("MISMATCH", "UNKNOWN", "MATCH"):
        if status in statuses:
            return status
    return "N/A"


def status_exit_code(status: str) -> int:
    return {"MATCH": 0, "N/A": 0, "MISMATCH": 1, "UNKNOWN": 2}.get(status, 2)


def _expected_builds(binary: dict[str, Any]) -> dict[str, dict[str, str]]:
    adopted = binary.get("adopted_builds", {})
    result: dict[str, dict[str, str]] = {}
    if not isinstance(adopted, dict):
        return result
    for platform, value in adopted.items():
        candidate = value.get("candidate") if isinstance(value, dict) else None
        if isinstance(candidate, dict):
            result[platform] = {
                "build_id": candidate["build_id"],
                "source_revision": candidate["source_revision"],
                "adopted_at": value["adopted_at"],
            }
    return result


def _redact_value(value: Any, authorizations: Iterable[str] | str | None) -> Any:
    if isinstance(authorizations, str):
        authorization_values = [authorizations]
    else:
        authorization_values = list(authorizations or [])
    secrets = {
        secret
        for authorization in authorization_values
        for secret in (authorization, authorization.removeprefix("Bearer "))
        if secret
    }
    if not secrets:
        return value
    pattern = re.compile(
        "|".join(re.escape(secret) for secret in sorted(secrets, key=len, reverse=True))
    )

    def redact(item: Any) -> Any:
        if isinstance(item, dict):
            return {key: redact(child) for key, child in item.items()}
        if isinstance(item, list):
            return [redact(child) for child in item]
        if isinstance(item, str):
            return pattern.sub("[REDACTED]", item)
        return item

    return redact(value)


def _instance_result(
    url: str,
    declaration: dict[str, Any],
    binary: dict[str, Any],
    identity_api: Any,
    request_options: RequestOptions,
    fetcher: Fetcher,
) -> dict[str, Any]:
    http_status, document, fetch_error = fetcher(url, request_options)
    result: dict[str, Any] = {
        "url": url,
        "http_status": http_status,
        "health_status": (
            "HTTP_OK"
            if http_status is not None and 200 <= http_status < 300
            else "HTTP_ERROR" if http_status is not None else "UNREACHABLE"
        ),
        "identity_status": "UNKNOWN",
    }
    if fetch_error:
        result["detail"] = {"reason": fetch_error}
        return result
    assert document is not None
    live_raw = _dotted_value(document, declaration["build_path"])
    if isinstance(live_raw, dict):
        display_fields = {
            "module": "module",
            "main_package": "main_package",
            "source_revision": "source_revision",
            "source_modified": "source_modified",
            "build_id": "build_id",
            "built_at": "built_at",
            "goos": "goos",
            "goarch": "goarch",
            "instance_id": "instance_id",
            "started_at": "live_started_at",
        }
        for source, target in display_fields.items():
            if source in live_raw and isinstance(live_raw[source], (str, bool, int)):
                result[target] = live_raw[source]
        if isinstance(live_raw.get("goos"), str) and isinstance(live_raw.get("goarch"), str):
            platform = f"{live_raw['goos']}-{live_raw['goarch']}"
            adoption = binary.get("adopted_builds", {}).get(platform, {})
            candidate = adoption.get("candidate") if isinstance(adoption, dict) else None
            if isinstance(candidate, dict):
                result.update(
                    expected_build_id=candidate["build_id"],
                    expected_source_revision=candidate["source_revision"],
                    adopted_at=adoption["adopted_at"],
                )
    live_identity, live_error = identity_api.validate_runtime_identity(live_raw)
    if live_error:
        result["detail"] = {"reason": "live: " + live_error}
        return result
    assert live_identity is not None
    platform = f"{live_identity['goos']}-{live_identity['goarch']}"
    result["platform"] = platform
    adoption = binary.get("adopted_builds", {}).get(platform, {})
    candidate = adoption.get("candidate") if isinstance(adoption, dict) else None
    if not isinstance(candidate, dict):
        result["detail"] = {"reason": f"no adopted candidate for runtime platform {platform}"}
        return result
    status, detail = identity_api.compare_identities(candidate, live_identity)
    result["identity_status"] = status
    result["detail"] = detail
    return result


def _component_n_a(component_id: str, component: dict[str, Any]) -> dict[str, Any] | None:
    if component.get("runtime_identity") == {"kind": "source_only"}:
        return {
            "status": "N/A",
            "observation_scope": "source_only",
            "detail": {
                "reason": "standard resident runtime is out of scope; process absence is not established"
            },
        }
    if _planned_without_runtime(component):
        return {
            "status": "N/A",
            "observation_scope": "planned_runtime",
            "detail": {"reason": "planned runtime has no declared resident target"},
        }
    return None


def check_manifest(
    manifest: dict[str, Any],
    identity_api: Any,
    component_filter: str | None = None,
    fetcher: Fetcher = _fetch_json,
    main_package_filter: str | None = None,
    deployment_instance_filter: str | None = None,
) -> list[dict[str, Any]]:
    validator.validate_manifest(manifest)
    components = manifest["components"]
    if component_filter is not None and component_filter not in components:
        raise validator.ManifestError(f"unknown component: {component_filter}")
    if deployment_instance_filter is not None and (component_filter is None or main_package_filter is None):
        raise validator.ManifestError("--deployment-instance requires --component and --main-package")
    if main_package_filter is not None:
        matches = []
        for component_id, component in components.items():
            if component_filter is not None and component_id != component_filter:
                continue
            deployment = component.get("deployment")
            binaries = deployment.get("go_binaries", []) if isinstance(deployment, dict) else []
            matches.extend(
                (component_id, binary)
                for binary in binaries
                if binary.get("main_package") == main_package_filter
                and (deployment_instance_filter is None or binary.get("deployment_instance") == deployment_instance_filter)
            )
        if len(matches) != 1:
            raise validator.ManifestError(
                "--main-package and optional --deployment-instance must match exactly one declared binary in the selected scope"
            )
        component_filter = matches[0][0]
    selected = (
        [(component_filter, components[component_filter])]
        if component_filter is not None
        else list(components.items())
    )
    results: list[dict[str, Any]] = []
    for component_id, component in selected:
        first_result = len(results)
        deployment = component.get("deployment")
        binaries = deployment.get("go_binaries", []) if isinstance(deployment, dict) else []
        targets = [
            binary for binary in binaries
            if isinstance(binary, dict)
            and (main_package_filter is None or binary["main_package"] == main_package_filter)
            and (deployment_instance_filter is None or binary.get("deployment_instance") == deployment_instance_filter)
        ]
        if not targets:
            not_applicable = _component_n_a(component_id, component)
            if not_applicable is None:
                row = {
                    "component": component_id,
                    "status": "UNKNOWN",
                    "observation_scope": "resident_runtime_unclassified",
                    "instances": [],
                    "detail": {
                        "reason": "standard resident runtime is undeclared; process presence is unknown"
                    },
                }
            else:
                row = {
                    "component": component_id,
                    **not_applicable,
                    "instances": [],
                }
            row["component_status"] = row["status"]
            results.append(row)
            continue
        for binary in targets:
            identity = binary.get("runtime_identity")
            row: dict[str, Any] = {
                "component": component_id,
                "repository": component["repository"],
                "module": binary["module"],
                "main_package": binary["main_package"],
                "expected_builds": _expected_builds(binary),
                "instances": [],
            }
            if "deployment_instance" in binary:
                row["deployment_instance"] = binary["deployment_instance"]
            if isinstance(identity, dict) and identity.get("kind") == "cli":
                row.update(
                    status="N/A",
                    observation_scope="cli_artifact",
                    detail={
                        "reason": "CLI is outside resident comparison; --build-info describes the CLI artifact itself only"
                    },
                )
            elif not isinstance(identity, dict):
                row.update(
                    status="UNKNOWN",
                    observation_scope="resident_runtime",
                    detail={"reason": "resident runtime identity endpoint is undeclared"},
                )
            else:
                row["observation_scope"] = "resident_runtime"
                authorizations: list[str] = []
                for endpoint in validator.runtime_identity_endpoints(identity):
                    url = endpoint["url"]
                    options, options_error = _prepare_request_options(url, endpoint)
                    if options_error:
                        instance = {
                            "url": url,
                            "http_status": None,
                            "health_status": "UNOBSERVED",
                            "identity_status": "UNKNOWN",
                            "detail": {"reason": options_error},
                        }
                    else:
                        assert options is not None
                        instance = _instance_result(
                            url, identity, binary, identity_api, options, fetcher
                        )
                        if options.authorization:
                            authorizations.append(options.authorization)
                    row["instances"].append(instance)
                row["status"] = aggregate_status(
                    [item["identity_status"] for item in row["instances"]]
                )
                row = _redact_value(row, authorizations)
            results.append(row)
        component_status = aggregate_status([row["status"] for row in results[first_result:]])
        for row in results[first_result:]:
            row["component_status"] = component_status
    return results


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--component", help="check one declared component")
    parser.add_argument("--main-package", help="check one exact declared Go main import path")
    parser.add_argument("--deployment-instance", help="exact deployment instance within component and main package")
    parser.add_argument(
        "--workspace",
        required=True,
        type=Path,
        help="RenCrow_Tools repository containing tools/observability/build_identity",
    )
    parser.add_argument("--json", action="store_true", help="write one JSON result document")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        identity_api = load_identity_api(args.workspace.resolve())
        manifest = validator.load_manifest(args.manifest)
        results = check_manifest(
            manifest,
            identity_api,
            args.component,
            main_package_filter=args.main_package,
            deployment_instance_filter=args.deployment_instance,
        )
    except (OSError, ValueError, validator.ManifestError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    overall = aggregate_status([result["status"] for result in results])
    report = {
        "schema_version": 1,
        "observation_scope": "manifest-declared runtime identities; no process discovery",
        "status": overall,
        "results": results,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        for result in results:
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        print(f"status={overall}")
    return status_exit_code(overall)


if __name__ == "__main__":
    raise SystemExit(main())
