"""Tests make validation independent from the production network."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "validate_endpoints.py"
spec = importlib.util.spec_from_file_location("validate_endpoints", SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def endpoint(id="alpha", **changes):
    e = dict(id=id, component="core", host="mac-host", transport="tcp",
             scope="loopback", port=1234, owner="core", source="docs/README.md",
             status="active", tls=False, auth="required",
             health=dict(path="/health/live", codes=[200], readiness=False))
    e.update(changes)
    return e


class ValidationTests(unittest.TestCase):
    def errors(self, *entries, edit=None, topology=None, eco_edit=None):
        eco = {"components": {"core": {}}, "runtime_profiles": {"model": {}}}
        registry = {"version": 1, "components": {"core": "managed"},
                    "profiles": {"model": "managed"}, "endpoints": list(entries)}
        if eco_edit:
            eco_edit(eco)
        if edit:
            edit(registry)
        return module.validate(registry, eco, topology)

    def test_valid(self):
        self.assertEqual(self.errors(endpoint()), [])

    def test_duplicate_id(self):
        self.assertTrue(any("duplicate id" in e for e in self.errors(endpoint(), endpoint(port=1235))))

    def test_same_listener(self):
        self.assertTrue(any("collision" in e for e in self.errors(endpoint(), endpoint("beta"))))

    def test_wildcard_overlaps_narrow(self):
        self.assertTrue(any("collision" in e for e in self.errors(endpoint(), endpoint("beta", scope="wildcard"))))

    def test_same_port_different_roles(self):
        self.assertEqual(self.errors(endpoint(), endpoint("beta", host="other-host")), [])

    def test_same_port_different_binding(self):
        self.assertEqual(self.errors(endpoint(), endpoint("beta", scope="lan")), [])

    def test_same_port_transport(self):
        udp = endpoint("beta", transport="udp")
        del udp["health"]
        self.assertEqual(self.errors(endpoint(), udp), [])

    def test_conditional_reservation(self):
        self.assertTrue(any("collision" in e for e in self.errors(endpoint(), endpoint("beta", status="conditional"))))

    def test_resume_retired_does_not_collide(self):
        self.assertEqual(self.errors(endpoint(), endpoint("beta", status="retired")), [])

    def test_valid_forward(self):
        self.assertEqual(self.errors(endpoint(), endpoint("beta", scope="tailnet", forwards_to="alpha")), [])

    def test_bad_route(self):
        self.assertTrue(any("unknown dependency" in e for e in self.errors(endpoint(depends=["missing"]))))

    def test_cycle(self):
        self.assertTrue(any("cycle" in e for e in self.errors(endpoint(forwards_to="beta"), endpoint("beta", port=1235, forwards_to="alpha"))))

    def test_retired_target(self):
        self.assertTrue(any("retired" in e for e in self.errors(endpoint(forwards_to="beta"), endpoint("beta", port=1235, status="retired"))))

    def test_port_bounds(self):
        for val in [False, -1, 0, 65536, "1234"]:
            self.assertTrue(self.errors(endpoint(port=val)))

    def test_private_host_shape(self):
        for val in ["198.51.100.1", "server.example.com", "https://server", "::1"]:
            self.assertTrue(self.errors(endpoint(host=val)))

    def test_health_path_no_query_or_url(self):
        for val in ["/?secret=x", "http://host/path", "//host/path", "/a/../b"]:
            self.assertTrue(self.errors(endpoint(health={"path": val, "codes": [200]})))

    def test_unix(self):
        a = endpoint(transport="unix", scope="unix", socket="resident.sock")
        del a["port"], a["health"]
        self.assertEqual(self.errors(a), [])
        b = copy.deepcopy(a)
        b["id"] = "beta"
        self.assertTrue(any("collision" in e for e in self.errors(a, b)))

    def test_complete_catalog(self):
        self.assertTrue(self.errors(endpoint(), edit=lambda d: d["profiles"].clear()))

    def test_catalog_mapping_required(self):
        def add_catalog(eco):
            eco["components"]["core"]["deployment"] = {"go_binaries": [{"runtime_identity": {"url": "http://127.0.0.1:1234/health"}}]}
        ptr = "/components/core/deployment/go_binaries/0/runtime_identity/url"
        self.assertTrue(any("unregistered" in e for e in self.errors(endpoint(), eco_edit=add_catalog)))
        bind = lambda d: d.update(catalog_bindings={ptr: "alpha"})
        self.assertEqual(self.errors(endpoint(), eco_edit=add_catalog, edit=bind), [])
        self.assertTrue(any("drift" in e for e in self.errors(endpoint(port=1235), eco_edit=add_catalog, edit=bind)))
        self.assertTrue(any("orphaned" in e for e in self.errors(endpoint(), edit=bind)))

    def test_implicit_default_port_for_service_url(self):
        def add_catalog(eco):
            eco["components"]["core"]["deployment"] = {"user_systemd": [{"url": "https://placeholder.example/health"}]}
        ptr = "/components/core/deployment/user_systemd/0/url"
        bind = lambda d: d.update(catalog_bindings={ptr: "alpha"})
        self.assertTrue(any("unregistered" in e for e in self.errors(endpoint(), eco_edit=add_catalog)))
        self.assertEqual(self.errors(endpoint(port=443, tls=True), edit=bind, eco_edit=add_catalog), [])
        self.assertTrue(any("TLS drift" in e for e in self.errors(endpoint(port=443), edit=bind, eco_edit=add_catalog)))

    def test_catalog_url_not_leaked(self):
        def add_catalog(eco):
            # RFC 2606 reserved hostname and deliberately fake userinfo.
            eco["components"]["core"]["deployment"] = {"user_systemd": [{"url": "https://fixture-user:fixture-placeholder@redaction-test.invalid:1234/path"}]}
        errors = self.errors(endpoint(), eco_edit=add_catalog)
        self.assertNotIn("fixture-placeholder", " ".join(errors))
        self.assertNotIn("redaction-test.invalid", " ".join(errors))

    def test_client_route(self):
        add = lambda d: d.update(client_routes=[{"client": "core", "target": "alpha", "source": "docs/README.md"}])
        self.assertEqual(self.errors(endpoint(), edit=add), [])
        self.assertTrue(self.errors(endpoint("beta"), edit=add))

    def test_physical_topology_overlap(self):
        self.assertTrue(any("collision" in e for e in self.errors(endpoint(), endpoint("beta", host="other", scope="wildcard"),
                            topology={"hosts": {"mac-host": "same", "other": "same"}})))

    def test_conditional_topology_opt_out(self):
        a, b = endpoint(), endpoint("beta", status="conditional")
        self.assertTrue(self.errors(a,b))
        self.assertEqual(self.errors(a,b,topology={"hosts": {}, "exclude_endpoints": ["beta"]}), [])
        self.assertTrue(self.errors(a,b,topology={"hosts": {}, "exclude_endpoints": ["alpha"]}))

    def test_external_infra_endpoint_only(self):
        e = endpoint(component="external-infra")
        self.assertEqual(self.errors(e), [])
        self.assertTrue(self.errors(e, edit=lambda d: d["components"].update({"external-infra": "infra"})))
        def add_catalog(eco):
            eco["components"]["core"]["deployment"] = {"user_systemd": [{"url": "http://localhost:1234/health"}]}
        bind = lambda d: d.update(catalog_bindings={"/components/core/deployment/user_systemd/0/url": "alpha"})
        self.assertTrue(any("drift" in err for err in self.errors(e, edit=bind, eco_edit=add_catalog)))

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "registry.json"
            p.write_text('{"version":1,"version":2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                module.read_json(p)


if __name__ == "__main__":
    unittest.main()
