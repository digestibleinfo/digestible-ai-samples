"""Basalt version of trial/llm_ladder/run_local.py: ONLY the server launch is different (basalt serve instead of
llama-server). Same frozen prompts.json and broken_hexagon.html (read from the ladder folder, not edited), same request
body, same page extraction, same samples.csv and run.json layout.

    python run_local_basalt.py <basalt_dir> <config.json> <cuda_bin_dir> <port> <out_dir> [hexagon snake tetris fixbug]

Request settings are the ladder's: thinking off, temperature 0.7, top_p 0.8, top_k 20, presence 1.5, seed 1, reply limit
12,000 tokens. Basalt takes its context from the config (16,384). q8_0 KV and ub 256 do not exist in Basalt (its default).
Samples GPU memory, GPU power and RAM once a second. Stops the server at the end.
"""
import csv, json, os, re, statistics, subprocess, sys, threading, time, urllib.request
from pathlib import Path
import psutil

LADDER = Path(os.environ["LADDER_DIR"]) if os.environ.get("LADDER_DIR") else Path(__file__).resolve().parents[1]
PROMPTS = json.loads((LADDER / "prompts.json").read_text(encoding="utf-8"))
E = os.environ  # BASALT_DIR, BASALT_CONFIG, CUDA_BIN, BASALT_PORT, OUT_DIR can replace the arguments (short command on screen)
if len(sys.argv) >= 6:
    basalt, config, cuda_bin, PORT, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), Path(sys.argv[5])
    tests = sys.argv[6:] or ["hexagon", "snake", "tetris", "fixbug"]
else:
    basalt, config, cuda_bin, PORT, out = Path(E["BASALT_DIR"]), E["BASALT_CONFIG"], E["CUDA_BIN"], int(E["BASALT_PORT"]), Path(E["OUT_DIR"])
    tests = sys.argv[1:] or ["hexagon", "snake", "tetris", "fixbug"]
VENV_SCRIPTS = E.get("BASALT_VENV_SCRIPTS", "")
out.mkdir(parents=True, exist_ok=True)
samples, stop = [], threading.Event()
t0 = time.time()


def gpu():
    r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    a, b = r.stdout.strip().splitlines()[0].split(",")
    return float(a), float(b)


def sampler():
    with open(out / "samples.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t_s", "gpu_used_mib", "gpu_power_w", "ram_used_gb"])
        while not stop.is_set():
            t = time.time() - t0; g, p = gpu(); r = psutil.virtual_memory().used / 1e9
            samples.append((t, g, p, r)); w.writerow([f"{t:.1f}", g, p, f"{r:.2f}"]); f.flush(); time.sleep(0.95)


baseline = statistics.median([gpu()[0] for _ in range(10)])
base_ram = psutil.virtual_memory().used / 1e9
threading.Thread(target=sampler, daemon=True).start()
log = open(out / "server.log", "w", encoding="utf-8")
env = dict(os.environ); env["PATH"] = (VENV_SCRIPTS + os.pathsep if VENV_SCRIPTS else "") + cuda_bin + os.pathsep + env["PATH"]
srv = subprocess.Popen([str(basalt / "bin" / "basalt.exe"), "serve", "--config", config], cwd=str(basalt), env=env,
                       stdout=log, stderr=subprocess.STDOUT)


def tail_log():  # show the server console on screen, without lines that contain a path
    pos = 0
    while not stop.is_set():
        try:
            with open(out / "server.log", encoding="utf-8", errors="replace") as f:
                f.seek(pos); data = f.read(); pos = f.tell()
            for ln in data.splitlines():
                if ":\\" not in ln and "\\\\" not in ln and "/" + "Users" not in ln:
                    print(ln[:86], flush=True)
        except Exception: pass
        time.sleep(1)


if os.environ.get("SHOW_LOG"): threading.Thread(target=tail_log, daemon=True).start()
(out / "server.pid").write_text(str(srv.pid))
t_load, ready = time.time(), False
while time.time() - t_load < 900 and srv.poll() is None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=5) as r:
            h = json.loads(r.read().decode())
            if r.status == 200 and not (h.get("load") and h["load"].get("percent", 100) < 100) and h.get("status", "ok") in ("ok", "ready"):
                ready = True; break
    except Exception: pass
    time.sleep(2)
load_s = round(time.time() - t_load, 1)
summary = {"model": "Gemma-4-26B-A4B-it-NVFP4-F8.basalt", "engine": "basalt v0.6.0", "load_s": load_s, "tests": {}}
try:
    try:
        props = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/props", timeout=10).read().decode()
        (out / "props.json").write_text(props, encoding="utf-8")
    except Exception as e:
        (out / "props.json").write_text(repr(e))
    for test in tests:
        prompt = PROMPTS[test]
        if "{FILE}" in prompt:
            prompt = prompt.replace("{FILE}", (LADDER / "broken_hexagon.html").read_text(encoding="utf-8"))
        d = out / test; d.mkdir(exist_ok=True)
        res = {"error": None if ready else "server not ready in 900 s"}
        if ready:
            body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": 12000, "temperature": 0.7, "top_p": 0.8,
                    "top_k": 20, "presence_penalty": 1.5, "seed": 1, "min_p": 0, "chat_template_kwargs": {"enable_thinking": False}}
            try:
                t1 = time.time()
                req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions", data=json.dumps(body).encode(),
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=7200) as r:
                    resp = json.loads(r.read().decode())
                msg = resp["choices"][0]["message"]
                content = msg.get("content") or ""
                gen_s = time.time() - t1
                tm = resp.get("timings", {}) or {}
                toks = resp.get("usage", {}).get("completion_tokens")
                tps = tm.get("predicted_per_second")
                res.update({"gen_s": round(gen_s, 1), "tokens": toks, "finish": resp["choices"][0].get("finish_reason"),
                            "tok_s": round(tps, 2) if tps else None, "tok_s_wall": round(toks / gen_s, 2) if toks else None,
                            "timings": tm, "reasoning_chars": len(msg.get("reasoning_content") or "")})
                (d / "reply.json").write_text(json.dumps(resp, indent=1, ensure_ascii=False), encoding="utf-8")
                m = re.search(r"```(?:html)?\s*\n(.*?)```", content, re.S)
                (d / "page.html").write_text((m.group(1) if m else content).strip(), encoding="utf-8")
            except Exception as e:
                res["error"] = repr(e)[:300]
        (d / "run.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        summary["tests"][test] = res
        print(test, json.dumps({k: v for k, v in res.items() if k != "timings"}), flush=True)
finally:
    subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
    try: srv.wait(timeout=60)
    except subprocess.TimeoutExpired: pass
    log.close(); time.sleep(3); stop.set()
summary["vram_peak_gb"] = round((max((g for _, g, _, _ in samples), default=0) - baseline) / 1024, 2)
summary["ram_peak_gb_over_baseline"] = round(max((r for *_, r in samples), default=0) - base_ram, 2)
summary["gpu_power_max_w"] = max((p for _, _, p, _ in samples), default=None)
summary["gpu_power_mean_w_while_running"] = round(statistics.mean(p for _, _, p, _ in samples), 1) if samples else None
(out / "run.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")



