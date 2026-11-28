"""The local side of the LLM test ladder: loads the model ONCE in llama-server and runs the chosen tests, one try each,
with the frozen prompts and the fixed settings below (same as the Bonsai and Qwen 3.8 runs).

    python run_local.py <llama_dir> <model.gguf> <ngl> <out_dir> [hexagon snake tetris fixbug]

Settings: thinking off, temperature 0.7, top_p 0.8, top_k 20, presence 1.5, seed 1, min-p 0, reply limit 12,000 tokens,
context 16,384, q8_0 KV cache, ub 256. Samples GPU and RAM once a second. Writes <out_dir>/<test>/page.html, reply.json,
run.json and <out_dir>/samples.csv, server.log. Stops the server at the end (never leaves the GPU loaded).
"""
import csv, json, re, statistics, subprocess, sys, threading, time, urllib.request
from pathlib import Path
import psutil

HERE = Path(__file__).resolve().parent
PROMPTS = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
PORT = 8083
llama, model, ngl, out = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), Path(sys.argv[4])
tests = sys.argv[5:] or ["hexagon", "snake", "tetris", "fixbug"]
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
srv = subprocess.Popen([str(llama / "llama-server.exe"), "-m", model, "--host", "127.0.0.1", "--port", str(PORT), "-c", "16384",
                        "-np", "1", "-ngl", str(ngl), "-ctk", "q8_0", "-ctv", "q8_0", "-ub", "256", "--jinja", "--min-p", "0"],
                       cwd=str(llama), stdout=log, stderr=subprocess.STDOUT)
t_load, ready = time.time(), False
while time.time() - t_load < 900 and srv.poll() is None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as r:
            if r.status == 200: ready = True; break
    except Exception: time.sleep(2)
load_s = round(time.time() - t_load, 1)
summary = {"model": Path(model).name, "ngl": ngl, "load_s": load_s, "tests": {}}
try:
    for test in tests:
        prompt = PROMPTS[test]
        if "{FILE}" in prompt:
            prompt = prompt.replace("{FILE}", (HERE / "broken_hexagon.html").read_text(encoding="utf-8"))
        d = out / test; d.mkdir(exist_ok=True)
        res = {"error": None if ready else "server not ready in 900 s"}
        if ready:
            body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": 12000, "temperature": 0.7, "top_p": 0.8,
                    "top_k": 20, "presence_penalty": 1.5, "seed": 1, "chat_template_kwargs": {"enable_thinking": False}}
            try:
                t1 = time.time()
                req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=7200) as r:
                    resp = json.loads(r.read().decode())
                content = resp["choices"][0]["message"].get("content") or ""
                tps = resp.get("timings", {}).get("predicted_per_second")
                res.update({"gen_s": round(time.time() - t1, 1), "tokens": resp.get("usage", {}).get("completion_tokens"),
                            "finish": resp["choices"][0].get("finish_reason"), "tok_s": round(tps, 2) if tps else None})
                (d / "reply.json").write_text(json.dumps(resp, indent=1, ensure_ascii=False), encoding="utf-8")
                m = re.search(r"```(?:html)?\s*\n(.*?)```", content, re.S)
                (d / "page.html").write_text((m.group(1) if m else content).strip(), encoding="utf-8")
            except Exception as e:
                res["error"] = repr(e)[:300]
        (d / "run.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        summary["tests"][test] = res
        print(test, json.dumps(res), flush=True)
finally:
    srv.terminate()
    try: srv.wait(timeout=60)
    except subprocess.TimeoutExpired: srv.kill()
    log.close(); time.sleep(2); stop.set()
pg = max((g for _, g, _ in samples), default=None)
summary["peak_vram_process_gb"] = round((pg - baseline) / 1024, 2) if pg else None
(out / "run.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
