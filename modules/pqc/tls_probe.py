"""TLS key-exchange probe: reports the group the server negotiated, for Owner domains only.

States are kept distinct and never collapse to "quantum-safe":
  HYBRID_VERIFIED              a hybrid ML-KEM group was negotiated AND the certificate chain verified
  CLASSICAL                    the client DID offer a hybrid group and the server chose a classical one
  UNKNOWN_CLIENT_CANNOT_OFFER  this client cannot offer a hybrid group, so a classical result says nothing about the server
  UNKNOWN                      connected but the group or the verification could not be read
  REFUSED                      host is not localhost and not on the Owner allowlist; no packet was sent
  UNREACHABLE                  no TLS session"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

HYBRID_GROUPS = ("X25519MLKEM768", "SecP256r1MLKEM768", "SecP384r1MLKEM1024", "X25519Kyber768Draft00")
OFFER = "X25519MLKEM768:X25519:secp256r1"
LOCAL = {"localhost", "127.0.0.1", "::1"}
ALLOWLIST = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "vault", "security", "owner_domains.json"))

HYBRID_VERIFIED, CLASSICAL = "HYBRID_VERIFIED", "CLASSICAL"
UNKNOWN_CANNOT_OFFER, UNKNOWN = "UNKNOWN_CLIENT_CANNOT_OFFER", "UNKNOWN"
REFUSED, UNREACHABLE = "REFUSED", "UNREACHABLE"


def _is_ip(host: str) -> bool:
    import ipaddress
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def owner_domains(path: str = ALLOWLIST) -> set:
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    items = d.get("domains", []) if isinstance(d, dict) else d
    return {str(x).strip().lower() for x in items if str(x).strip()}


def allowed(host: str, allowlist_path: str = ALLOWLIST) -> bool:
    h = host.strip().lower()
    return h in LOCAL or h in owner_domains(allowlist_path)


def _run(argv: list, timeout: float) -> tuple:
    try:
        p = subprocess.run(argv, input=b"", capture_output=True, timeout=timeout)
        return p.returncode, (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except OSError as e:
        return 127, str(e)


def parse(out: str) -> dict:
    """Read the negotiated group and verification result from `openssl s_client` text."""
    grp = None
    m = re.search(r"Negotiated TLS1\.3 group:\s*(\S+)", out)
    if m:
        grp = m.group(1)
    else:
        m = re.search(r"Server Temp Key:\s*([^,\s]+)", out)
        if m:
            grp = m.group(1)
    verified = bool(re.search(r"Verification: OK|Verify return code: 0 \(ok\)", out))
    return {"group": grp, "cert_verified": verified, "connected": bool(re.search(r"Protocol\s*:|New, TLSv|Cipher is", out))}


def client_can_offer(openssl: str, timeout: float = 10, run=_run) -> bool:
    """True only if this client accepts the hybrid group on the command line. A failure here means we cannot offer it."""
    rc, out = run([openssl, "s_client", "-groups", "X25519MLKEM768", "-connect", "127.0.0.1:1"], timeout)
    return not re.search(r"Error with command|unknown group|unsupported group|no supported groups|Invalid|invalid", out)


def probe(host: str, port: int = 443, ca_file: str | None = None, timeout: float = 15,
          allowlist_path: str = ALLOWLIST, openssl: str | None = None, run=_run) -> dict:
    res = {"host": host, "port": port, "state": UNKNOWN, "group": None, "cert_verified": False, "client_offered_hybrid": False,
           "claim": "key-exchange group observed on this connection only; says nothing about other paths or endpoints"}
    if not allowed(host, allowlist_path):
        res.update(state=REFUSED, reason="host is not localhost and not in the Owner domain allowlist; nothing was sent")
        return res
    ossl = openssl or shutil.which("openssl")
    if not ossl:
        res.update(state=UNKNOWN, reason="openssl not found")
        return res
    can = client_can_offer(ossl, 10, run)
    res["client_offered_hybrid"] = can
    argv = [ossl, "s_client", "-connect", "%s:%d" % (host, port), "-servername", host, "-verify_return_error",
            "-verify_ip" if _is_ip(host) else "-verify_hostname", host]
    if ca_file:
        argv += ["-CAfile", ca_file]
    argv += ["-groups", OFFER if can else "X25519:secp256r1"]
    rc, out = run(argv, timeout)
    info = parse(out)
    res.update(group=info["group"], cert_verified=info["cert_verified"])
    if not info["connected"] and not info["group"]:
        res.update(state=UNREACHABLE, reason=(out.strip().splitlines() or ["no output"])[-1][:200])
        return res
    g = info["group"]
    if g is None:
        res.update(state=UNKNOWN, reason="negotiated group not present in client output")
    elif g in HYBRID_GROUPS:
        if info["cert_verified"]:
            res["state"] = HYBRID_VERIFIED
        else:
            res.update(state=UNKNOWN, reason="hybrid group negotiated but the certificate chain did not verify")
    elif not can:
        res.update(state=UNKNOWN_CANNOT_OFFER, reason="client cannot offer a hybrid group; classical result is not evidence about the server")
    else:
        res["state"] = CLASSICAL
    return res
