"""One Claude Code run on Haiku for the Bonsai comparison (same prompt as the Bonsai run).

    python run_haiku.py

Runs `claude -p --model haiku --effort low --tools ""` (no tools, the page comes back as text, like the local run),
cost cap 0.50 dollars, one try. Writes runs/haiku/hexagon.html, raw.json, response.txt and run.json.
"""
import glob, json, os, re, subprocess, time
from pathlib import Path

PROMPT = ("Bouncing ball(s) inside a rotating hexagon with gravity and collisions. Draw on a canvas. "
          "Output only one HTML file with inline CSS and JavaScript, no external files.")
exe = glob.glob(os.path.expanduser(r"~\.vscode\extensions\anthropic.claude-code-*\resources\native-binary\claude.exe"))[-1]
out = Path("runs") / "haiku"
out.mkdir(parents=True, exist_ok=True)
print("Claude Code, model haiku, effort low, no tools, one try.", flush=True)
t0 = time.time()
r = subprocess.run([exe, "-p", PROMPT, "--model", "haiku", "--effort", "low", "--tools", "",
                    "--output-format", "json", "--max-budget-usd", "0.50", "--no-session-persistence"],
                   capture_output=True, text=True, encoding="utf-8")
wall = time.time() - t0
(out / "raw.json").write_text(r.stdout, encoding="utf-8")
j = json.loads(r.stdout)
text = j.get("result", "")
(out / "response.txt").write_text(text, encoding="utf-8")
m = re.search(r"```(?:html)?\s*(.*?)```", text, re.S)
html = (m.group(1) if m else text).strip()
(out / "hexagon.html").write_text(html, encoding="utf-8")
u = j.get("usage", {})
info = {"model": "haiku (Claude Code)", "wall_s": round(wall, 1), "api_ms": j.get("duration_api_ms"),
        "cost_usd": j.get("total_cost_usd"), "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
        "modelUsage": j.get("modelUsage"), "html_chars": len(html), "turns": j.get("num_turns"), "is_error": j.get("is_error")}
(out / "run.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
print(f"done in {wall:.0f} s | output tokens {info['output_tokens']} | cost ${info['cost_usd']} | html {len(html)} chars")

