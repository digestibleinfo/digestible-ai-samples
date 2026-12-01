# The LLM test ladder (user, 2026-11-28)

Every video that benchmarks a local LLM (chat model, quant, small or compressed model) runs the same four tests,
local model vs Claude Haiku, one try each, with the frozen prompts in `prompts.json`. Never edit a prompt, the broken
page or the settings. Keeping them fixed is what lets one video's numbers sit next to another's. If a prompt has to
change, make a new file (`prompts_v2.json`) and say so on screen.

| Rung | Test | What it shows the viewer |
|---|---|---|
| Easy | `hexagon`: balls in a rotating hexagon | physics on a canvas; the classic test people know |
| Medium | `snake`: a full Snake game | game rules, keyboard input, game over, restart |
| Hard | `tetris`: a full Tetris game | collision, rotation, line clears; where small models and Haiku split apart |
| Fix | `fixbug`: repair `broken_hexagon.html` | reading someone else's code and fixing one bug, the job people use Haiku for |

The bug in `broken_hexagon.html` (do not show it before the reveal): the wall loop runs `i < 5`, so the sixth wall
has no collision and balls fall out when it turns to the bottom. A pass fixes it so all balls stay in for 50 s. A rewrite
from scratch that works also passes, but say it rewrote the page.

## Running
- Local: `python trial/llm_ladder/run_local.py <llama_dir> <model.gguf> <ngl> <work>/runs/<model> hexagon snake tetris fixbug`.
  The model loads once and all four tests run. It stops the server at the end; confirm with nvidia-smi.
- Haiku: `python trial/llm_ladder/run_haiku.py <test> <work>/runs`, once per test, recorded in the terminal with
  `TERMINAL_PROMPT=plain` (template: `trial/jobs/ternary-bonsai-27b-16gb-2026-11-28/scripts/record_terminal_haiku.py`).
  The cap is 0.50 dollars per test, and the four tests cost a few cents.
- Haiku's thinking tokens count in its output, and it runs on Anthropic's servers. Compare wall time and cost, never
  tokens per second against local tok/s.

## Playing and judging (every page, both models)
Record each page with headless Chrome for **at least 50 s** (60 s for games), and longer than the narration over it.
A clip shorter than its narration freezes on the last frame (the user caught this on the first Bonsai cut). Log page
errors. Never pass a page from the criteria alone; watch the recording.

- **hexagon**: opens with no error, the hexagon visibly rotates, balls fall, bounce and stay inside for 50 s.
- **snake**: a scripted player (the same key sequence for both models, plus a simple bot that steers toward the food)
  for 60 s. Pass checks: arrow keys steer, eating grows the snake and adds 1 to the score, food never on the snake,
  a wall or self hit shows "Game Over" with the score, space restarts.
- **tetris**: the same scripted key sequence for both models (moves, rotations next to a wall, hard drops that should
  fill a line) for 60 s, then keep dropping until game over. Pass checks: all seven pieces appear, the next piece shows,
  a piece cannot rotate or move into a wall or block, a full line clears and the score rises, "Game Over" appears.
- **fixbug**: run the fixed page for 50 s and count balls outside the hexagon (a canvas probe or by eye). Pass means
  zero balls out, no new error, and the page still rotates.

Score each test as checks passed out of total (for example "snake 4 of 5") and show it on screen. A test where the
page does not open at all scores 0.

## In the video
- Order: easy, medium, hard, then fix. Each rung shows the local run time, Haiku's time and cost, then both pages
  side by side or one after the other, then the score.
- Cold open from the most surprising rung (usually Tetris, where one breaks and the other does not).
- Results table: rows = the four tests, columns = local time, local score, Haiku time, Haiku cost, Haiku score.
- Sample pack: prompts.json, broken_hexagon.html, both models' pages, the run.json files and the play clips.
