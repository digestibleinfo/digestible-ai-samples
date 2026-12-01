"""Tetris player v2: one identical bot for both models, page untouched. It reads only canvas pixels (both pages alike),
tries the four rotations with real key presses, picks the flattest landing, and hard drops. 60 s of bot, then only hard
drops until Game Over, then the same after-game-over actions. Page fillText is wrapped read-only to see canvas text.

    python play_tetris_v2.py gemma|haiku
"""
import json, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

FF = "ffmpeg"  # ffmpeg on PATH
JOB = Path(__file__).resolve().parents[1]
model = sys.argv[1]
PAGE = JOB / "runs" / model / "tetris" / "page.html"
OUT = JOB / "clips"
CV = {"gemma": "tetris", "haiku": "board"}[model]
INIT = """window.__txt=[];const _f=CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText=function(t){if(window.__txt.length<400)window.__txt.push(String(t));return _f.apply(this,arguments)};"""
GRID = """(id)=>{const c=document.getElementById(id),s=c.width/10,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
const o=[];for(let y=0;y<20;y++)for(let x=0;x<10;x++){const i=((y*s+s/2|0)*c.width+(x*s+s/2|0))*4;
if(d[i]+d[i+1]+d[i+2]>90)o.push([y,x]);}return o}"""
log = {"errors": [], "clears": [], "events": [], "pieces_locked": 0, "bad_active": 0}


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        vid = OUT / f"_vid_{model}_t2"; shutil.rmtree(vid, ignore_errors=True)
        ctx = b.new_context(viewport={"width": 900, "height": 900}, record_video_dir=str(vid), record_video_size={"width": 900, "height": 900})
        ctx.add_init_script(INIT)
        pg = ctx.new_page(); t0 = time.time()
        el = lambda: round(time.time() - t0, 1)
        pg.on("pageerror", lambda e: log["errors"].append({"t": el(), "err": str(e)[:160]}))
        pg.goto(PAGE.as_uri()); time.sleep(1.0); pg.mouse.click(450, 450)
        key = lambda k, n=1: [(pg.keyboard.press(k), time.sleep(0.05)) for _ in range(n)]
        cells = lambda: {tuple(c) for c in pg.evaluate(GRID, CV)}
        score = lambda: pg.inner_text("#score") + ("" if model == "gemma" else " lines " + pg.inner_text("#lines"))
        over = lambda: pg.evaluate("getComputedStyle(document.getElementById('overlay')).display=='flex'") if model == "gemma" \
            else pg.evaluate("window.__txt.includes('Game Over')")
        shape = lambda act: (min(x for _, x in act), sorted((y - min(q for q, _ in act), x - min(r for _, r in act)) for y, x in act))

        def cost(locked, cs, col):
            h = [min([y for y, x in locked if x == c], default=20) for c in range(10)]
            y = min(h[col + x] - 1 - dy for dy, x in cs if all(True for _ in [0]))
            while any((y + dy, col + x) in locked or y + dy > 19 for dy, x in cs): y -= 1
            g = locked | {(y + dy, col + x) for dy, x in cs}
            full = [r for r in range(20) if all((r, c) in g for c in range(10))]
            hs = [20 - min([q for q, x in g if x == c], default=20) for c in range(10)]
            holes = sum(1 for c in range(10) for r in range(20 - hs[c], 20) if (r, c) not in g)
            return 8 * holes + sum(abs(hs[i] - hs[i + 1]) for i in range(9)) + sum(hs) * 0.5 - 12 * len(full), full

        while el() < 62 and not over():
            locked = {c for c in cells() if c[0] >= 5}
            opts = []
            for r in range(4):
                act = cells() - locked
                if len(act) != 4: log["bad_active"] += 1
                else: opts.append((r, shape(act)))
                key("ArrowUp"); time.sleep(0.05)
            best = None
            for r, (_, cs) in opts:
                w = max(x for _, x in cs)
                for col in range(10 - w):
                    c, full = cost(locked, cs, col)
                    if best is None or c < best[0]: best = (c, r, col, full)
            if best:
                key("ArrowUp", best[1]); time.sleep(0.06)
                act = cells() - locked
                if act:
                    d = best[2] - min(x for _, x in act)
                    key("ArrowRight" if d > 0 else "ArrowLeft", abs(d))
                    if len(cells() - locked) != 4: log["bad_active"] += 1
            before = score(); key(" "); time.sleep(0.15); log["pieces_locked"] += 1
            if best and best[3]:
                log["clears"].append({"t": el(), "rows_expected": len(best[3]), "score_before": before, "score_after": score()})
        log["score_at_60s"] = score()
        log["events"].append({"t": el(), "phase": "only hard drops", "score": score()})
        while not over() and el() < 120: key(" "); time.sleep(0.2)
        log["events"].append({"t": el(), "phase": "game over shown", "over": over(), "score": score()})
        time.sleep(2); a = cells(); key("ArrowLeft", 3); time.sleep(1.5); b1 = cells()
        key(" ", 3); time.sleep(1.5)
        log["after_game_over"] = {"board_changed_by_left": a != b1, "board_changed_by_space": b1 != cells(), "errors_now": len(log["errors"])}
        pg.evaluate("window.__txt.length=0")
        if model == "gemma": pg.click("button")
        else: pg.keyboard.press("r")
        log["events"].append({"t": el(), "phase": "restarted", "over": over()})
        g = []
        for _ in range(6): g.append(sorted(cells())); time.sleep(1.0)
        log["after_restart"] = {"seconds_watched": 6, "distinct_boards": len({str(x) for x in g}), "over": over(), "score": score()}
        time.sleep(1); path = pg.video.path(); ctx.close(); b.close()
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(path), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(OUT / f"play_{model}_tetris_v2.mp4")], check=True)
        shutil.rmtree(vid, ignore_errors=True)
    (OUT / f"play_{model}_tetris_v2.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(model, json.dumps(log, indent=1)[:3500])


main()

