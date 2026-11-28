"""Second tetris check (line clears): a bot reads the 10x20 canvas, rotates the piece to read its shapes, picks the
placement with the fewest holes and lowest stack, hard-drops. Same bot for both models. 60 s, then spam hard drops until
game over. Writes media/play_<model>_tetris_bot.mp4 and media/tetris_bot_log.json."""
import json, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

FF = "ffmpeg"
OUT = Path(__file__).resolve().parents[1] / "media"
RUNS = Path("runs")
CFG = {"raon": {"canvas": "#game", "cell": 20, "hud": "info"}, "haiku": {"canvas": "#board", "cell": 30, "hud": "score"}}
JS = """([sel,cell]) => {const c=document.querySelector(sel);const x=c.getContext('2d');const out=[];
for(let j=0;j<20;j++){const r=[];for(let i=0;i<10;i++){const d=x.getImageData(i*cell+cell/2,j*cell+cell/2,1,1).data;r.push(Math.max(d[0],d[1],d[2])>110?1:0);}out.push(r);}return out;}"""


def read(pg, cfg):
    return pg.evaluate(JS, [cfg["canvas"], cfg["cell"]])


def active(g):
    return sorted((x, y) for y in range(4) for x in range(10) if g[y][x])


def score_of(L, shape, c):
    """shape: list of (x,y) normalised to min 0; drop at left column c on locked board L (rows 4+). None if impossible."""
    w = max(x for x, _ in shape) + 1
    if c < 0 or c + w > 10: return None
    y = 0
    def ok(yy): return all(0 <= yy + sy < 20 and not L[yy + sy][c + sx] for sx, sy in shape)
    if not ok(0): return None
    while ok(y + 1): y += 1
    B = [row[:] for row in L]
    for sx, sy in shape: B[y + sy][c + sx] = 1
    full = sum(all(r) for r in B)
    B = [r for r in B if not all(r)]; B = [[0] * 10] * (20 - len(B)) + B
    h = [next((j for j in range(20) if B[j][i]), 20) for i in range(10)]
    heights = [20 - v for v in h]
    holes = sum(1 for i in range(10) for j in range(h[i], 20) if not B[j][i])
    bump = sum(abs(heights[i] - heights[i + 1]) for i in range(9))
    return full * 5 - holes * 4 - sum(heights) * 0.5 - bump * 0.3


def run(model, br, log):
    cfg = CFG[model]; page = RUNS / model / "tetris" / "page.html"
    vid = OUT / f"_vt_{model}"; shutil.rmtree(vid, ignore_errors=True)
    ctx = br.new_context(viewport={"width": 1000, "height": 900}, record_video_dir=str(vid), record_video_size={"width": 1000, "height": 900})
    pg = ctx.new_page(); L = {"dialogs": [], "errors": [], "hud": []}
    pg.on("pageerror", lambda e: L["errors"].append(str(e)[:200])); pg.on("dialog", lambda d: (L["dialogs"].append(d.message), d.accept()))
    pg.goto(page.as_uri()); time.sleep(1.0); t0 = time.time(); pieces = 0
    while time.time() - t0 < 60:
        g = read(pg, cfg); locked = [[g[y][x] if y >= 4 else 0 for x in range(10)] for y in range(20)]
        shapes = {}
        for r in range(4):
            a = active(read(pg, cfg))
            if a:
                mx, my = min(x for x, _ in a), min(y for _, y in a)
                shapes[r] = (tuple(sorted((x - mx, y - my) for x, y in a)), mx)
            pg.keyboard.press("ArrowUp"); time.sleep(0.05)
        best = None
        for r, (shape, _) in shapes.items():
            for c in range(10):
                s = score_of(locked, list(shape), c)
                if s is not None and (best is None or s > best[0]): best = (s, r, c, shape)
        if best:
            _, r, c, shape = best
            for _ in range((r - 4) % 4): pg.keyboard.press("ArrowUp"); time.sleep(0.05)
            a = active(read(pg, cfg))
            if a:
                cur = min(x for x, _ in a)
                for _ in range(abs(c - cur)): pg.keyboard.press("ArrowLeft" if c < cur else "ArrowRight"); time.sleep(0.03)
        pg.keyboard.press(" "); pieces += 1; time.sleep(0.25)
        if pieces % 5 == 0:
            L["hud"].append([round(time.time() - t0, 1), pg.evaluate(f"() => document.body.innerText.replace(/\\s+/g,' ').slice(0,120)")])
    t1 = time.time()
    while time.time() - t1 < 40 and not L["dialogs"]:
        pg.keyboard.press(" "); time.sleep(0.12)
    time.sleep(3)
    L["pieces"] = pieces
    path = pg.video.path(); ctx.close()
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(path), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(OUT / f"play_{model}_tetris_bot.mp4")], check=True)
    shutil.rmtree(vid, ignore_errors=True); log[model] = L
    print(model, "pieces", pieces, "dialogs", len(L["dialogs"]), L["hud"][-2:], flush=True)


if __name__ == "__main__":
    log = {}
    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True)
        for m in ("haiku", "raon"): run(m, br, log)
        br.close()
    (OUT / "tetris_bot_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
