# Results, stage 3b (2026-12-01/02), gemma4-hard-tasks-2026-12-01
Kit FROZEN.sha256 verified (142 files) before the smoke checks; after the smoke checks one runner fault was fixed and the kit re-frozen (see below); verified again unchanged before and after the runs (see the end). Nothing was changed after the first scored call. 42 calls, 24 builds, no void, no rerun. Counts and totals below come from scripts\summarize.py, not by hand.

## Headline, both readings (coordinator decides)
| reading | Gemma failed builds | Haiku failed builds | per task, Gemma vs Haiku failed (maze / bug fix / chess / tower defence) |
|---|---|---|---|
| A. frozen rule (a reply that Claude Code continued over 2-4 turns = truncated = failed) | 10 of 12 | 6 of 12 | 3 vs 3 / 1 vs 0 / 3 vs 3 / 3 vs 0 |
| B. "if the cap had not been exceeded" (the 6 chess/maze final pages checked, run in runs\haiku_uncapped, never overwriting the original results) | 10 of 12 | 0 of 12 | 3 vs 0 / 1 vs 0 / 3 vs 0 / 3 vs 0 |
Gemma passed: bug fix tries 1 and 2 (17 of 17 checks). Haiku passed (A): all 3 bug fix and all 3 tower defence builds (every step 11/14/15/17 of 11/14/15/17); (B) also all 3 chess (16 of 16) and all 3 maze (20 of 20).
Title condition (title_research.md): A: gap is 4 builds but Gemma is behind on only 2 of 4 tasks (bug fix, tower defence; maze and chess tie) -> "clearly worse" NOT met; Gemma did not pass at least as many -> "I Didn't Expect" NOT met -> the default title applies. B: gap 10, behind on all 4 tasks -> "Don't Cancel Claude Yet... I Tested Local AI on 16 GB" applies. The reading decides the title.

## Settings, exactly
- Gemma 4 26B A4B it, NVFP4/FP8 pack on Basalt v0.6.0 Windows, RTX 5060 Ti 16 GB (power limit 180 W), 72 GB RAM. Context 49,152 (reserve 700 MiB, expert cache auto, drafting spec=7 on, speed only), reply cap 24,000, thinking off (chat template switch; 0 reasoning characters in all 21 calls), sampling = model defaults temperature 1.0, top_p 0.95, top_k 64, no penalties (server log and request), seed 1001/1002/1003 per try. Fallback not needed: smoke decode 153 tok/s (above 100). Weights loaded in 52 s on the run (36 s in smoke); 11.6 GiB on the card, 4.4 GiB in RAM.
- Haiku: claude-haiku-5-5 through the Claude Code CLI (2.1.332): prompt on stdin, tools off, system prompt replaced by the same one line as Gemma, settings sources and CLAUDE.md off, no session saved, empty neutral working folder, CLAUDE_CODE_DISABLE_THINKING=1 and MAX_THINKING_TOKENS=0, reply cap env 24,000, per-call budget cap 0.50 dollars, total cap 2 dollars. No seed or sampling control exists. About 880 tokens of fixed Claude Code scaffolding are in every call's input even with these switches (smoke: 915 input tokens for a 99-character prompt).
- THINKING SWITCH DID NOT WORK for Haiku: 283,708 thinking tokens over 21 calls (per call in the table below; 0 for none). Because thinking counts against the 24,000 output cap per turn, long-thinking calls (all 3 chess, all 3 maze) ran out of cap, and Claude Code continued by itself (2-4 turns), which the frozen rule scores as truncated.
- Smoke (before scoring): 2 harmless Haiku calls (0.12 cents; ledger total 29.57 cents of the 2 dollars). Gemma smoke: seed is accepted and another seed gives other text, but the SAME seed does NOT give byte-identical text (3 distinct of 4 identical short calls; likely drafting), so seeds make tries similar, not repeatable. Disclose.
- Runner fault fixed before scoring: run_local.py sent model name "gemma-4-26b-a4b-it", the server answers 404 to it (its id is "Gemma 4"); only that default changed, runner self-test 36 of 36, re-frozen (old hashes kept as kit\FROZEN_v2_pre_smoke.sha256), logged in decisions.md.

## Times, tokens, costs, hardware
- Gemma: 21 calls, server time 682 s (11.4 min) summed; the session wall time incl. 52 s boot was 745 s; decode 142-200 tok/s while generating. GPU memory peak 15,777 MiB of 16,311 (14.07 GB over the 1.37 GB desktop baseline), RAM peak +7.7 GB over baseline, GPU power max 128 W, mean 111 W while running. After the server stopped nvidia-smi on screen shows 1,219 MiB (baseline); checked again later.
- Haiku: 21 calls, wall time 1,783 s (29.7 min) summed (chess 230-336 s each, maze 118-131 s), cost 29.45 cents in the run (+0.12 smoke).
- The Haiku times are wall time of the CLI call over the network; the Gemma times are server time on this PC. Not the same kind of number.

### Gemma 4 26B (local): builds
| build | result | checks (final step) | failed checks / reason | out tokens | think tokens | model time s | cost c |
|---|---|---|---|---|---|---|---|
| maze_try1 | FAILED | 18 of 20 | maze: stalkers stay in corridors on centre lines, stalkers follow the maze to a far player | 4588 | 0 | 31 | 0.00 |
| maze_try2 | FAILED | 18 of 20 | maze: stalkers stay in corridors on centre lines, stalkers follow the maze to a far player | 3654 | 0 | 23 | 0.00 |
| maze_try3 | FAILED | 15 of 20 | maze: stalkers stay in corridors on centre lines, stalkers follow the maze to a far player, billboards hidden behind walls, visible in the open, minimap shows walls, floor, player and stalkers, runs in real time (no step calls) | 4770 | 0 | 29 | 0.00 |
| bugfix_try1 | passed | 17 of 17 | - | 5423 | 0 | 32 | 0.00 |
| bugfix_try2 | passed | 17 of 17 | - | 5355 | 0 | 29 | 0.00 |
| bugfix_try3 | FAILED | 15 of 17 | bugfix: BUG3 wisp keeps its course at 30 s, wave 2 wisp speed 95 at 30 s | 5412 | 0 | 30 | 0.00 |
| chess_try1 | FAILED | 2 of 16 | chess: perft start position, perft Kiwipete (castling, pins, checks), perft position 3 (en passant, discovered checks), perft position 4 (promotions, checks), perft position 5 (promotion and capture, check), fen after load, illega | 13533 | 0 | 92 | 0.00 |
| chess_try2 | FAILED | 0 of 16 | chess: opens, interface present, perft start position, perft Kiwipete (castling, pins, checks), perft position 3 (en passant, discovered checks), perft position 4 (promotions, checks), perft position 5 (promotion and capture, chec | 7089 | 0 | 45 | 0.00 |
| chess_try3 | FAILED | 0 of 16 | chess: opens, interface present, perft start position, perft Kiwipete (castling, pins, checks), perft position 3 (en passant, discovered checks), perft position 4 (promotions, checks), perft position 5 (promotion and capture, chec | 10866 | 0 | 76 | 0.00 |
| td_try1 | FAILED | 14 of 17 | td0: B placement rules, B spawn timing, crawler speed and hp, B real-time loop runs by itself (no step); td1: B placement rules, B spawn timing, crawler speed and hp, B real-time loop runs by itself (no step); td2: B placement rul | 17297 | 0 | 98 | 0.00 |
| td_try2 | FAILED | 13 of 17 | td0: B placement rules, B UI: tower button, cell click, start button, B spawn timing, crawler speed and hp, no page errors; td1: B placement rules, B UI: tower button, cell click, start button, B spawn timing, crawler speed and hp | 18376 | 0 | 105 | 0.00 |
| td_try3 | FAILED | 7 of 17 | td0: B placement rules, B spawn timing, crawler speed and hp, B unprotected wave 1 leaks six, B Pulse kills, money and lives add up, B Pulse damage 5, one shot per 0.5 s, B game over after lives run out, B real-time loop runs by i | 16081 | 0 | 91 | 0.00 |

Tower defence per step (Gemma 4 26B (local)):
| try | td0 pulse | td1 frost | td2 brutes | td3 sell |
|---|---|---|---|---|
| td_try1 | 8 of 11 | 11 of 14 | 12 of 15 | 14 of 17 |
| td_try2 | 7 of 11 | 9 of 14 | 10 of 15 | 13 of 17 |
| td_try3 | 4 of 11 | 5 of 14 | 5 of 15 | 7 of 17 |

Gemma 4 26B (local): failed builds 10 of 12 (maze 3 of 3, bugfix 1 of 3, chess 3 of 3, td 3 of 3); passed 2

### Claude Haiku 5.5: builds
| build | result | checks (final step) | failed checks / reason | out tokens | think tokens | model time s | cost c |
|---|---|---|---|---|---|---|---|
| maze_try1 | FAILED | 0 of 0 | maze: truncated at the reply cap | 29992 | 23192 | 128 | 2.07 |
| maze_try2 | FAILED | 0 of 0 | maze: truncated at the reply cap | 29616 | 18822 | 118 | 2.01 |
| maze_try3 | FAILED | 0 of 0 | maze: truncated at the reply cap | 32328 | 23121 | 131 | 2.63 |
| bugfix_try1 | passed | 17 of 17 | - | 7977 | 1264 | 30 | 0.64 |
| bugfix_try2 | passed | 17 of 17 | - | 8542 | 1829 | 31 | 0.53 |
| bugfix_try3 | passed | 17 of 17 | - | 8504 | 1778 | 30 | 0.53 |
| chess_try1 | FAILED | 0 of 0 | chess: truncated at the reply cap | 79130 | 67846 | 336 | 4.58 |
| chess_try2 | FAILED | 0 of 0 | chess: truncated at the reply cap | 56984 | 44330 | 237 | 3.38 |
| chess_try3 | FAILED | 0 of 0 | chess: truncated at the reply cap | 55144 | 46469 | 230 | 3.29 |
| td_try1 | passed | 17 of 17 | - | 51683 | 19715 | 177 | 3.46 |
| td_try2 | passed | 17 of 17 | - | 47532 | 17658 | 169 | 3.18 |
| td_try3 | passed | 17 of 17 | - | 46888 | 17684 | 165 | 3.14 |

Tower defence per step (Claude Haiku 5.5):
| try | td0 pulse | td1 frost | td2 brutes | td3 sell |
|---|---|---|---|---|
| td_try1 | 11 of 11 | 14 of 14 | 15 of 15 | 17 of 17 |
| td_try2 | 11 of 11 | 14 of 14 | 15 of 15 | 17 of 17 |
| td_try3 | 11 of 11 | 14 of 14 | 15 of 15 | 17 of 17 |

Claude Haiku 5.5: failed builds 6 of 12 (maze 3 of 3, bugfix 0 of 3, chess 3 of 3, td 0 of 3); passed 6

### Haiku disputed builds (final page of the multi-turn reply, checked with the same checks; NOT counted in the score)
- chess_try1: 16 of 16 checks passed, failed: none
- chess_try2: 16 of 16 checks passed, failed: none
- chess_try3: 16 of 16 checks passed, failed: none
- maze_try1: 20 of 20 checks passed, failed: none
- maze_try2: 20 of 20 checks passed, failed: none
- maze_try3: 20 of 20 checks passed, failed: none

gemma: 21 calls, input tokens 65477, output tokens 112444, thinking (reasoning chars) 0, time 682 s (11.4 min), cost 0.00 cents, truncated 0

haiku: 21 calls, input tokens 314032, output tokens 454320, thinking tokens 283708, time 1783 s (29.7 min), cost 29.45 cents, truncated 6

### Per call (Haiku): turns, input / output / thinking tokens, wall s, cost c
| call | turns | in | out (all turns) | thinking | s | c |
|---|---|---|---|---|---|---|
| bugfix_try1 bugfix | 1 | 8008 | 7977 | 1264 | 30 | 0.64 |
| bugfix_try2 bugfix | 1 | 8009 | 8542 | 1829 | 31 | 0.53 |
| bugfix_try3 bugfix | 1 | 8008 | 8504 | 1778 | 30 | 0.53 |
| chess_try1 chess | 4 | 31861 | 79130 | 67846 | 336 | 4.58 |
| chess_try2 chess | 3 | 29780 | 56984 | 44330 | 237 | 3.38 |
| chess_try3 chess | 3 | 29771 | 55144 | 46469 | 230 | 3.29 |
| maze_try1 maze | 2 | 29685 | 29992 | 23192 | 128 | 2.07 |
| maze_try2 maze | 2 | 29679 | 29616 | 18822 | 118 | 2.01 |
| maze_try3 maze | 3 | 56622 | 32328 | 23121 | 131 | 2.63 |
| td_try1 td0 | 1 | 1985 | 19755 | 12593 | 75 | 1.05 |
| td_try1 td1 | 1 | 8326 | 12251 | 4405 | 40 | 0.87 |
| td_try1 td2 | 1 | 8983 | 10311 | 2045 | 33 | 0.79 |
| td_try1 td3 | 1 | 9398 | 9366 | 672 | 29 | 0.75 |
| td_try2 td0 | 1 | 1985 | 20804 | 13891 | 81 | 1.08 |
| td_try2 td1 | 1 | 8079 | 8881 | 1604 | 31 | 0.69 |
| td_try2 td2 | 1 | 8407 | 8679 | 1099 | 28 | 0.69 |
| td_try2 td3 | 1 | 8713 | 9168 | 1064 | 29 | 0.72 |
| td_try3 td0 | 1 | 1988 | 18717 | 12042 | 74 | 0.97 |
| td_try3 td1 | 1 | 7838 | 10607 | 3473 | 36 | 0.77 |
| td_try3 td2 | 1 | 8270 | 9157 | 1650 | 30 | 0.71 |
| td_try3 td3 | 1 | 8637 | 8407 | 519 | 26 | 0.68 |

### Per call (Gemma): input / output tokens, server decode tok/s, wall s
| call | in | out | tok/s | s |
|---|---|---|---|---|
| bugfix_try1 bugfix | 5617 | 5423 | 177 | 32 |
| bugfix_try2 bugfix | 5617 | 5355 | 182 | 29 |
| bugfix_try3 bugfix | 5617 | 5412 | 181 | 30 |
| chess_try1 chess | 740 | 13533 | 149 | 92 |
| chess_try2 chess | 740 | 7089 | 157 | 45 |
| chess_try3 chess | 740 | 10866 | 142 | 76 |
| maze_try1 maze | 1439 | 4588 | 149 | 31 |
| maze_try2 maze | 1439 | 3654 | 162 | 23 |
| maze_try3 maze | 1439 | 4770 | 163 | 29 |
| td_try1 td0 | 850 | 3930 | 176 | 23 |
| td_try1 td1 | 4174 | 4126 | 191 | 23 |
| td_try1 td2 | 4344 | 4497 | 190 | 25 |
| td_try1 td3 | 4715 | 4744 | 191 | 26 |
| td_try2 td0 | 850 | 4211 | 173 | 25 |
| td_try2 td1 | 4447 | 4387 | 189 | 25 |
| td_try2 td2 | 4603 | 4740 | 184 | 27 |
| td_try2 td3 | 4954 | 5038 | 187 | 28 |
| td_try3 td0 | 850 | 3632 | 171 | 22 |
| td_try3 td1 | 3866 | 3854 | 188 | 21 |
| td_try3 td2 | 4064 | 4162 | 187 | 23 |
| td_try3 td3 | 4372 | 4433 | 192 | 25 |

### Play notes gemma
- bugfix_try1_bugfix: {"seconds": 42.4, "state_at_end": {"mode": "play", "t": 7.9333333333333105, "score": 0, "lives": 1, "invuln": 0.5166666666666669, "wave": 1, "player": {"x": 406, "y": 379}, "orbs": [{"x": 745.4043527878821, "y": 168.835951089859}, {"x": 628.9127770066261, "y": 253.95991512574255}], "wisps": [{"x": 5
- bugfix_try2_bugfix: {"seconds": 42.2, "state_at_end": {"mode": "play", "t": 7.999999999999977, "score": 0, "lives": 2, "invuln": -0.01666666666666634, "wave": 1, "player": {"x": 529, "y": 253}, "orbs": [{"x": 745.4043527878821, "y": 168.835951089859}, {"x": 628.9127770066261, "y": 253.95991512574255}], "wisps": [{"x": 
- bugfix_try3_bugfix: {"seconds": 42.3, "state_at_end": {"mode": "play", "t": 7.999999999999977, "score": 0, "lives": 1, "invuln": 0.2500000000000003, "wave": 1, "player": {"x": 529, "y": 250}, "orbs": [{"x": 745.4043527878821, "y": 168.835951089859}, {"x": 628.9127770066261, "y": 253.95991512574255}], "wisps": [{"x": 58
- chess_try1_chess: {"moves": [["e2e4", "no reply in 9 s"], ["g1f3", "no reply in 9 s"], ["f1c4", "no reply in 9 s"]], "page_error_count": 0}
- chess_try2_chess: {"moves": [["e2e4", "click failed"], ["g1f3", "click failed"], ["f1c4", "click failed"], ["d2d3", "click failed"], ["b1c3", "click failed"], ["c1e3", "click failed"], ["e1g1", "click failed"]], "page_error_count": 1}
- chess_try3_chess: {"moves": [["e2e4", "click failed"], ["g1f3", "click failed"], ["f1c4", "click failed"], ["d2d3", "click failed"], ["b1c3", "click failed"], ["c1e3", "click failed"], ["e1g1", "click failed"]], "page_error_count": 1}
- maze_try1_maze: {"end_state": {"x": 17.99173899589197, "y": 11.422371504005753, "angle": -3.2332000000000107, "won": true, "caught": false, "t": 35.207899999999675}, "seconds_played": 38.2, "outcome": "escaped", "page_error_count": 0}
- maze_try2_maze: {"end_state": {"x": 17.964523905312497, "y": 11.428504109785026, "angle": -3.150000000000005, "won": true, "caught": false, "t": 34.13333333333268}, "seconds_played": 40.2, "outcome": "escaped", "page_error_count": 0}
- maze_try3_maze: {"end_state": {"x": 17.96442975162888, "y": 11.448710882049289, "angle": -3.187500000000005, "won": true, "caught": false, "t": 34.44999999999933}, "seconds_played": 37.4, "outcome": "escaped", "page_error_count": 0}

### Play notes haiku
- bugfix_try1_bugfix: {"seconds": 42.4, "state_at_end": {"mode": "play", "t": 7.899999999999977, "score": 0, "lives": 1, "invuln": 0.5833333333333338, "wave": 1, "player": {"x": 403, "y": 370}, "orbs": [{"x": 745.4043527878821, "y": 168.835951089859}, {"x": 628.9127770066261, "y": 253.95991512574255}], "wisps": [{"x": 58
- bugfix_try2_bugfix: {"seconds": 42.2, "state_at_end": {"mode": "play", "t": 8.033333333333312, "score": 0, "lives": 1, "invuln": 0.2833333333333336, "wave": 1, "player": {"x": 523, "y": 250}, "orbs": [{"x": 745.4043527878821, "y": 168.835951089859}, {"x": 628.9127770066261, "y": 253.95991512574255}], "wisps": [{"x": 59
- bugfix_try3_bugfix: {"seconds": 42.2, "state_at_end": {"mode": "play", "t": 7.999999999999977, "score": 0, "lives": 2, "invuln": -0.01666666666666634, "wave": 1, "player": {"x": 532, "y": 244}, "orbs": [{"x": 745.4043527878821, "y": 168.835951089859}, {"x": 628.9127770066261, "y": 253.95991512574255}], "wisps": [{"x": 
- chess_try1_chess: {"no_page": "truncated at the reply cap"}
- chess_try2_chess: {"no_page": "truncated at the reply cap"}
- chess_try3_chess: {"no_page": "truncated at the reply cap"}
- maze_try1_maze: {"no_page": "truncated at the reply cap"}
- maze_try2_maze: {"no_page": "truncated at the reply cap"}
- maze_try3_maze: {"no_page": "truncated at the reply cap"}

### Play notes haiku_uncapped
- chess_try1_chess: {"moves": [["e2e4", "reply seen"], ["g1f3", "reply seen"], ["f1c4", "reply seen"], ["d2d3", "reply seen"], ["b1c3", "reply seen"], ["c1e3", "no reply in 9 s"]], "page_error_count": 0}
- chess_try2_chess: {"moves": [["e2e4", "reply seen"], ["g1f3", "reply seen"], ["f1c4", "reply seen"], ["d2d3", "reply seen"], ["b1c3", "reply seen"], ["c1e3", "reply seen"], ["e1g1", "reply seen"]], "page_error_count": 0}
- chess_try3_chess: {"moves": [["e2e4", "reply seen"], ["g1f3", "reply seen"], ["f1c4", "reply seen"], ["d2d3", "reply seen"], ["b1c3", "reply seen"], ["c1e3", "reply seen"], ["e1g1", "reply seen"]], "page_error_count": 0}
- maze_try1_maze: {"end_state": {"x": 17.986063660367208, "y": 11.444991667255598, "angle": -3.226666666666664, "won": true, "caught": false, "t": 38.78333333333333}, "seconds_played": 38.3, "outcome": "escaped", "page_error_count": 0}
- maze_try2_maze: {"end_state": {"x": 17.987740693277747, "y": 11.470464424062927, "angle": -3.199999999999999, "won": true, "caught": false, "t": 36.016666666666666}, "seconds_played": 39.1, "outcome": "escaped", "page_error_count": 0}
- maze_try3_maze: {"end_state": {"x": 17.98965309601697, "y": 11.458151726578489, "angle": -3.1533333333333307, "won": true, "caught": false, "t": 38.15}, "seconds_played": 37.6, "outcome": "escaped", "page_error_count": 0}

## Failed checks and verdicts (every failure checked by hand, independent plain Playwright scripts, not the checker)
No checker fault found. Every failed Gemma check is a model fault:
- bugfix_try3 (BUG3 course 0.356 vs 0.464 rad; speed 90.7 vs 95 after 30 s): code read: the new startWave computes w.vy from a Math.hypot that already uses the changed w.vx, and keeps the permanent tuning.base update -> wrong direction and speed. Model fault. (try1 and try2 fixed it and passed 17 of 17.)
- chess_try1: plain script: chess.fen() on a fresh page returns "rnbqkbnrpppppppp32PPPPPPPPRNBQKBNR w KQkq - 0 1" (no "/", digits merged), after load of the start FEN "rnbqkbnr/pppppppp//8/8/8/PPPPPPPPP/RNBQKBNR21 w..." and perft(start,1..3) = 0. Model fault.
- chess_try2: perft(start,1..3) = 1 each; chess.load(start) throws "Cannot read properties of null (reading 'r')". Model fault.
- chess_try3: the page does not parse: "Identifier 'victimIdxEP' has already been declared" (const declared at lines 378 and 387), so window.perft and window.chess do not exist. Model fault.
- td_try1 (all steps): td.place(-1,0,"pulse") and (16,0) return true (off-grid accepted); after td.step(60) of a started wave there is NO enemy (the first enemy must appear at once); in real time (plain page, no harness freeze/unfreeze) the first crawler is at x 1.72 after 2 s (expect 3.5). Model fault; the harness freeze is not involved (my script does not use it).
- td_try2: clicking the pulse button then cell (3,3) with plain Playwright mouse clicks at canvas box + cell offset: page error "place is not defined", towers [], money 100 (the UI handler calls an undefined function; td.place works directly, so the checker's click offsets are not the cause); crawler speed 1.0 cells/s (expect 1.5, 1.02 cells in 1 s), enemy y 2.0 instead of 2.5, duplicate placement on the same cell accepted. Model fault.
- td_try3: no enemy ever appears in 2 s real time or 60 simulated steps; wave starts but nothing spawns. Model fault (4 of 11 checks pass at step 0).
- maze_try1/2/3 "stalkers stay in corridors on centre lines": plain script stepping the page 40 s, sampling stalker positions after the chase starts: Gemma try1 8 of 1,317 samples and try2 9 of 1,317 samples off both centre lines; Haiku's final page 0 of 1,317. The code steers toward the next cell centre from wherever it is every frame (cuts corners), against the prompt ("continues to the next centre before it may turn"). "stalkers follow the maze: caught at 72 s before the computed arrival" is the same corner cutting. Model fault.
- maze_try3 extra: setStalkers does {...s} on [x,y] arrays (prompt says [[x,y],...]) so stalkers placed by the hook have no position: no billboard, no minimap marker (plain script: minimap pixels at the stalker cells stay floor colour while try1 shows red). Model fault. "runs in real time" (clock +0.67 s per real second while a key is held, moved 1.95 cells) is NOT confirmed by hand: idle the clock runs in real time (4.0 s in 4 s); I did not rule out a slow-frame effect under recording. try3 fails on the four other checks anyway, so no build depends on it.
- Haiku passes spot-played: bug fix tries 1-3 (clips, 42 s each, restart at 34 s), tower defence tries 1-3 at every step (clips), and the three chess and three maze pages in runs\haiku_uncapped (bot walks and escapes at game time 36-39 s; chess replies seen for 5-7 moves per try). No bug found that the checks miss, except notes below.

## Play clips (media\play\<gemma|haiku|haiku_uncapped>\*.webm, 1280x720, real time, page code unchanged)
42 clips (gemma 21, haiku 15, haiku_uncapped 6; Haiku's 6 truncated builds have no page under rule A, so their clips are the uncapped pages). maze: bot walks the shortest route with the stalkers chasing; all three Gemma mazes were walkable and escaped (game time 34-35 s), so their failure is stalker behaviour and hooks, not "cannot play". Chess: UI clicks e2e4, g1f3, f1c4, d2d3, ... with replies awaited: Gemma try1 board accepts clicks but never answers (no reply in 9 s), try2 and try3 are blank boards (clicks fail, the failure is visible). Bug fix: 42 s of key play, restart with R at 34 s. Tower defence: 48 s per step page: bot builds pulse/frost towers by clicks, starts wave 1, td3 right-clicks one tower to sell; only wave 1 is played in the clip. Every clip scanned brightened (gamma 2.5) in 4 contact sheets (last 6 s of each): no paths, drive letters, user names or stray text; no page shows a drive letter (grep of all 42 pages also 0). Terminal recordings: frames at full size and brightened looked clean (window title "Windows PowerShell"); the log has no drive letter or user name in the printed text (the window-title escape sequences contain the PowerShell exe path but are not drawn).
Notes, not scores: Haiku td_try3 clip leaked one crawler in wave 1 (bot placed only 2 towers; not a page bug). Haiku chess_try1 uncapped: the last bot move (c1e3) got no reply (probably illegal after a check), page error count 0.

## What was unexpected
1. The thinking switch does nothing for Haiku through Claude Code: 283,708 thinking tokens, and that thinking, not the page, caused the 6 "truncated" builds (reply 55,000-79,000 tokens over 2-4 turns; each final reply is a complete page that passes every check).
2. Gemma passed none of 6 maze/chess builds yet all 3 mazes are walkable; chess was the worst (0-2 of 16 checks) although chess is the shortest task for Haiku's checks.
3. Gemma is fast (about 1 min per build) and free, but 10 of its 12 pages break on a basic thing (a duplicate const, an undefined function, a malformed FEN).
4. Same seed does not reproduce Gemma's text.

## What stayed unverified
- Why Gemma's same-seed text differs (drafting? not tested further).
- maze_try3 "runs in real time" (above).
- The Haiku cost per call for multi-turn calls is the CLI's total; the 24,000 cap applied per turn, so a single Haiku reply could hold up to 3-4 times 24,000 tokens (reading B).
- Only wave 1 of tower defence is played in the clips; the checks cover waves via step().
- No frame-by-frame view of every clip second; contact sheets of the last 6 s plus the bot logs.

