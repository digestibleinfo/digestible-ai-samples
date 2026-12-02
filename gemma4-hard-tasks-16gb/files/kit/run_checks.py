"""Runs the hidden checks over the saved pages of one model's builds (same code for both models).

    python run_checks.py --builds <dir with builds/> [--only chess_try1] [--redo]

Per build: bugfix, chess, maze = one page; td = four pages (steps td0..td3), each checked with ALL checks of its step and
the earlier steps. Every page is recorded at 1280x720 (webm) under recordings/. Each page is checked in its own process with
a hard time limit (a page that hangs the browser is killed and counts as failed: "hung or too slow"). A build FAILED if any
step fails any check, a step has no page, a reply was truncated, or a page crashes or hangs. Writes results/<build>.json
(resume-safe: a finished result is skipped unless --redo; a redo renames the old file, never overwrites). Prints no paths.
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
KIT = Path(__file__).resolve().parent
SCRIPT = {"bugfix": "check_bugfix.py", "chess": "check_chess.py", "maze": "check_maze.py", "td": "check_td.py"}
GUARD_S = {"bugfix": 300, "chess": 1200, "maze": 900, "td": 1500}   # hard limit per page (all its checks together)


def summarize(res): return {"passed": sum(r["ok"] for r in res), "total": len(res), "failed": [r["name"] for r in res if not r["ok"]]}


def check_page(task, step, html, rec_dir=None, tag="page", timeout=None):
    cmd = [sys.executable, str(KIT / "checks" / SCRIPT[task]), str(html)]
    if task == "td": cmd.append(step[-1] if not step.isdigit() else step)
    if rec_dir: cmd.append(str(rec_dir))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    try:
        out, _ = p.communicate(timeout=timeout or float(os.environ.get("KIT_GUARD_S", GUARD_S[task])))
        j = json.loads(out[out.index("{"):])
        return j["results"]
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        return [{"name": "page hung or too slow", "ok": False, "detail": "the checks did not finish within the hard time limit; page and browser killed", "seconds": 0}]
    except Exception as e:
        return [{"name": "checker could not read the page", "ok": False, "detail": repr(e)[:100], "seconds": 0}]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--builds", required=True); ap.add_argument("--only", nargs="*"); ap.add_argument("--redo", action="store_true")
    a = ap.parse_args(); base = Path(a.builds)
    (base / "results").mkdir(exist_ok=True)
    for jf in sorted((base / "builds").glob("*_try?.json")):
        bid = jf.stem
        if a.only and bid not in a.only and bid.split("_")[0] not in a.only: continue
        rec = json.loads(jf.read_text(encoding="utf-8"))
        if rec.get("void"): print(f"{bid}: void, not checked"); continue
        rf = base / "results" / f"{bid}.json"
        if rf.exists():
            if not a.redo: print(f"{bid}: already checked"); continue
            n = 1
            while (base / "results" / f"{bid}.old{n}.json").exists(): n += 1
            rf.rename(base / "results" / f"{bid}.old{n}.json")
        steps = []
        for st in rec["steps"]:
            if st.get("failed") or not st.get("html_file"):
                steps.append({"step": st["step"], "page_failed": st.get("fail_reason"), "results": [], "summary": {"passed": 0, "total": 0, "failed": [st.get("fail_reason") or "no page"]}}); continue
            res = check_page(rec["task"], st["step"], base / "builds" / st["html_file"], base / "recordings" / f"{bid}_{st['step']}")
            steps.append({"step": st["step"], "results": res, "summary": summarize(res)})
            print(f"{bid} {st['step']}: {summarize(res)['passed']} of {summarize(res)['total']} checks passed", flush=True)
        failed = any(s.get("page_failed") or s["summary"]["failed"] for s in steps)
        rf.write_text(json.dumps({"build": bid, "model": rec["model"], "failed": failed, "steps": steps, "checked": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
