"""Gemma session for the recorded run: boots Basalt (context 49,152), waits until the model is loaded, samples GPU memory, power
and RAM once a second, runs kit/run_local.py (all 21 Gemma calls) with the server log shown on screen (lines with paths are
dropped), then stops the server by its PID. Prints no paths.   python gemma_session.py   (run from the work folder)"""
import csv, json, os, statistics, subprocess, sys, threading, time, urllib.request
from pathlib import Path
import psutil
E = os.environ
basalt, config, cuda_bin, PORT = Path(E["BASALT_DIR"]), E["BASALT_CONFIG"], E["CUDA_BIN"], int(E["BASALT_PORT"])
out = Path("runs/gemma"); out.mkdir(parents=True, exist_ok=True)
CTX = 49152
stop, samples, t0 = threading.Event(), [], time.time()

def gpu():
    r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    a, b = r.stdout.strip().splitlines()[0].split(","); return float(a), float(b)

def sampler():
    with open(out / "samples.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t_s", "gpu_used_mib", "gpu_power_w", "ram_used_gb"])
        while not stop.is_set():
            t = time.time() - t0; g, p = gpu(); r = psutil.virtual_memory().used / 1e9
            samples.append((t, g, p, r)); w.writerow([f"{t:.1f}", g, p, f"{r:.2f}"]); f.flush(); time.sleep(0.95)

def tail_log():
    pos = 0
    while not stop.is_set():
        try:
            with open(out / "server.log", encoding="utf-8", errors="replace") as f:
                f.seek(pos); data = f.read(); pos = f.tell()
            for ln in data.splitlines():
                if ":\\" not in ln and "\\\\" not in ln and "Users" not in ln and ln.strip(): print(ln[:86], flush=True)
        except Exception: pass
        time.sleep(1)

baseline = statistics.median([gpu()[0] for _ in range(10)]); base_ram = psutil.virtual_memory().used / 1e9
threading.Thread(target=sampler, daemon=True).start()
log = open(out / "server.log", "w", encoding="utf-8")
env = dict(os.environ); env["PATH"] = E["BASALT_VENV_SCRIPTS"] + os.pathsep + cuda_bin + os.pathsep + env["PATH"]
srv = subprocess.Popen([str(basalt / "bin" / "basalt.exe"), "serve", "--config", config], cwd=str(basalt), env=env, stdout=log, stderr=subprocess.STDOUT)
(out / "server.pid").write_text(str(srv.pid))
threading.Thread(target=tail_log, daemon=True).start()
t_load, ready = time.time(), False
while time.time() - t_load < 900 and srv.poll() is None:
    try:
        with urllib.request.urlopen(f"htt<path>", timeout=5) as r:
            h = json.loads(r.read().decode())
            if h.get("loaded") and h.get("max_context") == CTX: ready = True; break
    except Exception: pass
    time.sleep(2)
load_s = round(time.time() - t_load, 1); rc = None
try:
    if ready:
        time.sleep(2); print(f"model loaded in {load_s} s, context {CTX}", flush=True)
        try: (out / "props.json").write_text(urllib.request.urlopen(f"htt<path>", timeout=10).read().decode(), encoding="utf-8")
        except Exception as e: (out / "props.json").write_text(repr(e))
        rc = subprocess.run([sys.executable, "kit/run_local.py", "--base-url", f"htt<path>", "--out", "runs/gemma", "--ctx", str(CTX)]).returncode
    else: print("server not ready in 900 s", flush=True)
finally:
    time.sleep(3)
    subprocess.run(["taskkill", "/PID", str(srv.pid), "/T", "/F"], capture_output=True)
    try: srv.wait(timeout=60)
    except subprocess.TimeoutExpired: pass
    log.close(); time.sleep(3); stop.set(); time.sleep(1)
    peak = max((g for _, g, _, _ in samples), default=0)
    summ = {"engine": "basalt v0.6.0", "model": "Gemma-4-26B-A4B-it-NVFP4-F8", "context": CTX, "load_s": load_s, "run_local_exit": rc,
            "gpu_baseline_mib": baseline, "gpu_peak_mib": peak, "vram_peak_gb_over_baseline": round((peak - baseline) / 1024, 2),
            "ram_peak_gb_over_baseline": round(max((r for *_, r in samples), default=0) - base_ram, 2),
            "gpu_power_max_w": max((p for _, _, p, _ in samples), default=None),
            "gpu_power_mean_w_run": round(statistics.mean(p for _, _, p, _ in samples), 1) if samples else None,
            "wall_s": round(time.time() - t0, 1)}
    (out / "session.json").write_text(json.dumps(summ, indent=1)); print("server stopped", flush=True)
