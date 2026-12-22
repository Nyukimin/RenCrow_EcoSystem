"""Collect local RenCrow port observations; offline by default. No credentials.

Usage: python scripts/collect_endpoint_snapshot.py --host HOST --topology private.json
Optional --probe ENDPOINT_ID makes one anonymous loopback health GET;
no redirects, response body, DNS, credentials or external network.
Optional private topology (outside Git):
{"addresses":{"<local LAN address>":"lan","<local tailnet address>":"tailnet"},
 "owners":{"<exact executable/process name>":"<registered owner>"},
 "sockets":{"<endpoint id>":"<absolute local Unix socket pathname>"}}
Only symbolic scope, mapped owner or "unknown", registered ports, and ports
of explicitly mapped owner executables are output. Unknown process names are not emitted.
Socket lstat establishes socket-file presence only, never listening. UDP is
treated as bound rather than application-ready. A wildcard includes any address.
No command line, process ID, environment, private path or raw address is emitted.
"""
import argparse
import http.client
import socket
import ssl
import ipaddress
import json
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(command):
    data = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, timeout=10, check=True, encoding="utf-8", errors="replace")
    return data.stdout


def windows_rows():
    script = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'; $out = @()
foreach ($proto in @('tcp','udp')) {
  try {
    if ($proto -eq 'tcp') { $rows = Get-NetTCPConnection -State Listen }
    else { $rows = Get-NetUDPEndpoint }
    foreach ($r in $rows) {
      $p = Get-Process -Id $r.OwningProcess -ErrorAction SilentlyContinue
      $out += [PSCustomObject]@{transport=$proto; address=$r.LocalAddress; port=$r.LocalPort; exe=$p.ProcessName}
    }
  } catch { $out += [PSCustomObject]@{transport=$proto; failed=$true} }
}
ConvertTo-Json -InputObject @($out) -Compress
"""
    return json.loads(run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]))


def split_local(value):
    addr, sep, port = value.rpartition(":")
    if not sep or not port.isdecimal():
        return None
    return addr.strip("[]"), int(port)


def parse_lsof(raw, proto):
    rows, exe = [], None
    for line in raw.splitlines():
        if line.startswith("c"):
            exe = line[1:]
        elif line.startswith("n"):
            local = split_local(line[1:].split("->", 1)[0])
            if local:
                rows.append(dict(transport=proto, address=local[0], port=local[1], exe=exe))
    return rows


def parse_ss(raw, proto):
    rows = []
    for line in raw.splitlines():
        bits = line.split(None, 5)
        # ss -H -ltnp/-lunp: State Recv-Q Send-Q Local Peer Process
        if len(bits) < 5:
            continue
        local = split_local(bits[3])
        if not local:
            continue
        process = re.search(r'\("([^"]+)"', bits[5]) if len(bits) > 5 else None
        rows.append(dict(transport=proto,address=local[0],port=local[1],
                         exe=process.group(1) if process else None))
    return rows


def collect_os():
    if sys.platform == "win32":
        return windows_rows()
    rows = []
    for proto in ("tcp", "udp"):
        try:
            if sys.platform == "darwin":
                cmd = ["/usr/sbin/lsof", "-nP", "-a", "-i" + proto.upper(), "-Fpcn"]
                if proto == "tcp":
                    cmd.append("-sTCP:LISTEN")
                # lsof return 1 can mean no rows or limited access; mark unknown.
                rows.extend(parse_lsof(run(cmd), proto))
            elif sys.platform.startswith("linux"):
                rows.extend(parse_ss(run(["ss", "-H", "-ltnp" if proto == "tcp" else "-lunp"]), proto))
            else:
                rows.append(dict(transport=proto, failed=True))
        except (OSError, subprocess.SubprocessError):
            rows.append(dict(transport=proto,failed=True))
    return rows


def scope_for(address, declared):
    if address in ("*", "0.0.0.0", "::"):
        return "wildcard"
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
        if ip.is_loopback or (getattr(ip, "ipv4_mapped", None) and ip.ipv4_mapped.is_loopback):
            return "loopback"
    except (ValueError, AttributeError):
        return None
    scope = declared.get(address)
    return scope if scope in ("lan", "tailnet") else None


def snapshot(registry, host, topology, rows):
    endpoints = [e for e in registry["endpoints"] if e["host"] == host]
    if not endpoints:
        raise ValueError("unknown host role")
    expected = {(e.get("transport"), e.get("port")) for e in endpoints}
    owners = topology.get("owners", {})
    addresses = topology.get("addresses", {})
    result = dict(host=host, complete=False, listeners=[], socket_presence=[], collection_notes=[])
    known_owners = {e["owner"] for e in endpoints}
    for row in rows:
        proto = row.get("transport")
        if row.get("failed"):
            result["collection_notes"].append(f"{proto} inventory unverified")
            continue
        port = row.get("port")
        actual_owner = owners.get(row.get("exe"))
        owner = actual_owner if actual_owner in known_owners else "unknown"
        declared = (proto, port) in expected
        if not declared and owner == "unknown":
            continue
        scope = scope_for(row.get("address"), addresses)
        if scope is None:
            result["collection_notes"].append(f"{proto}/{port} scope unverified")
            continue
        obs = dict(transport=proto,scope=scope,port=port,owner=owner)
        if not declared:
            # An unregistered port never becomes "OK" merely because the process
            # is mapped. Associate only an unambiguous *single* owner endpoint.
            candidates = [e for e in endpoints if e["transport"] == proto and
                          e["owner"] == owner and e.get("status") != "retired"]
            if len(candidates) == 1:
                obs["endpoint_id"] = candidates[0]["id"]
        if obs not in result["listeners"]:
            result["listeners"].append(obs)
    for ep in endpoints:
        if ep["transport"] != "unix":
            continue
        pathname = topology.get("sockets", {}).get(ep["id"])
        status = "unverified"
        if pathname and Path(pathname).is_absolute():
            try:
                status = "present" if stat.S_ISSOCK(Path(pathname).lstat().st_mode) else "not_socket"
            except FileNotFoundError:
                status = "absent"
            except OSError:
                pass
        result["socket_presence"].append(dict(endpoint_id=ep["id"],state=status))
    # Standard host inventory can omit processes due to privilege or platform
    # limitations. Never assert exhaustive visibility; a human may establish
    # complete coverage with a full separately validated inventory.
    result["collection_notes"].append("absence is unverified; OS visibility and process permissions can vary")
    return result


def probe_receipt(registry, host, endpoint_id):
    """One explicitly chosen, local-loopback TCP health request.

    Only conventional health paths are permitted; no URL argument, DNS, redirect
    following, token or request body. GET reads the response headers, not body.
    LAN/Tailnet/TLS identity verification may require operator-supplied receipts.
    """
    ep = next((e for e in registry["endpoints"] if e["id"] == endpoint_id
               and e["host"] == host), None)
    health = ep.get("health", {}) if ep else {}
    path = health.get("path")
    if (not ep or ep.get("transport") != "tcp" or ep.get("scope") != "loopback"
            or ep.get("status") == "retired" or type(ep.get("tls")) is not bool
            or path not in ("/health", "/health/live", "/health/ready", "/ready", "/healthz", "/readyz")
            or type(ep.get("port")) is not int or not 1 <= ep["port"] <= 65535):
        raise ValueError("target is not an eligible existing loopback health endpoint")
    receipt = {"endpoint_id": endpoint_id, "path": path}
    conn = None
    try:
        if ep["tls"]:
            conn = http.client.HTTPSConnection("127.0.0.1", ep["port"], timeout=2,
                                              context=ssl.create_default_context())
        else:
            conn = http.client.HTTPConnection("127.0.0.1", ep["port"], timeout=2)
        conn.request("GET", path, headers={"Connection":"close","Accept":"application/json"})
        response = conn.getresponse()
        receipt["status_code"] = response.status
        if ep["tls"]:
            receipt["tls_verified"] = True
        response.close()
    except ConnectionRefusedError:
        receipt["error"] = "connection_refused"
    except (ssl.SSLError, ssl.CertificateError):
        receipt["error"] = "tls"
    except (TimeoutError, socket.timeout):
        receipt["error"] = "timeout"
    except (OSError, http.client.HTTPException):
        receipt["error"] = "unreachable"
    finally:
        if conn is not None:
            conn.close()
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--registry", type=Path, default=ROOT/"config"/"endpoints.json")
    parser.add_argument("--topology", type=Path, help="private symbolic mapping; no credentials")
    parser.add_argument("--probe", metavar="ENDPOINT_ID", help="optional one anonymous loopback health GET")
    args = parser.parse_args(argv)
    try:
        registry = json.loads(args.registry.read_text(encoding="utf-8-sig"))
        topology = json.loads(args.topology.read_text(encoding="utf-8-sig")) if args.topology else {}
        result = snapshot(registry,args.host,topology,collect_os())
        if args.probe:
            result["receipts"] = [probe_receipt(registry,args.host,args.probe)]
        print(json.dumps(result,ensure_ascii=True,indent=2))
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        print("Local snapshot unavailable or invalid; no credentials or raw inventory emitted.",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
