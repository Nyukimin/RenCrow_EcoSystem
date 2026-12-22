"""Offline, read-only comparison of one host snapshot against the endpoint registry.

Snapshot contract: host is the literal symbolic host role from the registry.
complete means the listener inventory is exhaustive for the host/transport/scope
(not just a netstat subset). Default false. No sockets are opened by this script.
listeners are objects with transport, scope, port or socket, owner (the
registry owner string, or "unknown") and optionally endpoint_id. No address,
credential, URL, or response body belongs in this file. Normalize private IPs
to symbolic scopes on the collecting host; use a separate snapshot per host.
settings: explicit endpoint_id plus transport, scope, port/socket; include
owner only if verified. Omit unverifiable settings, not guessed defaults.
receipts: endpoint_id, path, status_code OR error (connection_refused,
timeout, dns, tls, unreachable), tls_verified boolean where relevant.
Only anonymous existing health paths from the registry may establish health.
A 401/403 on a non-health path cannot establish health or authentication.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TRANSPORTS = {"tcp", "udp", "unix"}
SCOPES = {"loopback", "lan", "tailnet", "wildcard", "unix"}
ERRORS = {
    "connection_refused": "CONNECTION_REFUSED",
    "timeout": "TIMEOUT",
    "dns": "DNS_ERROR",
    "tls": "TLS_ERROR",
    "unreachable": "UNREACHABLE",
}
FAILURES = {
    "MISSING_LISTENER", "SETTING_DRIFT", "LISTENER_DRIFT",
    "OWNER_MISMATCH", "UNKNOWN_LISTENER", "PORT_CONFLICT",
    "CONNECTION_REFUSED", "TIMEOUT", "DNS_ERROR", "TLS_ERROR",
    "UNREACHABLE", "HEALTH_FAILED", "NOT_READY", "NON_ROUTE",
    "RETIRED_LISTENER", "BAD_RECEIPT", "UNEXPECTED_AUTH_DENIAL",
    "SOCKET_FILE_ABSENT", "SOCKET_FILE_WRONG_TYPE",
}


def binding(row):
    protocol = row.get("transport")
    if protocol not in TRANSPORTS:
        raise ValueError("invalid transport")
    scope = row.get("scope")
    if scope not in SCOPES:
        raise ValueError("invalid symbolic scope")
    if protocol == "unix":
        if scope != "unix" or not isinstance(row.get("socket"), str) or not row["socket"]:
            raise ValueError("invalid unix socket")
        return protocol, scope, row["socket"]
    port = row.get("port")
    if scope == "unix" or type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    return protocol, scope, port


def overlap(a, b):
    return (a[0] == b[0] and a[2] == b[2]
            and (a[1] == b[1] or "wildcard" in (a[1], b[1])))


def health_code(ep, receipt):
    error = receipt.get("error")
    code = receipt.get("status_code")
    if error and code is not None:
        return "BAD_RECEIPT"
    if error:
        return ERRORS.get(error, "BAD_RECEIPT")
    if type(code) is not int or not 100 <= code <= 599:
        return "BAD_RECEIPT"
    health = ep.get("health") or {}
    path = receipt.get("path")
    if path != health.get("path") or not path:
        if code in (401, 403) and ep.get("auth") == "required":
            return "PROTECTED_UNVERIFIED"
        if code == 404:
            return "NON_ROUTE"  # path not registered as a health probe
        return "HEALTH_UNVERIFIED"
    if ep.get("tls") is True and receipt.get("tls_verified") is not True:
        return "TLS_UNVERIFIED"
    if code in (401, 403):
        if code in health.get("codes", []) and ep.get("auth") == "required":
            return "PROTECTED_UNVERIFIED"
        return "UNEXPECTED_AUTH_DENIAL"
    if code == 503 and health.get("readiness") is True:
        return "NOT_READY"
    if code == 404 and code not in health.get("codes", []):
        return "NON_ROUTE"
    if code in health.get("codes", []):
        return "HEALTH_CONFIRMED"
    return "HEALTH_FAILED"


def diagnose(registry, snapshot):
    host = snapshot["host"]
    if type(host) is not str or host not in {e["host"] for e in registry["endpoints"]}:
        raise ValueError("unknown symbolic host role")
    complete = snapshot.get("complete", False)
    if type(complete) is not bool:
        raise ValueError("complete must be a boolean")
    expected = {e["id"]: e for e in registry["endpoints"] if e["host"] == host}
    listeners = snapshot.get("listeners", [])
    results = []

    def add(ep_id, code, **fields):
        results.append({"endpoint_id": ep_id, "status": code, **fields})

    # Observed listeners with no trustworthy attribution are never treated as
    # healthy. Exact bind and owner are both required.
    actual = [(binding(o), o) for o in listeners]
    for ep_id, ep in expected.items():
        desired = binding(ep)
        matches = [(b, o) for b, o in actual
                   if o.get("endpoint_id") == ep_id or overlap(b, desired)]
        matching = [(b, o) for b, o in matches if b == desired
                    and o.get("owner") == ep["owner"]
                    and o.get("endpoint_id", ep_id) == ep_id]
        if ep["status"] == "retired" and matches:
            add(ep_id, "RETIRED_LISTENER")
        elif matches:
            if matching:
                add(ep_id, "LISTENER_CONFIRMED", expected_binding=list(desired))
            # Valid loopback plus an unexpected wildcard/secondary port is
            # still drift. A correct row must not suppress conflicting rows.
            for b, o in matches:
                if (b, o) in matching:
                    continue
                same_owner = o.get("owner") == ep["owner"]
                if b == desired and o.get("owner") == "unknown":
                    add(ep_id, "OWNER_UNVERIFIED", expected_binding=list(desired))
                    continue
                status = ("LISTENER_DRIFT" if same_owner
                          else "OWNER_MISMATCH" if b == desired else "PORT_CONFLICT")
                add(ep_id, status, expected_binding=list(desired), observed_binding=list(b))
        elif ep["status"] == "active":
            add(ep_id, "MISSING_LISTENER" if complete else "LISTENER_UNVERIFIED",
                expected_binding=list(desired))
        else:
            add(ep_id, "INACTIVE_OR_UNVERIFIED", registry_status=ep["status"])

    for b, obs in actual:
        if not any(overlap(b, binding(ep)) for ep in expected.values()):
            matches = [ep for ep in expected.values()
                       if obs.get("endpoint_id") == ep["id"]]
            if not matches:
                add(None, "UNKNOWN_LISTENER", observed_binding=list(b))

    for obs in snapshot.get("settings", []):
        ep_id = obs.get("endpoint_id")
        ep = expected.get(ep_id)
        if not ep:
            add(None, "UNKNOWN_LISTENER", reason="unregistered setting endpoint")
            continue
        b = binding(obs)
        if b != binding(ep) or ("owner" in obs and obs["owner"] != ep["owner"]):
            add(ep_id, "SETTING_DRIFT", expected_binding=list(binding(ep)), observed_binding=list(b))
        else:
            add(ep_id, "SETTING_CONFIRMED", expected_binding=list(binding(ep)))

    for obs in snapshot.get("socket_presence", []):
        ep = expected.get(obs.get("endpoint_id"))
        if ep is None or ep["transport"] != "unix":
            add(None, "BAD_RECEIPT")
            continue
        state = obs.get("state")
        if state == "absent" and ep["status"] == "active":
            add(ep["id"], "SOCKET_FILE_ABSENT")
        elif state == "not_socket":
            add(ep["id"], "SOCKET_FILE_WRONG_TYPE")
        else:
            add(ep["id"], "SOCKET_CONNECTION_UNVERIFIED")

    receipt_ids = set()
    for receipt in snapshot.get("receipts", []):
        ep_id = receipt.get("endpoint_id")
        ep = expected.get(ep_id)
        if not ep:
            add(None, "BAD_RECEIPT", reason="unregistered receipt endpoint")
            continue
        receipt_ids.add(ep_id)
        status = health_code(ep, receipt)
        add(ep_id, status, **({"status_code": receipt["status_code"]}
                             if type(receipt.get("status_code")) is int else {}))
    for ep_id, ep in expected.items():
        if ep["status"] == "active" and ep.get("health") and ep_id not in receipt_ids:
            add(ep_id, "HEALTH_UNVERIFIED")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--registry", type=Path, default=ROOT / "config" / "endpoints.json")
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--site-profile", type=Path, help="private confirmed bind expectations for this deployment")
    args = parser.parse_args(argv)
    try:
        reg = json.loads(args.registry.read_text(encoding="utf-8-sig"))
        if args.site_profile:
            from endpoint_site_profile import effective_registry
            reg = effective_registry(reg, json.loads(args.site_profile.read_text(encoding="utf-8-sig")))
        report = diagnose(reg, json.loads(args.snapshot.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        print("Invalid registry/snapshot; no probes executed.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        for item in report:
            print(f"{item['status']}: {item['endpoint_id'] or '(unregistered)'}")
    # 1 means actionable finding, not that every other service passed. Incomplete
    # evidence alone is exit 3; healthy listeners do not prove application health.
    if any(item["status"] in FAILURES for item in report):
        return 1
    if any("UNVERIFIED" in item["status"] for item in report):
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
