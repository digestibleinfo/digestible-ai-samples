# Results: Gemma 4 26B A4B on Basalt v0.6.0 vs Claude Haiku, 2026-12-01

Model: Gemma-4-26B-A4B-it-NVFP4-F8.basalt (official pack, 18.43 GB). Engine: Basalt v0.6.0 (Windows), RTX 5060 Ti 16 GB (card power limit 180 W), 72 GB RAM. One try per test, the frozen ladder prompts (`prompts.json`, `broken_hexagon.html`, temperature 0.7, top_p 0.8, top_k 20, presence penalty 1.5, seed 1, thinking off, reply limit 12,000 tokens, context 16,384). Haiku: Claude Code, model haiku, lowest effort, no tools, cost cap 0.50 dollars per run.

## Scores (checks passed per page)
| Test | Gemma time | Gemma tokens, tok/s | Gemma score | Haiku time | Haiku cost | Haiku score | Who won |
|---|---|---|---|---|---|---|---|
| Hexagon | 11.5 s (see note) | 1,802, 166.1 | 4 of 4 | 40.8 s | 0.57 cents | 4 of 4 | Tie on quality, Gemma faster |
| Snake | 8.8 s | 1,601, 191.1 | 5 of 5 | 9.1 s | 0.15 cents | 5 of 5 | Tie, same time |
| Tetris | 16.4 s | 2,718, 170.3 | 5 of 5 | 28.4 s | 0.42 cents | 4 of 5 | Gemma |
| Fix the bug | 6.7 s | 1,120, 179.2 | 4 of 4 | 6.3 s | 0.14 cents | 4 of 4 | Tie, Haiku 0.4 s faster |
| Total | 43.4 s | | **18 of 18** | 84.6 s | 1.28 cents | **17 of 18** | Gemma by one check |

Note on times: Gemma's times are the server's own prompt plus generation time. The hexagon wall time in the terminal log (39.5 s) includes about 28 s of waiting for the model to finish loading, because the request was sent while the server was still loading, so 11.5 s is the real generation time. Haiku's times are wall time from the terminal, including Anthropic's servers and Claude Code, so the two sides are not measured the same way. Weights loaded in 36 s (server log). Haiku output tokens 9,781 / 2,239 / 7,575 / 1,338.

Speed: 166 to 191 tokens per second server-reported, mean about 177 (the video title says 170). Peak GPU memory 15.4 GB of 16.3 GB (idle desktop baseline 1.1 GB). Placement chosen by Basalt itself: 12.0 GiB on the card, 4.0 GiB in RAM (28 of 128 experts per layer). Speculative drafting was on (spec=7, 80 to 87 percent of drafts accepted); the llama.cpp ladder videos do not draft.

## What each check was
- Hexagon (4): opens with no error; the hexagon visibly rotates; balls fall and bounce; balls stay inside for 50 s. Gemma: probed 537 samples over 55 s, 0 of 6 balls beyond the corner radius, 0 errors. Haiku: its code hides `balls` inside a function, so this was checked by eye on frames at 5, 28 and 52 s (all 7 inside).
- Snake (5): arrow keys steer; eating grows the snake and adds 1; food never on the snake; a wall hit shows "Game Over" with the score; space restarts. Gemma was probed (528 samples, 0 food on the snake); Haiku's food check was by eye only.
- Tetris (5): seven pieces; next piece shown; no overlap with walls or blocks; a full line clears and the score rises; Game Over appears. The first script could not fill a row, so the line-clear check was replayed with `scripts/play_tetris_v2.py` (same unchanged pages, one pixel-reading bot with real key presses). Gemma: 68 pieces, 22 clears (24 lines), score 0 to 260, Game Over with the score, 5 of 5. Haiku: the first full row (6.4 s into the page) crashed it. Its line clear removes a row with `board.splice(r,1)` and then re-checks an index that no longer exists, so the board froze, the score stayed 160, 675 page errors were logged and R gave an empty board that did not move: 4 of 5. Its Game Over pass comes from the first run (no row was filled there). The v1 Tetris clips are not in this pack on purpose.
- Fix the bug (4): no error; still rotates; zero balls outside the hexagon for 55 s (10 probes each); no new error. Both fixed the loop (`i < 6`) and kept the page.

## Gemma's own flaws (outside the five Tetris checks)
Pressing space after Game Over throws errors (2 logged); pieces spawn already rotated; the Next preview is drawn partly outside its box; nothing stops a drop after Game Over in the code.

## Honesty notes
- Thinking and extra input (Haiku): Haiku thought before answering. Thinking tokens out of output tokens: hexagon 5,280 of 9,781, Snake 0 of 2,239, Tetris 2,209 of 7,575, fix the bug 142 of 1,338 (7,631 of 20,933 in total). Each Haiku call also carried 4,160 to 5,347 input tokens in total, including text that Claude Code added around my prompt (`run_haiku.py` passed no system prompt and no thinking setting). Gemma ran with thinking off. So Haiku's 84.6 s and its 1.28 cents include thinking, the two sides are not like for like, and the scores are not affected.
- One try each. A different run could differ. One check decides the 18 vs 17.
- Judged from played recordings, sampled frames (5 per page) and probes, not every second of every clip.
- Hexagon and Snake food checks for Haiku were by eye (its variables are hidden in a function).
- Basalt does not have llama.cpp's q8_0 KV cache or micro-batch setting, so these runs are not identical to the llama.cpp settings of earlier ladder videos.
- Harness faults: the first recorder launch died at once on a path bug (no server started) and was rerun; the first snake player started 1.5 s after load and the Gemma snake had already died, so both snake pages were replayed with a second player (keys at load, pixel reading for Haiku); only the player changed, the model outputs were not regenerated. A second Basalt boot with short prompts ran afterwards to probe settings (seed, temperature, thinking were honoured).
