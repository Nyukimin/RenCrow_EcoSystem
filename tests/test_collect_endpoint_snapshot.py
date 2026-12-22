from pathlib import Path
import importlib.util
import unittest
from unittest.mock import patch, MagicMock
import tempfile
import json

path = Path(__file__).resolve().parents[1]/"scripts"/"collect_endpoint_snapshot.py"
spec = importlib.util.spec_from_file_location("collector",path)
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)


class CollectorTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual("loopback",c.scope_for("127.0.0.1",{}))
        self.assertEqual("wildcard",c.scope_for("::",{}))
        self.assertIsNone(c.scope_for("192.0.2.1",{}))
        self.assertEqual("lan",c.scope_for("192.0.2.1",{"192.0.2.1":"lan"}))

    def test_parsers(self):
        rows = c.parse_lsof("p22\nccodex\nn127.0.0.1:8080\n","tcp")
        self.assertEqual(8080,rows[0]["port"])
        rows = c.parse_ss('LISTEN 0 128 [::1]:8080 *:* users:(("codex",pid=1,fd=2))',"tcp")
        self.assertEqual("codex",rows[0]["exe"])

    def test_filter_and_unverified(self):
        registry={"endpoints":[dict(id="api",host="host",transport="tcp",port=8080,owner="API")]}
        rows=[dict(transport="tcp",port=8080,address="192.0.2.1",exe="server"),
              dict(transport="tcp",port=9080,address="127.0.0.1",exe="not-ours"),
              dict(transport="udp",failed=True)]
        out=c.snapshot(registry,"host",{"addresses":{"192.0.2.1":"lan"}},rows)
        self.assertFalse(out["complete"])
        self.assertEqual([dict(transport="tcp",scope="lan",port=8080,owner="unknown")],out["listeners"])
        self.assertNotIn("192.0.2.1",json.dumps(out))
        self.assertNotIn("9080",json.dumps(out))
        out=c.snapshot(registry,"host",{"addresses":{"192.0.2.1":"lan"},"owners":{"server":"API"}},rows)
        self.assertEqual("API",out["listeners"][0]["owner"])

    def test_mapped_owner_unregistered_port(self):
        registry={"endpoints":[dict(id="api",host="host",transport="tcp",port=8080,owner="API",status="active")]}
        rows=[dict(transport="tcp",port=9090,address="127.0.0.1",exe="server"),
              dict(transport="tcp",port=9091,address="127.0.0.1",exe="other")]
        out=c.snapshot(registry,"host",{"owners":{"server":"API"}},rows)
        self.assertEqual([dict(transport="tcp",scope="loopback",port=9090,owner="API",endpoint_id="api")],out["listeners"])

    def test_probe_does_not_use_network_in_test(self):
        ep=dict(id="api",host="host",transport="tcp",scope="loopback",port=8080,
                owner="API",status="active",tls=False,health={"path":"/health"})
        registry={"endpoints":[ep]}
        conn=MagicMock(); response=conn.getresponse.return_value; response.status=302
        with patch.object(c.http.client,"HTTPConnection",return_value=conn) as cls:
            receipt=c.probe_receipt(registry,"host","api")
            cls.assert_called_once_with("127.0.0.1",8080,timeout=2)
            conn.request.assert_called_once()
            self.assertEqual(("GET","/health"),conn.request.call_args.args)
            response.read.assert_not_called()
            self.assertEqual(302,receipt["status_code"])
        ep["scope"]="lan"
        with self.assertRaises(ValueError):
            c.probe_receipt(registry,"host","api")
        ep["scope"]="loopback";ep["health"]["path"]="/api/messages"
        with self.assertRaises(ValueError):
            c.probe_receipt(registry,"host","api")

    def test_socket_absence_not_listener(self):
        registry={"endpoints":[dict(id="unix",host="host",transport="unix",owner="API")]}
        with tempfile.TemporaryDirectory() as d:
            x=str(Path(d)/"missing")
            out=c.snapshot(registry,"host",{"sockets":{"unix":x}},[])
            self.assertEqual([],out["listeners"])
            self.assertEqual([dict(endpoint_id="unix",state="absent")],out["socket_presence"])
            self.assertNotIn(x,json.dumps(out))


if __name__=="__main__":
    unittest.main()
