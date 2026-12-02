# Acceptance criteria and plan (stage 3a), gemma4-hard-tasks-2026-12-01

Kit: kit\ (frozen, see kit\FROZEN.sha256). Titles: title_research.md overrides decisions.md Stage 2.

## Titles (conditional, from title_research.md)
- Default, any result: **Local AI vs Claude Make a 3D Game From Scratch (16 GB GPU)**. First description line names Gemma 4 26B and Claude Haiku 5.5 (Haiku is not all of Claude); fixed line from Stage 2 about "one local model tested" stays.
- Only if Gemma is clearly worse (gap of 4+ failed builds, behind on 3 of 4 tasks): **Don't Cancel Claude Yet... I Tested Local AI on 16 GB**
- Only if Gemma passes at least as many builds AND passed most of them: **I Didn't Expect This From Local AI on 16 GB**
- Thumbnail: top line "GEMMA 4 VS HAIKU", bottom line carries the measured result. Drawn after 3b.

## Counts
42 model calls: 18 single-step (3 tasks x 3 tries x 2 models) + 24 tower defence (4 steps x 3 tries x 2 models). 24 builds (12 per model). Build fails on any missed hidden check, crash, hang, truncated reply or no page. Tower defence = one build per try, all four steps, earlier checks rerun at each step.

## Order in the video: maze, bug fix, chess (short), tower defence. About 10 minutes
| Time | Part | What is on screen |
|---|---|---|
| 0:00-0:30 | Cold open | The most surprising TRUE recording, chosen after 3b. Opening is the 3D maze: both models' builds playing side by side, first person. Promise: who built a maze you can actually escape. Three openers written at 3d, strongest kept; conditional drafts: (a) one model's maze walks through walls while the other's finishes; (b) both escape, then the later tasks split them; (c) a page that was "fixed", then breaks at 30 s. No disclaimers before 0:45, no step list. |
| 0:30-1:30 | Setup | Gemma 4 26B on Basalt vs Haiku 5.5; four tasks, three tries each, checks written and frozen before any run, same code for both; what "build failed" means. Speak the disclosures below. |
| 1:30-3:30 | Maze | Each model's three builds at 1280x720: the checker walking the maze with the three stalkers chasing and the minimap beside it; the check list as it ticks; who escaped, who was caught. Says what the task asks (fixed map, controls, no fisheye, stalkers, minimap, "You escaped!"). |
| 3:30-5:30 | Bug fix | The 3-bug game (restart leak, skipped orb, wisps turning at 30 s), the symptoms as a player reports them, the late bug shown live in each build, checks passed. |
| 5:30-6:30 | Chess (short) | Board with the opponent replying; the perft table in plain words ("count every legal position, compare with published numbers"); results per position. |
| 6:30-9:00 | Tower defence | The four steps per try; the per-step table; where a later change breaks an earlier feature (the recorded moment). |
| 9:00-10:00 | Verdict | N, X, Y in failed builds, per-task winner, what it means for a 16 GB owner, one honest limit, the part 1 link after the first payoff. |

Shown playing per task: maze = check bot walking the build with stalkers and minimap visible, then a short free look; bug fix = 40 s of play per build incl. the 30 s mark; chess = a few opponent moves plus the perft numbers on screen; tower defence = the scripted defence run for each step. Every page also exists as a 1280x720 recording from run_checks.py.

## Vox cards (7, one at a time, never more than two in a row)
1 the four tasks and why each is hard; 2 hidden checks written before the run, same code for both; 3 what "perft" means in plain words (counting every legal position); 4 what counts as a failed build (24 builds); 5 how to read the results table; 6 the unremovable differences card (context, thinking, seed, wrapper); 7 verdict per audience.

## Rule for the narration (user, 2026-12-01)
Do NOT define basic AI terms (token, tokens per second, VRAM, RAM, open model, prompt). Still say what each task asks, how it was checked and what each result means. Spoken times as words; no paths, no drive letters.

## Disclosures (on screen AND spoken)
- Thinking: Gemma runs with thinking off through the chat template switch; Haiku through Claude Code with the CLI's disable-thinking switches. If the recorded thinking tokens for Haiku are above 0, say how many.
- Context: Gemma 49,152 (fallback below); the same input limit of 25,000 estimated tokens applies to both; Haiku's is far larger. Cannot be equalised.
- Seeds: Gemma fixed per try (1001-1003); Haiku has none, so its tries are not repeatable.
- Sampling: Gemma uses its model file's own defaults (temperature 1.0, top_p 0.95, top_k 64, no penalties); Haiku's cannot be set.
- Haiku goes through Claude Code with the system prompt replaced by the same one line Gemma gets; sampling settings differ (Gemma 0.7 / top-p 0.8; Haiku's are not settable).
- Basalt used speculative drafting in part 1: speed only.

## Acceptance criteria (tick with timestamp in 3d)
1. [ ] Same four frozen prompts and checks for both models; FROZEN.sha256 verified unchanged before 3b and after.
2. [ ] 42 calls recorded, one json per build; voids listed with reasons.
3. [ ] Every page recorded at 1280x720; every check result shown per task.
4. [ ] N, X, Y counted as failed builds; title picked by the rule above.
5. [ ] Disclosures spoken and on screen.
6. [ ] Opening under 30 s from the most surprising true result.
7. [ ] Sample pack: kit, prompts, checks, refs not included in prompts, builds, results, README, link in description.

## Time estimates
- Gemma generation: about 6,000 output tokens per call at 166-191 per second (part 1) = about 35-45 s plus prompt reading; 21 calls = about 16-20 minutes typical, up to about 55 minutes if replies run to the 24,000 cap. Boot 1-2 minutes. Run only one GPU job at a time.
- Haiku: 21 calls about 8-12 minutes, a few cents expected, hard cap 2 dollars.
- Checks (CPU, Chromium, no GPU): about 12 minutes per model.

## Context and cap
Reply cap 24,000 for both. Longest input: tower defence step 3 = model's own file plus about 700 characters. Reference file is about 2,300 tokens; a richer model-written file may be 4,000-8,000, so input up to about 10,000 (about 16,000 with margin). Need input + 24,000: propose **--max-context 49,152**. Fallbacks, decided before any run and the same for both: 40,960; if Basalt cannot hold that on 16 GB (boot fails or speed under 100 per second), 32,768 AND cap lowered to 16,000 for BOTH (Haiku env CLAUDE_CODE_MAX_OUTPUT_TOKENS). The pre-flight in run_local.py refuses to send when input + cap exceeds the context.

## Kit v2 (re-freeze after review)
- Maze now has 3 stalkers (start cells (1,7), (7,7), (1,1); still for 20 s, then 1.2 cells/s on a shortest path; contact below 0.5 cells = "Caught!"), billboards hidden behind walls, a second-canvas minimap, step(n) and two test hooks. Route is winnable at every allowed speed: closest stalker 21 cells behind for the slowest allowed player, 33 for the reference, 47 for the fastest.
- Checks per task now: bug fix 17, chess 16, maze 20, tower defence 11/14/15/17 per step.
- False-fail test: 33 alternative correct references, 33 of 33 pass every check. Self-test 111 of 111 cases; runner self-test 36 of 36. Old hashes: kit\FROZEN_v1.sha256.
- Time estimate: Gemma replies are longer (maze and bug fix pages): about 7,000-9,000 output tokens per call on average, 21 calls = about 20-28 minutes at 166-191 per second plus reading time; up to about 55 minutes if replies hit the 24,000 cap. Call count (42), builds (24) and context (49,152) unchanged. Checks about 15 minutes per model on the CPU.
