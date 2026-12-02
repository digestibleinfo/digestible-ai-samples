"""Claude Haiku through Claude Code, pinned to claude-haiku-5-5. Never run before the stage 3b start; stage 3a only wrote it.

    python run_haiku.py --out <dir> [--only chess_try1 td] [--rerun-void] [--cap-usd 2.00] [--input-limit 25000]

Same prompt text as the local run (sent on STDIN, UTF-8; the command line stays short); the system prompt is system.txt (identical
to the local system message).
  --tools ""               no tools, so the page comes back as text
  --system-prompt <text>   replaces Claude Code's own system prompt with the one line
  --setting-sources ""     no user/project/local settings; CLAUDE.md files off by env; no slash commands; no MCP servers
  --no-session-persistence nothing written to disk by the CLI
  run from an empty folder with a neutral name on E: so no local path or project text can reach the model
  thinking OFF with env CLAUDE_CODE_DISABLE_THINKING=1 and MAX_THINKING_TOKENS=0 (names found in the CLI itself; their effect is
  checked by the recorded thinking tokens, printed after every call: anything above 0 is disclosed)
  reply cap: env CLAUDE_CODE_MAX_OUTPUT_TOKENS=24000, the same cap as the local run. No seed option exists for Haiku.
Truncation: a result with num_turns above 1 (Claude Code continued by itself), a stop reason max_tokens, an output-limit error
subtype or an output near the cap is a FAILED step "truncated", never void. A budget error or a missing/wrong answer is void.
Cost: every call is written to haiku_ledger.json BEFORE anything can raise, and void calls count; if the CLI gives no cost the
per-call cap is charged. The run stops at the cap (default 2 dollars across all runs). Same input limit as the local run.
"""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runlib import run_all, Void, REPLY_CAP, INPUT_LIMIT_TOKENS
import haiku_lib

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True); ap.add_argument("--cap-usd", type=float, default=2.00)
ap.add_argument("--per-call-usd", type=float, default=0.50); ap.add_argument("--rerun-void", action="store_true"); ap.add_argument("--only", nargs="*")
ap.add_argument("--claude", default=None, help="path to the CLI; default: the newest VS Code extension binary, else claude on PATH")
ap.add_argument("--input-limit", type=int, default=INPUT_LIMIT_TOKENS)
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
LEDGER = out / "haiku_ledger.json"
ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {"calls": []}
EXE = haiku_lib.find_claude(a.claude)
CWD = haiku_lib.neutral_dir()
if EXE is None: sys.exit("Claude Code CLI not found")


def spent(): return sum(c["cost_usd"] for c in ledger["calls"])


def record(bid, step, cost, note=""):
    ledger["calls"].append({"build": bid, "step": step, "cost_usd": cost, "note": note}); LEDGER.write_text(json.dumps(ledger, indent=1))


def send(system, prompt, seed, bid, step):
    remaining = a.cap_usd - spent()
    if remaining < 0.05: raise Void("budget cap reached: spent %.3f of %.2f dollars" % (spent(), a.cap_usd))
    budget = min(a.per_call_usd, remaining)
    t0 = time.time()
    try:
        j, code = haiku_lib.call(prompt, system, EXE, CWD, REPLY_CAP, budget)
    except Exception as e:
        record(bid, step, budget, "assumed: CLI call failed " + repr(e)[:60]); raise Void("could not run the Claude Code CLI: " + repr(e)[:100])
    dt = time.time() - t0
    if j is None:
        record(bid, step, budget, "assumed: no json from the CLI"); raise Void("CLI gave no json (exit %s); the per-call cap was charged to the ledger" % code)
    cost = float(j.get("total_cost_usd") or 0)
    record(bid, step, cost)                     # BEFORE any check below can raise
    u = j.get("usage", {}); mu = next(iter((j.get("modelUsage") or {}).values()), {})
    model_used = next(iter(j.get("modelUsage") or {"?": 0}))
    turns, subtype, stop = j.get("num_turns"), str(j.get("subtype")), j.get("stop_reason")
    in_tok = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
    out_tok = u.get("output_tokens") or 0; think = mu.get("thinkingTokens")
    expect = (len(system) + len(prompt)) / 3.0
    flag = "  [input is %d tokens above the prompt size: extra context?]" % (in_tok - expect) if in_tok - expect > 1500 else ""
    print(f"   {bid} {step}: input tokens {in_tok}, output tokens {out_tok}, thinking tokens {think}, turns {turns}, cost {cost * 100:.2f} cents, total {spent() * 100:.1f} cents{flag}", flush=True)
    trunc = stop == "max_tokens" or ("max" in subtype and "output" in subtype) or (turns or 1) > 1 or out_tok >= REPLY_CAP - 100
    if "budget" in subtype: raise Void("CLI stopped at the per-call budget (" + subtype + "); cost counted")
    if not trunc and j.get("is_error") and not j.get("result"): raise Void("CLI error: " + subtype[:80])
    if not trunc and "claude-haiku-5-5" not in model_used: raise Void("wrong model answered: " + model_used)
    return {"text": j.get("result", "") or "", "finish_reason": stop, "truncated": trunc, "in_tokens": in_tok, "out_tokens": out_tok,
            "think_tokens": think, "seconds": dt, "cost_usd": cost,
            "extra": {"api_ms": j.get("duration_api_ms"), "model": model_used, "num_turns": turns, "subtype": subtype,
                      "thinking_switch": "CLAUDE_CODE_DISABLE_THINKING=1, MAX_THINKING_TOKENS=0", "cache_read": u.get("cache_read_input_tokens"),
                      "cache_write": u.get("cache_creation_input_tokens"), "seed": None}}


run_all("haiku-5-5-claude-code", a.out, send, rerun_void=a.rerun_void, only=a.only, ledger_ok=lambda: a.cap_usd - spent() >= 0.05, input_limit=a.input_limit)
print("Haiku total so far: %.2f cents of the %.0f dollar cap" % (spent() * 100, a.cap_usd))
