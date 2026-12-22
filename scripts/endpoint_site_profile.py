"""Apply private, operator-verified bind expectations for registered direct LAN routes.

Only transforms in-memory comparison data. Never configures a listener.
"""
from copy import deepcopy


def effective_registry(registry, site):
    if not isinstance(site, dict) or set(site) != {"profile", "bind_scopes"}:
        raise ValueError("invalid private site profile")
    profile, mapping = site["profile"], site["bind_scopes"]
    if not isinstance(profile, str) or not isinstance(mapping, dict):
        raise ValueError("invalid private site profile")
    allowed = {r["entry"] for r in registry.get("access_routes", [])
               if r["profile"] == profile and r["kind"] == "direct" and r["client_scope"] == "lan"}
    if not allowed or not mapping:
        raise ValueError("unknown or empty private site profile")
    result = deepcopy(registry)
    entries = {e["id"]: e for e in result["endpoints"]}
    for key, value in mapping.items():
        if key not in allowed or key not in entries or value not in ("lan", "wildcard"):
            raise ValueError("bind override not covered by the site access route")
        entries[key]["scope"] = value
    return result
