"""Builds the buggy game given to the models (games/lantern_buggy.html) and the bug fix reference and mutants (refs/) from
games/lantern_good.html by exact string replacement (each replacement must match exactly once)."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
good = (HERE / "games" / "lantern_good.html").read_text(encoding="utf-8")
BUGS = {
    # bug1: state shared across restart: a module-level value is raised when wave 2 starts and never put back
    "bug1": ("    var sp = WAVE_SPEED[S.wave];\n", "    var sp = WAVE_SPEED[S.wave];\n    tuning.base = Math.max(tuning.base, sp - 10);\n"),
    # bug2: index shift: forward loop that splices the array it walks, so a second orb touching at the same moment is skipped
    "bug2": ("    for (var i = S.orbs.length - 1; i >= 0; i--) {\n", "    for (var i = 0; i < S.orbs.length; i++) {\n"),
    # bug3: shows after 30 s: arguments of atan2 swapped when the wave changes, wisps turn onto another course
    "bug3": ("      var dir = Math.atan2(w.vy, w.vx);", "      var dir = Math.atan2(w.vx, w.vy);"),
}
OTHER = {
    "mut_orb5": ("var ORB_POINTS = 10;", "var ORB_POINTS = 5;"),
    "mut_noprotect": ("var INVULN_SECONDS = 1.5;", "var INVULN_SECONDS = 0;"),
    "mut_noover": ("          S.mode = 'over';\n", ""),
    "mut_slow": ("var PLAYER_SPEED = 180;", "var PLAYER_SPEED = 120;"),
    "mut_nointerface": ("    clearOrbs: function () { S.orbs = []; },\n", ""),
    "mut_nodiag": ("    if (len > 0) { dx /= len; dy /= len; }\n", ""),
    "mut_keepscore": ("    S = newState();\n    particles", "    var keep = S ? S.score : 0;\n    S = newState();\n    S.score = keep;\n    particles"),
    "mut_hangstep": ("    step: function (n) { for (", "    step: function (n) { if (n === 1795) for (;;) {} for ("),
}


def sub(src, pair):
    a, b = pair
    assert src.count(a) == 1, a
    return src.replace(a, b)


def build(keys, table=BUGS):
    s = good
    for k in keys: s = sub(s, table[k])
    return s


w = lambda p, s: (HERE / p).write_text(s, encoding="utf-8", newline="\n")
w("games/lantern_buggy.html", build(["bug1", "bug2", "bug3"]))
w("refs/bugfix_good.html", good)
for k in BUGS: w(f"refs/bugfix_only_{k}.html", build([k]))
for k in OTHER: w(f"refs/bugfix_{k}.html", build([k], OTHER))
# correct-but-different fixes and loops: must pass every check
bug_all = build(["bug1", "bug2", "bug3"])
alt = bug_all
alt = sub(alt, ("    S = newState();\n    particles", "    S = newState();\n    tuning.base = BASE_WISP_SPEED;\n    particles"))
alt = sub(alt, ("        S.orbs.splice(i, 1);\n", "        S.orbs.splice(i, 1); i--;\n"))
alt = sub(alt, ("      var dir = Math.atan2(w.vx, w.vy);\n      w.vx = Math.cos(dir) * sp;\n      w.vy = Math.sin(dir) * sp;", "      var cur = Math.hypot(w.vx, w.vy) || 1;\n      w.vx = w.vx / cur * sp;\n      w.vy = w.vy / cur * sp;"))
w("refs/bugfix_alt_otherfixes.html", alt)
loop = good.replace("    requestAnimationFrame(frame);\n  }", "  }").replace("  requestAnimationFrame(frame);\n})();", "  setInterval(function () { frame(performance.now()); }, 16);\n})();")
assert loop != good
w("refs/bugfix_alt_interval.html", loop)
print("lines good:", good.count("\n"), "buggy:", build(["bug1", "bug2", "bug3"]).count("\n"))

# ---------- chess ----------
import json as _json
eng = (HERE / "checks" / "oracle.js").read_text(encoding="utf-8")
tpl = (HERE / "refs" / "src" / "chess_template.html").read_text(encoding="utf-8")
def chess(mut):
    e = eng.replace("const MUT = {};", "const MUT = " + _json.dumps(mut) + ";")
    assert "/*ENGINE*/" in tpl
    return tpl.replace("/*ENGINE_JSON*/", _json.dumps(e)).replace("/*ENGINE*/", e)
CHESS_ALT = {"delay2500": {"delayMs": 2500}, "delay0": {"delayMs": 0}, "worker": {"worker": True, "delayMs": 200}, "imgpieces": {"imgPieces": True}, "flipy": {"flipY": True},
             "table": {"table": True}, "overlay": {"overlay": True}, "slowperft": {"slowPerft": True},
             "combo": {"worker": True, "imgPieces": True, "flipY": True, "overlay": True, "delayMs": 600}}
for name, mut in CHESS_ALT.items(): w(f"refs/chess_alt_{name}.html", chess(mut))
w("refs/chess_good.html", chess({}))
for name, mut in {"noep": {"noEp": True}, "castlethrough": {"castleThrough": True}, "castleincheck": {"castleInCheck": True},
                  "promoq": {"promoQ": True}, "oppnone": {"oppNone": True}, "oppillegal": {"oppIllegal": True},
                  "nostale": {"noStale": True}, "nomate": {"noMate": True}, "hang": {"hangPerft": True},
                  "noui": {"noUi": True}, "nopromoui": {"noPromoUi": True}}.items():
    w(f"refs/chess_mut_{name}.html", chess(mut))

# ---------- maze ----------
mtpl = (HERE / "refs" / "src" / "maze_template.html").read_text(encoding="utf-8")
mmap = (HERE / "games" / "maze_map.txt").read_text(encoding="utf-8").strip()
def maze(mut):
    return mtpl.replace("/*MUT*/", "const MUT = " + _json.dumps(mut) + ";").replace("/*MAP*/", mmap)
w("refs/maze_good.html", maze({}))
MAZE_MUT = {"nocollide": {"noCollide": True}, "fisheye": {"fisheye": True}, "flat": {"flat": True}, "nowin": {"noWin": True},
            "notext": {"noText": True}, "invturn": {"invTurn": True}, "slow": {"speed": 0.5}, "nocatch": {"noCatch": True},
            "noocclusion": {"noOcclusion": True}, "nomapplayer": {"noMapPlayer": True}, "ghost": {"ghost": True},
            "faststalkers": {"stalkSpeed": 2.4}, "nodelay": {"delay": 0}, "nominimap": {"noMinimap": True}}
MAZE_ALT = {"slowest": {"speed": 2.0, "turn": 1.5}, "fastest": {"speed": 4.0, "turn": 3.0}, "fov60": {"fov": 60}, "fov75": {"fov": 75},
            "bigview": {"bigView": True}, "bigmap": {"bigMap": True}, "stripes": {"stripes": True}, "interval": {"interval": True},
            "wrap": {"angleWrap": True}, "nborder": {"nbOrder": True}, "radius25": {"radius": 0.25}}
for name, mut in MAZE_MUT.items(): w(f"refs/maze_mut_{name}.html", maze(mut))
for name, mut in MAZE_ALT.items(): w(f"refs/maze_alt_{name}.html", maze(mut))

# ---------- tower defence: reference per step + mutants ----------
ttpl = (HERE / "refs" / "src" / "td_template.html").read_text(encoding="utf-8")
def td(stage, mut):
    feats = _json.dumps({"frost": stage >= 1, "brute": stage >= 2, "sell": stage >= 3})
    return ttpl.replace("/*MUT*/", "const MUT = " + _json.dumps(mut) + ";").replace("/*FEATURES*/", feats)
for k in range(4): w(f"refs/td{k}_good.html", td(k, {}))
TDMUT = {  # file name: (stage, mutation)
    "m0_reward5": (0, {"crawlerReward": 5}), "m0_shortrange": (0, {"shortRange": True}), "m0_onpath": (0, {"placeOnPath": True}),
    "m0_nolost": (0, {"noLost": True}), "m0_fastcd": (0, {"fastCd": True}), "m0_noui": (0, {"noUi": True}), "m0_fastspawn": (0, {"fastSpawn": True}),
    "m1_noslow": (1, {"noSlow": True}), "m1_slowforever": (1, {"slowForever": True}), "m1_frostdmg3": (1, {"frostDmg": 3}),
    "m1_breaks_pulse": (1, {"pulseDmg": 3}),               # feature 2 breaks feature 1: Pulse damage changed
    "m2_brutehp30": (2, {"bruteHp": 30}), "m2_earlybrutes": (2, {"earlyBrutes": True}), "m2_breaks_reward": (2, {"crawlerReward": 5}),
    "m3_norefund": (3, {"noRefund": True}), "m3_keepcell": (3, {"sellKeepsCell": True}), "m3_breaks_frost": (3, {"noSlow": True}),
}
for name, (stage, mut) in TDMUT.items(): w(f"refs/td_{name}.html", td(stage, mut))
TDALT = {"cdafter": {"cdAfter": True}, "movethenspawn": {"moveThenSpawn": True}, "inttimers": {"intTimers": True}, "nearest": {"nearest": True},
         "deadnext": {"deadNext": True}, "interval": {"interval": True}, "layout": {"layout": True},
         "combo": {"cdAfter": True, "intTimers": True, "deadNext": True, "interval": True, "layout": True, "nearest": True, "moveThenSpawn": True}}
for name, mut in TDALT.items():
    for k in range(4): w(f"refs/td{k}_alt_{name}.html", td(k, mut))
# chain mutant: step 2 "forgets" Frost (the model rewrote the file and dropped the earlier feature)
w("refs/td_m2_dropsfrost.html", ttpl.replace("/*MUT*/", "const MUT = {};").replace("/*FEATURES*/", _json.dumps({"frost": False, "brute": True, "sell": False})))
