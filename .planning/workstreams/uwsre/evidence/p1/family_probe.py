import os, sys, tempfile
os.environ["CPP_TOWER_STATE_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, ".")
from modules.gsd_x import cli
PROMPTS = [
    "haz una web para un restaurante",
    "build a vite static landing page",
    "build an express api with login and postgres and file uploads",
    "tengo un cliente portal con auth, usa Django",
    "que hora es",
]
for p in PROMPTS:
    b = cli.family_block(p, {"session_id": ""})
    heads = [l[:70] for l in b.splitlines() if l.startswith("Family baseline")]
    sec = [l for l in b.splitlines() if l.startswith("- [") and any(k in l.lower() for k in ("secur", "secret", "auth", "private"))]
    print(repr(p), "->", len(b), "chars;", heads, "| security-ish rules shown:", len(sec))
