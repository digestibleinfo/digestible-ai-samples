"""One recorded hexagon run for the ternary-bonsai trial (stage 3b).

    python run_hex.py <name> <model.gguf> <ngl>

Same prompt, sampling and server flags as trial/jobs/qwen-3-8-27b-16gb/scripts/run_tasks.py (t3_physics_hexagon):
non-thinking, temp 0.7, top_p 0.8, top_k 20, presence 1.5, seed 1, max 12000 tokens, ctx 16384, q8_0 KV cache.
Samples GPU/RAM once a second. Writes run.json, samples.csv, server.log, reply.json, hexagon.html to runs/<name>/.
"""
import csv, json, re, statistics, subprocess, sys, threading, time, urllib.request
from pathlib import Path
import psutil

LLAMA = Path("llama")  # folder with the Bonsai team's llama.cpp build
RUNS = Path("runs")
PORT = 8083
PROMPT = ("Bouncing ball(s) inside a rotating hexagon with gravity and collisions. Draw on a canvas. "
          "Output only one HTML file with inline CSS and JavaScript, no external files.")
name, model, ngl = sys.argv[1], sys.argv[2], int(sys.argv[3])
out = RUNS / name
out.mkdir(parents=True, exist_ok=True)
samples, stop = [], threading.Event()
t0 = time.time()

def gpu_mib():
    r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    return float(r.stdout.strip().splitlines()[0])

def sampler():
    with open(out / "samples.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t_s", "gpu_used_mib", "ram_used_gb"])
        while not stop.is_set():
            t = time.time() - t0; g, r = gpu_mib(), psutil.virtual_memory().used / 1e9
            samples.append((t, g, r)); w.writerow([f"{t:.1f}", g, f"{r:.2f}"]); f.flush(); time.sleep(0.95)

baseline = statistics.median([gpu_mib() for _ in range(10)])
threading.Thread(target=sampler, daemon=True).start()
log = open(out / "server.log", "w", encoding="utf-8")
srv = subprocess.Popen([str(LLAMA / "llama-server.exe"), "-m", model, "--host", "127.0.0.1", "--port", str(PORT), "-c", "16384",
                        "-np", "1", "-ngl", str(ngl), "-ctk", "q8_0", "-ctv", "q8_0", "-ub", "256", "--jinja", "--min-p", "0"],
                       cwd=str(LLAMA), stdout=log, stderr=subprocess.STDOUT)
t_load = time.time(); ready = False
while time.time() - t_load < 900 and srv.poll() is None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as r:
            if r.status == 200: ready = True; break
    except Exception: time.sleep(2)
load_s = round(time.time() - t_load, 1)
timing, error, content = {}, None, ""
if ready:
    body = {"messages": [{"role": "user", "content": PROMPT}], "max_tokens": 12000, "temperature": 0.7, "top_p": 0.8, "top_k": 20,
            "presence_penalty": 1.5, "seed": 1, "chat_template_kwargs": {"enable_thinking": False}}
    try:
        t1 = time.time()
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=7200) as r: resp = json.loads(r.read().decode())
        msg = resp["choices"][0]["message"]; content = msg.get("content") or ""
        tps = resp.get("timings", {}).get("predicted_per_second")
        timing = {"gen_s": round(time.time() - t1, 1), "tokens": resp.get("usage", {}).get("completion_tokens"),
                  "finish": resp["choices"][0].get("finish_reason"), "tok_s": round(tps, 2) if tps else None,
                  "prompt_tok_s": round(resp.get("timings", {}).get("prompt_per_second") or 0, 1),
                  "reasoning_chars": len(msg.get("reasoning_content") or "")}
        (out / "reply.json").write_text(json.dumps(resp, indent=1, ensure_ascii=False), encoding="utf-8")
        m = re.search(r"```(?:html)?\s*\n(.*?)```", content, re.S)
        html = (m.group(1) if m else content).strip()
        (out / "hexagon.html").write_text(html, encoding="utf-8")
        timing["html_found"] = "<canvas" in html.lower() or "<html" in html.lower()
    except Exception as e:
        error = repr(e)[:300]
else:
    error = "server not ready in 900 s"
srv.terminate()
try: srv.wait(timeout=60)
except subprocess.TimeoutExpired: srv.kill()
log.close(); time.sleep(2); stop.set()
pg = max(g for _, g, _ in samples) if samples else None; pr = max(r for _, _, r in samples) if samples else None
(out / "run.json").write_text(json.dumps({"name": name, "model": Path(model).name, "ngl": ngl, "load_s": load_s,
    "peak_vram_process_gb": round((pg - baseline) / 1024, 2) if pg else None, "peak_ram_gb": round(pr, 2) if pr else None,
    "timing": timing, "error": error}, indent=1), encoding="utf-8")
print(json.dumps({"name": name, "timing": timing, "error": error}))

