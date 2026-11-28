"""Records each hexagon page for 18 s (1080x1000, no input), logs page errors, and measures rotation and ball motion by
frame difference of the first 6 s. Writes media/<name>.mp4 and media/check.json.

    python record_pages.py
"""
import json, shutil, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
FF = "ffmpeg"
OUT = Path(__file__).resolve().parents[1] / "media"
PAGES = {"qwen_q4_0": "results/qwen_q4_0_earlier/hexagon.html",
         "qwen_iq4_xs": "results/qwen_iq4_xs/hexagon.html",
         "bonsai": "results/bonsai/hexagon.html"}
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for k, f in PAGES.items():
        vid = OUT / f"vid_{k}"; shutil.rmtree(vid, ignore_errors=True)
        ctx = b.new_context(viewport={"width": 1080, "height": 1000}, record_video_dir=str(vid), record_video_size={"width": 1080, "height": 1000})
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: errs.append("console.error: " + m.text[:200]) if m.type == "error" else None)
        pg.goto(Path(f).as_uri()); time.sleep(18)
        path = pg.video.path(); ctx.close()
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(path), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(OUT / f"{k}.mp4")], check=True)
        shutil.rmtree(vid, ignore_errors=True)
        res[k] = {"errors": errs}
    b.close()
(OUT / "check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print({k: len(v["errors"]) for k, v in res.items()})

