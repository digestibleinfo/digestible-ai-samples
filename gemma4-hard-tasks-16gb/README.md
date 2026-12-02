# Gemma 4 26B A4B vs Claude Haiku on four hard tasks (16 GB GPU): sample pack

Used in the Digestible AI video "Don't Cancel Claude Yet... I Tested Local AI on 16 GB" (part 2; part 1 with easier games: https://www.youtube.com/watch?v=gdPnwBv65lM). The model file and the Basalt program are not in this pack: [jesdga/Gemma-4-Basalt](https://huggingface.co/jesdga/Gemma-4-Basalt) (file `Gemma-4-26B-A4B-it-NVFP4-F8.basalt`) and [jesdga95/basalt](https://github.com/jesdga95/basalt) (release v0.6.0, Windows zip).

**Download:** [gemma4-hard-tasks-samples.zip](https://github.com/digestibleinfo/digestible-ai-samples/raw/main/gemma4-hard-tasks-16gb/gemma4-hard-tasks-samples.zip). The same files are in [files](files). No video files are included.

## What was tested
Four hard tasks, three tries each, on Gemma 4 26B A4B (Basalt v0.6.0) and on Claude Haiku 5.5 (Claude Code): a 3D maze with stalkers, fixing three bugs in a given page, a chess engine page checked with perft counts, and a tower defence built in four steps. 24 builds in total (12 per model). A build fails if it misses any hidden check. Prompts: `files/kit/prompts.json`, one system line: `files/kit/system.txt`, hidden checks: `files/kit/checks/`, the broken page and reference pages: `files/kit/games/`, `files/kit/refs/`. `files/kit/FROZEN.sha256` lists the hash of every kit file; the kit was frozen before the first scored call.

## Results (failed builds out of 12)
| Reading | Gemma | Haiku |
|---|---|---|
| B (headline): the 6 Haiku maze and chess replies that ran past my 24,000 token cap are judged by their complete final page | 10 of 12 | 0 of 12 |
| A (rule set before the run): those 6 replies count as truncated and failed | 10 of 12 | 6 of 12 |

Per task, Gemma vs Haiku failed (maze / bug fix / chess / tower defence): A 3 vs 3 / 1 vs 0 / 3 vs 3 / 3 vs 0; B 3 vs 0 / 1 vs 0 / 3 vs 0 / 3 vs 0. Full tables, per-check failures, tokens, times and costs: `files/results.md`. Acceptance plan: `files/criteria.md`.

## Where things are
- `files/runs/gemma/builds/` and `files/runs/haiku/builds/`: every returned page (`<task>_try<n>_<step>.html`) and its call record (`<task>_try<n>.json`).
- `files/runs/<model>/results/`: the per-build check results (one json per task and try).
- `files/runs/haiku_uncapped/`: the 6 Haiku maze and chess final pages and their check results, used for reading B. The originals in `runs/haiku` were not overwritten.
- `files/runs/gemma/`: `server.log`, `samples.csv` (GPU and RAM samples), `props.json`, `session.json`. `files/runs/haiku/haiku_ledger.json`: cost of every Haiku call.
- `files/scripts/`: the session script, the summary script that produces `results.md` counts, and the page-playing script. Screen recordings are not included.

## Setup
RTX 5060 Ti 16 GB (power limit 180 W), 72 GB RAM, Windows 11. Gemma: Basalt v0.6.0, context 49,152, reply cap 24,000 tokens, thinking off, temperature 1.0, top_p 0.95, top_k 64, no penalties, seeds 1001 to 1003 (the same seed did not give the same text), speculative drafting on. Haiku: `claude-haiku-5-5`, Claude Code, tools off, the same system line, reply cap 24,000 per turn, 0.50 dollars per call, no seed.

## Rerun on your own card
1. Download Basalt and the Gemma 4 pack (links above), start the server with a context of at least 49,152.
2. `python files/kit/run_local.py --base-url http://127.0.0.1:8083 --out <work>/runs/gemma --ctx 49152` (3 tries per task; `--only` picks tasks).
3. `python files/kit/run_haiku.py` (needs Claude Code logged in; read its header for arguments) for the Haiku side.
4. `python files/kit/run_checks.py` scores saved pages with the hidden checks (Playwright, Node). Verify the kit with `FROZEN.sha256` first. A smaller GPU needs a smaller context, which changes the long-page limit; say so if you compare.

## Reading B versus strict reading A
My rule before the run: a reply that hits the cap is truncated and fails. Haiku's thinking could not be switched off (details below), so on the 6 long tasks Claude Code kept going over 2 to 4 turns and wrote a complete page. Reading A counts them as failed (6 of 12 failed); reading B judges the complete final page, which passed every check (0 of 12). The video leads with B and states A. The gap on the other tasks does not depend on the reading.

## Caveats
- Thinking: Gemma ran with thinking off (0 reasoning characters in all 21 calls). For Haiku the off switches (`CLAUDE_CODE_DISABLE_THINKING`, `MAX_THINKING_TOKENS=0`) did not work: 283,708 thinking tokens over 21 calls, and each call also carried about 880 tokens of Claude Code scaffolding in its input. The two sides are not like for like.
- Time: Haiku's times are wall time over the network (1,783 s, 29.45 cents); Gemma's are the server's own time (682 s). They are not the same kind of number.
- Three tries each on one PC and one local model: not a ranking of the models. Other local models, quants or settings may do better or worse. Checks are my own, hidden from both models.
- Sampling and KV settings honoured by Basalt were not independently verified beyond the server log.
- Page code is exactly what each model returned. Local folder paths were removed from text files in this pack.
