"""The Claude Haiku baseline for the LLM test ladder: one test, one try, same frozen prompt as the local model.

    python run_haiku.py hexagon|snake|tetris|fixbug [out_dir]

Runs `claude -p --model haiku --effort low --tools ""` (no tools, so the page comes back as text, like the local run),
cost cap 0.50 dollars, no session saved. Prints only the model line and a result line (no paths), so it can be recorded
in the terminal. Writes <out_dir>/haiku/<test>/page.html, raw.json, response.txt, run.json (default out_dir: runs).
"""
import glob, json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
test = sys.argv[1]
prompt = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))[test]
if "{FILE}" in prompt:
    prompt = prompt.replace("{FILE}", (HERE / "broken_hexagon.html").read_text(encoding="utf-8"))
exe = glob.glob(os.path.expanduser(r"~\.vscode\extensions\anthropic.claude-code-*\resources\native-binary\claude.exe"))[-1]
out = Path(sys.argv[2] if len(sys.argv) > 2 else "runs") / "haiku" / test
out.mkdir(parents=True, exist_ok=True)
print(f"Claude Code, model haiku, effort low, no tools, one try. Test: {test}", flush=True)
t0 = time.time()
r = subprocess.run([exe, "-p", prompt, "--model", "haiku", "--effort", "low", "--tools", "",
                    "--output-format", "json", "--max-budget-usd", "0.50", "--no-session-persistence"],
                   capture_output=True, text=True, encoding="utf-8")
wall = time.time() - t0
(out / "raw.json").write_text(r.stdout, encoding="utf-8")
j = json.loads(r.stdout)
text = j.get("result", "")
(out / "response.txt").write_text(text, encoding="utf-8")
m = re.search(r"```(?:html)?\s*(.*?)```", text, re.S)
html = (m.group(1) if m else text).strip()
(out / "page.html").write_text(html, encoding="utf-8")
u = j.get("usage", {})
mu = next(iter((j.get("modelUsage") or {}).values()), {})
info = {"test": test, "model": next(iter(j.get("modelUsage") or {"haiku": 0})), "wall_s": round(wall, 1),
        "api_ms": j.get("duration_api_ms"), "cost_usd": j.get("total_cost_usd"), "output_tokens": u.get("output_tokens"),
        "thinking_tokens": mu.get("thinkingTokens"), "html_chars": len(html), "is_error": j.get("is_error")}
(out / "run.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
print(f"done in {wall:.0f} s | output tokens {info['output_tokens']} | cost ${info['cost_usd']} | html {len(html)} chars")
