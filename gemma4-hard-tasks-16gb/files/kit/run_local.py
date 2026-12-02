"""Local model through Basalt's OpenAI-style endpoint (started separately, never by this script).

    python run_local.py --base-url htt<path> --out <dir> --ctx 49152 [--only chess_try1 td] [--rerun-void]

Same prompt text as Haiku (system message = system.txt), 3 fresh tries per task, fixed seed per try (1001, 1002, 1003),
reply cap 24,000 tokens, thinking off through chat_template_kwargs.enable_thinking=false (the switch part 1 proved the server
honours).
Sampling: the model's own published defaults, no penalties: temperature 1.0, top_p 0.95, top_k 64. Source: the sampling defaults
stored in the model file's metadata (Basalt docs, configuration/sampling.md: "the model's GGUF metadata keys are the defaults"),
which part 1's probe of the live server read back as exactly these three values (part 1 results.md). The earlier ladder videos'
presence penalty 1.5 is NOT used: it punishes a model for repeating a long file. min_p and penalties are left out of the request.
Input limit: a page longer than (ctx - 24,000) tokens (estimated, the same estimate and the same limit as for Haiku) is a FAILED
step "too long for the context", and so is a server answer that says the context was exceeded; neither is void.
A finish_reason of "length" is a truncated reply = a failed step, never rerun. Prints no paths.
"""
import argparse, json, sys, time, urllib.error, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runlib import run_all, Void, TooLong, REPLY_CAP

ap = argparse.ArgumentParser()
ap.add_argument("--base-url", default="htt<path>"); ap.add_argument("--out", required=True)
ap.add_argument("--ctx", type=int, required=True, help="context the server was started with")
ap.add_argument("--model", default="Gemma 4"); ap.add_argument("--rerun-void", action="store_true"); ap.add_argument("--only", nargs="*")
a = ap.parse_args()


def send(system, prompt, seed, bid, step):
    body = {"model": a.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}], "max_tokens": REPLY_CAP,
            "temperature": 1.0, "top_p": 0.95, "top_k": 64, "seed": seed, "stream": False, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(a.base_url + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=3600) as r: resp = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        msg = e.read().decode()[:300]
        if e.code == 400 and "context" in msg.lower(): raise TooLong("server: " + msg[:100])
        raise Void(f"server answered HTTP {e.code}: {msg[:160]}")
    except Exception as e:
        raise Void("server not reachable: " + repr(e)[:120])
    dt = time.time() - t0
    ch = resp["choices"][0]; msg = ch.get("message", {}); u = resp.get("usage", {})
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
    fin = ch.get("finish_reason")
    return {"text": msg.get("content") or "", "finish_reason": fin, "truncated": fin == "length", "in_tokens": u.get("prompt_tokens"),
            "out_tokens": u.get("completion_tokens"), "think_tokens": len(reasoning), "seconds": dt, "cost_usd": 0.0,
            "extra": {"timings": resp.get("timings"), "reasoning_chars": len(reasoning), "seed_sent": seed, "ctx_declared": a.ctx,
                      "sampling": "temperature 1.0, top_p 0.95, top_k 64, no penalties"}}


run_all("local-gemma4-26b-basalt", a.out, send, rerun_void=a.rerun_void, only=a.only, input_limit=a.ctx - REPLY_CAP)
