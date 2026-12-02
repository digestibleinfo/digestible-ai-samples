"""Shared test harness: opens one page in headless Chromium at 1280x720, records it to a video, collects page errors,
runs named yes/no checks (each with its own time limit) and returns a list of results.

A check is a function f(ctx) -> (ok: bool, detail: str). An exception or a time-out is a FAIL with the reason.
ctx has: page, errors (list of page errors), t (seconds since load). Nothing here prints a local path.
Every ctx.ev() call runs through the DevTools protocol with a hard per-call time limit, so a page script that hangs inside
one check is terminated after ctx.call_s seconds (default 20) and only that check fails; the later checks continue.
"""
import json, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright

VIEW = {"width": 1280, "height": 720}

FREEZE_JS = """
(() => {
  const raf = window.requestAnimationFrame.bind(window), st = window.setTimeout.bind(window), si = window.setInterval.bind(window);
  window.__freeze = true; const held = [];
  window.requestAnimationFrame = cb => { if (window.__freeze) { held.push(['raf', cb]); return held.length; } return raf(cb); };
  window.setTimeout = (cb, ms, ...a) => { if (window.__freeze && typeof cb === 'function' && (ms || 0) <= 100) { held.push(['to', cb, ms, a]); return held.length; } return st(cb, ms, ...a); };
  window.setInterval = (cb, ms, ...a) => { if (window.__freeze && typeof cb === 'function' && (ms || 0) <= 100) { held.push(['iv', cb, ms, a]); return held.length; } return si(cb, ms, ...a); };
  window.__unfreeze = () => { window.__freeze = false; for (const h of held.splice(0)) { if (h[0] === 'raf') raf(h[1]); else if (h[0] === 'to') st(h[1], h[2], ...h[3]); else si(h[1], h[2], ...h[3]); } };
})();
"""


class Ctx:
    def __init__(self, page, errors, cdp):
        self.page, self.errors, self.cdp, self.t0, self.call_s, self.deadline = page, errors, cdp, time.time(), 20, None

    @property
    def t(self):
        return time.time() - self.t0

    def ev(self, js, arg=None, timeout_s=None):
        """evaluate js (an expression, statements, or an arrow function applied to arg) with a hard time limit"""
        if self.deadline and time.time() > self.deadline: raise TimeoutError("this check ran past its own time limit")
        expr = "(()=>{const __r=eval(%s); return typeof __r==='function' ? __r(%s) : __r;})()" % (json.dumps(js), json.dumps(arg) if arg is not None else "undefined")
        r = self.cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True,
                                                "timeout": int((timeout_s or self.call_s) * 1000)})
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]; txt = (d.get("exception") or {}).get("description") or d.get("text", "")
            raise RuntimeError("page script failed or was cut off: " + re.sub(r"\s+", " ", txt)[:100])
        return r["result"].get("value")

    def hold(self, keys, seconds):
        for k in keys: self.page.keyboard.down(k)
        time.sleep(seconds)
        for k in keys: self.page.keyboard.up(k)

    def press(self, key):
        self.page.keyboard.press(key)

    def settle(self, seconds=0.15):
        """let timers a previous action started (e.g. Black's pending reply) finish before the next position is loaded"""
        time.sleep(seconds)


def run_page(html_path, checks, rec_dir=None, tag="page", total_limit=600, freeze=False):
    """checks: list of (name, func, limit_seconds). Returns list of dicts {name, ok, detail, seconds}."""
    results = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        kw = dict(viewport=VIEW)
        if rec_dir:
            Path(rec_dir).mkdir(parents=True, exist_ok=True)
            kw.update(record_video_dir=str(rec_dir), record_video_size=VIEW)
        cx = br.new_context(**kw)
        if freeze: cx.add_init_script(FREEZE_JS)
        page = cx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on("dialog", lambda d: d.dismiss())
        t_start = time.time()
        try:
            page.goto(Path(html_path).resolve().as_uri(), wait_until="load", timeout=15000)
            page.wait_for_timeout(300)
        except Exception as e:
            results.append(dict(name="page opens", ok=False, detail="load failed: " + repr(e)[:120], seconds=0))
            for name, f, lim in checks:
                results.append(dict(name=name, ok=False, detail="page did not load", seconds=0))
            cx.close(); br.close(); return _rename_video(rec_dir, tag, results)
        ctx = Ctx(page, errors, cx.new_cdp_session(page))
        for name, f, lim in checks:
            if time.time() - t_start > total_limit:
                results.append(dict(name=name, ok=False, detail="total time limit reached", seconds=0)); continue
            t1 = time.time()
            page.set_default_timeout(max(2000, int(lim * 1000)))
            ctx.call_s = min(20, max(3, lim)); ctx.deadline = t1 + lim
            try:
                r = f(ctx)
                ok, detail = bool(r[0]), str(r[1])
                if time.time() - t1 > lim:
                    ok, detail = False, f"over time limit {lim}s: " + detail
            except Exception as e:
                ok, detail = False, "error: " + re.sub(r"\s+", " ", repr(e))[:160]
            results.append(dict(name=name, ok=ok, detail=detail, seconds=round(time.time() - t1, 1)))
            try:
                for k in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"): page.keyboard.up(k)
            except Exception:
                pass
        cx.close(); br.close()
    return _rename_video(rec_dir, tag, results)


def _rename_video(rec_dir, tag, results):
    if rec_dir:
        for v in Path(rec_dir).glob("*.webm"):
            if not v.name.startswith(tag):
                try: v.rename(Path(rec_dir) / f"{tag}.webm")
                except Exception: pass
    return results


def summarize(results):
    return {"passed": sum(r["ok"] for r in results), "total": len(results),
            "failed": [r["name"] for r in results if not r["ok"]]}
