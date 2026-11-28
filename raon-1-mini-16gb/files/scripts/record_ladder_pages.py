"""Plays every ladder page (Raon local vs Haiku) and records it: hexagon + fixbug 50 s idle, snake 60 s with a bot
(reads the canvas, steers toward the food) then drives into a wall and presses Space, tetris 60 s of one fixed seeded key
sequence then hard drops until game over. Writes media/play_<model>_<test>.mp4 and media/play_log.json (page errors,
dialogs, scores over time).

    python record_ladder_pages.py [model test ...]   (default: everything)
"""
import json, random, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

FF = "ffmpeg"
OUT = Path(__file__).resolve().parents[1] / "media"
RUNS = Path("runs")
MODELS = {"raon": RUNS / "raon", "haiku": RUNS / "haiku"}
# snake pixel colours (food, snake colours) per model
SNAKE_COL = {"raon": {"food": [(255, 0, 0)], "snake": [(0, 255, 0)]},
             "haiku": {"food": [(243, 139, 168)], "snake": [(166, 227, 161), (148, 226, 213)]}}
GRID_JS = """() => {const c=document.querySelector('canvas');const x=c.getContext('2d');const n=c.width/20;const out=[];
for(let j=0;j<n;j++){const r=[];for(let i=0;i<n;i++){const d=x.getImageData(i*20+10,j*20+10,1,1).data;r.push([d[0],d[1],d[2]]);}out.push(r);}return out;}"""


def near(p, cols, tol=45):
    return any(abs(p[0] - c[0]) + abs(p[1] - c[1]) + abs(p[2] - c[2]) < tol for c in cols)


def play_snake(pg, model, log):
    cols = SNAKE_COL[model]
    time.sleep(1.0)
    prev, head, d = set(), None, None
    keys = {(1, 0): "ArrowRight", (-1, 0): "ArrowLeft", (0, 1): "ArrowDown", (0, -1): "ArrowUp"}
    if model == "raon":
        pg.keyboard.press("ArrowRight"); d = (1, 0)
    t0, last_score, ate = time.time(), None, 0
    while time.time() - t0 < 60:
        g = pg.evaluate(GRID_JS)
        n = len(g)
        snake = {(i, j) for j in range(n) for i in range(n) if near(g[j][i], cols["snake"])}
        food = next(((i, j) for j in range(n) for i in range(n) if near(g[j][i], cols["food"])), None)
        new = snake - prev
        if len(new) == 1:
            nh = next(iter(new))
            if head and (nh[0] - head[0], nh[1] - head[1]) in keys: d = (nh[0] - head[0], nh[1] - head[1])
            head = nh
        elif head is None and snake:
            head = next(iter(snake))
        prev = snake
        if head and food:
            cands = []
            for k in keys:
                if d and k == (-d[0], -d[1]): continue
                nx, ny = head[0] + k[0], head[1] + k[1]
                if not (0 <= nx < n and 0 <= ny < n) or (nx, ny) in snake: continue
                cands.append((abs(nx - food[0]) + abs(ny - food[1]) + (0 if k == d else 0.1), k))
            if cands:
                k = min(cands)[1]
                if k != d:
                    pg.keyboard.press(keys[k]); d = k
        sc = pg.evaluate("() => (document.getElementById('score')||{}).textContent||''")
        if sc != last_score: log.setdefault("score_trace", []).append([round(time.time() - t0, 1), sc]); last_score = sc
        time.sleep(0.03)
    log["bot_end_score"] = last_score
    # drive into the wall, show game over, restart with Space
    for _ in range(25):
        pg.keyboard.press("ArrowUp"); time.sleep(0.15)
        pg.keyboard.press("ArrowLeft"); time.sleep(0.15)
    time.sleep(3)
    log["score_at_game_over"] = pg.evaluate("() => (document.getElementById('score')||{}).textContent||''")
    pg.keyboard.press(" "); time.sleep(2.5)
    log["score_after_space"] = pg.evaluate("() => (document.getElementById('score')||{}).textContent||''")
    time.sleep(4)


def play_tetris(pg, model, log):
    rng = random.Random(7)
    seq = ["ArrowLeft", "ArrowLeft", "ArrowLeft", "ArrowLeft", "ArrowLeft", "ArrowUp", "ArrowUp", "ArrowUp", " ",
           "ArrowRight", "ArrowRight", "ArrowRight", "ArrowUp", " ", "ArrowRight", "ArrowRight", "ArrowRight", "ArrowRight",
           "ArrowRight", "ArrowRight", "ArrowRight", "ArrowUp", " "]
    time.sleep(1.0); t0 = time.time(); i = 0
    while time.time() - t0 < 60:
        k = seq[i % len(seq)] if i < 60 else rng.choice(["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", " ", " "])
        pg.keyboard.press(k); i += 1; time.sleep(0.4)
        if i % 10 == 0:
            log.setdefault("score_trace", []).append([round(time.time() - t0, 1), pg.evaluate("() => (document.getElementById('score')||document.getElementById('info')||{}).textContent||''")])
    t1 = time.time()
    while time.time() - t1 < 40 and not log.get("dialogs"):  # hard drops until game over
        pg.keyboard.press(" "); time.sleep(0.12)
    time.sleep(3)


def run(model, test, br, log):
    page = MODELS[model] / test / "page.html"
    vid = OUT / f"_v_{model}_{test}"; shutil.rmtree(vid, ignore_errors=True)
    ctx = br.new_context(viewport={"width": 1000, "height": 900}, record_video_dir=str(vid), record_video_size={"width": 1000, "height": 900})
    pg = ctx.new_page(); L = {"errors": [], "dialogs": []}
    pg.on("pageerror", lambda e: L["errors"].append(str(e)[:200]))
    pg.on("console", lambda m: L["errors"].append("console.error: " + m.text[:200]) if m.type == "error" else None)
    pg.on("dialog", lambda d: (L["dialogs"].append(d.message), d.accept()))
    pg.goto(page.as_uri())
    if test in ("hexagon", "fixbug"): time.sleep(52)
    elif test == "snake": play_snake(pg, model, L)
    else: play_tetris(pg, model, L)
    path = pg.video.path(); ctx.close()
    dst = OUT / f"play_{model}_{test}.mp4"
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(path), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(dst)], check=True)
    shutil.rmtree(vid, ignore_errors=True)
    log[f"{model}_{test}"] = L
    print(model, test, "errors", len(L["errors"]), "dialogs", L["dialogs"], flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    jobs = list(zip(a[::2], a[1::2])) or [(m, t) for t in ("hexagon", "snake", "tetris", "fixbug") for m in ("raon", "haiku")]
    lf = OUT / "play_log.json"
    log = json.loads(lf.read_text()) if lf.exists() else {}
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True)
        for m, t in jobs:
            run(m, t, br, log); lf.write_text(json.dumps(log, indent=1), encoding="utf-8")
        br.close()
