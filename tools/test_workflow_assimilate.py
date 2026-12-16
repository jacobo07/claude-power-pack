"""Gates for tools/workflow_assimilate.py. Fixtures are written here (our own, synthetic); no third-party workflow.
Run: python -m pytest -q tools/test_workflow_assimilate.py   (or python tools/test_workflow_assimilate.py)
Each clause has a negative control: a broken input that must change the verdict."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workflow_assimilate as W  # noqa: E402

TOOL = Path(__file__).resolve().parent / "workflow_assimilate.py"
CANARY = "CANARY-9f3a71-zz"   # stands in for a credential: must never reach the report


def n8n(extra_nodes=(), extra_conn=None):
    nodes = [
        {"name": "form_trigger", "type": "n8n-nodes-base.formTrigger", "parameters": {}},
        {"name": "note1", "type": "n8n-nodes-base.stickyNote", "parameters": {"content": "private note text"}},
        {"name": "write_captions", "type": "@n8n/n8n-nodes-langchain.agent",
         "parameters": {"text": "Please write exactly 10 captions about the lantern.\n1. one\n2. two\n3. three\n4. four\n5. five\n6. six\n7. seven\n8. eight"}},
        {"name": "fetch_image", "type": "n8n-nodes-base.httpRequest",
         "parameters": {"url": f"https://api.example-host.test/v1/hidden/path?k={CANARY}", "headers": {"x-auth": CANARY}}},
        {"name": "resize_image", "type": "n8n-nodes-base.editImage", "parameters": {"width": 1000, "height": 1000, "aspect_ratio": "9:16"}},
        {"name": "wait", "type": "n8n-nodes-base.wait", "parameters": {"amount": 5}},
        {"name": "check_status", "type": "n8n-nodes-base.if", "parameters": {}},
        {"name": "run_code", "type": "n8n-nodes-base.code", "parameters": {"jsCode": f"const k='{CANARY}'; return eval(k);"}},
        *extra_nodes,
    ]
    conn = {"form_trigger": {"main": [[{"node": "write_captions"}]]},
            "write_captions": {"main": [[{"node": "fetch_image"}]]},
            "fetch_image": {"main": [[{"node": "resize_image"}]]},
            "resize_image": {"main": [[{"node": "wait"}]]},
            "wait": {"main": [[{"node": "check_status"}]]},
            "check_status": {"main": [[{"node": "wait"}, {"node": "run_code"}]]}}
    conn.update(extra_conn or {})
    return {"name": "synthetic", "nodes": nodes, "connections": conn}


def write(tmp_path, obj, name="wf.json"):
    p = tmp_path / name
    p.write_text(json.dumps(obj))
    return str(p)


@pytest.fixture
def rep(tmp_path):
    return W.analyse(write(tmp_path, n8n()))


def test_inventory_and_triggers(rep):
    assert rep["inventory"]["nodes"] == 8 and rep["triggers"] == ["form_trigger"] and rep["dialect"] == "n8n"
    assert rep["inventory"]["families"]["llm"] == 1 and rep["inventory"]["families"]["note"] == 1


def test_hosts_only_no_path_or_query(rep):
    assert [h["host"] for h in rep["external_hosts"]] == ["api.example-host.test"]


def test_redaction_contract_no_canary_prompt_or_note_text_in_output(tmp_path):
    p = write(tmp_path, n8n())
    out = subprocess.run([sys.executable, str(TOOL), "analyse", p, "--md", str(tmp_path / "o.md")], capture_output=True, text=True)
    blob = out.stdout + (tmp_path / "o.md").read_text()
    for forbidden in (CANARY, "hidden/path", "lantern", "private note text", "x-auth", "eval(k)"):
        assert forbidden not in blob, forbidden
    assert out.returncode == 0


def test_redaction_control_the_probe_can_see_a_leak():
    # positive control: the strings the redaction test looks for really are present in the input
    s = json.dumps(n8n())
    assert CANARY in s and "lantern" in s and "private note text" in s


def test_embedded_code_flagged_with_dangerous_token_no_code(rep):
    c = {x["node"]: x for x in rep["embedded_code"]}["run_code"]
    assert "eval(" in c["dangerous_tokens"] and c["code_bytes"] > 0 and c["code_sha256_prefix"]
    assert "jsCode" not in json.dumps(rep)


def test_contradictions_found(rep):
    kinds = {(c["node"], c["kind"]) for c in rep["contradictions"]}
    assert ("write_captions", "count") in kinds       # asked 10, defined 8 (D1 shape)
    assert ("resize_image", "aspect") in kinds        # 9:16 declared, 1000x1000 output (D7 shape)


def test_clean_twin_has_no_contradictions(tmp_path):
    wf = n8n()
    wf["nodes"][2]["parameters"]["text"] = "Please write exactly 8 captions.\n" + "\n".join(f"{i}. x" for i in range(1, 9))
    wf["nodes"][4]["parameters"]["aspect_ratio"] = "1:1"
    assert W.analyse(write(tmp_path, wf))["contradictions"] == []


def test_duration_and_hands_contradictions(tmp_path):
    wf = n8n([{"name": "make_video", "type": "n8n-nodes-base.httpRequest",
               "parameters": {"duration": 8, "prompt": "A 4-6 seconds clip. Avoid hands. She is holding the product."}}])
    kinds = {c["kind"] for c in W.analyse(write(tmp_path, wf))["contradictions"] if c["node"] == "make_video"}
    assert kinds == {"duration", "hands"}


def test_ignore_aspect_flag(tmp_path):
    wf = n8n([{"name": "stretch", "type": "n8n-nodes-base.editImage", "parameters": {"ignoreAspectRatio": True}}])
    assert any(c["node"] == "stretch" and c["kind"] == "aspect" for c in W.analyse(write(tmp_path, wf))["contradictions"])


def test_loop_with_wait_is_not_unbounded_and_without_wait_is(rep, tmp_path):
    assert rep["structure"]["loops"] and rep["structure"]["unbounded_loops"] == 0
    wf = n8n([{"name": "a", "type": "n8n-nodes-base.set", "parameters": {}}, {"name": "b", "type": "n8n-nodes-base.set", "parameters": {}}],
             {"a": {"main": [[{"node": "b"}]]}, "b": {"main": [[{"node": "a"}]]}, "write_captions": {"main": [[{"node": "fetch_image"}, {"node": "a"}]]}})
    assert W.analyse(write(tmp_path, wf))["structure"]["unbounded_loops"] == 1


def test_dangling_edge_and_orphan(tmp_path):
    wf = n8n([{"name": "lonely", "type": "n8n-nodes-base.set", "parameters": {}}], {"run_code": {"main": [[{"node": "ghost"}]]}})
    s = W.analyse(write(tmp_path, wf))["structure"]
    assert "run_code->ghost" in s["dangling_edges"] and "lonely" in s["orphans"] and "lonely" in s["isolated"]


def test_ai_subnodes_are_not_orphans_but_a_plain_orphan_still_is(tmp_path):
    wf = n8n([{"name": "tool1", "type": "n8n-nodes-base.set", "parameters": {}}, {"name": "stray", "type": "n8n-nodes-base.set", "parameters": {}}],
             {"tool1": {"ai_tool": [[{"node": "write_captions"}]]}, "stray": {"main": [[{"node": "run_code"}]]}})
    o = W.analyse(write(tmp_path, wf))["structure"]["orphans"]
    assert "tool1" not in o and "stray" in o


def test_deterministic_replaceable_candidates(rep):
    got = {c["node"]: c["candidate"] for c in rep["deterministic_replaceable"]}
    assert got["resize_image"] == "geometry" and got["wait"] == "poll_wait"
    assert "write_captions" not in got


def test_generic_dag_dialect(tmp_path):
    dag = {"nodes": [{"id": "a", "type": "webhook"}, {"id": "b", "type": "llm"}, {"id": "c", "type": "upload"}],
           "edges": [{"from": "a", "to": "b"}, ["b", "c"]]}
    r = W.analyse(write(tmp_path, dag))
    assert r["dialect"] == "dag" and r["inventory"]["edges"] == 2 and r["triggers"] == ["a"]


@pytest.mark.parametrize("content", ["not json", "[]", '{"nodes": []}', '{"nodes": ["x"]}', '{"foo": 1}'])
def test_unrecognised_input_is_inconclusive_exit_2(tmp_path, content):
    p = tmp_path / "bad.json"
    p.write_text(content)
    r = subprocess.run([sys.executable, str(TOOL), "analyse", str(p)], capture_output=True, text=True)
    assert r.returncode == 2 and "INCONCLUSIVE" in r.stderr and r.stdout == ""


def test_missing_file_is_inconclusive(tmp_path):
    assert subprocess.run([sys.executable, str(TOOL), "analyse", str(tmp_path / "none.json")], capture_output=True).returncode == 2


def _filled(rep):
    d = copy.deepcopy(rep)
    for r in d["capability_diff"]:
        r.update(our_equivalent=r["our_equivalent"] or "module X", decision=r["decision"] or "REUSE", acceptance="a check", validation="a test")
        r["class"] = "EXISTING" if r["class"] == "UNCLASSIFIED" else r["class"]
    return d


def test_skeleton_is_not_valid_until_filled(rep):
    assert any("empty" in e or "UNCLASSIFIED" in e for e in W.validate(rep))
    assert W.validate(_filled(rep)) == []


def test_validate_rejects_dropped_duplicated_and_foreign_nodes(rep):
    d = _filled(rep)
    d1 = copy.deepcopy(d)
    d1["capability_diff"][2]["nodes"].pop()
    assert any("appears in 0 rows" in e for e in W.validate(d1))
    d2 = copy.deepcopy(d)
    d2["capability_diff"][2]["nodes"].append(d2["capability_diff"][3]["nodes"][0])
    assert any("appears in 2 rows" in e for e in W.validate(d2))
    d3 = copy.deepcopy(d)
    d3["capability_diff"][2]["nodes"].append("invented")
    assert any("not in the inventory" in e for e in W.validate(d3))


def test_filled_row_still_unclassified_is_invalid(rep):
    d = _filled(rep)
    d["capability_diff"][2]["class"] = "UNCLASSIFIED"
    assert W.validate(d) == [f"row {d['capability_diff'][2]['id']} is UNCLASSIFIED"]


def test_validate_cli_exit_codes(rep, tmp_path):
    ok, bad = tmp_path / "ok.json", tmp_path / "bad.json"
    ok.write_text(json.dumps(_filled(rep)))
    bad.write_text(json.dumps(rep))
    run = lambda p: subprocess.run([sys.executable, str(TOOL), "validate", str(p)], capture_output=True, text=True).returncode
    assert run(ok) == 0 and run(bad) == 1


def test_duplicate_node_names_do_not_collapse(tmp_path):
    wf = n8n([{"name": "wait", "type": "n8n-nodes-base.wait", "parameters": {}}])
    assert W.analyse(write(tmp_path, wf))["inventory"]["nodes"] == 9


if __name__ == "__main__":
    sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", __file__]))
