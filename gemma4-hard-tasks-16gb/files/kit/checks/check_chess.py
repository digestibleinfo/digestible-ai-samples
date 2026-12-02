"""Hidden checks, task 2 (chess). Every check tests something the prompt asks for: window.perft(fen, depth), window.chess
(fen, load, move, moves, status, turn), full legal rules, an opponent that answers with legal moves, a clickable board with
data-square cells and a promotion choice with data-promo buttons.
Perft values: chessprogramming.org "Perft Results" (positions 1-5, the first three are start, Kiwipete, position 3).
Usage: python check_chess.py page.html [record_dir]
"""
import json, random, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from harness import run_page, summarize

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
PERFT = {  # name: (fen, [expected per depth], source)
    "start position": (START, [20, 400, 8902, 197281]),
    "Kiwipete (castling, pins, checks)": ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039, 97862]),
    "position 3 (en passant, discovered checks)": ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812, 43238]),
    "position 4 (promotions, checks)": ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264, 9467]),
    "position 5 (promotion and capture, check)": ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486, 62379]),
}
PERFT_LIMIT_S = 120


def L(c, fen):
    """load a position, first letting Black's pending reply from the previous check finish (so a stale reply is never blamed on this check)"""
    t0 = time.time()
    while time.time() - t0 < 4:
        if c.ev("window.chess.turn()") == "w" or c.ev("window.chess.status()") != "playing": break
        time.sleep(0.05)
    time.sleep(0.12)
    return c.ev("f => window.chess.load(f)", fen)


def node(*a):
    return subprocess.run(["node", str(HERE / "oracle_cli.js"), *a], capture_output=True, text=True, timeout=30).stdout.strip()


def cdp_eval(c, expr, ms):
    cdp = c.page.context.new_cdp_session(c.page)
    r = cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "timeout": ms})
    if "exceptionDetails" in r: raise RuntimeError("terminated or failed: " + str(r["exceptionDetails"].get("text", ""))[:60])
    return r["result"].get("value")


def c_open(c):
    miss = c.ev("['perft'].filter(k=>typeof window[k]!=='function').concat(['fen','load','move','moves','status','turn'].filter(k=>typeof (window.chess||{})[k]!=='function'))")
    return (not miss and not c.errors), "interface present" if not miss else "missing " + ",".join(miss)


def perft_check(name):
    fen, exp = PERFT[name]
    def f(c):
        t0, got, bad = time.time(), [], []
        for d, e in enumerate(exp, 1):
            left = int((PERFT_LIMIT_S - (time.time() - t0)) * 1000)
            if left <= 0: bad.append(f"d{d} out of time"); break
            try: v = cdp_eval(c, f"window.perft({json.dumps(fen)},{d})", left)
            except Exception as ex: bad.append(f"d{d} {ex}"); break
            got.append(v)
            if v != e: bad.append(f"d{d} got {v} want {e}")
        return (not bad), f"{name}: got {got} want {exp}" + ("; " + "; ".join(bad) if bad else "") + f" in {time.time() - t0:.1f}s"
    return f


def c_roundtrip(c):
    f = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    L(c, f)
    got = c.ev("window.chess.fen()")
    return got.split()[:3] == f.split()[:3], f"fen after load: {got}"


def c_illegal(c):
    L(c, START)
    r = [c.ev("window.chess.move('e2e5')"), c.ev("window.chess.move('e7e5')"), c.ev("window.chess.move('e1e2')"), c.ev("window.chess.move('a1a3')")]
    f = c.ev("window.chess.fen()")
    return (not any(r) and f.split()[:3] == START.split()[:3]), f"results {r}, fen unchanged: {f.split()[:3] == START.split()[:3]}"


def c_special_moves(c):
    out = []
    def mv(fen): L(c, fen); return set(c.ev("window.chess.moves()"))
    m = mv("rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3")
    out.append(("en passant e5d6 offered", "e5d6" in m)); out.append(("no illegal e5f6", "e5f6" not in m))
    m = mv("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    out.append(("castling e1g1 and e1c1 offered", {"e1g1", "e1c1"} <= m))
    m = mv("r3k2r/8/8/8/8/8/8/R3K2R w - - 0 1"); out.append(("no castling without rights", not ({"e1g1", "e1c1"} & m)))
    m = mv("r3k3/8/8/8/8/5r2/8/R3K2R w KQq - 0 1"); out.append(("no castling through an attacked square (f1)", "e1g1" not in m and "e1c1" in m))
    m = mv("4k3/8/8/8/8/8/4r3/R3K2R w KQ - 0 1"); out.append(("no castling out of check", not ({"e1g1", "e1c1"} & m)))
    m = mv("8/P6k/8/8/8/8/8/K7 w - - 0 1"); out.append(("promotion to q r b n", {"a7a8q", "a7a8r", "a7a8b", "a7a8n"} <= m))
    bad = [n for n, ok in out if not ok]
    return (not bad), "failed: " + ", ".join(bad) if bad else f"{len(out)} special-move facts correct"


def c_status(c):
    out = []
    cases = [("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1", "checkmate"), ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", "stalemate"),
             ("7k/8/8/8/8/8/8/K7 w - - 0 1", "draw"), ("7k/8/8/8/8/8/8/K6R w - - 100 80", "draw"), ("7k/8/8/8/8/8/8/K6R w - - 0 1", "playing")]
    for fen, want in cases:
        L(c, fen); time.sleep(0.15)
        got = c.ev("window.chess.status()"); out.append((want, got))
    bad = [f"want {w} got {g}" for w, g in out if w != g]
    return (not bad), "; ".join(bad) if bad else "checkmate, stalemate, draw (kings only, 100 half-moves) and playing all correct"


def c_mate_in_one_shown(c):
    L(c, "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")
    ok = c.ev("window.chess.move('a1a8')"); time.sleep(0.3)
    s = c.ev("window.chess.status()"); txt = c.ev("document.body.innerText").lower()
    return (ok and s == "checkmate" and "checkmate" in txt), f"move accepted {ok}, status {s}, word 'checkmate' on the page {'checkmate' in txt}"


def c_opponent_reply(c):
    L(c, START)
    ok = c.ev("window.chess.move('e2e4')")
    if not ok: return False, "e2e4 refused"
    mid = node("after", START, "e2e4"); t0 = time.time()
    while time.time() - t0 < 20:
        if c.ev("window.chess.turn()") == "w": break
        time.sleep(0.1)
    end = c.ev("window.chess.fen()")
    if end.split()[:3] == mid.split()[:3]: return False, "no reply from black within 20 s"
    legal = node("reach", mid, end) == "true"
    return legal, f"black replied in {time.time() - t0:.1f}s; reply is a legal move: {legal}"


def c_play_game(c):
    L(c, START)
    rng = random.Random(2026)
    plies = 0
    for turn in range(14):
        if c.ev("window.chess.status()") != "playing": break
        before = c.ev("window.chess.fen()")
        mv = rng.choice(c.ev("window.chess.moves()"))
        if not c.ev("m => window.chess.move(m)", mv): return False, f"legal move {mv} refused at ply {plies}"
        mid = node("after", before, mv); plies += 1
        if c.ev("window.chess.status()") != "playing": break
        t0 = time.time()
        while time.time() - t0 < 20 and c.ev("window.chess.turn()") != "w": time.sleep(0.05)
        end = c.ev("window.chess.fen()")
        if end.split()[:3] == mid.split()[:3]: return False, f"no black reply at ply {plies} within 20 s"
        if node("reach", mid, end) != "true": return False, f"black made an illegal move at ply {plies}"
        plies += 1
    return plies >= 8, f"{plies} plies played, every black reply legal"


def c_ui_move(c):
    L(c, START)
    n = c.ev("document.querySelectorAll('[data-square]').length")
    filled = c.ev("[...document.querySelectorAll('[data-square]')].filter(e=>e.innerText.trim()||e.querySelector('img,svg')).length")
    if n != 64: return False, f"{n} [data-square] cells (need 64)"
    if filled != 32: return False, f"{filled} cells show a piece at the start (need 32)"
    c.page.click('[data-square="e2"]'); c.page.click('[data-square="e4"]'); time.sleep(0.1)
    f = c.ev("window.chess.fen()")
    return "4P3" in f.split()[0], f"after clicking e2 then e4 the position is {f.split()[0]}"


def c_ui_promotion(c):
    L(c, "8/P6k/8/8/8/8/8/K7 w - - 0 1")
    c.page.click('[data-square="a7"]'); c.page.click('[data-square="a8"]'); time.sleep(0.2)
    vis = c.ev("[...document.querySelectorAll('[data-promo]')].filter(e=>e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true})).map(e=>e.dataset.promo).sort().join('')")
    if vis != "bnqr": return False, f"visible promotion choices '{vis}' (need b n q r)"
    c.page.click('[data-promo="n"]'); time.sleep(0.2)
    f = c.ev("window.chess.fen()")
    return f.startswith("N7/"), f"after choosing knight the first rank is {f.split()[0].split('/')[0]}"


def c_noerr(c):
    return len(c.errors) == 0, f"{len(c.errors)} page errors" + (": " + c.errors[0] if c.errors else "")


CHECKS = [("opens, interface present", c_open, 8)]
for n in PERFT: CHECKS.append((f"perft {n}", perft_check(n), PERFT_LIMIT_S + 20))
CHECKS += [("fen after load", c_roundtrip, 5), ("illegal moves refused", c_illegal, 5), ("special moves in moves()", c_special_moves, 10),
           ("status: mate, stalemate, draw", c_status, 15), ("mate in one shown on the page", c_mate_in_one_shown, 10),
           ("opponent answers with a legal move", c_opponent_reply, 30), ("14 moves of play, every reply legal", c_play_game, 120),
           ("UI: 64 squares, click e2-e4", c_ui_move, 10), ("UI: promotion choice", c_ui_promotion, 10), ("no page errors", c_noerr, 2)]


def run(html, rec_dir=None, tag="chess"):
    return run_page(html, CHECKS, rec_dir, tag, total_limit=900)


if __name__ == "__main__":
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps({"results": r, "summary": summarize(r)}, indent=1))



