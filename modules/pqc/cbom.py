"""CycloneDX 1.6 cryptographic bill of materials (CBOM) from dependency manifests and code.

Static detection only. A CBOM lists what the repository *references*; it never says a system is protected.
Every component carries its evidence (file:line) and a `quantum` classification that is about the primitive,
not about whether the deployment is safe."""
from __future__ import annotations

import json
import os
import re

SCHEMA = "uwsre-cbom/1"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".planning", ".claude"}
CODE_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".java", ".rs", ".rb", ".php", ".cs", ".kt"}
MAX_BYTES = 1_000_000

# quantum classes: the primitive's exposure to a cryptographically relevant quantum computer (CRQC)
Q_VULN = "quantum-vulnerable-public-key"      # Shor
Q_PQ = "post-quantum-primitive"                # FIPS 203/204/205 family
Q_SYM = "symmetric-or-hash-key-size-dependent"  # Grover halves effective strength; needs key/digest size
Q_BROKEN = "classically-broken"

ALGS = [  # (name, regex, primitive, quantum class)
    ("RSA", r"\bRSA\b|rsa[-_ ]?(?:2048|3072|4096|oaep|pss)|generate_private_key\(\s*public_exponent|RSA_generate_key", "pke/signature", Q_VULN),
    ("ECDSA", r"\bECDSA\b|\bsecp256r1\b|\bsecp384r1\b|\bprime256v1\b|P-256|P-384", "signature", Q_VULN),
    ("ECDH", r"\bECDH\b|\bECDHE\b", "key-agree", Q_VULN),
    ("X25519", r"\bX25519\b|\bx25519\b", "key-agree", Q_VULN),
    ("Ed25519", r"\bEd25519\b|\bed25519\b", "signature", Q_VULN),
    ("DH", r"\bDiffie-?Hellman\b|\bDHE\b|dh\.generate_parameters", "key-agree", Q_VULN),
    ("ML-KEM", r"\bML-?KEM\b|\bKyber\b|X25519MLKEM768|mlkem", "kem", Q_PQ),
    ("ML-DSA", r"\bML-?DSA\b|\bDilithium\b", "signature", Q_PQ),
    ("SLH-DSA", r"\bSLH-?DSA\b|\bSPHINCS", "signature", Q_PQ),
    ("AES", r"\bAES[-_ ]?(?:128|192|256)?\b|AESGCM", "block-cipher/ae", Q_SYM),
    ("ChaCha20-Poly1305", r"ChaCha20|Poly1305", "stream-cipher/ae", Q_SYM),
    ("SHA-2", r"\bSHA-?(?:224|256|384|512)\b|sha256|sha512", "hash", Q_SYM),
    ("SHA-1", r"\bSHA-?1\b|\bsha1\b|hashlib\.sha1", "hash", Q_BROKEN),
    ("MD5", r"\bMD5\b|hashlib\.md5|\bmd5\b", "hash", Q_BROKEN),
    ("DES", r"\b3DES\b|\bTripleDES\b|\bDES\b", "block-cipher", Q_BROKEN),
    ("RC4", r"\bRC4\b|\bARC4\b", "stream-cipher", Q_BROKEN),
]
_ALG_RES = [(n, re.compile(rx), p, q) for n, rx, p, q in ALGS]

# dependency name -> algorithms it can bring. Presence of a library is not use of an algorithm: marked `library`.
LIBS = {
    "cryptography": "general crypto library", "pycryptodome": "general crypto library", "pycryptodomex": "general crypto library",
    "pyopenssl": "TLS/X.509", "pynacl": "NaCl (X25519/Ed25519/XSalsa20)", "paramiko": "SSH", "pyjwt": "JWT signing",
    "python-jose": "JOSE/JWT", "jsonwebtoken": "JWT signing", "jose": "JOSE/JWT", "bcryptjs": "password hashing",
    "bcrypt": "password hashing", "argon2-cffi": "password hashing", "node-forge": "RSA/TLS/X.509", "crypto-js": "AES/SHA",
    "tweetnacl": "X25519/Ed25519", "liboqs-python": "post-quantum (liboqs)", "oqs": "post-quantum (liboqs)",
    "pqcrypto": "post-quantum", "@noble/post-quantum": "post-quantum", "@noble/curves": "elliptic curves",
    "@noble/hashes": "hashes", "golang.org/x/crypto": "Go crypto", "github.com/cloudflare/circl": "post-quantum (circl)",
}


def _norm(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def _manifest_deps(path: str, text: str) -> list:
    base = os.path.basename(path).lower()
    out = []
    if base.startswith("requirements") and base.endswith(".txt"):
        for i, ln in enumerate(text.splitlines(), 1):
            m = re.match(r"\s*([A-Za-z0-9_.\-]+)\s*(?:[=<>!~].*)?$", ln.split("#")[0])
            if m:
                out.append((_norm(m.group(1)), i))
    elif base == "package.json":
        try:
            d = json.loads(text)
        except ValueError:
            return out
        names = set()
        for k in ("dependencies", "devDependencies", "peerDependencies"):
            names |= set((d.get(k) or {}).keys())
        for n in names:
            m = re.search(r'"%s"\s*:' % re.escape(n), text)
            out.append((_norm(n), text[:m.start()].count("\n") + 1 if m else 1))
    elif base == "go.mod":
        for i, ln in enumerate(text.splitlines(), 1):
            m = re.match(r"\s*(?:require\s+)?([\w./\-]+)\s+v[\w.\-+]+", ln)
            if m:
                out.append((_norm(m.group(1)), i))
    elif base == "pyproject.toml":
        for i, ln in enumerate(text.splitlines(), 1):
            m = re.match(r'\s*"?([A-Za-z0-9_.\-]+)"?\s*(?:[=<>!~\[].*)?,?\s*$', ln)
            if m and _norm(m.group(1)) in LIBS:
                out.append((_norm(m.group(1)), i))
    return out


def _walk(repo: str):
    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for f in sorted(files):
            yield os.path.join(root, f)


def scan(repo: str) -> dict:
    """Return {'libraries': [...], 'algorithms': [...]} with file:line evidence."""
    libs, algs = [], []
    for p in _walk(repo):
        rel = os.path.relpath(p, repo).replace(os.sep, "/")
        ext = os.path.splitext(p)[1].lower()
        base = os.path.basename(p).lower()
        is_manifest = base in {"package.json", "go.mod", "pyproject.toml"} or (base.startswith("requirements") and base.endswith(".txt"))
        if not (is_manifest or ext in CODE_EXT):
            continue
        try:
            if os.path.getsize(p) > MAX_BYTES:
                continue
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if is_manifest:
            for name, line in _manifest_deps(p, text):
                if name in LIBS:
                    libs.append({"name": name, "role": LIBS[name], "file": rel, "line": line})
        if ext in CODE_EXT:
            for i, ln in enumerate(text.splitlines(), 1):
                for n, rx, prim, q in _ALG_RES:
                    if rx.search(ln):
                        algs.append({"algorithm": n, "primitive": prim, "quantum": q, "file": rel, "line": i})
    return {"libraries": libs, "algorithms": algs}


def build_cbom(repo: str) -> dict:
    found = scan(repo)
    comps = []
    for a in found["algorithms"]:
        comps.append({
            "type": "cryptographic-asset", "bom-ref": "alg:%s:%s:%d" % (a["algorithm"], a["file"], a["line"]),
            "name": a["algorithm"],
            "cryptoProperties": {"assetType": "algorithm", "algorithmProperties": {"primitive": a["primitive"]}},
            "evidence": {"occurrences": [{"location": a["file"], "line": a["line"]}]},
            "properties": [{"name": "uwsre:quantum", "value": a["quantum"]}, {"name": "uwsre:detection", "value": "static-pattern"}],
        })
    for l in found["libraries"]:
        comps.append({
            "type": "library", "bom-ref": "lib:%s:%s" % (l["name"], l["file"]), "name": l["name"],
            "description": l["role"],
            "evidence": {"occurrences": [{"location": l["file"], "line": l["line"]}]},
            "properties": [{"name": "uwsre:detection", "value": "manifest-listing"}],
        })
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
            "metadata": {"properties": [{"name": "uwsre:schema", "value": SCHEMA},
                                        {"name": "uwsre:assessment", "value": "static-detection-only"}]},
            "components": comps}


def summarize(cbom: dict) -> dict:
    by = {}
    for c in cbom.get("components", []):
        for p in c.get("properties", []):
            if p["name"] == "uwsre:quantum":
                by[p["value"]] = by.get(p["value"], 0) + 1
    return {"components": len(cbom.get("components", [])), "by_quantum_class": by,
            "claim": "none: static detection never establishes that a deployment is quantum-safe"}
