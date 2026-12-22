"""Validate the canonical endpoint registry. Standard library only; no I/O to services."""
import argparse
import itertools
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SYMBOL = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,95}$")
ACTIVE = {"active", "reserved", "conditional"}
FIELDS = {"id", "component", "host", "transport", "scope", "port", "socket",
          "owner", "source", "status", "tls", "auth", "health", "depends",
          "forwards_to", "service", "paths"}
REQUIRED = FIELDS - {"port", "socket", "health", "depends", "forwards_to", "service", "paths"}


def read_json(path):
    def no_duplicates(pairs):
        result = {}
        for key, val in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key] = val
        return result
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=no_duplicates)


def catalog_urls(ecosystem):
    """Return public catalog pointer, owning component, HTTP port and TLS requirement.

    Only deployment.go_binaries and deployment.user_systemd are inspected.
    Never return URL contents or credentials.
    """
    def escaped(key):
        return str(key).replace("~", "~0").replace("/", "~1")

    def walk(value, path, owner, found):
        if isinstance(value, dict):
            for key, val in value.items():
                walk(val, path + "/" + escaped(key), owner, found)
        elif isinstance(value, list):
            for idx, val in enumerate(value):
                walk(val, path + "/" + str(idx), owner, found)
        elif isinstance(value, str) and value.startswith(("http://", "https://")):
            try:
                url = urlsplit(value)
                port = url.port
                # Runtime health and unit service URLs may legally omit 80/443.
                # Never treat a documentation or CI run URL as a service.
                if port is None and (path.endswith("/runtime_identity/url") or
                                     re.search(r"/deployment/user_systemd/\d+/url$", path)):
                    port = 443 if url.scheme == "https" else 80
            except ValueError:
                # An invalid explicit port must fail rather than disappear.
                found[path] = (owner, None, None)
                return
            if port is not None:
                found[path] = (owner, port, url.scheme == "https")

    found = {}
    for owner, component in ecosystem.get("components", {}).items():
        deployment = component.get("deployment", {})
        for section in ("go_binaries", "user_systemd"):
            if section in deployment:
                walk(deployment[section], "/components/" + escaped(owner) +
                     "/deployment/" + section, owner, found)
    return found


def validate(registry, ecosystem, topology=None):
    errors = []
    if not isinstance(registry, dict) or type(registry.get("version")) is not int or registry["version"] != 1:
        return ["registry must be an object with version 1"]
    for name, catalog in (("components", "components"), ("profiles", "runtime_profiles")):
        values = registry.get(name)
        if not isinstance(values, dict):
            errors.append(name + ": expected object")
            continue
        actual = ecosystem.get(catalog, {})
        if set(values) != set(actual):
            errors.append(name + ": missing or extra IDs: " + str(sorted(set(values) ^ set(actual))))
        for k, v in values.items():
            if not isinstance(v, str) or not v.strip():
                errors.append(name + ": blank/invalid disposition: " + k)
    entries = registry.get("endpoints")
    if not isinstance(entries, list):
        return errors + ["endpoints: expected array"]
    seen = {}
    entries_valid = []
    for index, entry in enumerate(entries):
        prefix = f"entry[{index}]"
        if not isinstance(entry, dict):
            errors.append(prefix + ": expected object")
            continue
        bad_before = len(errors)
        for k in sorted(REQUIRED - entry.keys()):
            errors.append(prefix + ": missing " + k)
        for k in sorted(entry.keys() - FIELDS):
            errors.append(prefix + ": unknown field " + k)
        i = entry.get("id")
        if not isinstance(i, str) or not SYMBOL.fullmatch(i):
            errors.append(prefix + ": invalid symbolic id")
        elif i in seen:
            errors.append(prefix + ": duplicate id " + i)
        else:
            seen[i] = entry
            prefix = i
        component = entry.get("component")
        if not isinstance(component, str) or (component != "external-infra" and component not in ecosystem.get("components", {})):
            errors.append(prefix + ": unknown component")
        host = entry.get("host")
        if not isinstance(host, str) or not SYMBOL.fullmatch(host):
            errors.append(prefix + ": host must be a symbolic role, not IP, DNS name or URL")
        transport, scope = entry.get("transport"), entry.get("scope")
        if transport not in ("tcp", "udp", "unix"):
            errors.append(prefix + ": invalid transport")
        if transport == "unix":
            if scope != "unix" or "port" in entry:
                errors.append(prefix + ": unix transport needs unix scope and no port")
            # A portable socket identity, not a user filesystem path.
            sock = entry.get("socket")
            if not isinstance(sock, str) or not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,95}", sock):
                errors.append(prefix + ": invalid symbolic socket name")
        else:
            if scope not in ("loopback", "lan", "tailnet", "wildcard"):
                errors.append(prefix + ": invalid IP binding scope")
            port = entry.get("port")
            if type(port) is not int or not 1 <= port <= 65535 or "socket" in entry:
                errors.append(prefix + ": invalid network port or incompatible socket")
        if entry.get("status") not in ("active", "reserved", "conditional", "retired"):
            errors.append(prefix + ": invalid status")
        if entry.get("tls") is not None and type(entry["tls"]) is not bool:
            errors.append(prefix + ": tls must be boolean or null")
        if entry.get("auth") not in ("required", "none", "unknown", "transport"):
            errors.append(prefix + ": invalid auth classification")
        for field in ("owner", "source", "service"):
            if field == "service" and field not in entry:
                continue
            val = entry.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(prefix + ": invalid " + field)
        if "paths" in entry:
            paths = entry["paths"]
            if (transport != "tcp" or not isinstance(paths, list) or not paths or any(
                not isinstance(x, str) or not re.fullmatch(r"/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]*", x)
                or any(part in (".", "..") for part in x.split("/")) for x in paths)
                or len(set(paths)) != len(paths)):
                errors.append(prefix + ": invalid application route paths")
        if "health" in entry:
            h = entry["health"]
            if not isinstance(h, dict):
                errors.append(prefix + ": invalid health object")
            else:
                path = h.get("path")
                # Avoid credential-bearing URLs and paths containing queries/fragments.
                if not isinstance(path, str) or not re.fullmatch(r"/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]*", path) or any(part in (".", "..") for part in path.split("/")):
                    errors.append(prefix + ": health must use a safe relative path (no URL/query/fragment)")
                codes = h.get("codes")
                if not isinstance(codes, list) or not codes or any(type(c) is not int or not 100 <= c <= 599 for c in codes) or len(codes) != len(set(codes)):
                    errors.append(prefix + ": invalid expected HTTP status codes")
                if set(h) - {"path", "codes", "readiness"}:
                    errors.append(prefix + ": unknown health fields")
                if "readiness" in h and type(h["readiness"]) is not bool:
                    errors.append(prefix + ": invalid readiness")
                if transport != "tcp":
                    errors.append(prefix + ": HTTP health requires tcp")
        if "depends" in entry:
            deps = entry["depends"]
            if not isinstance(deps, list) or any(not isinstance(x, str) or not SYMBOL.fullmatch(x) for x in deps):
                errors.append(prefix + ": invalid depends list")
            elif len(set(deps)) != len(deps):
                errors.append(prefix + ": duplicate depends")
        if "forwards_to" in entry:
            target = entry["forwards_to"]
            if not isinstance(target, str) or not SYMBOL.fullmatch(target):
                errors.append(prefix + ": invalid forwards_to")
        if len(errors) == bad_before:
            entries_valid.append(entry)

    by_id = {e["id"]: e for e in entries_valid}
    for entry in entries_valid:
        for ref in [*entry.get("depends", []), *([entry["forwards_to"]] if "forwards_to" in entry else [])]:
            if ref == entry["id"]:
                errors.append(entry["id"] + ": self-reference")
            elif ref not in by_id:
                errors.append(entry["id"] + ": unknown dependency/forward target " + ref)
            elif entry["status"] == "active" and by_id[ref]["status"] == "retired":
                errors.append(entry["id"] + ": active reference to retired endpoint " + ref)
    urls = catalog_urls(ecosystem)
    bindings = registry.get("catalog_bindings", {})
    if not isinstance(bindings, dict):
        errors.append("catalog_bindings must be an object")
    else:
        for path in sorted(set(urls) - set(bindings)):
            errors.append("unregistered catalog deployment URL: " + path)
        for path in sorted(set(bindings) - set(urls)):
            errors.append("orphaned catalog binding: " + path)
        for path, (owner, port, tls) in urls.items():
            if path not in bindings:
                continue
            endpoint = bindings[path]
            if not isinstance(endpoint, str) or endpoint not in by_id:
                errors.append("invalid catalog endpoint reference: " + path)
                continue
            e = by_id[endpoint]
            if e["component"] != owner or e["transport"] != "tcp" or port is None or e.get("port") != port:
                errors.append("catalog owner/port drift: " + path)
            if e["tls"] is not None and e["tls"] != tls:
                errors.append("catalog TLS drift: " + path)
    routes = registry.get("client_routes", [])
    if not isinstance(routes, list):
        errors.append("client_routes must be an array")
    else:
        duplicates = set()
        for idx, r in enumerate(routes):
            if not isinstance(r, dict) or set(r) != {"client", "target", "source"} or not all(isinstance(v, str) and v.strip() for v in r.values()):
                errors.append("invalid client route at index " + str(idx))
                continue
            if r["client"] not in ecosystem.get("components", {}) or r["target"] not in by_id:
                errors.append("unknown client or target at route index " + str(idx))
            key = (r["client"], r["target"], r["source"])
            if key in duplicates:
                errors.append("duplicate client route at index " + str(idx))
            duplicates.add(key)

    # Access routes name client paths into an existing listener. They do not
    # allocate another socket, broaden a bind, or authorize a new publication.
    access = registry.get("access_routes", [])
    if not isinstance(access, list):
        errors.append("access_routes must be an array")
    else:
        seen_access = set()
        for route in access:
            fields = {"id", "profile", "client_scope", "entry", "application", "kind", "path"}
            if not isinstance(route, dict) or set(route) != fields or not all(
                isinstance(route[k], str) for k in fields):
                errors.append("invalid access route"); continue
            key, scope = route["id"], route["client_scope"]
            if (not SYMBOL.fullmatch(key) or not SYMBOL.fullmatch(route["profile"]) or
                key in seen_access or scope not in ("loopback", "lan", "tailnet")):
                errors.append("invalid or duplicate scoped access route"); continue
            seen_access.add(key)
            entry, app = by_id.get(route["entry"]), by_id.get(route["application"])
            if not entry or not app or entry["transport"] != "tcp" or app["transport"] != "tcp":
                errors.append("unknown or non-TCP access route endpoint: " + key); continue
            if any(route["path"] not in ep.get("paths", []) for ep in (entry, app)):
                errors.append("undeclared access route path: " + key)
            if route["kind"] == "direct":
                if entry is not app or entry.get("forwards_to"):
                    errors.append("direct route must use the application listener: " + key)
            elif route["kind"] == "forwarded":
                cur, visited = entry, set()
                while cur and cur["id"] not in visited and cur is not app:
                    visited.add(cur["id"]); cur = by_id.get(cur.get("forwards_to"))
                if entry is app or cur is not app or scope != entry["scope"]:
                    errors.append("forwarded route does not resolve to the specified application/scope: " + key)
            else:
                errors.append("invalid access route kind: " + key)

    # Optional private installation topology maps multiple logical roles to the
    # same symbolic physical host. Only explicitly conditional endpoints may
    # be excluded, for mutually exclusive development/profile allocations.
    roles = {e["host"] for e in entries_valid}
    host_map, excluded = {}, set()
    if topology is not None:
        if not isinstance(topology, dict) or set(topology) - {"hosts", "exclude_endpoints"}:
            errors.append("invalid private topology")
        else:
            hosts = topology.get("hosts")
            if not isinstance(hosts, dict):
                errors.append("topology hosts must be an object")
            else:
                for role, physical in hosts.items():
                    if role not in roles or not isinstance(physical, str) or not SYMBOL.fullmatch(physical):
                        errors.append("topology contains invalid role or physical host label")
                    else:
                        host_map[role] = physical
            names = topology.get("exclude_endpoints", [])
            if not isinstance(names, list) or any(not isinstance(x, str) for x in names):
                errors.append("topology exclude_endpoints must be an array of endpoint IDs")
            else:
                for name in names:
                    if name not in by_id or by_id[name]["status"] != "conditional":
                        errors.append("topology can exclude only known conditional endpoints")
                    else:
                        excluded.add(name)

    # A forward is a separate binding with an explicit target, never an excuse
    # for claiming the same listener twice. LAN and tailnet are distinct scopes;
    # wildcard overlaps every narrower scope. Conditional reserves a port.
    current = [e for e in entries_valid if e["status"] in ACTIVE and e["id"] not in excluded]
    for a, b in itertools.combinations(current, 2):
        if (host_map.get(a["host"], a["host"]), a["transport"]) != (host_map.get(b["host"], b["host"]), b["transport"]):
            continue
        if a["transport"] == "unix":
            clash = a["socket"] == b["socket"]
        else:
            clash = a["port"] == b["port"] and (a["scope"] == b["scope"] or "wildcard" in (a["scope"], b["scope"]))
        if clash:
            errors.append("binding collision: " + a["id"] + " vs " + b["id"])
    visiting, done = set(), set()

    def visit(i):
        if i in visiting:
            errors.append("forwarding cycle involving " + i)
            return
        if i in done or i not in by_id:
            return
        visiting.add(i)
        t = by_id[i].get("forwards_to")
        if t:
            visit(t)
        visiting.remove(i)
        done.add(i)

    for i in by_id:
        visit(i)
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--registry", type=Path, default=ROOT / "config" / "endpoints.json")
    ap.add_argument("--ecosystem", type=Path, default=ROOT / "ecosystem.yaml")
    ap.add_argument("--topology", type=Path, help="Private symbolic physical-host mapping; exclude_endpoints allows opt-out of conditional listeners only")
    ap.add_argument("--site-profile", type=Path, help="private confirmed bind expectations for a registered site access route")
    args = ap.parse_args(argv)
    try:
        reg = read_json(args.registry)
        eco = read_json(args.ecosystem)
        topo = read_json(args.topology) if args.topology else None
        errors = validate(reg, eco, topo)
        if args.site_profile and not errors:
            from endpoint_site_profile import effective_registry
            errors = validate(effective_registry(reg, read_json(args.site_profile)), eco, topo)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print("INVALID registry or ecosystem: " + type(exc).__name__, file=sys.stderr)
        return 1
    for err in errors:
        print("ERROR " + err, file=sys.stderr)
    if not errors:
        print("PASS endpoint registry schema, coverage, bindings and routes")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
