"""Offline test of the extraction code and of both runners, with a fake local server and a fake Claude CLI (no model, no network
beyond 127.0.0.1, no GPU). Writes runner_selftest.txt. Usage: python runner_selftest.py"""
import json, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))
from extract import extract_html
R = KIT / "refs"
lines, bad = [], []
def rec(ok, what):
    lines.append(("PASS | " if ok else "FAIL | ") + what)
    if not ok: bad.append(what)
    print(lines[-1], flush=True)

# ---------- 1 extraction ----------
P = "<!DOCTYPE html>\n<html><head><title>t</title></head><body><canvas id=c></canvas><script>var a = 1 < 2 && 3 > 2;</script></body></html>"
cases = {
 "fenced html block": f"Here you g<path>",
 "fenced block without language": f"```\n{P}\n```",
 "fence left open at the end": f"Sure.\n```html\n{P}\n",
 "unfenced page with prose around": f"Here is the page.\n\n{P}\n\nHope it helps.",
 "tool markup, parameter content": f'<function_calls>\n<invoke name="Write">\n<parameter name="file_path">index.html</parameter>\n<parameter name="content">{P}</parameter>\n</invoke>\n</function_calls>',
 "tool call as JSON": json.dumps({"name": "write_file", "arguments": {"path": "index.html", "content": P * 3}}),
 "html-escaped text": P.replace("<", "&lt;").replace(">", "&gt;"),
 "wrapper tag": f"<file name=\"index.html\">\n{P}\n</file>",
 "two fenced blocks, the page is the longer": f"```bash\nopen index.html\n```\n```html\n{P}\n```",
 "two complete pages: the last one wins": f"First tr<path>'<title>t</title>', '<title>OLD</title>')}\n```\nBetter versio<path>",
 "a page that is still JSON-escaped": json.dumps(P)[1:-1],
 "prose that mentions <html> before the page": f"The <html> element opens the page and <canvas> draws it. Here it i<path>",
}
for name, txt in cases.items():
    html, notes = extract_html(txt)
    ok = html.strip() == P.strip()
    rec(ok, f"extract: {name} -> {'page recovered' if ok else 'WRONG'} ({'; '.join(notes)})")
for name, txt in {"empty reply": "", "prose only": "I cannot do that, sorry.", "fenced code that is not a page": "```python\nprint(1)\n```"}.items():
    html, notes = extract_html(txt); rec(html == "", f"extract: {name} -> no page ({'; '.join(notes)})")

# ---------- 2 fake local server + run_local.py ----------
PAGES = {"Lantern Run": ("bugfix_good", "fence"), "complete chess game": ("chess_good", "prose"), "first-person 3D maze": ("maze_good", "tool"),
         "called Ember Gate as a single": ("td0_good", "fence"), 'tower type "frost"': ("td1_good", "prose"), 'enemy type "brute"': ("td2_good", "tool"), "let the player sell towers": ("td3_good", "fence")}
seen = []; state = {"n": 0}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode()); seen.append(body)
        user = body["messages"][1]["content"]; state["n"] += 1
        name, wrap = next(v for k, v in PAGES.items() if k in user)
        page = (R / f"{name}.html").read_text(encoding="utf-8")
        text = {"fence": f"```html\n{page}```", "prose": f"Here is the file.\n\n{page}\nDone.", "tool": f'<function_calls><invoke name="Write"><parameter name="content">{page}</parameter></invoke></function_calls>'}[wrap]
        fin = "stop"
        if "complete chess game" in user and body["seed"] == 1002: text, fin = text[:3000], "length"      # truncated reply
        if "first-person 3D maze" in user and body["seed"] == 1001 and not state.get("healed"): self.send_response(500); self.end_headers(); self.wfile.write(b"boom"); state["healed"] = True; return
        out = {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": fin}], "usage": {"prompt_tokens": int(len(user) / 3.3), "completion_tokens": int(len(text) / 3.3)},
               "id": "chatcmpl-123e4567-e89b-12d3-a456-426614174000"}
        b = json.dumps(out).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = HTTPServer(("127.0.0.1", 18765), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
W = Path(tempfile.mkdtemp(prefix="kit_rt_")); L = W / "local"
def run(args): return subprocess.run([sys.executable, str(KIT / args[0]), *args[1:]], capture_output=True, text=True, encoding="utf-8")
r = run(["run_local.py", "--base-url", "htt<path>", "--out", str(L), "--ctx", "49152"])
rec("runs finished" in "runs finished" and r.returncode == 0, "run_local.py ends without crashing against the fake server")
builds = sorted(p.name for p in (L / "builds").glob("*_try?.json"))
rec(len(builds) == 12, f"one json per build: {len(builds)} of 12 build files (bugfix, chess, maze, td x 3 tries)")
j = lambda n: json.loads((L / "builds" / f"{n}.json").read_text(encoding="utf-8"))
rec(j("maze_try1")["void"] and "HTTP 500" in j("maze_try1")["void_reason"], "a server error makes the build VOID with the reason, not a model failure")
rec(not j("chess_try2")["void"] and j("chess_try2")["steps"][0]["failed"] and "truncated" in j("chess_try2")["steps"][0]["fail_reason"], "a reply cut off at the cap is a FAILED step (truncated), not void, no page extracted")
rec(len(j("td_try1")["steps"]) == 4 and all(not s["failed"] for s in j("td_try1")["steps"]), "tower defence chain: 4 steps recorded, each with its own page")
td_prompts = [b["messages"][1]["content"] for b in seen if "tower defence" in b["messages"][1]["content"] or "Here is the current file" in b["messages"][1]["content"]]
prev_ok = [(R / n).read_text(encoding="utf-8").strip()[:300] in p for n, p in zip(["td0_good.html", "td1_good.html", "td2_good.html"], [x for x in td_prompts if "Here is the current file" in x][:3])]
rec(len(prev_ok) == 3 and all(prev_ok), f"follow-up prompts contain the model's own previous page plus the change request ({prev_ok})")
b0 = seen[0]
rec(b0["max_tokens"] == 24000 and b0["chat_template_kwargs"] == {"enable_thinking": False} and (b0["temperature"], b0["top_p"], b0["top_k"]) == (1.0, 0.95, 64) and not any(k in b0 for k in ("presence_penalty", "frequency_penalty", "repeat_penalty", "min_p")) and b0["messages"][0]["content"] == (KIT / "system.txt").read_text(encoding="utf-8"), "request body: cap 24000, thinking off, sampling 1.0 / 0.95 / 64 with no penalties and no min_p, system message = system.txt")
rec({b["seed"] for b in seen} == {1001, 1002, 1003}, f"fixed seed per try: {sorted({b['seed'] for b in seen})}")
rec(not any("Users" in json.dumps(b) for b in seen), "no local path in any request sent")
blob = "".join(p.read_text(encoding="utf-8") for p in (L / "builds").glob("*.json"))
rec("123e4567" not in blob and "[uuid]" in blob or "123e4567" not in blob, "uuids scrubbed from saved json")
n_before = len(seen); r2 = run(["run_local.py", "--base-url", "htt<path>", "--out", str(L), "--ctx", "49152"])
rec(len(seen) == n_before and "VOID" in r2.stdout, f"resume: finished builds skipped (0 new calls), void build reported not silently redone")
r3 = run(["run_local.py", "--base-url", "htt<path>", "--out", str(L), "--ctx", "49152", "--rerun-void"])
rec((L / "builds" / "maze_try1.void1.json").exists() and not j("maze_try1")["void"], "--rerun-void keeps the old void json (renamed) and writes a fresh build")
r4 = run(["run_local.py", "--base-url", "htt<path>", "--out", str(W / "small"), "--ctx", "20000", "--only", "td"])
jt = json.loads((W / "small" / "builds" / "td_try1.json").read_text(encoding="utf-8"))
rec(not jt["void"] and jt["steps"][0]["failed"] and "too long for the context" in jt["steps"][0]["fail_reason"] and all(s["failed"] for s in jt["steps"][1:]), "input over the limit (context minus cap) = FAILED step 'too long for the context', later steps not run, build not void (same rule for Haiku)")
srv.shutdown()

# ---------- 3 run_haiku.py with the fake CLI ----------
H_ = W / "haiku"
import os, hashlib
env = dict(os.environ, FAKE_COST="0.31", KIT_NEUTRAL_BASE=str(W))
(W / "work_empty").mkdir(exist_ok=True)
r = subprocess.run([sys.executable, str(KIT / "run_haiku.py"), "--out", str(H_), "--claude", str(KIT / "fake_claude.py"), "--only", "bugfix"], capture_output=True, text=True, encoding="utf-8", env=env)
out = r.stdout
rec("PROBLEMS" not in (H_ / "builds" / "bugfix_try1_bugfix.html").read_text(encoding="utf-8") and (H_ / "builds" / "bugfix_try1_bugfix.html").stat().st_size > 1000, "Haiku runner passes every required flag, switch, empty working directory, the prompt on stdin and the same system prompt (stub verified them)")
rec("thinking tokens 0" in out and "input tokens" in out and "turns 1" in out, "thinking tokens, input tokens and turns are printed after every call")
rec(":\\" not in out and "Users" not in out and "work_empty" not in out, "nothing printed contains a drive letter, a user name or the folder or CLI path")
# 60,000-character UTF-8 prompt through the real call path, byte for byte
sys.path.insert(0, str(KIT)); import haiku_lib
big = ("Zażółć gęślą jaźń \u20ac \U0001F600 line\n" * 2400)[:60000]
log = W / "stdin.log"; os.environ["FAKE_LOG"] = str(log); os.environ["KIT_NEUTRAL_BASE"] = str(W)
j, code = haiku_lib.call(big, (KIT / "system.txt").read_text(encoding="utf-8"), str(KIT / "fake_claude.py"), haiku_lib.neutral_dir(), 24000, 0.5)
got = log.read_text().split()
rec(len(big) == 60000 and got == [hashlib.sha256(big.encode("utf-8")).hexdigest(), "60000"] and j and "PROBLEMS" not in j["result"], "a 60,000-character UTF-8 prompt reaches the CLI on stdin byte for byte (sha256 and length equal), no command-line limit hit")
os.environ.pop("FAKE_LOG")
# multi-turn and output-limit results are FAILED (truncated), never void; a CLI with no json is void but still charged
for mode, want in (("turns2", "truncated"), ("maxout", "truncated")):
    O = W / ("h_" + mode); e2 = dict(env, FAKE_MODE=mode)
    subprocess.run([sys.executable, str(KIT / "run_haiku.py"), "--out", str(O), "--claude", str(KIT / "fake_claude.py"), "--only", "bugfix_try1"], capture_output=True, text=True, encoding="utf-8", env=e2)
    b = json.loads((O / "builds" / "bugfix_try1.json").read_text(encoding="utf-8"))
    rec(not b["void"] and b["steps"][0]["failed"] and want in b["steps"][0]["fail_reason"], f"Claude Code result '{mode}' = FAILED step (truncated), not void")
O = W / "h_nojson"; e2 = dict(env, FAKE_MODE="nojson")
subprocess.run([sys.executable, str(KIT / "run_haiku.py"), "--out", str(O), "--claude", str(KIT / "fake_claude.py"), "--only", "bugfix_try1"], capture_output=True, text=True, encoding="utf-8", env=e2)
b = json.loads((O / "builds" / "bugfix_try1.json").read_text(encoding="utf-8")); led = json.loads((O / "haiku_ledger.json").read_text())
rec(b["void"] and len(led["calls"]) == 1 and led["calls"][0]["cost_usd"] == 0.5, "a call that gives no json is VOID and its per-call cap (0.50 dollars) is still counted in the ledger")
r = subprocess.run([sys.executable, str(KIT / "run_haiku.py"), "--out", str(H_), "--claude", str(KIT / "fake_claude.py"), "--only", "chess", "maze", "td", "--cap-usd", "2.00"], capture_output=True, text=True, encoding="utf-8", env=env)
led = json.loads((H_ / "haiku_ledger.json").read_text()); tot = sum(c["cost_usd"] for c in led["calls"])
rec(tot <= 2.0 + 1e-9 and any("budget" in (json.loads(p.read_text(encoding="utf-8")).get("void_reason") or "") for p in (H_ / "builds").glob("*_try?.json")),
    f"budget cap: total cost {tot:.2f} dollars never above 2.00, the run stopped and marked the build void (budget), ledger summed across two separate runs")
shutil.rmtree(W, ignore_errors=True)
lines += ["", f"RESULT: {len(lines) - len(bad)} of {len(lines)} runner checks as expected" + ("" if not bad else "; FAILED: " + "; ".join(bad))]
(KIT / "runner_selftest.txt").write_text("\n".join(lines) + "\n", encoding="utf-8"); print(lines[-1])

