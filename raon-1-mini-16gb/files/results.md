# Results: Raon-1 Mini IQ4_XS (KRAFTON fork build) vs Claude Haiku, 2026-11-28

Runtime: KRAFTON fork, branch raon-1-mini, commit b5547cce7, built with MSVC 19.44 + CUDA 13.0 for compute 12.0 (RTX 5060 Ti 16 GB), 13.2 min build.
Load test (llama-bench, pp512 / tg64): ngl 99 = 68.6 / 8.5 tok/s (spills past 16 GB, slow); ngl 26 = 8.5; ngl 25 = 8.5; **ngl 24 = 1227 / 37.0**; ngl 20 = 584 / 19.1; ngl 16 = 401 / 13.3. Used ngl 24.
Ladder run (frozen prompts, temp 0.7, 16K ctx, q8_0 KV): load 12.6 s, about 36 tok/s, peak GPU 14.61 GB, no reply hit the 12,000 token limit. File 16.2 GB (15.09 GiB).

| Rung | Local time | Local tokens | Local score | Haiku time | Haiku cost | Haiku score | Winner |
|---|---|---|---|---|---|---|---|
| hexagon | 38.2 s | 1355 | 3 of 4 | 23.6 s | 0.40 cents | 4 of 4 | Haiku |
| snake | 29.6 s | 1054 | 1 of 5 | 12.9 s | 0.24 cents | 5 of 5 | Haiku |
| tetris | 53.2 s | 1882 | 4 of 5 (unplayable speed) | 26.3 s | 0.38 cents | 5 of 5 | Haiku |
| fixbug | 24.0 s | 817 | 3 of 3 | 8.9 s | 0.17 cents | 3 of 3 | tie on score, Haiku faster |
Haiku total 1.18 cents (cap 0.50 dollars each, never near). Local cost 0.

## What was watched (recordings in media/, sheets sheet_*.png)
- hexagon Raon: rotates, balls fall and bounce, but they leave the hexagon through a wall and by 40 s none are left (FAIL stay inside). Haiku: all balls stay inside 50 s.
- snake Raon: nothing ever moves. The first tick sees head == itself (direction 0,0), counts it as self collision, calls endGame, then draw() erases the overlay: frozen dot, no Game Over text, Space restarts into the same dead state, arrows do nothing. 1 of 5 (draws snake and food, food not on snake). Haiku: bot ate 29 apples in 51 s, +1 each, Game Over with score, Space restarts to 0: 5 of 5.
- tetris Raon: all seven pieces appear; the next-piece preview is drawn at x 240 on a 200 px canvas, so it is invisible (FAIL); walls and blocks stop pieces; gravity runs once per animation frame, so a piece falls 20 rows in about 0.3 s (a human cannot play it; my bot could not place a piece); line clear logic verified by injecting a near-full board (score 300 for 2 lines, an injected test, not a played one); Game Over shows as a browser alert with the score (not on the canvas, headless video does not show it). 4 of 5. Haiku: next piece shown, bot cleared 37 lines to score 11,970 in 60 s, Game Over overlay: 5 of 5.
- fixbug: both changed `i < 5` to `i < 6` and returned the whole page (not a from-scratch rewrite); no balls out for 50 s, rotation intact, no errors: 3 of 3 each.
- No page errors logged for any page (play_log.json). Tetris bot log: tetris_bot_log.json.

## Honest answer to the title
Raon-1 Mini loads on 16 GB only with 24 of the layers on the GPU (37 tok/s); fully on the GPU it falls to 8.5 tok/s. Haiku wins hexagon, snake and tetris on quality and every rung on time (it costs about 1.2 cents for all four); Raon matches it only on the fix-the-bug rung. Caveats: one try each, temp 0.7 not the card's 1.0, the fork build, thinking off for Raon.


## IMPORTANT caveat on the ngl choice (found after the ladder)
The ngl 99 speed is not stable on this 16 GB card because the 15.09 GiB file plus buffers sits at the card's limit: when the desktop holds extra VRAM it spills into shared memory (68 / 9 tok/s, first and fourth bench runs), when the card is quiet it fits (recorded bench: 99 / 72 tok/s; later bench: 2239 / 108 tok/s, 2 reps, 419 MiB used before). ngl 24 is stable: 31 to 39 tok/s in every bench. The ladder was run at ngl 24 (36 tok/s) before this was seen. A rerun at ngl 99 with a quiet GPU was blocked by the permission system (it was part of renaming the finished run folder), so it was NOT done. The ladder timings and the pages are from ngl 24; a rerun could change local times (about 3x faster) and the pages (numerics). Decision for the user: rerun the local ladder at ngl 99 on a quiet GPU, or keep ngl 24 and say "37 tok/s, stable". terminal_bench.mp4 shows ngl 99 faster than 24, which contradicts the ladder's ngl 24 choice: re-record it if ngl 24 stays.
