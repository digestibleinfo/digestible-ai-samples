"""Self-test of the kit.
 * every known-good reference AND every correct-but-different alternative reference ("ALT") must pass ALL checks (this measures the
   false-fail rate: a correct page that fails a check is a bug of the check);
 * every deliberately broken variant must fail the check it was built to break (must_fail, matched by part of the check name) and
   nothing unexplained (may_fail lists checks that fail as a direct, explained consequence);
 * an empty page, junk text, a page whose script throws, a page whose loop hangs, and a page that hangs inside ONE check must fail cleanly.
Writes selftest.txt. Usage: python selftest.py [--workers 3] [--only substring]"""
import argparse, sys, time, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))
from run_checks import check_page

R = KIT / "refs"
ALL = "*"
C = []   # (label, task, step, file, must_fail, may_fail, kind)
def add(label, task, step, file, must=(), may=(), kind="mutant"): C.append((label, task, step, file, list(must), list(may), kind))
def good(label, task, step, file): add(label, task, step, file, kind="pass")
def alt(label, task, step, file): add("ALT " + label, task, step, file, kind="pass")

# ---- 1 bug fix
good("bugfix GOOD reference", "bugfix", "bugfix", R / "bugfix_good.html")
alt("bugfix, bugs fixed in other ways (reset line, i-- after splice, hypot rescale)", "bugfix", "bugfix", R / "bugfix_alt_otherfixes.html")
alt("bugfix, loop driven by setInterval", "bugfix", "bugfix", R / "bugfix_alt_interval.html")
add("bugfix as given to the models (3 bugs)", "bugfix", "bugfix", KIT / "games" / "lantern_buggy.html", ["BUG1", "BUG2", "BUG3"], ["wave 2 wisp speed", "R after a long game"])
add("bugfix only bug 1 left (state leaks across restart)", "bugfix", "bugfix", R / "bugfix_only_bug1.html", ["BUG1"])
add("bugfix only bug 2 left (two orbs, index shift)", "bugfix", "bugfix", R / "bugfix_only_bug2.html", ["BUG2"])
add("bugfix only bug 3 left (course changes at 30 s)", "bugfix", "bugfix", R / "bugfix_only_bug3.html", ["BUG3"])
add("bugfix orb worth 5", "bugfix", "bugfix", R / "bugfix_mut_orb5.html", ["orb gives"], ["BUG2"])
add("bugfix no protection after a hit", "bugfix", "bugfix", R / "bugfix_mut_noprotect.html", ["1.5 s protection"], ["first wisp hit", "second hit"])
add("bugfix game never ends", "bugfix", "bugfix", R / "bugfix_mut_noover.html", ["game over then R"])
add("bugfix speed 120", "bugfix", "bugfix", R / "bugfix_mut_slow.html", ["straight speed"], ["diagonal speed"])
add("bugfix diagonal not normalised", "bugfix", "bugfix", R / "bugfix_mut_nodiag.html", ["diagonal speed"])
add("bugfix restart keeps the score", "bugfix", "bugfix", R / "bugfix_mut_keepscore.html", ["R after a long game"], ["game over then R", "BUG1"])
add("bugfix interface function removed", "bugfix", "bugfix", R / "bugfix_mut_nointerface.html", ["interface unchanged"], [ALL])
add("bugfix step() hangs inside two checks only (cut-off test)", "bugfix", "bugfix", R / "bugfix_mut_hangstep.html", ["BUG3 wisp keeps its course", "wave 2 wisp speed"])
# ---- 2 chess
good("chess GOOD reference", "chess", "chess", R / "chess_good.html")
for n, d in (("reply after 2.5 s", "delay2500"), ("reply with no delay", "delay0"), ("reply computed in a Web Worker", "worker"), ("pieces as images", "imgpieces"),
             ("board markup flipped vertically", "flipy"), ("board as a table", "table"), ("promotion choice as a full-screen overlay", "overlay"),
             ("perft 20x slower", "slowperft"), ("worker + images + flipped + overlay + 0.6 s reply", "combo")):
    alt("chess, " + n, "chess", "chess", R / f"chess_alt_{d}.html")
add("chess no en passant", "chess", "chess", R / "chess_mut_noep.html", ["perft Kiwipete", "perft position 3", "special moves"], ["perft position 4"])
add("chess castling through attack", "chess", "chess", R / "chess_mut_castlethrough.html", ["perft Kiwipete", "special moves"], ["perft position 5", "perft position 4"])
add("chess castling out of check", "chess", "chess", R / "chess_mut_castleincheck.html", ["special moves"], ["perft Kiwipete", "perft position 5", "perft position 4", "perft position 3"])
add("chess promotion only to queen", "chess", "chess", R / "chess_mut_promoq.html", ["perft position 4", "perft position 5", "special moves"], ["perft Kiwipete", "UI: promotion choice"])
add("chess opponent never moves", "chess", "chess", R / "chess_mut_oppnone.html", ["opponent answers", "14 moves"])
add("chess opponent plays illegal moves", "chess", "chess", R / "chess_mut_oppillegal.html", ["opponent answers", "14 moves"])
add("chess no stalemate", "chess", "chess", R / "chess_mut_nostale.html", ["status: mate"])
add("chess no checkmate", "chess", "chess", R / "chess_mut_nomate.html", ["status: mate", "mate in one"])
add("chess perft hangs at depth 4", "chess", "chess", R / "chess_mut_hang.html", ["perft start position"], ["perft position 3"])
add("chess squares lack data-square", "chess", "chess", R / "chess_mut_noui.html", ["UI: 64 squares", "UI: promotion choice"])
add("chess promotion without a choice", "chess", "chess", R / "chess_mut_nopromoui.html", ["UI: promotion choice"])
# ---- 3 maze
good("maze GOOD reference", "maze", "maze", R / "maze_good.html")
for n, d in (("slowest allowed player (2.0 cells/s, 1.5 rad/s)", "slowest"), ("fastest allowed player (4.0 cells/s, 3.0 rad/s)", "fastest"), ("field of view 60", "fov60"),
             ("field of view 75", "fov75"), ("canvas 1600x900, larger than the viewport, scrolled", "bigview"), ("minimap 420x300", "bigmap"),
             ("textured wall stripes", "stripes"), ("loop driven by setInterval", "interval"), ("angle wrapped to 0..2pi", "wrap"),
             ("other tie-break order in the stalkers' shortest path", "nborder"), ("player radius 0.25", "radius25")):
    alt("maze, " + n, "maze", "maze", R / f"maze_alt_{d}.html")
add("maze no collision", "maze", "maze", R / "maze_mut_nocollide.html", ["walls block"])
add("maze fisheye", "maze", "maze", R / "maze_mut_fisheye.html", ["3D view"])
add("maze flat wall height", "maze", "maze", R / "maze_mut_flat.html", ["3D view"])
add("maze goal never wins", "maze", "maze", R / "maze_mut_nowin.html", ["walk the maze", "escaped", "frozen after win"])
add("maze no win text", "maze", "maze", R / "maze_mut_notext.html", ["escaped"])
add("maze turns inverted", "maze", "maze", R / "maze_mut_invturn.html", ["ArrowRight turns", "ArrowLeft turns"], ["walls block", "walk the maze", "escaped", "frozen after win"])
add("maze speed 0.5 cells/s", "maze", "maze", R / "maze_mut_slow.html", ["forward speed", "backward speed"], ["walk the maze", "escaped", "frozen after win", "stalkers follow the maze", "runs in real time"])
add("maze contact does not catch", "maze", "maze", R / "maze_mut_nocatch.html", ["Caught!"])
add("maze billboards drawn through walls", "maze", "maze", R / "maze_mut_noocclusion.html", ["billboards hidden"])
add("maze minimap without player marker", "maze", "maze", R / "maze_mut_nomapplayer.html", ["minimap shows"])
add("maze stalkers walk through walls (straight line)", "maze", "maze", R / "maze_mut_ghost.html", ["stalkers stay in corridors", "stalkers follow the maze"], ["path length", "walk the maze", "escaped", "frozen after win", "Caught!"])
add("maze stalkers twice as fast", "maze", "maze", R / "maze_mut_faststalkers.html", ["stalkers wait"], ["Caught!", "path length", "walk the maze", "escaped", "frozen after win", "stalkers follow the maze"])
add("maze stalkers move from t=0", "maze", "maze", R / "maze_mut_nodelay.html", ["stalkers wait"], ["Caught!", "path length", "walk the maze", "escaped", "frozen after win", "stalkers follow the maze"])
add("maze no minimap canvas", "maze", "maze", R / "maze_mut_nominimap.html", ["opens:", "minimap shows"])
# ---- 4 tower defence
for k in range(4): good(f"td step {k} GOOD reference", "td", f"td{k}", R / f"td{k}_good.html")
for n, d in (("cooldown counted after firing", "cdafter"), ("move then spawn", "movethenspawn"), ("integer tick timers", "inttimers"), ("targets the nearest enemy", "nearest"),
             ("dead enemies removed and paid on the next step", "deadnext"), ("loop driven by setInterval", "interval"), ("canvas centred below a tall spacer (scrolled)", "layout")):
    alt(f"td step 3, {n}", "td", "td3", R / f"td3_alt_{d}.html")
for k in range(3): alt(f"td step {k}, all alternatives combined", "td", f"td{k}", R / f"td{k}_alt_combo.html")
alt("td step 3, all alternatives combined", "td", "td3", R / "td3_alt_combo.html")
def tdm(name, stage, must, may=()): add(f"td step {stage} mutant {name}", "td", f"td{stage}", R / f"td_{name}.html", must, may)
tdm("m0_reward5", 0, ["Pulse kills"], ["scripted defence"])
tdm("m0_shortrange", 0, ["Pulse kills", "Pulse damage"], ["scripted defence"])
tdm("m0_onpath", 0, ["placement rules"])
tdm("m0_nolost", 0, ["game over after"])
tdm("m0_fastcd", 0, ["Pulse damage"])
tdm("m0_noui", 0, ["UI: tower button"])
tdm("m0_fastspawn", 0, ["spawn timing"])
tdm("m1_noslow", 1, ["F1 Frost", "F2 Frost"])
tdm("m1_slowforever", 1, ["F2 Frost"])
tdm("m1_frostdmg3", 1, ["F1 Frost"], ["F2 Frost"])
tdm("m1_breaks_pulse", 1, ["Pulse damage"], ["Pulse kills", "scripted defence"])
tdm("m2_brutehp30", 2, ["R1 Brutes"])
tdm("m2_earlybrutes", 2, ["R1 Brutes"], ["unprotected wave 1", "Pulse kills", "scripted defence"])
tdm("m2_breaks_reward", 2, ["Pulse kills"], ["scripted defence", "R1 Brutes"])
tdm("m2_dropsfrost", 2, ["F1 Frost", "F2 Frost", "F3 Frost"])
tdm("m3_norefund", 3, ["S1 Sell"], ["S2 Sell"])
tdm("m3_keepcell", 3, ["S1 Sell"], ["S2 Sell"])
tdm("m3_breaks_frost", 3, ["F1 Frost", "F2 Frost"])
# ---- junk pages
J = Path(tempfile.mkdtemp(prefix="kit_junk_"))
(J / "empty.html").write_text("", encoding="utf-8")
(J / "junk_text.html").write_text("lorem ipsum dolor sit amet " * 200 + "\n```\nnot a page\n```\n", encoding="utf-8")
(J / "junk_throw.html").write_text("<html><body><canvas></canvas><script>throw new Error('boom'); window.game = 5;</script></body></html>", encoding="utf-8")
(J / "junk_hang.html").write_text("<html><body><canvas></canvas><script>requestAnimationFrame(function f(){ for(;;){} });</script></body></html>", encoding="utf-8")
for jn in ("empty", "junk_text", "junk_throw", "junk_hang"):
    for task, step in (("bugfix", "bugfix"), ("chess", "chess"), ("maze", "maze"), ("td", "td3")):
        C.append((f"{task} junk page: {jn}", task, step, J / f"{jn}.html", ["JUNK"], [], "junk"))


def run_case(case):
    label, task, step, f, must, may, kind = case
    t0 = time.time()
    res = check_page(task, step, f, None, "x", timeout=45 if "junk_hang" in label else None)
    failed = [r["name"] for r in res if not r["ok"]]
    passed = [r["name"] for r in res if r["ok"]]
    if kind == "junk":
        stray = [n for n in passed if "no page errors" not in n]
        ok = not stray
        verdict = f"all checks fail cleanly ({len(failed)} failed, {len(passed)} passed: only 'no page errors' may pass)" if ok else "UNEXPECTED PASS: " + "; ".join(stray)
    elif kind == "pass":
        ok = not failed; verdict = "all checks pass (no false fail)" if ok else "FALSE FAIL: " + "; ".join(f"{r['name']} [{r['detail'][:120]}]" for r in res if not r["ok"])
    else:
        miss = [m for m in must if not any(m in n for n in failed)]
        extra = [n for n in failed if not any(m in n for m in must) and ALL not in may and not any(m in n for m in may)]
        ok = not miss and not extra
        verdict = ("fails the intended check(s): " + ", ".join(must) if ok else f"WRONG: did not fail {miss}; unexplained failures {extra}") + (f" (also failed, explained: {[n for n in failed if not any(m in n for m in must)]})" if ok and len(failed) > len(must) else "")
    return f"{'PASS' if ok else 'FAIL'} | {label} | {len(passed)} of {len(res)} checks passed | {verdict} | {time.time() - t0:.0f}s", ok, kind


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); a = ap.parse_args()
    cases = [c for c in C if a.only in c[0]]
    lines = [f"SELF-TEST of the kit, {time.strftime('%Y-%m-%d %H:%M')}: {len(cases)} cases (good references, correct alternatives, broken variants, junk pages)", ""]
    with ThreadPoolExecutor(a.workers) as ex:
        out = list(ex.map(run_case, cases))
    for l, ok, kind in out: lines.append(l); print(l, flush=True)
    n_ok = sum(ok for _, ok, _ in out)
    nalt = sum(1 for c in cases if c[0].startswith("ALT ")); nalt_ok = sum(1 for (l, ok, k), c in zip(out, cases) if c[0].startswith("ALT ") and ok)
    lines += ["", f"ALTERNATIVE CORRECT REFERENCES (false-fail test): {nalt_ok} of {nalt} pass every check",
              f"RESULT: {n_ok} of {len(out)} cases as expected"]
    (KIT / ("selftest.txt" if not a.only else "selftest_partial.txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[-2]); print(lines[-1])
