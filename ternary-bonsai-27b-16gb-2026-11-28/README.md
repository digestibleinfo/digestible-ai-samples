# Ternary Bonsai 2.5 27B on a 16 GB GPU: sample pack

Used in the Digestible AI video "Free Bonsai 2.5 on a 16 GB GPU vs Claude Haiku: Same Page, 2.5x Slower" (an earlier cut compared it with Qwen 3.8 27B; those Qwen files stay in this pack). The model files are not in this pack: [Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) (file PTQ1_0, 5.99 GB) and [unsloth/Qwen3.8-27B-GGUF](https://huggingface.co/unsloth/Qwen3.8-27B-GGUF) (file UD-IQ4_XS, 14.35 GB).

**Download:** [ternary-bonsai-samples.zip](https://github.com/digestibleinfo/digestible-ai-samples/raw/main/ternary-bonsai-27b-16gb-2026-11-28/ternary-bonsai-samples.zip). The same files are in [files](files).

## What was tested
One job, one try per model: "Bouncing ball(s) inside a rotating hexagon with gravity and collisions. Draw on a canvas. Output only one HTML file with inline CSS and JavaScript, no external files." (`files/prompts.txt`). Plus `llama-bench` (512-token prompt, 128 tokens written) on the two files.

## Setup
RTX 5060 Ti 16 GB, llama.cpp build 12232 from the Bonsai team (prism-b12232, CUDA 13.3 Windows zip; Bonsai's PTQ1_0 format needs their build), every layer on the GPU, thinking off, temperature 0.7, top_p 0.8, top_k 20, presence penalty 1.5, seed 1, limit 12,000 tokens, context 16,384, q8_0 KV cache, min-p 0.

## Results
| run | file | tokens | tok/s | time | peak VRAM by the process | page |
|---|---|---|---|---|---|---|
| Ternary Bonsai 2.5 27B | PTQ1_0, 5.99 GB | 3,597 | 54.93 | 66 s | 6.42 GB | passes: no error, hexagon rotates, balls bounce and stay in |
| Qwen 3.8 27B | UD-IQ4_XS, 14.35 GB | 4,616 | 19.69 | 235 s | 13.62 GB | passes |
| Qwen 3.8 27B (earlier video, not re-run) | Q4_0, 14.95 GB, 50 of 65 layers on the GPU, rest in RAM | 8,196 | 3.35 | 41 min | 11.6 GB | runs, but the hexagon never rotates (spin control resets to 0.00) |

llama-bench (prompt / write tokens per second): Bonsai 1255.64 / 57.43, Qwen IQ4_XS 974.19 / 19.76. Speed-up Bonsai vs IQ4_XS: 2.79x in the page run, 2.91x in llama-bench.

## Claude Haiku (the comparison in the video)
Same prompt, one try: Claude Haiku 5.5 through Claude Code (`--model haiku --effort low`, no tools, cost cap 0.50 dollars), run with `scripts/run_haiku.py`. Result: 26.4 s, 6,067 output tokens (including about 1,900 thinking tokens), cost 0.41 cent (Claude Code's reported cost), page passes (no error, rotates, 6 balls stay inside over 50 s, richer page with controls and trails). Saved in `files/results/claude_haiku`. Haiku was about 2.5x faster than Bonsai on this job (26.4 s vs 66.3 s); tokens per second are not compared because Haiku's time includes its thinking and runs on Anthropic's servers.

## Rerun
1. Download the Bonsai team's llama.cpp build and the two model files, put the build in a `llama` folder.
2. `python scripts/run_hex.py bonsai-ptq1 <path to the Bonsai file> 99`, then the same with the Qwen file. It writes `runs/<name>/run.json`, `samples.csv` and `hexagon.html`.
3. `python scripts/record_pages.py` (needs Playwright and ffmpeg) opens each saved page for 50 seconds and logs page errors.

## Caveats
- One prompt, one seed, one try per model: a small sample, not a ranking. The Bonsai makers' own chart (Terminal-Bench 2.1 60.1 vs 70.8 for the full-size model, general average 82.1 vs 84.3) is theirs, not measured here.
- The earlier Qwen Q4_0 run used a different llama.cpp build and did not use min-p 0; it spilled into RAM, so part of Bonsai's 16x speed-up over it is "fits" against "does not fit". IQ4_XS is the fair comparison.
- Peak VRAM is the memory the model server used above the card's idle level.
- The first Bonsai attempt failed with a corrupted-file error because the download was still running; the numbers above come from the rerun on the complete file.
- Pages were judged by one look at a recording and the page-error log, not by an automated physics check.


