#!/usr/bin/env python3
"""Ledger-enforcing wrapper around the Higgsfield CLI (account credits only).

Hard rules enforced here (mission brief, Owner 2026-12-01):
  * generation goes through the `higgsfield` CLI logged in to the Owner's ACCOUNT
    (checked: `account status` must report a plan and a credit balance); never an API key;
  * at most STILL_CAP image generations before the look review;
  * NO video/audio/3d job type until deliver/OWNER-LOOK-DECISION.md exists, says
    "LOOK: APPROVED" and names "VIDEO BUDGET:";
  * every generation, accepted or rejected, is a row in higgsfield_ledger.jsonl
    (append-only; verdicts are further rows, never edits).
It never reads ~/.config/higgsfield.

Usage:
  hf_gen.py cost  <model> --prompt-file F [--aspect 16:9] [--resolution 2k]
  hf_gen.py create <model> --prompt-file F --out NAME [--aspect ..] [--resolution ..] [--ref PATH]...
  hf_gen.py verdict <row_id> accepted|rejected --reason TEXT
  hf_gen.py summary
  hf_gen.py --selftest
"""
import argparse, hashlib, json, os, re, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
LEDGER = os.environ.get("HF_LEDGER", os.path.join(os.getcwd(), "higgsfield_ledger.jsonl"))
DECISION = os.environ.get("HF_DECISION_FILE", os.path.join(os.getcwd(), "OWNER-LOOK-DECISION.md"))
WORK = os.environ.get("HF_WORK_DIR", os.path.join(os.getcwd(), "gen"))
STILL_CAP = int(os.environ.get("HF_STILL_CAP", "24"))
# Host-portable: explicit HF_CLI, then PATH, then the GEX44 npm-global install where it was first used.
HF = os.environ.get("HF_CLI") or __import__("shutil").which("higgsfield") or os.path.expanduser("~/.npm-global/bin/higgsfield")


class Refusal(Exception):
    pass


def cli(args, timeout=900):
    """Run the higgsfield CLI. Tests replace this via the module global."""
    p = subprocess.run([HF] + args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def rows():
    if not os.path.exists(LEDGER):
        return []
    out = []
    for ln in open(LEDGER, encoding="utf-8"):
        ln = ln.strip()
        if ln:
            out.append(json.loads(ln))
    return out


def append(row):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def decision_allows_video(path=None):
    path = path or DECISION
    if not os.path.exists(path):
        return False
    t = open(path, encoding="utf-8").read()
    return bool(re.search(r"^LOOK:\s*APPROVED\b", t, re.M) and re.search(r"^VIDEO BUDGET:\s*\S+", t, re.M))


def model_type(model):
    rc, out, err = cli(["model", "list", "--json"], timeout=120)
    if rc != 0:
        raise Refusal("cannot list models (rc=%s): refuse rather than guess the job type" % rc)
    for m in json.loads(out):
        if m.get("job_type") == model:
            return m.get("type")
    raise Refusal("unknown model %r: refuse" % model)


def account():
    rc, out, err = cli(["account", "status", "--json"], timeout=60)
    if rc != 0:
        raise Refusal("not logged in to an account (account status rc=%s): BLOCKED, no API fallback" % rc)
    d = json.loads(out)
    if "credits" not in d or not d.get("subscription_plan_type"):
        raise Refusal("account status lacks credits/plan: cannot prove account-credit billing: BLOCKED")
    return float(d["credits"]), d["subscription_plan_type"]


def check_gate(model, decision_path=None, ledger_rows=None):
    t = model_type(model)
    n_img = sum(1 for r in (rows() if ledger_rows is None else ledger_rows) if r.get("kind") == "generation" and r.get("type") == "image")
    if t != "image" and not decision_allows_video(decision_path):
        raise Refusal("model %s is type %r: no non-image generation before OWNER-LOOK-DECISION.md approves the look and names a video budget" % (model, t))
    if t == "image" and n_img >= STILL_CAP and not decision_allows_video(decision_path):
        raise Refusal("still cap %d reached (%d rows): park for the look review" % (STILL_CAP, n_img))
    return t


def urls_in(obj):
    found = []
    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and re.match(r"https://\S+\.(png|jpe?g|webp)(\?\S*)?$", o, re.I):
            found.append(o)
    walk(obj)
    return found


def cmd_cost(a):
    prompt = open(a.prompt_file, encoding="utf-8").read()
    cmd = ["generate", "cost", a.model, "--prompt", prompt, "--json"]
    for k in ("aspect_ratio", "resolution"):
        v = getattr(a, k, None)
        if v:
            cmd += ["--" + k, v]
    rc, out, err = cli(cmd, timeout=120)
    print(out.strip() or err.strip())
    return rc


def cmd_create(a):
    t = check_gate(a.model)
    before, plan = account()
    prompt = open(a.prompt_file, encoding="utf-8").read()
    phash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
    cmd = ["generate", "create", a.model, "--prompt", prompt, "--wait", "--wait-timeout", "10m", "--json"]
    if a.aspect:
        cmd += ["--aspect_ratio", a.aspect]
    if a.resolution:
        cmd += ["--resolution", a.resolution]
    for r in a.ref or []:
        cmd += ["--image-references", r]
    rid = "g%03d" % (1 + sum(1 for r in rows() if r.get("kind") == "generation"))
    # row is written BEFORE the call result is trusted: a crash still leaves a trace
    append({"kind": "generation", "id": rid, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "model": a.model, "type": t, "prompt_sha256_16": phash, "prompt_file": os.path.relpath(a.prompt_file, REPO) if os.path.abspath(a.prompt_file).startswith(REPO) else a.prompt_file,
            "inputs": a.ref or [], "credits_before": before, "plan": plan, "status": "submitted", "verdict": "pending-review"})
    rc, out, err = cli(cmd, timeout=900)
    after = account()[0]
    asset = None
    status = "failed"
    if rc == 0:
        try:
            urls = urls_in(json.loads(out))
        except ValueError:
            urls = []
        if urls:
            os.makedirs(WORK, exist_ok=True)
            ext = os.path.splitext(urls[0].split("?")[0])[1] or ".png"
            asset = os.path.join(WORK, "%s-%s%s" % (rid, a.out, ext))
            urllib.request.urlretrieve(urls[0], asset)
            status = "done"
    append({"kind": "result", "id": rid, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": status, "credits_after": after, "cost": round(before - after, 4), "asset": asset, "rc": rc,
            "stderr_tail": err.strip()[-300:]})
    print(json.dumps({"id": rid, "status": status, "asset": asset, "cost": round(before - after, 4), "credits_after": after}))
    return 0 if status == "done" else 1


def cmd_verdict(a):
    ids = {r["id"] for r in rows() if r.get("kind") == "generation"}
    if a.row_id not in ids:
        raise Refusal("no such row %s" % a.row_id)
    append({"kind": "verdict", "id": a.row_id, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "verdict": a.verdict, "reason": a.reason})
    return 0


def cmd_summary(a):
    gens = [r for r in rows() if r.get("kind") == "generation"]
    res = {r["id"]: r for r in rows() if r.get("kind") == "result"}
    cost = sum(r.get("cost", 0) for r in res.values())
    print(json.dumps({"generations": len(gens), "still_cap": STILL_CAP, "credits_spent": round(cost, 4),
                      "failed": sum(1 for r in res.values() if r.get("status") != "done")}))
    return 0


def selftest():
    global LEDGER, cli
    import tempfile
    real_cli, real_ledger = cli, LEDGER
    # The system temp dir, not a host-specific folder (the GEX44 ~/tmp-cwcine broke the selftest on Windows).
    tmp = tempfile.mkdtemp(prefix="hfself-")
    LEDGER = os.path.join(tmp, "l.jsonl")
    models = [{"job_type": "img1", "type": "image"}, {"job_type": "vid1", "type": "video"}]
    def fake(args, timeout=0):
        if args[:2] == ["model", "list"]:
            return 0, json.dumps(models), ""
        if args[:2] == ["account", "status"]:
            return 0, json.dumps({"credits": 100.0, "subscription_plan_type": "ultra"}), ""
        return 0, "{}", ""
    cli = fake
    ok = True
    def expect(name, fn, refuse):
        nonlocal ok
        try:
            fn(); got = False
        except Refusal:
            got = True
        good = (got == refuse)
        ok &= good
        print(("ok   " if good else "FAIL ") + name)
    nodec = os.path.join(tmp, "none.md")
    appr = os.path.join(tmp, "dec.md"); open(appr, "w").write("LOOK: APPROVED\nVIDEO BUDGET: 100 credits\n")
    vague = os.path.join(tmp, "vague.md"); open(vague, "w").write("LOOK: APPROVED\n")
    expect("video refused without decision file", lambda: check_gate("vid1", nodec, []), True)
    expect("video refused when approved but no budget (negative control)", lambda: check_gate("vid1", vague, []), True)
    expect("video allowed with approval + budget (positive control)", lambda: check_gate("vid1", appr, []), False)
    expect("image allowed under cap", lambda: check_gate("img1", nodec, [{"kind": "generation", "type": "image"}] * 23), False)
    expect("image refused at cap", lambda: check_gate("img1", nodec, [{"kind": "generation", "type": "image"}] * 24), True)
    expect("unknown model refused", lambda: check_gate("nope", nodec, []), True)
    cli = lambda a, timeout=0: (1, "", "not logged in")
    expect("no account -> BLOCKED", account, True)
    cli = lambda a, timeout=0: (0, json.dumps({"credits": 5}), "")
    expect("no plan reported -> BLOCKED", account, True)
    cli, LEDGER = real_cli, real_ledger
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("cost", "create"):
        p = sub.add_parser(name)
        p.add_argument("model"); p.add_argument("--prompt-file", required=True)
        p.add_argument("--aspect"); p.add_argument("--resolution")
        if name == "create":
            p.add_argument("--out", required=True); p.add_argument("--ref", action="append")
    p = sub.add_parser("verdict"); p.add_argument("row_id"); p.add_argument("verdict", choices=["accepted", "rejected"]); p.add_argument("--reason", required=True)
    sub.add_parser("summary")
    a = ap.parse_args()
    try:
        return {"cost": cmd_cost, "create": cmd_create, "verdict": cmd_verdict, "summary": cmd_summary}[a.cmd](a)
    except Refusal as e:
        print("REFUSED: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
