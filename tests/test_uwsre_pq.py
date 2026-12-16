"""UWSRE phase 7: CBOM, TLS probe states, crypto-agility. Both poles for each."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from modules.pqc import agility as ag, cbom, tls_probe as tp  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
import uwsre_pq  # noqa: E402


def _repo(files):
    d = tempfile.mkdtemp()
    for n, t in files.items():
        p = os.path.join(d, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(t)
    return d


class Cbom(unittest.TestCase):
    def test_detects_vulnerable_pq_and_broken_with_evidence(self):
        d = _repo({"requirements.txt": "flask\ncryptography==41\n",
                   "app.py": "import hashlib\nh = hashlib.md5(b'x')\nkey = 'RSA-2048'\nk = 'ML-KEM-768'\n"})
        doc = cbom.build_cbom(d)
        self.assertEqual((doc["bomFormat"], doc["specVersion"]), ("CycloneDX", "1.6"))
        by = {(c["name"]): c for c in doc["components"]}
        self.assertEqual(by["MD5"]["evidence"]["occurrences"][0], {"location": "app.py", "line": 2})
        self.assertIn(cbom.Q_VULN, str(by["RSA"]["properties"]))
        self.assertIn(cbom.Q_PQ, str(by["ML-KEM"]["properties"]))
        self.assertEqual(by["cryptography"]["evidence"]["occurrences"][0]["location"], "requirements.txt")

    def test_clean_repo_empty_and_never_claims_safety(self):
        d = _repo({"index.html": "<h1>hola</h1>", "requirements.txt": "flask\n"})
        doc = cbom.build_cbom(d)
        self.assertEqual(doc["components"], [])
        self.assertIn("static-detection-only", json.dumps(doc))
        self.assertTrue(cbom.summarize(doc)["claim"].startswith("none:"))

    def test_skips_vendored_dirs(self):
        d = _repo({"node_modules/x/a.js": "RSA", "src/a.js": "const a = 1"})
        self.assertEqual(cbom.build_cbom(d)["components"], [])


# canned outputs of `openssl s_client`, the 3.2+ and 3.0 shapes
OUT_HYBRID = "Protocol  : TLSv1.3\nNegotiated TLS1.3 group: X25519MLKEM768\nVerification: OK\n"
OUT_CLASSIC = "Protocol  : TLSv1.3\nNegotiated TLS1.3 group: X25519\nVerification: OK\n"
OUT_HYBRID_BADCERT = "Protocol  : TLSv1.3\nNegotiated TLS1.3 group: X25519MLKEM768\nVerify return code: 18 (self-signed)\n"


def fake(can_offer, out):
    def run(argv, timeout):
        if "127.0.0.1:1" in argv:
            return (0, "ok") if can_offer else (1, "Error with command: \"-groups X25519MLKEM768\"")
        return 0, out
    return run


class Probe(unittest.TestCase):
    def test_non_owner_host_refused_and_nothing_run(self):
        called = []
        r = tp.probe("example.com", run=lambda a, t: called.append(a) or (0, ""), openssl="/bin/true")
        self.assertEqual(r["state"], tp.REFUSED)
        self.assertEqual(called, [])

    def test_owner_domain_allowed(self):
        d = tempfile.mkdtemp()
        al = os.path.join(d, "o.json")
        json.dump({"domains": ["Mi.Dominio.com"]}, open(al, "w"))
        self.assertTrue(tp.allowed("mi.dominio.com", al))
        self.assertFalse(tp.allowed("evil.mi.dominio.com", al))
        self.assertFalse(tp.allowed("anything.com", os.path.join(d, "missing.json")))

    def test_states_from_canned_output(self):
        k = dict(openssl="/bin/true")
        self.assertEqual(tp.probe("localhost", run=fake(True, OUT_HYBRID), **k)["state"], tp.HYBRID_VERIFIED)
        self.assertEqual(tp.probe("localhost", run=fake(True, OUT_CLASSIC), **k)["state"], tp.CLASSICAL)
        self.assertEqual(tp.probe("localhost", run=fake(False, OUT_CLASSIC), **k)["state"], tp.UNKNOWN_CANNOT_OFFER)
        # hybrid group with an unverified certificate is NOT verified
        self.assertEqual(tp.probe("localhost", run=fake(True, OUT_HYBRID_BADCERT), **k)["state"], tp.UNKNOWN)

    def test_unreachable(self):
        r = tp.probe("localhost", 1, run=fake(True, "connect:errno=111"), openssl="/bin/true")
        self.assertEqual(r["state"], tp.UNREACHABLE)

    @unittest.skipUnless(shutil.which("openssl"), "openssl missing")
    def test_real_s_server_on_localhost(self):
        d = tempfile.mkdtemp()
        cert, key = os.path.join(d, "c.pem"), os.path.join(d, "k.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                        "-keyout", key, "-out", cert, "-subj", "/CN=localhost", "-days", "1",
                        "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"], check=True, capture_output=True)
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        srv = subprocess.Popen(["openssl", "s_server", "-accept", str(port), "-cert", cert, "-key", key, "-tls1_3", "-www"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    socket.create_connection(("127.0.0.1", port), 0.2).close(); break
                except OSError:
                    time.sleep(0.1)
            good = tp.probe("127.0.0.1", port, ca_file=cert)
            bad = tp.probe("127.0.0.1", port)  # no CA: certificate must not verify
        finally:
            srv.kill()
        self.assertTrue(good["cert_verified"], good)
        self.assertIsNotNone(good["group"], good)
        # host openssl cannot offer ML-KEM here, so a classical result must be UNKNOWN, never CLASSICAL
        if not good["client_offered_hybrid"]:
            self.assertEqual(good["state"], tp.UNKNOWN_CANNOT_OFFER)
        self.assertFalse(bad["cert_verified"], bad)
        self.assertNotEqual(bad["state"], tp.HYBRID_VERIFIED)


class Agility(unittest.TestCase):
    def setUp(self):
        self.old = ag.Key("old", 1, ag.RETIRED, os.urandom(16))
        self.k2 = ag.Key("k2", 2, ag.ACTIVE, os.urandom(32))
        self.ring = ag.MemoryKeyring([self.old, self.k2])
        self.pol = ag.Policy()

    def test_roundtrip_and_context_binding(self):
        b = ag.encrypt(self.ring, self.pol, b"secret", b"ctx")
        self.assertEqual(ag.decrypt(self.ring, self.pol, b, b"ctx"), b"secret")
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(self.ring, self.pol, b, b"other")

    def test_header_tamper_and_algorithm_confusion(self):
        b = bytearray(ag.encrypt(self.ring, self.pol, b"x"))
        b[4] = 3  # claim ChaCha20 for an AES key
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(self.ring, self.pol, bytes(b))
        b[4] = 0  # alg id 0 / "none" never valid
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(self.ring, self.pol, bytes(b))

    def test_downgrade_refused_and_legacy_window_read_only(self):
        ring_old = ag.MemoryKeyring([ag.Key("old", 1, ag.ACTIVE, self.old.material)])
        blob = ag.encrypt(ring_old, ag.Policy(min_rank=1), b"legacy")
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(self.ring, self.pol, blob)
        self.assertEqual(ag.decrypt(self.ring, ag.Policy(legacy_decrypt_ranks=(1,)), blob), b"legacy")
        with self.assertRaises(ag.AgilityError):
            ag.encrypt(ring_old, self.pol, b"x")  # cannot write below the floor

    def test_revoked_and_unknown_key(self):
        b = ag.encrypt(self.ring, self.pol, b"x")
        self.ring.put(ag.Key("k2", 2, ag.REVOKED, self.k2.material))
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(self.ring, self.pol, b)
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(ag.MemoryKeyring([]), self.pol, b)

    def test_crash_matrix_leaves_everything_readable_and_resumable(self):
        r = uwsre_pq.agility_check()
        self.assertTrue(r["ok"], [x for x in r["results"] if not (x["readable_after_crash"] and x["complete_after_resume"])])
        self.assertEqual(r["cases"], 12)

    def test_control_a_naive_in_place_migration_loses_data(self):
        """Negative control: truncating the record before writing the new ciphertext is NOT crash safe."""
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.rec")
        open(p, "wb").write(ag.encrypt(self.ring, self.pol, b"data", b"a.rec"))
        open(p, "wb").close()  # crash window of a naive open('wb') rewrite
        with self.assertRaises(ag.AgilityError):
            ag.decrypt(self.ring, self.pol, open(p, "rb").read(), b"a.rec")


if __name__ == "__main__":
    unittest.main()


class B10(unittest.TestCase):
    def test_applicability_split(self):
        from modules.tower import baselines as bl
        ids = lambda p: {e["id"] for e in bl.security_entries_for(["web_surface", "web_surface:" + p])}
        self.assertIn("web_surface-sec-pq-inventory", ids("auth"))
        self.assertNotIn("web_surface-sec-pq-transport", ids("auth"))
        self.assertTrue({"web_surface-sec-pq-inventory", "web_surface-sec-pq-transport",
                         "web_surface-sec-crypto-agility"} <= ids("long_lived_confidential"))
        self.assertFalse({i for i in ids("static") if "pq" in i or "agility" in i})
