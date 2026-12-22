import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "scripts" / "check_endpoint_runtime.py"
spec = importlib.util.spec_from_file_location("check_endpoint_runtime", MODULE)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def endpoint(i="api", host="mac", port=18792, scope="loopback", tls=False,
             health=None, state="active", transport="tcp"):
    data = dict(id=i, host=host, transport=transport, scope=scope,
                owner=i, status=state, tls=tls, auth="required")
    data.update(socket="resident.sock" if transport == "unix" else None)
    if transport != "unix":
        data["port"] = port
    if health is not None:
        data["health"] = health
    return data


class RuntimeDiagnostics(unittest.TestCase):
    def report(self, listeners=(), settings=(), receipts=(), complete=False):
        registry = {"endpoints": [
            endpoint(health={"path": "/health", "codes": [200], "readiness": True}),
            endpoint("lan_gateway", port=18793, scope="lan", tls=True,
                     health={"path": "/health", "codes": [200]}),
            endpoint("retired", port=19800, state="retired"),
            endpoint("kuro", scope="unix", transport="unix"),
            endpoint("other", host="windows"),
        ]}
        snapshot = dict(host="mac", complete=complete, listeners=list(listeners),
                        settings=list(settings), receipts=list(receipts))
        return checker.diagnose(registry, snapshot)

    def test_incomplete_missing_not_confirmed_stopped(self):
        report = self.report()
        self.assertIn(("api", "LISTENER_UNVERIFIED"),
                      [(r["endpoint_id"], r["status"]) for r in report])
        self.assertIn("MISSING_LISTENER", [r["status"] for r in self.report(complete=True)])

    def test_same_host_bind_and_owner(self):
        listeners = [dict(transport="tcp", scope="loopback", port=18792, owner="api")]
        self.assertIn("LISTENER_CONFIRMED", [r["status"] for r in self.report(listeners)])
        listeners[0]["owner"] = "different-process"
        self.assertIn("OWNER_MISMATCH", [r["status"] for r in self.report(listeners)])
        listeners[0]["owner"] = "api"
        listeners[0]["scope"] = "wildcard"
        self.assertIn("LISTENER_DRIFT", [r["status"] for r in self.report(listeners)])

    def test_unknown_and_setting_drift(self):
        listeners = [dict(transport="tcp", scope="lan", port=21234, owner="unrelated")]
        settings = [dict(endpoint_id="api", transport="tcp", scope="loopback", port=9999)]
        statuses = [r["status"] for r in self.report(listeners, settings)]
        self.assertIn("UNKNOWN_LISTENER", statuses)
        self.assertIn("SETTING_DRIFT", statuses)

    def test_retired_listener(self):
        listeners = [dict(transport="tcp", scope="loopback", port=19800, owner="retired")]
        self.assertIn("RETIRED_LISTENER", [r["status"] for r in self.report(listeners)])

    def test_socket_and_host(self):
        obs = dict(transport="unix", scope="unix", socket="resident.sock", owner="kuro")
        self.assertIn(("kuro", "LISTENER_CONFIRMED"),
                      [(r["endpoint_id"], r["status"]) for r in self.report([obs])])
        self.assertNotIn("other", [r["endpoint_id"] for r in self.report()])

    def test_receipts(self):
        receipts = [
            dict(endpoint_id="api", path="/health", status_code=503),
            dict(endpoint_id="api", path="/not-health", status_code=404),
            dict(endpoint_id="api", path="/protected", status_code=403),
            dict(endpoint_id="api", path="/health", status_code=200),
            dict(endpoint_id="lan_gateway", path="/health", status_code=200, tls_verified=False),
            dict(endpoint_id="lan_gateway", path="/health", error="connection_refused"),
            dict(endpoint_id="lan_gateway", path="/health", error="timeout"),
            dict(endpoint_id="lan_gateway", path="/health", error="tls"),
        ]
        statuses = [r["status"] for r in self.report(receipts=receipts)]
        for code in ("NOT_READY", "NON_ROUTE", "PROTECTED_UNVERIFIED", "HEALTH_CONFIRMED",
                     "TLS_UNVERIFIED", "CONNECTION_REFUSED", "TIMEOUT", "TLS_ERROR"):
            self.assertIn(code, statuses)

    def test_validation(self):
        with self.assertRaises(ValueError):
            checker.binding({"transport": "tcp", "scope": "192.0.2.5", "port": 18792})
        with self.assertRaises(ValueError):
            checker.binding({"transport": "tcp", "scope": "lan", "port": True})


if __name__ == "__main__":
    unittest.main()
