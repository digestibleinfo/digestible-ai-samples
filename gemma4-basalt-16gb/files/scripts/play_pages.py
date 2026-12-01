"""Plays every ladder page in headless Chrome and records it (hexagon/fixbug 55 s, snake/tetris 60 s scripted + more).
Same scripted keys for both models. Writes clips/play_<model>_<test>.mp4 and clips/play_<model>_<test>.json
(page errors, text samples, probes). Judging is done by watching the recording; the JSON only supports it.

    python play_pages.py <model:gemma|haiku> <test> ...
"""
import json, random, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

FF = "ffmpeg"  # ffmpeg on PATH
RUNS = Path(__file__).resolve().parents[1] / "runs"
OUT = Path(__file__).resolve().parents[1] / "clips"
OUT.mkdir(exist_ok=True)
model, tests = sys.argv[1], sys.argv[2:]
ev = lambda pg, js: pg.evaluate(js)


def safe(pg, js):
    try:
        return pg.evaluate(js)
    except Exception as e:
        return None


def text(pg):
    return safe(pg, "document.body.innerText") or ""


def play(pg, test, log):
    t0 = time.time()
    if test in ("hexagon", "fixbug"):
        while time.time() - t0 < 55:
            time.sleep(5)
            out = safe(pg, "typeof balls!=='undefined' ? balls.filter(b=>Math.hypot(b.x-400,b.y-400)>340).length+'/'+balls.length : 'n/a'")
            log["probes"].append({"t": round(time.time() - t0), "outside/total": out})
        return
    if test == "snake":
        def state():
            if model == "gemma":
                s = safe(pg, "JSON.stringify({h:snake[0],f:food,n:snake.length,go:isGameOver,body:snake})")
            else:  # Haiku's code is wrapped in a function: read the canvas pixels (food red, head bright green, body dark green)
                s = safe(pg, """(()=>{const c=document.getElementById('game'),d=c.getContext('2d').getImageData(0,0,400,400).data;let f=null,h=null,n=0;
                  for(let y=0;y<20;y++)for(let x=0;x<20;x++){const i=((y*20+10)*400+x*20+10)*4,r=d[i],g=d[i+1],b=d[i+2];
                  if(r==231&&g==76&&b==60)f={x,y};else if(r==46&&g==204&&b==113){h={x,y};n++}else if(r==39&&g==174&&b==96)n++;}
                  return JSON.stringify({h,f,n,go:(n==0),body:[]})})()""")
            return json.loads(s) if s else None
        seq = ["ArrowDown", "ArrowLeft", "ArrowUp", "ArrowRight", "ArrowDown", "ArrowLeft"]  # scripted opening, same for both models
        for k in seq:
            pg.keyboard.press(k); time.sleep(0.12)
            log["probes"].append({"t": round(time.time() - t0, 1), "key": k, "state": (state() or {}).get("h")})
        log["restarts"] = 0; log["game_overs"] = []
        while time.time() - t0 < 60:
            s = state()
            if s:
                h, f = s["h"], s["f"]
                body = s.get("body") or []
                fos = any(c["x"] == f["x"] and c["y"] == f["y"] for c in body) if (f and body) else None
                log["probes"].append({"t": round(time.time() - t0, 1), "len": s["n"], "go": s["go"], "food_on_snake": fos, "text": text(pg).replace("\n", " ")[:70]})
                if s["go"]:
                    log["game_overs"].append({"t": round(time.time() - t0, 1), "text": text(pg).replace("\n", " ")[:120], "len": s["n"]})
                    time.sleep(1.2); pg.keyboard.press(" "); log["restarts"] += 1; time.sleep(0.3)
                    log["probes"].append({"t": round(time.time() - t0, 1), "after_space_text": text(pg).replace("\n", " ")[:70], "state": (state() or {}).get("go")})
                elif h and f:
                    key = ("ArrowRight" if f["x"] > h["x"] else "ArrowLeft") if f["x"] != h["x"] else ("ArrowDown" if f["y"] > h["y"] else "ArrowUp")
                    pg.keyboard.press(key)
            time.sleep(0.09)
        time.sleep(2)
        return
    if test == "tetris":
        moves = ["ArrowLeft"] * 3 + ["ArrowUp"] + ["ArrowLeft"] * 5 + ["ArrowUp", "ArrowUp"] + ["ArrowRight"] * 4 + ["ArrowDown"] * 3 + [" "] + \
                ["ArrowRight"] * 6 + ["ArrowUp"] + ["ArrowRight"] * 5 + ["ArrowUp"] + [" "] + ["ArrowLeft"] * 2 + [" "]
        i = 0
        while time.time() - t0 < 60:
            pg.keyboard.press(moves[i % len(moves)]); i += 1; time.sleep(0.3)
            if i % 10 == 0: log["probes"].append({"t": round(time.time() - t0, 1), "text": text(pg).replace("\n", " ")[:90]})
        while time.time() - t0 < 160:  # keep dropping until game over
            pg.keyboard.press(" "); time.sleep(0.25)
            if "game over" in text(pg).lower(): break
        log["end_text"] = text(pg).replace("\n", " ")[:160]
        time.sleep(4)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for test in tests:
        vid = OUT / f"_vid_{model}_{test}"; shutil.rmtree(vid, ignore_errors=True)
        ctx = b.new_context(viewport={"width": 900, "height": 900}, record_video_dir=str(vid), record_video_size={"width": 900, "height": 900})
        pg = ctx.new_page(); log = {"errors": [], "probes": []}
        pg.on("pageerror", lambda e: log["errors"].append(str(e)[:200]))
        pg.on("console", lambda m: log["errors"].append("console.error: " + m.text[:200]) if m.type == "error" else None)
        pg.goto((RUNS / model / test / "page.html").as_uri())
        if test != "snake": time.sleep(1.5); pg.mouse.click(450, 450)  # focus (the snake starts moving at load: keys at once)
        play(pg, test, log)
        path = pg.video.path(); ctx.close()
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(path), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(OUT / f"play_{model}_{test}.mp4")], check=True)
        shutil.rmtree(vid, ignore_errors=True)
        (OUT / f"play_{model}_{test}.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
        print(model, test, "errors:", len(log["errors"]), flush=True)
    b.close()




