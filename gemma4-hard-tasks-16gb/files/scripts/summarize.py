"""Counts everything from the saved jsons (no hand counting). Prints markdown tables and a totals block."""
import json, sys
from pathlib import Path
J = Path(__file__).resolve().parents[1]
disp = Path(r"<path>")
TASKS = ["maze", "bugfix", "chess", "td"]
out = []
tot = {}
for m, label in (("gemma", "Gemma 4 26B (local)"), ("haiku", "Claude Haiku 5.5")):
    out.append(f"\n### {label}: builds\n| build | result | checks (final step) | failed checks / reason | out tokens | think tokens | model time s | cost c |\n|---|---|---|---|---|---|---|---|")
    fails = {t: 0 for t in TASKS}; per_step = {}
    for t in TASKS:
        for k in (1, 2, 3):
            b = f"{t}_try{k}"
            rec = json.loads((J / "runs" / m / "builds" / f"{b}.json").read_text(encoding="utf-8"))
            res = json.loads((J / "runs" / m / "results" / f"{b}.json").read_text(encoding="utf-8"))
            failed = res["failed"]; fails[t] += failed
            steps = res["steps"]
            last = steps[-1]["summary"]
            reason = "; ".join(f"{s['step']}: " + (s.get("page_failed") or ", ".join(s["summary"]["failed"])) for s in steps if s.get("page_failed") or s["summary"]["failed"]) or "-"
            ot = sum((s.get("out_tokens") or 0) for s in rec["steps"]); th = sum((s.get("think_tokens") or 0) for s in rec["steps"])
            sec = sum((s.get("seconds") or 0) for s in rec["steps"]); cost = sum((s.get("cost_usd") or 0) for s in rec["steps"]) * 100
            out.append(f"| {b} | {'FAILED' if failed else 'passed'} | {last['passed']} of {last['total']} | {reason[:230]} | {ot} | {th} | {sec:.0f} | {cost:.2f} |")
            if t == "td":
                per_step[b] = [(s["step"], s["summary"]["passed"], s["summary"]["total"]) for s in steps]
    out.append(f"\nTower defence per step ({label}):\n| try | td0 pulse | td1 frost | td2 brutes | td3 sell |\n|---|---|---|---|---|")
    for b, v in per_step.items(): out.append(f"| {b} | " + " | ".join(f"{p} of {n}" for _, p, n in v) + " |")
    tot[m] = fails
    n = sum(fails.values())
    out.append(f"\n{label}: failed builds {n} of 12 (" + ", ".join(f"{t} {fails[t]} of 3" for t in TASKS) + f"); passed {12 - n}")
# Haiku sensitivity: truncated-by-continuation builds judged on their final page (NOT the score)
if disp.exists():
    out.append("\n### Haiku disputed builds (final page of the multi-turn reply, checked with the same checks; NOT counted in the score)")
    for f in sorted(disp.glob("*_try?.json")):
        r = json.loads(f.read_text(encoding="utf-8")); s = r["steps"][0]["summary"]
        out.append(f"- {r['build']}: {s['passed']} of {s['total']} checks passed, failed: {s['failed'] or 'none'}")
# tokens / time / cost
for m in ("gemma", "haiku"):
    tin = tout = tth = 0; sec = 0.0; cost = 0.0; calls = 0; trunc = 0
    for f in sorted((J / "runs" / m / "builds").glob("*_try?.json")):
        for s in json.loads(f.read_text(encoding="utf-8"))["steps"]:
            if "out_tokens" not in s: continue
            calls += 1; tin += s["in_tokens"] or 0; tout += s["out_tokens"] or 0; tth += s["think_tokens"] or 0; sec += s["seconds"] or 0; cost += s["cost_usd"] or 0; trunc += bool(s.get("truncated"))
    out.append(f"\n{m}: {calls} calls, input tokens {tin}, output tokens {tout}, thinking {'(reasoning chars) ' if m == 'gemma' else 'tokens '}{tth}, time {sec:.0f} s ({sec/60:.1f} min), cost {cost*100:.2f} cents, truncated {trunc}")
print("\n".join(out))
