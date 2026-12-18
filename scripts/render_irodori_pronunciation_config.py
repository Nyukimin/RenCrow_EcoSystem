#!/usr/bin/env python3
"""Create an isolated CORE config candidate for EcoSystem's Irodori placement."""

import argparse
import json
import os
from pathlib import Path
import sys

from validate_ecosystem import ManifestError, irodori_pronunciation_host, load_manifest, validate_manifest


# CORE is hosted on 207. Local Tool traffic stays on loopback when co-located.
# 7892 is the pronunciation Tool API, never the normal 7870 playback Gateway.
_TOOL_URL = {
    "205": "http://192.168.1.205:7892",
    "207": "http://127.0.0.1:7892",
}


def _object_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("CORE config contains a duplicate key")
        out[key] = value
    return out


def _invalid_constant(_value):
    raise ValueError("CORE config contains a non-finite number")


def render_candidate(manifest, source):
    node = irodori_pronunciation_host(manifest["runtime_profiles"]["irodori"])
    if not isinstance(source, dict):
        raise ValueError("CORE config must be a JSON object")
    if node is None:
        return source
    tts = source.setdefault("tts", {})
    if not isinstance(tts, dict):
        raise ValueError("CORE tts must be an object")
    pronunciation = tts.setdefault("pronunciation_check", {})
    if not isinstance(pronunciation, dict):
        raise ValueError("CORE tts.pronunciation_check must be an object")
    pronunciation["tool_base_url"] = _TOOL_URL[node]
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--core-host", choices=["207"], required=True, help="confirmed CORE host (loopback semantics)")
    parser.add_argument("--source", type=Path, required=True, help="existing JSON-formatted CORE config")
    parser.add_argument("--output", type=Path, required=True, help="new candidate path in an access-restricted directory")
    args = parser.parse_args()
    try:
        manifest = load_manifest(args.manifest)
        validate_manifest(manifest)
        source = json.loads(args.source.read_text(encoding="utf-8-sig"), object_pairs_hook=_object_pairs, parse_constant=_invalid_constant)
        encoded = json.dumps(render_candidate(manifest, source), ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        # Never replace a file or follow an existing output symlink; file data is
        # not printed. Use an ACL-restricted directory on Windows.
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        with os.fdopen(os.open(args.output, flags, 0o600), "w", encoding="utf-8", newline="\n") as f:
            f.write(encoded)
    except ManifestError as exc:
        print(f"[NG] {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError):
        # Input may contain sensitive values; don't print the config or parser context.
        print("[NG] candidate not generated: use a valid JSON-formatted CORE config and a new, writable output path", file=sys.stderr)
        return 1
    print("[OK] CORE candidate generated; no active runtime was modified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
