"""Clean play clips (1280x720, real time, page code unchanged) of every saved page, played by a bot or scripted keys.
    python play_clips.py <builds_dir> <out_dir> [only ids...]      e.g. runs/gemma/builds media/play/gemma maze
Writes <out>/<build>[_step].webm and play_notes.json (what the bot saw: page errors, state). Prints no paths."""
import json, sys, time
from collections import deque
from pathlib import Path
from playwright.sync_api import sync_playwright

MAP = [l.strip() for l in (Path(__file__).resolve().parents[1] / "kit" / "games" / "maze_map.txt").read_text().splitlines() if l.strip()]
VIEW = {"width": 1280, "height": 720}
notes = {}


def bfs(start, goal):
    prev = {start: None}; q = deque([start])
    while q:
        x, y = q.popleft()
        if (x, y) == goal: break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if 0 <= n[1] < len(MAP) and 0 <= n[0] < len(MAP[0]) and MAP[n[1]][n[0]] != "#" and n not in prev: prev[n] = (x, y); q.append(n)
    p, c = [], goal
    while c: p.append(c); c = prev[c]
    return p[::-1]


def run(name, html, out, fn):
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        cx = br.new_context(viewport=VIEW, record_video_dir=str(out / "_tmp"), record_video_size=VIEW)
        pg = cx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160])); pg.on("dialog", lambda d: d.dismiss())
        info = {}
        try:
            pg.goto(Path(html).resolve().as_uri(), wait_until="load", timeout=15000); pg.wait_for_timeout(500)
            info = fn(pg) or {}
        except Exception as e:
            info = {"bot_error": repr(e)[:160]}
        info["page_errors"] = errs[:5]; info["page_error_count"] = len(errs)
        pg.wait_for_timeout(1500)
        cx.close(); br.close()
    for v in (out / "_tmp").glob("*.webm"):
        v.replace(out / f"{name}.webm")
    notes[name] = info
    print(name, json.dumps({k: v for k, v in info.items() if k != "page_errors"})[:150], flush=True)


def maze(pg):
    path = bfs((4, 4), (17, 11)); wp = [(x + .5, y + .5) for x, y in path][1:]
    import math
    down = set()
    def hold(want):
        for k in list(down - want): pg.keyboard.up(k); down.discard(k)
        for k in want - down: pg.keyboard.down(k); down.add(k)
    t0 = time.time(); i = 0; s = {}
    while time.time() - t0 < 130:
        s = pg.evaluate("window.maze.state()")
        if s.get("won") or s.get("caught"): break
        tx, ty = wp[i]
        if math.hypot(tx - s["x"], ty - s["y"]) < 0.3 and i < len(wp) - 1: i += 1; tx, ty = wp[i]
        err = (math.atan2(ty - s["y"], tx - s["x"]) - s["angle"] + math.pi) % (2 * math.pi) - math.pi
        want = set()
        if err > 0.12: want.add("ArrowRight")
        elif err < -0.12: want.add("ArrowLeft")
        if abs(err) < 0.5: want.add("ArrowUp")
        hold(want); time.sleep(0.04)
    hold(set()); pg.wait_for_timeout(3500)
    s = pg.evaluate("window.maze.state()")
    return {"end_state": {k: v for k, v in s.items() if k != "stalkers"}, "seconds_played": round(time.time() - t0, 1), "outcome": "escaped" if s.get("won") else ("caught" if s.get("caught") else "timeout")}


def chess(pg):
    tried = []
    want = ["e2e4", "g1f3", "f1c4", "d2d3", "b1c3", "c1e3", "e1g1"]
    def fen(): return pg.evaluate("window.chess.fen()")
    for mv in want:
        try:
            f0 = fen()
            pg.locator(f'[data-square="{mv[:2]}"]').click(timeout=3000); pg.wait_for_timeout(300)
            pg.locator(f'[data-square="{mv[2:4]}"]').click(timeout=3000)
        except Exception as e:
            tried.append((mv, "click failed")); continue
        t = time.time(); changed = False
        while time.time() - t < 9:
            pg.wait_for_timeout(400)
            if len(set(fen().split()[1:2])) and fen().split()[1] == "w" and fen() != f0: changed = True; break
        tried.append((mv, "reply seen" if changed else "no reply in 9 s"))
        if not changed and len(tried) >= 3: break
    pg.wait_for_timeout(1500)
    return {"moves": tried}


def bugfix(pg):
    t0 = time.time(); seq = ["ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"]; j = 0; restarted = False
    while time.time() - t0 < 42:
        k = seq[j % 4]; j += 1
        pg.keyboard.down(k); pg.wait_for_timeout(700); pg.keyboard.up(k)
        if not restarted and time.time() - t0 > 34: pg.keyboard.press("r"); restarted = True
    try: st = pg.evaluate("(window.game&&window.game.state)?window.game.state():null")
    except Exception: st = None
    return {"seconds": round(time.time() - t0, 1), "state_at_end": st}


TOWERS = [("pulse", 4, 3), ("pulse", 6, 3), ("frost", 8, 5), ("pulse", 6, 5), ("pulse", 9, 6), ("pulse", 10, 8)]


def td(pg, step):
    box = pg.locator("canvas").first.bounding_box(); done = []
    def cell(c, r): return (box["x"] + (c + .5) * 48, box["y"] + (r + .5) * 48)
    def build(kind, c, r):
        pg.locator(f'[data-tower="{kind}"]').first.click(timeout=2500); x, y = cell(c, r); pg.mouse.click(x, y)
    pg.locator("canvas").first.scroll_into_view_if_needed()
    box = pg.locator("canvas").first.bounding_box()
    t0 = time.time(); started = False; idx = 0; sold = False
    while time.time() - t0 < 48:
        el = time.time() - t0
        try:
            if idx < len(TOWERS) and el > 1.0 + idx * 4:
                k, c, r = TOWERS[idx]
                if k == "frost" and step == "td0": idx += 1; continue
                build(k, c, r); idx += 1
            if not started and el > 3:
                pg.locator('[data-action="start-wave"]').first.click(timeout=2500); started = True
            if step == "td3" and not sold and el > 36:
                x, y = cell(6, 3); pg.mouse.click(x, y, button="right"); sold = True
        except Exception as e:
            done.append(repr(e)[:80]); idx += 1
        pg.wait_for_timeout(250)
    st = None
    try: st = pg.evaluate("window.td.state()")
    except Exception: pass
    return {"bot_notes": done[:4], "end": ({k: st[k] for k in ("status", "money", "lives", "wave", "kills")} | {"towers": len(st["towers"])}) if st else None}


def main():
    builds, out = Path(sys.argv[1]), Path(sys.argv[2]); only = sys.argv[3:]
    for jf in sorted(builds.glob("*_try?.json")):
        rec = json.loads(jf.read_text(encoding="utf-8")); bid = jf.stem; task = rec["task"]
        if only and bid not in only and task not in only: continue
        for st in rec["steps"]:
            if st.get("failed") or not st.get("html_file"): print(bid, st["step"], "no page, no clip", flush=True); notes[f"{bid}_{st['step']}"] = {"no_page": st.get("fail_reason")}; continue
            h = builds / st["html_file"]; name = f"{bid}_{st['step']}"
            fn = {"maze": maze, "chess": chess, "bugfix": bugfix}.get(task) or (lambda pg, s=st["step"]: td(pg, s))
            run(name, h, out, fn)
    (out / "play_notes.json").write_text(json.dumps(notes, indent=1));


main()
