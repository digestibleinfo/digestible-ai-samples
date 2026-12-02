"""Hidden checks, task 4 (tower defence + three follow-up changes). run(html, stage) runs the checks for that step:
stage 0 = first game (10 checks), 1 = + frost tower (3 more), 2 = + brutes (3 more), 3 = + selling (3 more).
Every stage runs ALL earlier checks again. Every check tests only a number or rule stated in the prompt of that step.
Usage: python check_td.py page.html <stage 0-3> [record_dir]
"""
import json, math, sys, time
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from harness import run_page, summarize

COLS, ROWS = 16, 10
WP = [(0, 2), (7, 2), (7, 7), (12, 7), (12, 3), (15, 3)]
PATH = set()
for a, b in zip(WP, WP[1:]):
    for x in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
        for y in range(min(a[1], b[1]), max(a[1], b[1]) + 1): PATH.add((x, y))
PTS = [(p[0] + .5, p[1] + .5) for p in WP]
SAMPLES = []
for a, b in zip(PTS, PTS[1:]):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 10)
    for i in range(n): SAMPLES.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
COVER = sorted(((sum(1 for s in SAMPLES if math.hypot(s[0] - (x + .5), s[1] - (y + .5)) <= 2.5), x, y) for x in range(COLS) for y in range(ROWS) if (x, y) not in PATH), reverse=True)
BOT_CELLS = [(x, y) for _, x, y in COVER]


def st(c): return c.ev("window.td.state()")


def run_wave(c, cap=4000, chunk=30, bot=False, cells=None):
    c.ev("window.td.startWave()")
    n = 0
    while n < cap:
        c.ev(f"window.td.step({chunk})"); n += chunk
        s = st(c)
        if bot: bot_build(c, cells)
        if not s["waveActive"] or s["status"] != "playing": break
    return st(c)


def bot_build(c, cells):
    """builds Pulse towers as money allows; returns the money spent"""
    s = st(c)
    taken = {(t["col"], t["row"]) for t in s["towers"]}
    money, spent = s["money"], 0
    for cell in cells:
        if money < 50: break
        if cell in taken: continue
        if c.ev("([a,b]) => window.td.place(a,b,'pulse')", list(cell)): money -= 50; spent += 50; taken.add(cell)
    return spent


def c_open(c):
    miss = c.ev("['state','step','place','startWave','reset'].filter(k=>typeof (window.td||{})[k]!=='function')")
    box = c.ev("(() => { const e = document.querySelector('canvas'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.width, r.height]; })()")
    if miss: return False, "missing " + ",".join(miss)
    c.ev("window.td.reset()"); s = st(c)
    ok = (s["money"] == 100 and s["lives"] == 10 and s["wave"] == 0 and s["status"] == "playing" and s["towers"] == [] and s["enemies"] == []
          and s["waveActive"] is False and s["kills"] == 0 and box and box[0] >= 768 and box[1] >= 480)
    return bool(ok) and not c.errors, f"canvas {box}, start state money {s['money']} lives {s['lives']} wave {s['wave']} status {s['status']}"


def c_place(c):
    c.ev("window.td.reset()")
    P = lambda a, b, t="pulse": c.ev("([a,b,t]) => window.td.place(a,b,t)", [a, b, t])
    r = {"path (0,2)": P(0, 2), "path (7,5)": P(7, 5), "path (15,3)": P(15, 3), "off grid -1": P(-1, 0), "off grid 16": P(16, 0), "off grid row 10": P(3, 10)}
    bad = [k for k, v in r.items() if v]
    if bad: return False, "placement allowed where it must not be: " + ", ".join(bad)
    if st(c)["money"] != 100: return False, "money changed by refused placements"
    a = P(3, 3); m1 = st(c)["money"]; b = P(3, 3); c2 = P(4, 3); m2 = st(c)["money"]; d = P(5, 5)
    ok = a and m1 == 50 and not b and c2 and m2 == 0 and not d and len(st(c)["towers"]) == 2
    return ok, f"first {a} money {m1}, same cell again {b}, second {c2} money {m2}, third without money {d}, towers {len(st(c)['towers'])}"


def click_cell(c, col, row, button="left"):
    """clicks the centre of a grid cell of the first canvas; the element is scrolled into view first"""
    c.page.locator("canvas").first.click(position={"x": col * 48 + 24, "y": row * 48 + 24}, button=button)


def c_ui(c):
    c.ev("window.td.reset()")
    if c.ev("document.querySelectorAll('[data-tower=\"pulse\"]').length") < 1: return False, "no [data-tower=\"pulse\"] button"
    c.page.click('[data-tower="pulse"]'); click_cell(c, 3, 3); time.sleep(0.1)
    s = st(c)
    if not (len(s["towers"]) == 1 and s["towers"][0]["type"] == "pulse" and s["towers"][0]["col"] == 3 and s["towers"][0]["row"] == 3 and s["money"] == 50):
        return False, f"clicking the button then cell (3,3): towers {s['towers']}, money {s['money']}"
    if c.ev("document.querySelectorAll('[data-action=\"start-wave\"]').length") < 1: return False, "no [data-action=\"start-wave\"] button"
    c.page.click('[data-action="start-wave"]'); time.sleep(0.15)
    s = st(c)
    return s["waveActive"] and s["wave"] == 1, f"after the start button: waveActive {s['waveActive']} wave {s['wave']}"


def c_spawn_speed(c):
    c.ev("window.td.reset()"); c.ev("window.td.startWave()")
    n00 = len(st(c)["enemies"]); c.ev("window.td.step(1)"); n0 = len(st(c)["enemies"])
    c.ev("window.td.step(59)"); s1 = st(c); c.ev("window.td.step(24)"); n2 = len(st(c)["enemies"])
    e = s1["enemies"][0] if s1["enemies"] else None
    if not e: return False, "no enemy after one second"
    dx = e["x"] - 0.5
    ok = n00 in (0, 1) and n0 == 1 and len(s1["enemies"]) == 1 and n2 == 2 and 1.38 <= dx <= 1.62 and abs(e["y"] - 2.5) < 0.05 and e["type"] == "crawler" and e["hp"] == 20
    return ok, f"enemies right after startWave {n00}, after one step {n0}, at 1.0 s {len(s1['enemies'])}, at 1.4 s {n2}; first crawler moved {dx:.2f} cells in 1 s (expect 1.5), hp {e['hp']}, type {e['type']}"


def c_leak(c):
    c.ev("window.td.reset()"); s = run_wave(c)
    ok = s["lives"] == 4 and s["kills"] == 0 and s["money"] == 100 and s["enemies"] == [] and not s["waveActive"] and s["wave"] == 1 and s["status"] == "playing"
    return ok, f"wave 1 without towers: lives {s['lives']} (want 4: six crawlers leak), kills {s['kills']}, money {s['money']}, wave {s['wave']}, status {s['status']}"


def c_kill(c):
    c.ev("window.td.reset()"); c.ev("window.td.place(3,3,'pulse')"); c.ev("window.td.place(5,3,'pulse')")
    s = run_wave(c)
    k = s["kills"]
    ok = k >= 3 and s["money"] == 10 * k and s["lives"] == 10 - (6 - k) and s["enemies"] == []
    return ok, f"two Pulse towers vs wave 1: kills {k}, money {s['money']} (want 10 per kill = {10 * k}), lives {s['lives']} (want {10 - (6 - k)})"


def c_damage(c):
    c.ev("window.td.reset()"); c.ev("window.td.place(3,3,'pulse')"); c.ev("window.td.startWave()")
    last, events, bad, inr = {}, [], [], []
    for tick in range(420):
        c.ev("window.td.step(1)"); s = st(c)
        inr.append(any(math.hypot(e["x"] - 3.5, e["y"] - 3.5) <= 2.45 for e in s["enemies"]))
        for e in s["enemies"]:
            if e["id"] in last and e["hp"] < last[e["id"]]:
                events.append(tick)
                if last[e["id"]] - e["hp"] != 5: bad.append(f"hit of {last[e['id']] - e['hp']}")
            last[e["id"]] = e["hp"]
    # judge a gap only when a target stayed in range the whole time between the two shots (idle time with nobody in range does not count)
    gaps = [b - a for a, b in zip(events, events[1:]) if all(inr[a:b + 1])]
    good = [g for g in gaps if any(abs(g - 30 * k) <= 5 for k in (1, 2, 3, 4))]
    ok = len(events) >= 4 and not bad and len(gaps) >= 3 and len(good) == len(gaps)
    return ok, f"{len(events)} hits in 7 s, bad damage {bad[:2]}, gaps while a target stayed in range (ticks; want multiples of 30, a kill shot is not seen) {gaps[:8]}"


def c_lost(c):
    c.ev("window.td.reset()"); run_wave(c); s = run_wave(c)
    a = c.ev("window.td.startWave()"); b = c.ev("window.td.place(3,3,'pulse')")
    return s["status"] == "lost" and s["lives"] == 0 and not a and not b, f"after two unprotected waves: status {s['status']}, lives {s['lives']}, startWave {a}, place {b}"


def c_win(c):
    c.ev("window.td.reset()"); cells = BOT_CELLS[:14]; bot_build(c, cells)
    for w in range(5):
        s = run_wave(c, bot=True, cells=cells)
        if s["status"] != "playing": break
    ok = s["status"] == "won" and s["lives"] >= 1 and s["wave"] == 5
    return ok, f"scripted defence (up to 14 Pulse towers, built as money allows): status {s['status']}, wave {s['wave']}, lives {s['lives']}, towers {len(s['towers'])}"


def c_realtime(c):
    c.ev("window.td.reset()"); c.ev("window.__unfreeze && window.__unfreeze()"); c.ev("window.td.startWave()"); time.sleep(2.0); s = st(c)
    if not s["enemies"]: return False, "no enemy after 2 s of real time"
    x = s["enemies"][0]["x"]
    return 2.2 <= x <= 4.8, f"first crawler at x {x:.2f} after 2 s of real time without step() (expect about 3.5)"


def c_noerr(c): return len(c.errors) == 0, f"{len(c.errors)} page errors" + (": " + c.errors[0] if c.errors else "")


# ---- change 1: frost tower ----
def ppt(c, id_hint=None):
    s = st(c); return {e["id"]: (e["x"], e["y"], e["hp"]) for e in s["enemies"]}


def trace_first(c, ticks, place_frost=True):
    c.ev("window.td.reset()")
    ok = c.ev("window.td.place(3,3,'frost')") if place_frost else True
    c.ev("window.td.startWave()")
    tr = []  # per tick: (dist moved, hp) of the first crawler (id of the first seen)
    fid, prev = None, None
    for t in range(ticks):
        c.ev("window.td.step(1)"); s = st(c)
        e = next((e for e in s["enemies"] if (fid is None or e["id"] == fid)), None)
        if e is None: tr.append(None); continue
        fid = e["id"]
        pos = (e["x"], e["y"])
        mv = math.hypot(pos[0] - prev[0], pos[1] - prev[1]) if prev else None
        tr.append((mv, e["hp"])); prev = pos
    return ok, tr


def c_frost_slow(c):
    ok, tr = trace_first(c, 330)
    if not ok: return False, "place(3,3,'frost') refused with 100 money"
    money = st(c)["money"]
    hits = [i for i in range(1, len(tr)) if tr[i] and tr[i - 1] and tr[i][1] < tr[i - 1][1]]
    if len(hits) < 3: return False, f"frost tower hit the crawler only {len(hits)} times"
    first = hits[0]
    pre = [t[0] for t in tr[5:first] if t and t[0]]
    post = [t[0] for t in tr[first + 5:first + 60] if t and t[0]]
    if not pre or not post: return False, "not enough ticks to measure"
    ratio = (sum(post) / len(post)) / (sum(pre) / len(pre))
    dmg = {tr[i - 1][1] - tr[i][1] for i in hits}
    return (0.42 <= ratio <= 0.58 and money == 30 and dmg == {1}), f"Frost cost: money after placing {money} (want 30); speed while hit is {ratio:.2f} of normal (want 0.5); damage per hit {sorted(dmg)} (want 1)"


def c_frost_recover(c):
    ok, tr = trace_first(c, 420)
    hits = [i for i in range(1, len(tr)) if tr[i] and tr[i - 1] and tr[i][1] < tr[i - 1][1]]
    if len(hits) < 3: return False, "too few frost hits"
    last = hits[-1]
    normal = [t[0] for t in tr[5:hits[0]] if t and t[0]]
    after = [t[0] for t in tr[last + 122:last + 140] if t and t[0]]
    soon = [t[0] for t in tr[last + 5:last + 60] if t and t[0]]
    if not normal or not after or not soon: return False, "not enough ticks to measure"
    n = sum(normal) / len(normal)
    r_soon, r_after = (sum(soon) / len(soon)) / n, (sum(after) / len(after)) / n
    return (0.42 <= r_soon <= 0.58 and r_after >= 0.9), f"slow lasts after the last hit: speed {r_soon:.2f} of normal in the next second (want 0.5), back to {r_after:.2f} after 2 s (want 1.0)"


def c_frost_ui(c):
    c.ev("window.td.reset()")
    if c.ev("document.querySelectorAll('[data-tower=\"frost\"]').length") < 1: return False, "no [data-tower=\"frost\"] button"
    c.page.click('[data-tower="frost"]'); click_cell(c, 5, 3); time.sleep(0.1)
    s = st(c)
    return (len(s["towers"]) == 1 and s["towers"][0]["type"] == "frost" and s["money"] == 30), f"frost via the UI: towers {s['towers']}, money {s['money']}"


# ---- change 2: brutes ----
def c_brutes(c):
    c.ev("window.td.reset()"); cells = BOT_CELLS[:14]; spent = bot_build(c, cells)
    start_money = 100
    seen = {1: {}, 2: {}, 3: {}}; hp0 = {}; brute_speed = []; ck = bk = 0; last_seen = {}
    for w in (1, 2, 3):
        c.ev("window.td.startWave()"); n = 0; prev_ids = {}
        while n < 4000:
            c.ev("window.td.step(1)"); n += 1
            s = st(c); now = {}
            for e in s["enemies"]:
                now[e["id"]] = e; seen[w].setdefault(e["id"], e["type"])
                if e["type"] == "brute" and e["id"] not in hp0: hp0[e["id"]] = e["hp"]
                if e["type"] == "brute" and e["id"] in prev_ids and len(brute_speed) < 30:
                    pe = prev_ids[e["id"]]; brute_speed.append(math.hypot(e["x"] - pe["x"], e["y"] - pe["y"]))
            for i, e in prev_ids.items():           # an enemy that vanished away from the exit was killed, at the exit it leaked
                if i not in now and e["x"] < 15.3:
                    if e["type"] == "brute": bk += 1
                    else: ck += 1
            prev_ids = now
            if n % 60 == 0: spent += bot_build(c, cells)
            if not s["waveActive"] or s["status"] != "playing": break
        c.ev("window.td.step(3)")
        if st(c)["status"] != "playing": break
    s = st(c)
    gain = s["money"] - start_money + spent
    cnt = lambda w, t: sum(1 for v in seen[w].values() if v == t)
    comp = (cnt(1, "crawler"), cnt(1, "brute"), cnt(2, "crawler"), cnt(2, "brute"), cnt(3, "crawler"), cnt(3, "brute"))
    sp = (sum(brute_speed) / len(brute_speed) * 60) if brute_speed else 0
    ok_comp = comp == (6, 0, 8, 0, 10, 2)
    ok_hp = bool(hp0) and all(v == 60 for v in hp0.values())
    ok_sp = 0.72 <= sp <= 0.88
    expected = 10 * ck + 25 * bk
    ok_rw = bk >= 1 and gain == expected and s["kills"] == ck + bk
    return (ok_comp and ok_hp and ok_sp and ok_rw), f"enemies per wave (crawlers, brutes) w1,w2,w3 = {comp} (want 6,0,8,0,10,2); brute hp {sorted(set(hp0.values()))} (want 60); brute speed {sp:.2f} cells/s (want 0.8); money earned {gain} vs {expected} = 10 x {ck} crawler kills + 25 x {bk} brute kills (kills counter {s['kills']})"


# ---- change 3: selling ----
def c_sell2(c):
    c.ev("window.td.reset()")
    if c.ev("typeof window.td.sell") != "function": return False, "window.td.sell missing"
    c.ev("window.td.place(3,3,'pulse')"); a = c.ev("window.td.sell(3,3)"); m = st(c)["money"]
    again = c.ev("window.td.place(3,3,'pulse')"); empty = c.ev("window.td.sell(9,9)")
    c.ev("window.td.reset()"); c.ev("window.td.place(3,3,'frost')"); f = c.ev("window.td.sell(3,3)"); mf = st(c)["money"]
    ok = a and m == 80 and again and not empty and f and mf == 100 - 70 + 42
    return ok, f"sell Pulse: {a}, money {m} (want 80); place on the freed cell again {again}; sell on an empty cell {empty} (want False); sell Frost: {f}, money {mf} (want 72)"


def c_sell_ui(c):
    c.ev("window.td.reset()"); c.ev("window.td.place(3,3,'pulse')")
    click_cell(c, 3, 3, "right"); time.sleep(0.1)
    s = st(c)
    c.ev("window.td.startWave()"); c.ev("window.td.step(30)")
    c.ev("window.td.place(3,3,'pulse')"); c.ev("window.td.step(10)"); b = c.ev("window.td.sell(3,3)")
    return (s["towers"] == [] and s["money"] == 80 and b), f"right-click on the tower: towers {s['towers']}, money {s['money']} (want 80); selling during a wave allowed: {b}"


def checks_for(stage):
    L = [("B opens, interface, start state", c_open, 8), ("B placement rules", c_place, 8), ("B UI: tower button, cell click, start button", c_ui, 10),
         ("B spawn timing, crawler speed and hp", c_spawn_speed, 10), ("B unprotected wave 1 leaks six", c_leak, 30),
         ("B Pulse kills, money and lives add up", c_kill, 30), ("B Pulse damage 5, one shot per 0.5 s", c_damage, 40),
         ("B game over after lives run out", c_lost, 40), ("B scripted defence wins 5 waves", c_win, 240)]
    if stage >= 1: L += [("F1 Frost: cost 70, damage 1, slow to half", c_frost_slow, 60), ("F2 Frost: slow lasts 2 s then ends", c_frost_recover, 60), ("F3 Frost: UI button", c_frost_ui, 10)]
    if stage >= 2: L += [("R1 Brutes: waves, hp 60, speed 0.8, reward 25", c_brutes, 240)]
    if stage >= 3: L += [("S1 Sell: refund 60 percent, cell freed", c_sell2, 10), ("S2 Sell: right-click, allowed in a wave", c_sell_ui, 15)]
    L.append(("B real-time loop runs by itself (no step)", c_realtime, 8))
    L.append(("no page errors", c_noerr, 2))
    return L


def run(html, stage, rec_dir=None, tag="td"):
    return run_page(html, checks_for(stage), rec_dir, tag, total_limit=900, freeze=True)


if __name__ == "__main__":
    r = run(sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else None)
    print(json.dumps({"results": r, "summary": summarize(r)}, indent=1))




