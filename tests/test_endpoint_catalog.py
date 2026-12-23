"""Regression examples from control-plane incidents. No sockets or real deployment data."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_endpoint_runtime as runtime
import validate_endpoints as static


class EndpointCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = static.read_json(ROOT / "config" / "endpoints.json")
        cls.eco = static.read_json(ROOT / "ecosystem.yaml")
        cls.byid = {e["id"]: e for e in cls.reg["endpoints"]}

    def test_real_catalog_resolves_all_components_and_profiles(self):
        self.assertEqual(static.validate(self.reg, self.eco), [])
        self.assertEqual(set(self.reg["components"]), set(self.eco["components"]))
        self.assertEqual(set(self.reg["profiles"]), set(self.eco["runtime_profiles"]))

    def test_missing_lumina_listener_flags_active_route_not_reserved_port(self):
        ep = self.byid["lumina-tunnel-health"]
        self.assertEqual((ep["scope"], ep["depends"]), ("loopback", ["board-comm"]))
        kit = self.byid["kit-tunnel-health"]
        listener = {key: kit[key] for key in ("transport", "scope", "port", "owner")}
        report = runtime.diagnose(self.reg, {
            "host": ep["host"], "complete": True,
            "listeners": [dict(listener, endpoint_id=kit["id"])],
            "receipts": [{"endpoint_id": kit["id"], "path": kit["health"]["path"], "status_code": 200}],
        })
        statuses = {(r["endpoint_id"], r["status"]) for r in report}
        self.assertIn((kit["id"], "HEALTH_CONFIRMED"), statuses)
        self.assertIn((ep["id"], "MISSING_LISTENER"), statuses)

    def test_loopback_ui_aliases_do_not_replace_bot_ingress(self):
        for alias in ("board-ui", "board-ui-alt"):
            self.assertEqual(self.byid[alias]["forwards_to"], "board-studio")
        self.assertEqual(self.byid["board-lan"]["forwards_to"], "board-comm")
        self.assertIn("/mcp", self.byid["board-lan"]["paths"])
        self.assertEqual(self.byid["kuro-resident"]["transport"], "unix")
        self.assertNotIn("port", self.byid["kuro-resident"])
        report = runtime.diagnose(self.reg, {
            "host": "control", "complete": False, "listeners": [],
            "receipts": [{"endpoint_id": "board-lan", "path": "/health/live",
                          "error": "connection_refused"},
                         {"endpoint_id": "board-studio", "path": "/health/live",
                          "status_code": 200}]})
        labels = {(r["endpoint_id"], r["status"]) for r in report}
        self.assertIn(("board-lan", "CONNECTION_REFUSED"), labels)
        self.assertIn(("board-studio", "HEALTH_CONFIRMED"), labels)

    def test_gateway_change_without_catalog_changed_fails(self):
        reg = copy.deepcopy(self.reg)
        gate = next(e for e in reg["endpoints"] if e["id"] == "board-lan")
        gate["port"] += 100
        self.assertTrue(any("catalog owner/port drift" in e for e in static.validate(reg, self.eco)))

    def test_valid_listener_does_not_mask_accidental_exposure(self):
        expected = self.byid["core"]
        sample = dict(transport="tcp", scope="loopback", port=expected["port"],
                      owner=expected["owner"], endpoint_id="core")
        exposed = dict(sample, scope="wildcard")
        report = runtime.diagnose(self.reg, {"host": "control", "complete": False,
                                             "listeners": [sample, exposed]})
        self.assertIn(("core", "LISTENER_DRIFT"), {(r["endpoint_id"], r["status"]) for r in report})

    def test_two_distinct_portal_ingresses_terminate_on_one_listener(self):
        routes = {r["id"]: r for r in self.reg["access_routes"]}
        local, remote = routes["portal-home-direct"], routes["portal-tailnet-serve"]
        self.assertEqual((local["client_scope"], remote["client_scope"]), ("lan", "tailnet"))
        self.assertEqual((local["entry"], remote["entry"]), ("portal", "tailnet-portal"))
        self.assertEqual((local["application"], remote["application"]), ("portal", "portal"))
        self.assertEqual((local["path"], remote["path"]), ("/living", "/living"))
        self.assertEqual(self.byid[remote["entry"]]["forwards_to"], "portal")

    def test_unrelated_or_unregistered_access_path_is_rejected(self):
        reg = copy.deepcopy(self.reg)
        reg["access_routes"][1]["application"] = "board-studio"
        self.assertTrue(any("forwarded route" in e for e in static.validate(reg, self.eco)))
        reg = copy.deepcopy(self.reg)
        reg["access_routes"][0]["path"] = "/not-registered"
        self.assertTrue(any("undeclared access" in e for e in static.validate(reg, self.eco)))

    def test_private_bind_expectation_applies_only_to_declared_direct_route(self):
        from endpoint_site_profile import effective_registry
        site = {"profile": "home-dual-access", "bind_scopes": {"portal": "lan"}}
        selected = effective_registry(self.reg, site)
        self.assertEqual(next(e["scope"] for e in selected["endpoints"] if e["id"] == "portal"), "lan")
        self.assertEqual(self.byid["portal"]["scope"], "loopback")
        self.assertEqual(static.validate(selected, self.eco), [])
        snap = {"host": "control", "complete": False, "listeners": [
                {"owner": self.byid["portal"]["owner"], "transport": "tcp", "scope": "lan",
                 "port": self.byid["portal"]["port"], "endpoint_id": "portal"}]}
        self.assertIn(("portal", "LISTENER_CONFIRMED"),
                      {(r["endpoint_id"], r["status"]) for r in runtime.diagnose(selected, snap)})
        with self.assertRaises(ValueError):
            effective_registry(self.reg, {"profile": "home-dual-access", "bind_scopes": {"core": "lan"}})

    def test_profile_colocation_requires_explicit_choice(self):
        alloc = {"hosts": {"k2-profile": "box", "muse-profile": "box"}}
        self.assertTrue(any("binding collision" in e and "muse-glimmer" in e
                            for e in static.validate(self.reg, self.eco, alloc)))
        alloc["exclude_endpoints"] = ["muse-glimmer"]
        self.assertEqual(static.validate(self.reg, self.eco, alloc), [])


if __name__ == "__main__":
    unittest.main()
