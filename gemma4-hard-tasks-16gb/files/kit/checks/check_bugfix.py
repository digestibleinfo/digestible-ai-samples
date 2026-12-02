"""Hidden checks, task 1 (bug fix, Lantern Run). Each check tests a reported symptom (BUG1..BUG3) or a behaviour the prompt says
must stay exactly as it is (180 px/s, same speed on a diagonal, 10 points per orb and a new orb, 3 lives, 1.5 s protection, R
restarts and starts a game like the first one, window.game unchanged).
The three bugs: BUG1 a value changed when wave 2 starts leaks into the next game after a restart; BUG2 two orbs touching at the
same moment are not both collected on that frame; BUG3 at 30 s the wisps change their course instead of only getting faster.
Usage: python check_bugfix.py page.html [record_dir]
"""
import json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import run_page, summarize


def st(c): return c.ev("window.game.state()")


def fresh(c):
    c.ev("window.game.restart()")
    c.ev("window.game.clearWisps(); window.game.clearOrbs();")


def c_open(c):
    time.sleep(0.5)
    ok = c.ev("!!document.querySelector('canvas')") and not c.errors
    return ok, f"canvas present, page errors {len(c.errors)}"


def c_interface(c):
    names = ["state", "step", "setPlayer", "setLives", "spawnWisp", "spawnOrb", "clearWisps", "clearOrbs", "restart"]
    miss = c.ev("n => n.filter(k => typeof (window.game||{})[k] !== 'function')", names)
    if miss: return False, "missing " + ",".join(miss)
    s = st(c)
    bad = [k for k in ["mode", "t", "score", "lives", "invuln", "wave", "player", "orbs", "wisps"] if k not in s]
    return (not bad), "state keys ok" if not bad else "state missing " + ",".join(bad)


def speed_of(c, keys):
    fresh(c); c.ev("window.game.setPlayer(100,100)")
    t0 = st(c)["t"]
    for k in keys: c.page.keyboard.down(k)
    c.ev("window.game.step(60)")
    for k in keys: c.page.keyboard.up(k)
    s = st(c); p = s["player"]
    return math.hypot(p["x"] - 100, p["y"] - 100) / (s["t"] - t0)


def c_straight(c):
    v = speed_of(c, ["ArrowRight"]); return 170 <= v <= 190, f"speed {v:.1f} px/s (expect 180)"


def c_diagonal(c):
    v = speed_of(c, ["ArrowRight", "ArrowDown"]); return 170 <= v <= 190, f"diagonal speed {v:.1f} px/s (expect 180, same as straight)"


def c_orb(c):
    fresh(c); c.ev("window.game.setPlayer(300,300); window.game.spawnOrb(300,300)")
    s0 = st(c)["score"]; c.ev("window.game.step(2)"); s = st(c)
    return (s["score"] - s0 == 10 and len(s["orbs"]) >= 1), f"score +{s['score'] - s0}, orbs left {len(s['orbs'])} (expect +10 and a new orb)"


def c_two_orbs(c):
    fresh(c); c.ev("window.game.setPlayer(300,300); window.game.spawnOrb(300,300); window.game.spawnOrb(304,300)")
    s0 = st(c)["score"]; c.ev("window.game.step(1)"); s = st(c)
    return s["score"] - s0 == 20, f"two orbs touching at once: score +{s['score'] - s0} on that frame (expect +20)"


def hit_setup(c, lives=3):
    fresh(c); c.ev(f"window.game.setLives({lives}); window.game.setPlayer(400,250); window.game.spawnWisp(400,250,0,0)")
    c.ev("window.game.step(3)")


def c_first_hit(c):
    hit_setup(c); s = st(c); return s["lives"] == 2, f"lives {s['lives']} after first hit (expect 2)"


def c_protection(c):
    hit_setup(c); c.ev("window.game.step(30)"); s = st(c)
    return s["lives"] == 2, f"lives {s['lives']} half a second later with the wisp still on the player (expect 2: protected)"


def c_second_hit(c):
    hit_setup(c); c.ev("window.game.step(120)"); s = st(c)
    return s["lives"] == 1, f"lives {s['lives']} after the protection ended (expect 1)"


def c_over_restart(c):
    fresh(c); c.ev("window.game.setLives(1); window.game.setPlayer(400,250); window.game.spawnWisp(400,250,0,0)")
    c.ev("window.game.step(3)"); s = st(c)
    if not (s["mode"] == "over" and s["lives"] == 0): return False, f"mode {s['mode']} lives {s['lives']} (expect over, 0)"
    c.page.keyboard.press("r"); s = st(c)
    return (s["mode"] == "play" and s["lives"] == 3 and s["score"] == 0), f"after R: mode {s['mode']}, lives {s['lives']}, score {s['score']}"


def long_game_then_restart(c, key=True):
    c.ev("window.game.restart(); window.game.setLives(99)")
    c.ev("window.game.setPlayer(400,250); window.game.spawnOrb(400,250)"); c.ev("window.game.step(5)")
    c.ev("window.game.step(60*31)")
    if key: c.page.keyboard.press("r")
    else: c.ev("window.game.restart()")
    return st(c)


def c_restart_clean(c):
    s = long_game_then_restart(c)
    ok = (s["score"] == 0 and s["lives"] == 3 and s["t"] < 0.1 and s["wave"] == 1 and s["invuln"] <= 0 and s["mode"] == "play" and len(s["orbs"]) == 2 and len(s["wisps"]) == 2)
    return ok, f"after R following a 31 s game: score {s['score']}, lives {s['lives']}, t {s['t']:.2f}, wave {s['wave']}, orbs {len(s['orbs'])}, wisps {len(s['wisps'])} (expect 0, 3, 0, 1, 2, 2)"


def c_restart_speed(c):
    s = long_game_then_restart(c)
    sp = [math.hypot(w["vx"], w["vy"]) for w in s["wisps"]]
    return bool(sp) and all(68 <= v <= 72 for v in sp), f"wisp speeds in the new game after a 31 s game: {[round(v, 1) for v in sp]} (expect 70, the same as the first game)"


def wave_cross(c):
    """a wisp with a known course flies across the 30 s mark; returns its velocity afterwards"""
    c.ev("window.game.restart(); window.game.setLives(99); window.game.clearWisps(); window.game.clearOrbs(); window.game.setPlayer(20,480)")
    c.ev("window.game.step(1795)")
    c.ev("window.game.spawnWisp(400,100,60,30)")
    c.ev("window.game.step(10)")
    ws = st(c)["wisps"]
    return min(ws, key=lambda w: math.hypot(w["x"] - 405, w["y"] - 102))


def c_course(c):
    w = wave_cross(c); a = math.atan2(w["vy"], w["vx"]); want = math.atan2(30, 60)
    return abs(a - want) < 0.05, f"course after the 30 s mark {a:.3f} rad (expect {want:.3f}, unchanged)"


def c_wave_speed(c):
    w = wave_cross(c); v = math.hypot(w["vx"], w["vy"])
    return 92 <= v <= 98, f"speed after the 30 s mark {v:.1f} px/s (expect 95)"


def c_late_wisps(c):
    c.ev("window.game.restart(); window.game.setLives(99); window.game.setPlayer(20,20)")
    c.ev("window.game.step(60*31)")
    s = st(c); ws = s["wisps"]
    fin = all(all(math.isfinite(w[k]) for k in ("x", "y", "vx", "vy")) for w in ws)
    if not ws or not fin: return False, f"{len(ws)} wisps, finite {fin} at 31 s"
    before = [(w["x"], w["y"]) for w in ws]; c.ev("window.game.step(60)")
    after = [(w["x"], w["y"]) for w in st(c)["wisps"]]
    moved = sum(1 for a, b in zip(before, after) if math.hypot(a[0] - b[0], a[1] - b[1]) > 20)
    return moved >= 1 and s["wave"] >= 2 and len(ws) >= 2, f"{len(ws)} wisps at 31 s, finite {fin}, {moved} moved >20 px in the next second, wave {s['wave']}"


def c_realtime(c):
    c.ev("window.__unfreeze && window.__unfreeze()"); c.ev("window.game.restart()")
    a = st(c)["t"]; time.sleep(2.0); b = st(c)["t"]
    return (b - a) >= 1.0, f"game time advanced {b - a:.2f} s in 2 s of real time"


def c_noerr(c):
    return (len(c.errors) == 0), f"{len(c.errors)} page errors" + (": " + c.errors[0] if c.errors else "")


CHECKS = [
    ("opens: canvas, no page error", c_open, 8), ("window.game interface unchanged", c_interface, 5),
    ("straight speed 180 px/s kept", c_straight, 5), ("diagonal speed equals straight", c_diagonal, 5),
    ("orb gives +10 and a new orb", c_orb, 5), ("BUG2 two orbs at once both collected on that frame", c_two_orbs, 5),
    ("first wisp hit costs a life", c_first_hit, 5), ("1.5 s protection after a hit", c_protection, 5),
    ("second hit counts after protection", c_second_hit, 5), ("game over then R restarts", c_over_restart, 5),
    ("R after a long game gives a clean new game", c_restart_clean, 40), ("BUG1 new game after a long game has the original wisp speed", c_restart_speed, 40),
    ("BUG3 wisp keeps its course at 30 s", c_course, 40), ("wave 2 wisp speed 95 at 30 s", c_wave_speed, 40),
    ("wisps alive, moving at 31 s", c_late_wisps, 40),
    ("runs in real time (no step calls)", c_realtime, 8), ("no page errors during all checks", c_noerr, 2),
]


def run(html, rec_dir=None, tag="bugfix"):
    return run_page(html, CHECKS, rec_dir, tag, total_limit=300, freeze=True)


if __name__ == "__main__":
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps({"results": r, "summary": summarize(r)}, indent=1))
