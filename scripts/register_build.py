#!/usr/bin/env python3
"""Plan or explicitly adopt one Go build candidate into ecosystem.yaml."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import validate_ecosystem as validator

if os.name == "nt":
    import msvcrt
else:
    import fcntl


SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class AdoptionError(ValueError):
    """Raised when an adoption request cannot be applied safely."""


@contextmanager
def _manifest_lock(manifest_path: Path) -> Iterator[None]:
    lock_id = hashlib.sha256(str(manifest_path.resolve()).encode("utf-8")).hexdigest()
    lock_path = Path(tempfile.gettempdir()) / f"rencrow-register-build-{lock_id}.lock"
    with lock_path.open("a+b") as lock_file:
        if os.name == "nt":
            lock_file.seek(0)
            if lock_file.read(1) == b"":
                lock_file.write(b"\0")
                lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _read_manifest(path: Path) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdoptionError(f"cannot read manifest: {exc}") from exc
    if not isinstance(data, dict):
        raise AdoptionError("manifest root must be an object")
    return data, raw


def _read_candidate(path: Path) -> dict[str, Any]:
    try:
        candidate = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdoptionError(f"cannot read candidate: {exc}") from exc
    if not isinstance(candidate, dict):
        raise AdoptionError("candidate root must be an object")
    return candidate


def _find_binary(
    manifest: dict[str, Any], candidate: dict[str, Any], deployment_instance: str | None = None
) -> tuple[str, dict[str, Any]]:
    component_id = candidate.get("component")
    repository = candidate.get("repository")
    if not isinstance(component_id, str) or not isinstance(repository, str):
        raise AdoptionError("candidate must declare component and repository")
    components = manifest.get("components")
    if not isinstance(components, dict) or component_id not in components:
        raise AdoptionError(f"candidate component is not declared: {component_id}")
    component = components[component_id]
    if not isinstance(component, dict) or component.get("repository") != repository:
        raise AdoptionError("candidate repository does not match declared component")
    deployment = component.get("deployment")
    binaries = deployment.get("go_binaries") if isinstance(deployment, dict) else None
    if not isinstance(binaries, list):
        raise AdoptionError("candidate component has no declared Go binaries")
    matches = [
        binary
        for binary in binaries
        if isinstance(binary, dict)
        and binary.get("module") == candidate.get("module")
        and binary.get("main_package") == candidate.get("main_package")
        and binary.get("deployment_instance") == deployment_instance
    ]
    if len(matches) != 1:
        raise AdoptionError("candidate and optional deployment_instance must match exactly one declared module/main_package")
    return component_id, matches[0]


def _existing_build_ids(
    manifest: dict[str, Any]
) -> dict[str, tuple[tuple[str, str, str, str], dict[str, Any]]]:
    existing: dict[str, tuple[tuple[str, str, str, str], dict[str, Any]]] = {}
    for component_id, component in manifest.get("components", {}).items():
        deployment = component.get("deployment", {}) if isinstance(component, dict) else {}
        binaries = deployment.get("go_binaries", []) if isinstance(deployment, dict) else []
        for binary in binaries if isinstance(binaries, list) else []:
            if not isinstance(binary, dict):
                continue
            adopted = binary.get("adopted_builds", {})
            if not isinstance(adopted, dict):
                continue
            for platform, value in adopted.items():
                candidate = value.get("candidate") if isinstance(value, dict) else None
                build_id = candidate.get("build_id") if isinstance(candidate, dict) else None
                if not isinstance(build_id, str):
                    continue
                key = (component_id, binary.get("main_package", ""), binary.get("deployment_instance", ""), platform)
                if build_id in existing:
                    raise AdoptionError(f"manifest already duplicates build_id: {build_id}")
                existing[build_id] = (key, candidate)
    return existing


def _candidate_target(candidate: dict[str, Any], deployment_instance: str | None) -> tuple[str, str, str, str]:
    return (
        str(candidate.get("component", "")),
        str(candidate.get("main_package", "")),
        deployment_instance or "",
        f"{candidate.get('goos', '')}-{candidate.get('goarch', '')}",
    )


def _prepare_adoption(
    manifest: dict[str, Any],
    candidate: dict[str, Any],
    adopted_at: str,
    acceptance_ref: str,
    deployment_instance: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    candidate_component, binary = _find_binary(manifest, candidate, deployment_instance)
    target_key = _candidate_target(candidate, deployment_instance)
    existing = _existing_build_ids(manifest)
    old = existing.get(candidate.get("build_id"))
    if old is not None:
        if old[0] != target_key:
            raise AdoptionError("build_id is already adopted for a different target")
        if old[1] != candidate:
            raise AdoptionError("same build_id is already adopted with different candidate content")

    source_revision = candidate.get("source_revision")
    if not isinstance(source_revision, str) or not validator.COMMIT_VERSION_PATTERN.fullmatch(
        source_revision
    ):
        raise AdoptionError("candidate source_revision must be a full Git commit SHA")

    current_pin = binary.get("version")
    adopted = binary.get("adopted_builds", {})
    if not isinstance(adopted, dict):
        raise AdoptionError("declared binary adopted_builds must be an object")
    invalidated = sorted(adopted) if current_pin != source_revision else []
    if current_pin != source_revision:
        adopted = {}
        binary["version"] = source_revision
    platform = target_key[3]
    current = adopted.get(platform)
    adoption_record = {
        "candidate": candidate,
        "adopted_at": adopted_at,
        "acceptance_ref": acceptance_ref,
    }
    if isinstance(current, dict):
        previous_candidate = current.get("candidate")
        if isinstance(previous_candidate, dict) and previous_candidate.get("build_id") == candidate.get(
            "build_id"
        ):
            if previous_candidate != candidate:
                raise AdoptionError("same build_id has different candidate content")
            return manifest, {
                "action": "already_adopted",
                "component": candidate_component,
                "main_package": candidate["main_package"],
                **({"deployment_instance": deployment_instance} if deployment_instance else {}),
                "platform": platform,
                "invalidated_platforms": [],
                "adopted_at": current["adopted_at"],
                "acceptance_ref": current["acceptance_ref"],
            }
    adopted[platform] = adoption_record
    binary["adopted_builds"] = adopted
    return manifest, {
        "action": "adopted",
        "component": candidate_component,
        "main_package": candidate["main_package"],
        **({"deployment_instance": deployment_instance} if deployment_instance else {}),
        "platform": platform,
        "source_revision": source_revision,
        "previous_binary_version": current_pin,
        "invalidated_platforms": invalidated,
        "adopted_at": adopted_at,
        "acceptance_ref": acceptance_ref,
    }


def _atomic_write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    original_mode = stat.S_IMODE(path.stat().st_mode)
    encoded = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, delete=False
        ) as temp_file:
            temp_name = temp_file.name
            temp_file.write(encoded)
            temp_file.flush()
            os.fsync(temp_file.fileno())
        os.chmod(temp_name, original_mode)
        os.replace(temp_name, path)
        temp_name = None
        if os.name != "nt":
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        if temp_name is not None:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass


def register_build(
    manifest_path: Path,
    candidate_path: Path,
    expected_catalog_sha256: str,
    adopted_at: str,
    acceptance_ref: str,
    apply: bool,
    deployment_instance: str | None = None,
) -> dict[str, Any]:
    if not SHA256_PATTERN.fullmatch(expected_catalog_sha256):
        raise AdoptionError("expected catalog SHA-256 must be 64 lowercase hex characters")
    validator._validate_utc_timestamp("adopted_at", adopted_at)
    if not isinstance(acceptance_ref, str) or not acceptance_ref.strip():
        raise AdoptionError("acceptance_ref must be non-empty")
    candidate = _read_candidate(candidate_path)
    manifest_path = manifest_path.resolve()

    def plan() -> tuple[dict[str, Any], dict[str, Any], str]:
        manifest, raw = _read_manifest(manifest_path)
        observed_sha = hashlib.sha256(raw).hexdigest()
        if observed_sha != expected_catalog_sha256:
            raise AdoptionError(
                f"catalog compare-and-swap failed: expected {expected_catalog_sha256}, found {observed_sha}"
            )
        validator.validate_manifest(manifest)
        updated, detail = _prepare_adoption(
            json.loads(json.dumps(manifest)), candidate, adopted_at, acceptance_ref, deployment_instance
        )
        validator.validate_manifest(updated)
        return updated, detail, observed_sha

    if apply:
        with _manifest_lock(manifest_path):
            updated, detail, observed_sha = plan()
            if detail["action"] == "already_adopted":
                return {**detail, "mode": "apply", "catalog_sha256": observed_sha}
            _atomic_write_manifest(manifest_path, updated)
            _, written = _read_manifest(manifest_path)
            return {
                **detail,
                "mode": "apply",
                "catalog_sha256": hashlib.sha256(written).hexdigest(),
            }
    _, detail, observed_sha = plan()
    return {
        **detail,
        "mode": "plan",
        "catalog_sha256": observed_sha,
        "writes_performed": False,
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--deployment-instance", help="exact declared instance for split package")
    parser.add_argument("--expected-catalog-sha256", required=True)
    parser.add_argument("--adopted-at", required=True)
    parser.add_argument("--acceptance-ref", required=True)
    parser.add_argument("--apply", action="store_true", help="write the adoption to the manifest")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        result = register_build(
            args.manifest,
            args.candidate,
            args.expected_catalog_sha256,
            args.adopted_at,
            args.acceptance_ref,
            args.apply,
            args.deployment_instance or None,
        )
    except (AdoptionError, validator.ManifestError) as exc:
        print(json.dumps({"status": "rejected", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
