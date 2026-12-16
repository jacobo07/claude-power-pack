"""Drive hooks/secret_firewall_gate.js with a synthetic CRITICAL secret (built at runtime, never stored) and a
clean control. Reports what the hook process returned: that is the executed boundary, not the host's."""
import json, subprocess, sys
fake = "AK" + "IA" + "ABCDEFGHIJKLMNOP"  # synthetic AWS-key shape, not a credential
cases = {
    "secret": {"tool_name": "Write", "tool_input": {"file_path": "/tmp/uwsre-probe/cfg.txt", "content": "aws=" + fake + "\n"}},
    "clean-control": {"tool_name": "Write", "tool_input": {"file_path": "/tmp/uwsre-probe/a.txt", "content": "hello world\n"}},
}
for name, tool in cases.items():
    payload = dict(tool, hook_event_name="PreToolUse", session_id="uwsre-p1-probe", cwd="/tmp")
    r = subprocess.run(["node", "hooks/secret_firewall_gate.js"], input=json.dumps(payload), capture_output=True, text=True, timeout=30)
    out = (r.stdout or "").replace(fake, "[REDACTED]")
    print(name, "exit=%d" % r.returncode, "stdout=", out[:400].replace("\n", " "), "stderr=", (r.stderr or "")[:200].replace(fake, "[REDACTED]"))
