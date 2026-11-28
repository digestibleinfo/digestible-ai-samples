# Results (3b, 2026-11-28), RTX 5060 Ti 16 GB, same prompt, same sampling, one try each
Prompt (t3_physics_hexagon): "Bouncing ball(s) inside a rotating hexagon with gravity and collisions. Draw on a canvas. Output only one HTML file with inline CSS and JavaScript, no external files."
Settings: thinking off, temp 0.7, top_p 0.8, top_k 20, presence 1.5, seed 1, max 12000 tokens, context 16384, q8_0 KV cache, ub 256.

| Run | File | Layers on GPU | tok/s (generation) | Reply | Time | Peak VRAM (process) | Peak RAM | Page |
|---|---|---|---|---|---|---|---|---|
| Qwen 3.8 27B Q4_0 (old run, flint llama build, reused) | 14.95 GB (14.95 per HF) | 50 of 65 (RAM offload) | 3.35 | 8,196 tokens | 40.7 min | 11.6 GB | 33 GB | runs, hexagon never rotates (spin slider resets to 0.00) |
| Qwen 3.8 27B UD-IQ4_XS (new, PrismML build 12232) | 14.35 GB (13.36 GiB) | 65 of 65 | 19.69 | 4,616 tokens | 234.8 s | 13.62 GB | 29.26 GB | no page error, hexagon rotates, 8 balls |
| Ternary Bonsai 2.5 27B PTQ1_0 (new, PrismML build 12232) | 5.99 GB (5.57 GiB) | 65 of 65 (ngl 99) | 54.93 | 3,597 tokens | 66.3 s | 6.42 GB | 21.31 GB | no page error, hexagon rotates, 12 balls, settle at the bottom |

llama-bench (pp512 / tg128, same build): Bonsai 1255.64 / 57.43 t/s; Qwen IQ4_XS 974.19 / 19.76 (recorded in media/terminal.mp4).
Speed-up Bonsai vs IQ4_XS: 54.93/19.69 = 2.79x in the task run; 57.43/19.76 = 2.91x in llama-bench. vs old Q4_0: 54.93/3.35 = 16.4x (Q4_0 spilled to RAM; partly "fits vs does not fit").
Load: Bonsai 6.6 s, IQ4_XS 10.5 s. Load model note: the first Bonsai attempt ran while the file was still downloading and failed with a corrupted-file error; the rerun on the complete file is the one reported.
Pages recorded (18 s each, no input): media/qwen_q4_0.mp4, qwen_iq4_xs.mp4, bonsai.mp4; no JS errors in any (media/check.json).
Quality read (one prompt, one seed): Bonsai's page is simpler (no control panel, no telemetry) than Qwen's but passes the hexagon checks; the bigger Q4_0 page was the one that failed (never rotates). The makers' chart (Terminal-Bench 60.1 vs 70.8) is theirs, not ours.
