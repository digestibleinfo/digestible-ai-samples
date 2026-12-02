"""Shared by run_local.py and run_haiku.py: the task list, the build loop (resume-safe, one json per build), the follow-up
method for tower defence, scrubbing of ids and credentials, and the printed (path-free) progress line.

Build = one try of one task by one model. Tower defence = one build of 4 steps: td0 then td1, td2, td3, each follow-up gets the
model's OWN previous page plus the change request (the same for both models). A reply cut off at the reply cap is a FAILED
step ("truncated"), never rerun. A problem of the harness (server down, CLI crash, budget abort) makes the build VOID: it is
saved with void=true and the reason, never overwritten; use --rerun-void to start it again (old file renamed, kept).
"""
import hashlib, json, re, sys, time
from pathlib import Path
KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))
from extract import extract_html

PROMPTS = json.loads((KIT / "prompts.json").read_text(encoding="utf-8"))
SYSTEM = PROMPTS["system"]
BUGGY = (KIT / "games" / "lantern_buggy.html").read_text(encoding="utf-8")
TASKS = {"bugfix": ["bugfix"], "chess": ["chess"], "maze": ["maze"], "td": ["td0", "td1", "td2", "td3"]}
TRIES = (1, 2, 3)
REPLY_CAP = 24000
SEED = {1: 1001, 2: 1002, 3: 1003}   # local only; Claude Code / Haiku has no seed option


class Void(Exception):
    """harness problem: the build is saved as void"""


class TooLong(Exception):
    """the page to send is longer than the input limit: a FAILED step (too long for the context), the same rule for both models"""


CHARS_PER_TOKEN_SAFE = 2.8     # the same conservative estimate for both models
INPUT_LIMIT_TOKENS = 25000     # = local context 49,152 minus the 24,000 reply cap, rounded down; applied to Haiku too


def scrub(o):
    """removes session ids, uuids, credential fields and local paths from anything saved"""
    if isinstance(o, dict):
        return {k: ("[removed]" if re.search(r"session|uuid|token(?!s)|api[_-]?key|authorization|secret|password|credential|cookie|request_id|org", k, re.I) and not re.search(r"tokens?$", k, re.I) else scrub(v)) for k, v in o.items()}
    if isinstance(o, list): return [scrub(x) for x in o]
    if isinstance(o, str):
        s = re.sub(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", "[uuid]", o)
        s = re.sub(r"\b[A-Za-z]:\\[^\s\"'<>|]*", "[path]", s)
        s = re.sub(r"/(?:Users|home)/[^/\s\"']+", "[path]", s)
        return s
    return o


def prompt_for(step, previous_html):
    p = PROMPTS[step]
    if "{FILE}" in p: p = p.replace("{FILE}", BUGGY if step == "bugfix" else previous_html)
    return p


def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def run_all(model, out_dir, send, rerun_void=False, only=None, ledger_ok=lambda: True, input_limit=INPUT_LIMIT_TOKENS):
    """send(system, prompt, seed, build_id, step) -> dict(text, finish_reason, truncated, in_tokens, out_tokens, think_tokens, seconds, cost_usd, extra)"""
    out = Path(out_dir); (out / "builds").mkdir(parents=True, exist_ok=True)
    for task, steps in TASKS.items():
        for k in TRIES:
            bid = f"{task}_try{k}"
            if only and bid not in only and task not in only: continue
            jf = out / "builds" / f"{bid}.json"
            if jf.exists():
                old = json.loads(jf.read_text(encoding="utf-8"))
                if not old.get("void"): print(f"{bid}: already done, skipped"); continue
                if not rerun_void: print(f"{bid}: VOID ({old['void_reason']}); use --rerun-void"); continue
                n = 1
                while (out / "builds" / f"{bid}.void{n}.json").exists(): n += 1
                jf.rename(out / "builds" / f"{bid}.void{n}.json")
            rec = {"model": model, "task": task, "try": k, "seed": SEED[k] if model.startswith("local") else None, "reply_cap": REPLY_CAP,
                   "steps": [], "void": False, "void_reason": None, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
            prev = ""
            try:
                for si, step in enumerate(steps):
                    if si > 0 and not prev.strip():
                        rec["steps"].append({"step": step, "failed": True, "fail_reason": "not run: the previous step gave no page", "html_file": None}); continue
                    prompt = prompt_for(step, prev)
                    if not ledger_ok(): raise Void("budget cap reached before this call")
                    est = int((len(SYSTEM) + len(prompt)) / CHARS_PER_TOKEN_SAFE) + 50
                    try:
                        if est > input_limit: raise TooLong(f"input about {est} tokens, limit {input_limit}")
                        r = send(SYSTEM, prompt, SEED[k], bid, step)
                    except TooLong as tl:
                        rec["steps"].append({"step": step, "failed": True, "fail_reason": f"too long for the context ({tl})", "html_file": None, "prompt_chars": len(prompt)})
                        prev = ""; print(f"{bid} {step}: FAILED, too long for the context ({tl})", flush=True); continue
                    st = {"step": step, "prompt_sha": sha(prompt), "prompt_chars": len(prompt), **{x: r.get(x) for x in ("finish_reason", "in_tokens", "out_tokens", "think_tokens", "seconds", "cost_usd", "truncated")}, "extra": r.get("extra", {})}
                    html, notes = ("", ["not extracted: reply was cut off at the cap"]) if r.get("truncated") else extract_html(r["text"])
                    st["extract_notes"] = notes; st["reply_text"] = r["text"]
                    st["failed"] = bool(r.get("truncated")) or not html
                    st["fail_reason"] = "truncated at the reply cap" if r.get("truncated") else ("no page in the reply" if not html else None)
                    hf = out / "builds" / f"{bid}_{step}.html"
                    hf.write_text(html, encoding="utf-8"); st["html_file"] = hf.name; st["html_chars"] = len(html)
                    rec["steps"].append(st); prev = html
                    print(f"{bid} {step}: {r.get('seconds'):.0f}s, in {r.get('in_tokens')} out {r.get('out_tokens')} think {r.get('think_tokens')}, "
                          f"{'TRUNCATED' if r.get('truncated') else 'ok'}, page {len(html)} chars", flush=True)
            except Void as v:
                rec["void"], rec["void_reason"] = True, str(v)
                print(f"{bid}: VOID, {v}", flush=True)
            except Exception as e:
                rec["void"], rec["void_reason"] = True, "harness error: " + re.sub(r"\s+", " ", repr(e))[:200]
                print(f"{bid}: VOID, {rec['void_reason']}", flush=True)
            rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
            jf.write_text(json.dumps(scrub(rec), indent=1, ensure_ascii=False), encoding="utf-8")
            if rec["void"] and "budget" in (rec["void_reason"] or ""): print("stopping: budget"); return

