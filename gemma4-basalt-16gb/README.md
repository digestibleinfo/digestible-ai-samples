# Gemma 4 26B A4B on a 16 GB GPU vs Claude Haiku: sample pack

Used in the Digestible AI video "Google's Gemma 4 on a 16 GB GPU: 170 Tokens a Second, and Claude Haiku Lost". The model file and the Basalt program are not in this pack: [jesdga/Gemma-4-Basalt](https://huggingface.co/jesdga/Gemma-4-Basalt) (file `Gemma-4-26B-A4B-it-NVFP4-F8.basalt`, 18.43 GB) and [jesdga95/basalt](https://github.com/jesdga95/basalt) (release v0.6.0, Windows zip).

**Download:** [gemma4-basalt-samples.zip](https://github.com/digestibleinfo/digestible-ai-samples/raw/main/gemma4-basalt-16gb/gemma4-basalt-samples.zip). The same files are in [files](files).

## What was tested
The fixed four-job ladder (`files/LADDER.md`, prompts in `files/prompts.json`, the broken page in `files/broken_hexagon.html`): a bouncing-balls hexagon (easy), Snake (medium), Tetris (hard) and fix-the-bug. Each ran once on Gemma 4 through Basalt and once on Claude Haiku through Claude Code. Every page was played 50 to 60 s and scored with a checklist.

## Setup
RTX 5060 Ti 16 GB with the card power limit at 180 W, 72 GB RAM, Windows 11. Basalt v0.6.0 (official Windows build for RTX 50 series; other cards were not tested), started with `scripts/basalt_config.json` (context 16,384, VRAM reserve 700 MiB, expert cache auto). It needs Basalt's Python requirements and the CUDA 13 runtime DLLs on PATH. Request settings are the ladder's: temperature 0.7, top_p 0.8, top_k 20, presence penalty 1.5, seed 1, thinking off. Speculative drafting was on (spec=7). Haiku: lowest effort, no tools, cost cap 0.50 dollars per run.

## Results
| Test | Gemma time | Gemma score | Haiku time | Haiku cost | Haiku score |
|---|---|---|---|---|---|
| Hexagon | 11.5 s | 4 of 4 | 40.8 s | 0.57 cents | 4 of 4 |
| Snake | 8.8 s | 5 of 5 | 9.1 s | 0.15 cents | 5 of 5 |
| Tetris | 16.4 s | 5 of 5 | 28.4 s | 0.42 cents | 4 of 5 |
| Fix the bug | 6.7 s | 4 of 4 | 6.3 s | 0.14 cents | 4 of 4 |
| Total | 43.4 s | **18 of 18** | 84.6 s | 1.28 cents | **17 of 18** |

Gemma speed 166 to 191 tokens per second (mean about 177). Haiku's Tetris froze on its first full row. Details, checks and Gemma's own flaws: `files/results.md`. Saved pages and run logs: `files/runs/<gemma|haiku>/<test>/`. Played clips and probe logs: `files/clips` (the Haiku hexagon clip is left out: Haiku's reply started with a stray fake file-write line naming a folder on my PC, which shows faintly at the top edge of that recording; in the saved reply files that folder name is removed, nothing else was changed, and the page behaves the same). Terminal output as plain text: `files/logs`.

## Rerun
1. Download Basalt v0.6.0 and the pack, install Basalt's Python requirements and the CUDA 13 DLLs, and put the pack path into `scripts/basalt_config.json`.
2. `python scripts/run_local_basalt.py <basalt folder> scripts/basalt_config.json <CUDA bin folder> 8084 <work folder>/runs/gemma hexagon snake tetris fixbug`
3. `python scripts/run_haiku.py <test> <work folder>/runs` for each test (needs Claude Code).
4. `python scripts/play_pages.py <gemma|haiku> <tests>` and `python scripts/play_tetris_v2.py <gemma|haiku>` (Playwright and ffmpeg) play the saved pages and log errors. The scripts expect pages under `runs/<model>/<test>/page.html`.

## Caveats
Thinking and extra input (Haiku): Haiku thought before answering. Thinking tokens out of output tokens: hexagon 5,280 of 9,781, Snake 0 of 2,239, Tetris 2,209 of 7,575, fix the bug 142 of 1,338 (7,631 of 20,933 in total). Each Haiku call also carried 4,160 to 5,347 input tokens in total, including text that Claude Code added around my prompt (`run_haiku.py` passed no system prompt and no thinking setting). Gemma ran with thinking off. So Haiku's 84.6 s and its 1.28 cents include thinking, the two sides are not like for like, and the scores are not affected.

One try each, one PC, so a different run could differ and this is not a ranking of the two models. Haiku's time is wall time including Anthropic's servers and Claude Code; Gemma's is the server's own time, so they are not measured the same way. Speculative drafting was on for Gemma and Basalt has no q8_0 KV cache or batch setting, so the numbers do not compare one to one with the llama.cpp ladder videos, and there is no llama.cpp comparison of the same model. The Haiku hexagon and Snake-food checks were done by eye. Gemma has its own flaws (errors on space after Game Over, pieces spawn rotated, Next preview partly outside its box). Page code is unchanged from what each model returned, except that a local folder path was removed from Haiku's hexagon reply files. The scores use my own checklists.


