# Raon-1 Mini on a 16 GB GPU vs Claude Haiku: sample pack

Used in the Digestible AI video "Raon-1 Mini on a 16 GB GPU: Can PUBG's Free AI Beat Claude Haiku?". The model file is not in this pack: [KRAFTON/Raon-1-mini-gguf](https://huggingface.co/KRAFTON/Raon-1-mini-gguf) (file `raon-1-mini-IQ4_XS.gguf`, 16.2 GB).

**Download:** [raon-1-mini-samples.zip](https://github.com/digestibleinfo/digestible-ai-samples/raw/main/raon-1-mini-16gb/raon-1-mini-samples.zip). The same files are in [files](files).

## What was tested
The fixed four-job ladder (`files/LADDER.md`, prompts in `files/prompts.json`, the broken page in `files/broken_hexagon.html`): a bouncing-balls hexagon (easy), Snake (medium), Tetris (hard) and fix-the-bug. Each ran once on the local model and once on Claude Haiku. Every page was played 50 s (60 s or more for games) and scored with a checklist.

## Setup
RTX 5060 Ti 16 GB. KRAFTON's llama.cpp fork (branch `raon-1-mini`, commit b5547cce7, built with MSVC and CUDA 13.0 for compute 12.0, about 13 minutes); mainline llama.cpp b12835 could not load the final file ("expected 736 tensors, got 731"). 24 of the model's 25 layers on the GPU (about 36 tokens per second), temperature 0.7 (the ladder's fixed value; the model card recommends 1.0), 16K context, q8_0 KV cache, thinking off. Haiku: Claude Haiku through Claude Code, lowest effort, no tools, cost cap 0.50 dollars per run.

## Results
| Job | Raon time | Raon score | Haiku time | Haiku cost | Haiku score | Winner |
|---|---|---|---|---|---|---|
| Hexagon | 38.2 s | 3 of 4 | 23.6 s | 0.40 cents | 4 of 4 | Haiku |
| Snake | 29.6 s | 1 of 5 | 12.9 s | 0.24 cents | 5 of 5 | Haiku |
| Tetris | 53.2 s | 4 of 5 (unplayable speed) | 26.3 s | 0.38 cents | 5 of 5 | Haiku |
| Fix the bug | 24.0 s | 3 of 3 | 8.9 s | 0.17 cents | 3 of 3 | Tie on score, Haiku faster |

Haiku total: 1.18 cents for all four. Raon: free. Details and what was watched: `files/results.md`. Saved pages and run logs: `files/runs` (`raon/<job>/page.html`, `haiku/<job>/page.html`). Played clips and the Tetris bot log: `files/clips`.

## Rerun
1. Build the KRAFTON fork with CUDA, download the model file, put both where `run_local.py` expects them (see `LADDER.md`).
2. `python run_local.py <llama folder> raon-1-mini-IQ4_XS.gguf 24 <work>/runs/raon hexagon snake tetris fixbug`
3. `python run_haiku.py <job> <work>/runs` for each job (needs Claude Code).
4. `scripts/record_ladder_pages.py` and `scripts/record_tetris_bot.py` (Playwright and ffmpeg) play the saved pages and log errors.

## Caveats
One try each, so a different run could differ. The Raon pages come from 24 layers on the GPU; with all 99 on a quiet card the same file ran 72 to 108 tokens per second, but 9 when the desktop held extra video memory, and the ladder was not rerun at that setting. Temperature 0.7 differs from the card's 1.0. Raon's Tetris line clear was checked by injecting a nearly full board, not by play. The scores use my own checklists per job.
