"""Crypto-agility pattern: AEAD envelope with algorithm and key ids, rotation, downgrade and algorithm-confusion
prevention, and an interruption-safe resumable migration. The Keyring is an interface; this adds no KMS."""
from __future__ import annotations

import os
import struct
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

MAGIC = b"UWE1"
# alg id -> (name, key bytes, strength rank). Id 0 is reserved and never valid ("none" must not exist).
ALGS = {1: ("AES-128-GCM", 16, 1), 2: ("AES-256-GCM", 32, 2), 3: ("CHACHA20-POLY1305", 32, 2)}
ACTIVE, RETIRED, REVOKED = "active", "retired", "revoked"


class AgilityError(Exception):
    pass


@dataclass(frozen=True)
class Key:
    key_id: str
    alg: int
    state: str
    material: bytes


class Keyring:
    """Interface. A real deployment backs this with its existing KMS/HSM; nothing here stores keys durably."""
    def get(self, key_id: str) -> Key | None: raise NotImplementedError
    def active(self) -> Key | None: raise NotImplementedError


class MemoryKeyring(Keyring):
    def __init__(self, keys=()):
        self._k = {k.key_id: k for k in keys}

    def put(self, k: Key) -> None:
        self._k[k.key_id] = k

    def get(self, key_id):
        return self._k.get(key_id)

    def active(self):
        act = [k for k in self._k.values() if k.state == ACTIVE]
        if len(act) != 1:
            raise AgilityError("exactly one active key is required, found %d" % len(act))
        return act[0]


@dataclass(frozen=True)
class Policy:
    min_rank: int = 2                    # floor: ciphertext or keys below this strength are refused (downgrade prevention)
    legacy_decrypt_ranks: tuple = ()     # ranks still readable during a migration window, never writable


def _aead(alg: int, material: bytes):
    if alg not in ALGS or len(material) != ALGS[alg][1]:
        raise AgilityError("key material does not match its algorithm")
    return ChaCha20Poly1305(material) if alg == 3 else AESGCM(material)


def _header(alg: int, key_id: str) -> bytes:
    kid = key_id.encode("utf-8")
    if not 0 < len(kid) < 256:
        raise AgilityError("key id length")
    return MAGIC + bytes([alg, len(kid)]) + kid


def encrypt(ring: Keyring, policy: Policy, plaintext: bytes, context: bytes = b"") -> bytes:
    k = ring.active()
    if k.alg not in ALGS or ALGS[k.alg][2] < policy.min_rank:
        raise AgilityError("active key is below the policy floor; refusing to write weaker ciphertext")
    hdr = _header(k.alg, k.key_id)
    nonce = os.urandom(12)
    # algorithm id and key id are bound as AAD, so editing the header invalidates the tag
    return hdr + nonce + _aead(k.alg, k.material).encrypt(nonce, plaintext, hdr + context)


def parse_header(blob: bytes) -> tuple:
    if len(blob) < 8 or blob[:4] != MAGIC:
        raise AgilityError("not an envelope")
    alg, ln = blob[4], blob[5]
    if alg not in ALGS:
        raise AgilityError("unknown algorithm id %d" % alg)
    kid = blob[6:6 + ln]
    if len(kid) != ln:
        raise AgilityError("truncated header")
    return alg, kid.decode("utf-8", "replace"), blob[:6 + ln], blob[6 + ln:]


def decrypt(ring: Keyring, policy: Policy, blob: bytes, context: bytes = b"") -> bytes:
    alg, kid, hdr, rest = parse_header(blob)
    k = ring.get(kid)
    if k is None:
        raise AgilityError("unknown key id")
    if k.state == REVOKED:
        raise AgilityError("key is revoked")
    if k.alg != alg:                       # algorithm confusion: the header may not choose the algorithm for a key
        raise AgilityError("algorithm in header does not match the key's bound algorithm")
    rank = ALGS[alg][2]
    if rank < policy.min_rank and rank not in policy.legacy_decrypt_ranks:
        raise AgilityError("algorithm below the policy floor")
    if len(rest) < 28:
        raise AgilityError("truncated ciphertext")
    try:
        return _aead(alg, k.material).decrypt(rest[:12], rest[12:], hdr + context)
    except InvalidTag as e:
        raise AgilityError("authentication failed") from e


# ---- interruption-safe migration -------------------------------------------------------------------------------
STEPS = ("after_read", "after_decrypt", "after_tmp_write", "after_replace")


class Crash(Exception):
    """Injected interruption (tests only)."""


def needs_migration(ring: Keyring, blob: bytes) -> bool:
    alg, kid, _h, _r = parse_header(blob)
    a = ring.active()
    return not (kid == a.key_id and alg == a.alg)


def migrate_dir(directory: str, ring: Keyring, policy: Policy, crash=None) -> dict:
    """Re-encrypt every `*.rec` under the active key. Per-record atomic (tmp + replace); the state of each file is its
    own progress marker, so a crash at any step leaves every record readable and a re-run finishes the job. Idempotent."""
    done = skipped = 0
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".rec"):
            continue
        path = os.path.join(directory, name)
        blob = open(path, "rb").read()
        if crash:
            crash("after_read", name)
        if not needs_migration(ring, blob):
            skipped += 1
            continue
        pt = decrypt(ring, policy, blob, name.encode())
        if crash:
            crash("after_decrypt", name)
        new = encrypt(ring, policy, pt, name.encode())
        tmp = path + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(new)
            fh.flush()
            os.fsync(fh.fileno())
        if crash:
            crash("after_tmp_write", name)
        os.replace(tmp, path)
        if crash:
            crash("after_replace", name)
        done += 1
    for name in os.listdir(directory):           # a leftover tmp from a crash is never trusted; the original still stands
        if name.endswith(".rec.tmp"):
            os.unlink(os.path.join(directory, name))
    return {"migrated": done, "already_current": skipped}
