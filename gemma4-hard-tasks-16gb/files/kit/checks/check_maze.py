"""Hidden checks, task 3 (3D raycast maze with 3 stalkers and a minimap). Every check tests something the maze prompt states:
the exact map, start, controls and speed ranges, solid walls, the first-person view (first canvas), the minimap (second canvas),
three stalkers (start cells, 10 s delay, 1.5 cells/s, shortest path through corridors, contact below 0.5 cells = "Caught!"),
billboards hidden behind walls, the goal and "You escaped!", R, and the deterministic window.maze.step(n) plus the test hooks.
All movement checks run with the page's own loop held and use step(n) (1/60 s per step), so timing never matters; one last check
releases the loop and requires real-time running.
Usage: python check_maze.py page.html [record_dir]
"""
import io, json, math, sys, time
from collections import deque
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from harness import run_page, summarize
from PIL import Image, ImageChops

MAP = (HERE.parent / "games" / "maze_map.txt").read_text(encoding="utf-8").strip().split("\n")
START = (4.5, 4.5)
STARTS = [(1.5, 7.5), (7.5, 7.5), (1.5, 1.5)]
GOAL = next((x, y) for y, r in enumerate(MAP) for x, ch in enumerate(r) if ch == "G")
PARK = [[1.5, 1.5], [1.5, 7.5], [2.5, 7.5]]          # three cells behind the start, outside the east-facing view
OPEN = lambda x, y: 0 <= y < len(MAP) and 0 <= x < len(MAP[0]) and MAP[y][x] in ".SG"


def st(c): return c.ev("window.maze.state()")
def norm(a): return (a + math.pi) % (2 * math.pi) - math.pi
def step(c, n): c.ev(f"window.maze.step({n})")


def bfs_dist(a, b):
    q = deque([a]); d = {a: 0}
    while q:
        x, y = q.popleft()
        if (x, y) == b: return d[(x, y)]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if OPEN(*n) and n not in d: d[n] = d[(x, y)] + 1; q.append(n)
    return None


def cell(p): return (int(math.floor(p["x"])), int(math.floor(p["y"])))
def on_line(p): return min(abs(p["x"] - math.floor(p["x"]) - .5), abs(p["y"] - math.floor(p["y"]) - .5)) < 0.04


def reset(c):
    c.page.keyboard.press("r"); step(c, 0)


def hold_step(c, keys, n):
    for k in keys: c.page.keyboard.down(k)
    s0 = st(c); step(c, n)
    for k in keys: c.page.keyboard.up(k)
    return s0, st(c)


def inner_shot(c, idx):
    """screenshot of the canvas number idx without its border and padding (element screenshot: scrolls into view for big canvases)"""
    import base64
    data = c.ev("i => { try { return document.querySelectorAll('canvas')[i].toDataURL('image/png'); } catch (e) { return null; } }", idx)
    if data and data.startswith("data:image/png;base64,"):
        im = Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1]))).convert("RGBA")
        if im.getchannel("A").getextrema()[1] > 0:
            bg = Image.new("RGBA", im.size, (0, 0, 0, 255)); bg.alpha_composite(im); return bg.convert("RGB")
    loc = c.page.locator("canvas").nth(idx)
    b = c.ev("i => { const e = document.querySelectorAll('canvas')[i]; const s = getComputedStyle(e); const f = k => parseFloat(s[k]) || 0; return [f('borderLeftWidth')+f('paddingLeft'), f('borderTopWidth')+f('paddingTop'), f('borderRightWidth')+f('paddingRight'), f('borderBottomWidth')+f('paddingBottom')]; }", idx)
    im = Image.open(io.BytesIO(loc.screenshot())).convert("RGB")
    w, h = im.size
    return im.crop((int(round(b[0])), int(round(b[1])), w - int(round(b[2])), h - int(round(b[3]))))


def c_open(c):
    n = c.ev("document.querySelectorAll('canvas').length")
    boxes = c.ev("[...document.querySelectorAll('canvas')].map(e => { const r = e.getBoundingClientRect(); return [r.left + scrollX, r.top + scrollY, r.width, r.height]; })")
    s = st(c) if c.ev("typeof (window.maze||{}).state") == "function" else None
    miss = [k for k in ("step", "setPlayer", "setStalkers") if c.ev(f"typeof (window.maze||{{}}).{k}") != "function"]
    if n < 2 or s is None or miss: return False, f"canvases {n}, missing functions {miss}, state {s}"
    a, b = boxes[0], boxes[1]
    apart = a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1]
    shape = all(isinstance(s.get(k), (int, float)) and math.isfinite(s[k]) for k in ("x", "y", "angle", "t")) and s.get("won") is False and s.get("caught") is False \
        and isinstance(s.get("stalkers"), list) and len(s["stalkers"]) == 3
    ok = a[2] >= 640 and a[3] >= 360 and b[2] >= 210 and b[3] >= 150 and apart and shape and not c.errors
    return ok, f"canvas sizes {[round(x) for x in a[2:]]} and {[round(x) for x in b[2:]]}, apart {apart}, state shape ok {shape}, errors {len(c.errors)}"


def c_start(c):
    reset(c); s = st(c)
    ok = abs(s["x"] - START[0]) < 0.06 and abs(s["y"] - START[1]) < 0.06 and abs(norm(s["angle"])) < 0.02 and s["t"] < 0.05 \
        and all(abs(a["x"] - b[0]) < 0.02 and abs(a["y"] - b[1]) < 0.02 for a, b in zip(s["stalkers"], STARTS))
    return ok, f"start {s['x']:.2f},{s['y']:.2f} angle {s['angle']:.3f} t {s['t']:.2f}, stalkers {[(round(a['x'], 1), round(a['y'], 1)) for a in s['stalkers']]} (want 4.5,4.5,0 and {STARTS})"


def c_forward(c):
    reset(c); s0, s1 = hold_step(c, ["ArrowUp"], 30); v = math.hypot(s1["x"] - s0["x"], s1["y"] - s0["y"]) / (s1["t"] - s0["t"])
    return 1.97 <= v <= 4.03 and s1["x"] > s0["x"] and abs(s1["y"] - s0["y"]) < 0.05, f"forward speed {v:.2f} cells/s along +x (allowed 2.0 to 4.0)"


def c_back(c):
    reset(c); s0, s1 = hold_step(c, ["ArrowDown"], 30); v = math.hypot(s1["x"] - s0["x"], s1["y"] - s0["y"]) / (s1["t"] - s0["t"])
    return 1.97 <= v <= 4.03 and s1["x"] < s0["x"], f"backward speed {v:.2f} cells/s toward smaller x"


def c_turn_right(c):
    reset(c); s0, s1 = hold_step(c, ["ArrowRight"], 30); w = norm(s1["angle"] - s0["angle"]) / (s1["t"] - s0["t"])
    return 1.47 <= w <= 3.03, f"ArrowRight turn rate {w:.2f} rad/s (angle must increase; allowed 1.5 to 3.0)"


def c_turn_left(c):
    reset(c); s0, s1 = hold_step(c, ["ArrowLeft"], 30); w = norm(s1["angle"] - s0["angle"]) / (s1["t"] - s0["t"])
    return -3.03 <= w <= -1.47, f"ArrowLeft turn rate {w:.2f} rad/s (angle must decrease; allowed -3.0 to -1.5)"


def c_walls_block(c):  # 4 x 4 s of holding Up against the room walls
    bad = []
    for name, ang in (("east", 0.0), ("north", -math.pi / 2), ("south", math.pi / 2), ("west", math.pi)):
        reset(c); c.ev("a => window.maze.setPlayer(4.5, 4.5, a)", ang)
        c.page.keyboard.down("ArrowUp")
        for i in range(24):
            step(c, 10); s = st(c)
            if not OPEN(int(math.floor(s["x"])), int(math.floor(s["y"]))): bad.append(f"{name}: inside a wall at {s['x']:.2f},{s['y']:.2f}")
        c.page.keyboard.up("ArrowUp")
    return (not bad), "; ".join(bad[:2]) if bad else "4 runs of 4 s into the four room walls, never inside a wall cell"


def col_wall_h(im, x):
    w, h = im.size
    top, bot = im.getpixel((x, 5)), im.getpixel((x, h - 6))
    near = lambda p, q: sum(abs(a - b) for a, b in zip(p, q)) < 40
    mid = h // 2
    if near(im.getpixel((x, mid)), top) or near(im.getpixel((x, mid)), bot): return 0, top, bot
    a = mid
    while a > 5 and not near(im.getpixel((x, a - 1)), top): a -= 1
    b = mid
    while b < h - 6 and not near(im.getpixel((x, b + 1)), bot): b += 1
    return b - a + 1, top, bot


def c_render_3d(c):
    reset(c); c.ev("a => { window.maze.setPlayer(4.5, 4.5, 0); window.maze.setStalkers(a); }", PARK)
    im = inner_shot(c, 0); w, h = im.size
    h0, top, bot = col_wall_h(im, w // 2)
    if sum(abs(a - b) for a, b in zip(top, bot)) < 60: return False, f"ceiling {top} and floor {bot} are not clearly different flat colours"
    if not (0.5 * h / 3.5 <= h0 <= 2.0 * h / 3.5): return False, f"centre wall height {h0}px of {h}px at 3.5 cells is outside half to double of canvas height / 3.5"
    hl, hr = col_wall_h(im, int(w * 0.10))[0], col_wall_h(im, int(w * 0.90))[0]
    if hl == 0 or hr == 0: return False, "edge columns show no wall"
    flat = abs(hl - h0) / h0 < 0.06 and abs(hr - h0) / h0 < 0.06
    c.ev("a => window.maze.setPlayer(5.5, 4.5, 0)", 0)
    h1 = col_wall_h(inner_shot(c, 0), w // 2)[0]
    return (flat and h1 > h0 * 1.15), f"wall {h0}px at 3.5 cells, {h1}px at 2.5 (must grow >15%); edge columns {hl}/{hr} vs centre {h0} (within 6%, no fisheye); ceiling {top} floor {bot}"


_S = {}


def stalker_still_run(c):
    """player still at the start; stalkers wait, then walk; samples every 0.1 s until caught or 14.2 s"""
    if "still" in _S: return _S["still"]
    reset(c); step(c, 19 * 60 + 30)
    wait = st(c)
    step(c, 90); moved = st(c)
    samples = []
    while st(c)["t"] < 24.4 and not st(c)["caught"]:
        step(c, 6); s = st(c); samples.append(s)
    _S["still"] = (wait, moved, samples); return _S["still"]


def c_stalker_wait(c):
    wait, moved, _ = stalker_still_run(c)
    still = all(abs(a["x"] - b[0]) < 0.01 and abs(a["y"] - b[1]) < 0.01 for a, b in zip(wait["stalkers"], STARTS))
    d = [math.hypot(a["x"] - b[0], a["y"] - b[1]) for a, b in zip(moved["stalkers"], STARTS)]
    dt = moved["t"] - 20.0
    ok = still and all(abs(x / dt - 1.2) < 0.15 for x in d)
    return ok, f"at {wait['t']:.1f} s stalkers still at their cells: {still}; {dt:.1f} s after the 20 s delay they moved {[round(x, 2) for x in d]} cells (want {1.2 * dt:.2f} each)"


def c_stalker_corridors(c):
    wait, moved, samples = stalker_still_run(c)
    bad = []
    for s in [moved] + samples:
        for i, p in enumerate(s["stalkers"]):
            if not OPEN(*cell(p)): bad.append(f"stalker {i} inside a wall at {p['x']:.2f},{p['y']:.2f}")
            elif not on_line(p): bad.append(f"stalker {i} off the corridor centre line at {p['x']:.2f},{p['y']:.2f}")
    return (not bad), "; ".join(bad[:2]) if bad else f"{len(samples) + 1} samples x 3 stalkers: always on a floor cell and on a centre line"


def c_stalker_shrink(c):
    wait, moved, samples = stalker_still_run(c)
    seq = [moved] + samples[::5]
    target = cell(moved)  # player cell is fixed
    pc = (4, 4); bad = []
    for i in range(3):
        d = [bfs_dist(cell(s["stalkers"][i]), pc) for s in seq]
        if any(b > a for a, b in zip(d, d[1:])): bad.append(f"stalker {i} path length went up {d}")
        if d[0] - d[-1] < 2: bad.append(f"stalker {i} path length did not shrink {d}")
    return (not bad), "; ".join(bad[:2]) if bad else "path length to the player never grows and shrinks by 2+ cells in 2 s for all three"


def c_stalker_long(c):
    reset(c); P = (15, 13); c.ev("p => window.maze.setPlayer(p[0] + .5, p[1] + .5, 0)", list(P))
    horizon = 20 + (min(bfs_dist((int(a - .5), int(b - .5)), P) for a, b in STARTS) - 4) / 1.2
    bad, prev, first = [], None, None
    while st(c)["t"] < horizon:
        step(c, 60); s = st(c)
        if s["caught"]: bad.append(f"caught at {s['t']:.0f} s, before the computed arrival"); break
        ds = [bfs_dist(cell(p), P) for p in s["stalkers"]]
        for i, p in enumerate(s["stalkers"]):
            if not OPEN(*cell(p)): bad.append(f"stalker {i} inside a wall at {p['x']:.2f},{p['y']:.2f} at {s['t']:.0f} s")
        if prev and any(b > a for a, b in zip(prev, ds)) and s["t"] > 21: bad.append(f"a path length grew {prev} -> {ds} at {s['t']:.0f} s")
        if first is None and s["t"] >= 21: first = ds
        prev = ds
    if first is None or prev is None: return False, "; ".join(bad[:2]) or "no samples"
    gain = [a - b for a, b in zip(first, prev)]
    walked = horizon - 21
    ok = not bad and all(g >= 1.2 * walked - 3 for g in gain)
    return ok, "; ".join(bad[:2]) if bad else f"over {walked:.0f} s through the maze the three path lengths shrank by {gain} cells (want about {1.2 * walked:.0f} each), never in a wall"


def c_caught(c):
    reset(c); step(c, 60 * 24); a = st(c)
    step(c, 72); b = st(c); txt = c.ev("document.body.innerText")
    s0, s1 = hold_step(c, ["ArrowUp"], 30)
    froze = math.hypot(s1["x"] - s0["x"], s1["y"] - s0["y"]) < 0.05
    c.page.keyboard.press("r"); step(c, 0); r = st(c); txt2 = c.ev("document.body.innerText")
    reset_ok = not r["caught"] and r["t"] < 0.1 and all(abs(p["x"] - q[0]) < 0.02 and abs(p["y"] - q[1]) < 0.02 for p, q in zip(r["stalkers"], STARTS)) and "Caught!" not in txt2
    ok = (not a["caught"]) and b["caught"] and not b["won"] and "Caught!" in txt and froze and reset_ok
    return ok, f"caught at 24.0 s: {a['caught']} (want False); by 25.2 s: {b['caught']} (want True), 'Caught!' shown {'Caught!' in txt}; movement frozen {froze}; R resets stalkers, clock and message {reset_ok}"


def c_occlusion(c):
    reset(c); c.ev("a => { window.maze.setPlayer(4.5, 4.5, 0); window.maze.setStalkers(a); }", PARK)
    A = inner_shot(c, 0)
    c.ev("a => window.maze.setStalkers(a)", [[9.5, 3.5], PARK[1], PARK[2]]); B = inner_shot(c, 0)
    c.ev("a => window.maze.setStalkers(a)", [[6.5, 4.5], PARK[1], PARK[2]]); C = inner_shot(c, 0)
    cnt = lambda p, q: sum(1 for v in ImageChops.difference(p, q).convert("L").getdata() if v > 12)
    ab, ac = cnt(A, B), cnt(A, C)
    return (ab <= 30 and ac >= 400), f"stalker behind the wall changes {ab} pixels (want about 0); same stalker in open sight 2 cells ahead changes {ac} (want 400+)"


def c_minimap(c):
    reset(c); c.ev("a => { window.maze.setPlayer(4.5, 4.5, 0); window.maze.setStalkers(a); }", PARK)
    im = inner_shot(c, 1); w, h = im.size; kx, ky = w / 21, h / 15
    px = lambda cx, cy: im.getpixel((min(w - 1, int((cx + .5) * kx)), min(h - 1, int((cy + .5) * ky))))
    close = lambda p, q: sum(abs(a - b) for a, b in zip(p, q)) < 40
    marks = {(4, 4), (1, 1), (1, 7), (2, 7)}
    walls = [px(x, y) for y in range(15) for x in range(21) if MAP[y][x] == "#"]
    floors = [px(x, y) for y in range(15) for x in range(21) if MAP[y][x] != "#" and (x, y) not in marks]
    A, B = walls[0], floors[0]
    if sum(abs(a - b) for a, b in zip(A, B)) < 60: return False, f"wall colour {A} and floor colour {B} are not clearly different"
    wrong = sum(1 for p in walls if not close(p, A)) + sum(1 for p in floors if not close(p, B))
    marker_ok = all(not close(px(*m), B) and not close(px(*m), A) for m in marks)
    c.ev("a => window.maze.setPlayer(6.5, 4.5, 0)", 0)
    im2 = inner_shot(c, 1); px2 = lambda cx, cy: im2.getpixel((min(w - 1, int((cx + .5) * kx)), min(h - 1, int((cy + .5) * ky))))
    moved_ok = close(px2(4, 4), B) and not close(px2(6, 4), B)
    return (wrong == 0 and marker_ok and moved_ok), f"{wrong} map cells with the wrong colour (every wall one colour, every floor cell one other colour); markers for player and 3 stalkers {marker_ok}; marker follows the player to a new cell {moved_ok}"


def bfs_path():
    s = (4, 4); prev = {s: None}; q = deque([s])
    while q:
        x, y = q.popleft()
        if (x, y) == GOAL: break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if OPEN(*n) and n not in prev: prev[n] = (x, y); q.append(n)
    path, cur = [], GOAL
    while cur: path.append(cur); cur = prev[cur]
    return path[::-1]


def c_reach_goal(c):
    reset(c); path = bfs_path()[1:]; keys = set()
    def setk(want):
        for k in list(keys - want): c.page.keyboard.up(k); keys.discard(k)
        for k in want - keys: c.page.keyboard.down(k); keys.add(k)
    s = st(c); margin = [999]; tick = [0]
    try:
        for (cx, cy) in path:
            tx, ty = cx + .5, cy + .5
            while st(c)["t"] < 220:
                s = st(c)
                if s["won"] or s["caught"]: break
                tick[0] += 1
                if tick[0] % 8 == 0 and s["t"] > 20: margin[0] = min(margin[0], min(bfs_dist(cell(p), cell(s)) or 0 for p in s["stalkers"]))
                dx, dy = tx - s["x"], ty - s["y"]
                if math.hypot(dx, dy) < 0.22: break
                e = norm(math.atan2(dy, dx) - s["angle"])
                setk({"ArrowRight" if e > 0 else "ArrowLeft"} if abs(e) > 0.12 else {"ArrowUp"}); step(c, 2)
            if s["won"] or s["caught"]: break
    finally:
        setk(set())
    s = st(c); _S["won"] = s["won"]; _S["text"] = c.ev("document.body.innerText")
    return bool(s["won"]) and not s["caught"], f"walked the {len(path)}-cell route with the stalkers active: won={s['won']}, caught={s['caught']}, game time {s['t']:.0f} s, closest stalker was {margin[0]} cells behind"


def c_win_text(c): return ("You escaped!" in _S.get("text", "")), "text 'You escaped!' on the page: " + str("You escaped!" in _S.get("text", ""))


def c_after_win(c):
    if not _S.get("won"): return False, "never reached the goal"
    s0, s1 = hold_step(c, ["ArrowUp"], 30)
    froze = math.hypot(s1["x"] - s0["x"], s1["y"] - s0["y"]) < 0.05
    c.page.keyboard.press("r"); step(c, 0); s = st(c); t = c.ev("document.body.innerText")
    back = abs(s["x"] - START[0]) < 0.06 and abs(s["y"] - START[1]) < 0.06 and s["won"] is False and "You escaped!" not in t and s["t"] < 0.1 \
        and all(abs(p["x"] - q[0]) < 0.02 for p, q in zip(s["stalkers"], STARTS))
    return froze and back, f"movement frozen after winning: {froze}; R restores start, clock, stalkers, won false, message gone: {back}"


def c_realtime(c):
    c.ev("window.__unfreeze && window.__unfreeze()"); reset(c)
    s0 = st(c); c.page.keyboard.down("ArrowUp"); time.sleep(1.0); c.page.keyboard.up("ArrowUp"); s1 = st(c)
    return (s1["x"] - s0["x"] > 1.2 and s1["t"] - s0["t"] > 0.7), f"in 1 s of real time without step(): moved {s1['x'] - s0['x']:.2f} cells, game clock +{s1['t'] - s0['t']:.2f} s"


def c_noerr(c): return len(c.errors) == 0, f"{len(c.errors)} page errors" + (": " + c.errors[0] if c.errors else "")


CHECKS = [("opens: 3D canvas first, minimap canvas second, state shape", c_open, 8), ("start cell, facing, stalkers on their cells", c_start, 5),
          ("forward speed 2-4 cells/s", c_forward, 6), ("backward speed", c_back, 6), ("ArrowRight turns right (angle up)", c_turn_right, 6),
          ("ArrowLeft turns left (angle down)", c_turn_left, 6), ("walls block movement", c_walls_block, 60),
          ("3D view: flat ceiling/floor, perspective, no fisheye", c_render_3d, 25),
          ("stalkers wait 20 s then walk 1.2 cells/s", c_stalker_wait, 30), ("stalkers stay in corridors on centre lines", c_stalker_corridors, 30),
          ("stalker path length to a still player shrinks", c_stalker_shrink, 30), ("stalkers follow the maze to a far player", c_stalker_long, 120),
          ("contact = Caught!, frozen, R resets", c_caught, 30), ("billboards hidden behind walls, visible in the open", c_occlusion, 30),
          ("minimap shows walls, floor, player and stalkers", c_minimap, 30), ("walk the maze to the goal, not caught", c_reach_goal, 240),
          ("'You escaped!' shown", c_win_text, 3), ("frozen after win, R restarts", c_after_win, 20),
          ("runs in real time (no step calls)", c_realtime, 10), ("no page errors", c_noerr, 2)]


def run(html, rec_dir=None, tag="maze"):
    _S.clear()
    return run_page(html, CHECKS, rec_dir, tag, total_limit=700, freeze=True)


if __name__ == "__main__":
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps({"results": r, "summary": summarize(r)}, indent=1))
