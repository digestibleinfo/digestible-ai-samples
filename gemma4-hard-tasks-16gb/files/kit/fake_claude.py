"""OFFLINE STUB standing in for the Claude Code CLI, used only by runner_selftest.py. It makes no network call. It checks that
the runner passes the required flags, the thinking switches, an empty neutral working directory and a prompt on stdin without any
local path, then answers with a canned page and fake usage numbers. FAKE_MODE: turns2 (num_turns 2), maxout (output-limit error),
nojson, budget; FAKE_LOG: file that receives the sha256 and length of the prompt bytes it read."""
import hashlib, json, os, sys
from pathlib import Path
KIT = Path(__file__).resolve().parent
a = sys.argv[1:]
def opt(name): return a[a.index(name) + 1] if name in a else None
raw = sys.stdin.buffer.read()
prompt = raw.decode("utf-8")
if os.environ.get("FAKE_LOG"):
    with open(os.environ["FAKE_LOG"], "a") as f: f.write(f"{hashlib.sha256(raw).hexdigest()} {len(prompt)}\n")
problems = []
if "-p" not in a or len(" ".join(a)) > 5000: problems.append("prompt on the command line")
if opt("--model") != "claude-haiku-5-5": problems.append("model not pinned")
if opt("--tools") != "": problems.append("tools not disabled")
if opt("--setting-sources") != "": problems.append("setting sources not emptied")
if opt("--system-prompt") != (KIT / "system.txt").read_text(encoding="utf-8"): problems.append("system prompt differs from system.txt")
for f in ("--no-session-persistence", "--disable-slash-commands", "--strict-mcp-config"):
    if f not in a: problems.append("missing " + f)
for k, v in (("CLAUDE_CODE_DISABLE_THINKING", "1"), ("MAX_THINKING_TOKENS", "0"), ("CLAUDE_CODE_MAX_OUTPUT_TOKENS", "24000"), ("CLAUDE_CODE_DISABLE_CLAUDE_MDS", "1")):
    if os.environ.get(k) != v: problems.append("env " + k)
if os.listdir(os.getcwd()): problems.append("working directory not empty")
if "\\Users\\" in prompt or "/Users/" in prompt: problems.append("local path in prompt")
mode = os.environ.get("FAKE_MODE", "")
if mode == "nojson": print("not json"); sys.exit(1)
page = (KIT / "refs" / "bugfix_good.html").read_text(encoding="utf-8")
cap = float(opt("--max-budget-usd"))
res = {"type": "result", "subtype": "error_max_output_tokens" if mode == "maxout" else ("error_max_budget_usd" if mode == "budget" else "success"),
       "is_error": bool(problems), "result": ("PROBLEMS: " + "; ".join(problems)) if problems else "```html\n" + page + "```\n",
       "session_id": "123e4567-e89b-12d3-a456-426614174000", "uuid": "123e4567-e89b-12d3-a456-426614174001", "num_turns": 2 if mode == "turns2" else 1,
       "total_cost_usd": min(float(os.environ.get("FAKE_COST", "0.31")), cap), "stop_reason": "end_turn", "duration_api_ms": 1234,
       "usage": {"input_tokens": 12, "cache_read_input_tokens": 0, "cache_creation_input_tokens": int(len(prompt) / 3.2), "output_tokens": 6000},
       "modelUsage": {"claude-haiku-5-5": {"thinkingTokens": 0, "inputTokens": 12, "outputTokens": 6000}}}
print(json.dumps(res))
