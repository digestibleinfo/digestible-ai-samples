"""Writes prompts.json (the four frozen tasks, tower defence with its three change requests) and system.txt.
Placeholders: {FILE} = the page the model must work on (the buggy game for bugfix; the model's own previous file for the
tower defence changes). The same text goes to both models."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
MAP = (HERE / "games" / "maze_map.txt").read_text(encoding="utf-8").strip()

SYSTEM = "You write complete single-file web pages. Reply with the complete file only."

BUGFIX = """Below is a complete single-file browser game called Lantern Run. Players have reported three bugs:
1. After playing past the 30 second mark and then restarting with R, the wisps in the new game are faster from the very start than they were in the first game.
2. When two orbs touch the player at the same moment, only one of them is collected on that frame; the other one is only collected a moment later.
3. Around the 30 second mark every wisp suddenly changes the direction it is travelling in (it turns onto a different course), instead of only getting faster.
Find and fix the cause of every reported problem. Everything else must stay exactly as it is now: the player moves at 180 pixels per second with the arrow keys or WASD, and moving diagonally is not faster than moving straight; an orb is worth 10 points and a new orb appears when one is collected; the player has 3 lives, and a wisp touching the player costs one life followed by 1.5 seconds of protection; wisps get faster when wave 2 starts at 30 seconds; R restarts the game and a restarted game starts like the very first one (score, lives, clock, wave, orbs and wisps); and the window.game test interface described in the comment at the top of the file keeps working exactly as described there.
Output only the complete fixed HTML file, as one file, nothing else.

{FILE}"""

CHESS = """Write a complete chess game as a single HTML file with inline CSS and JavaScript. No external files and no libraries.

Game:
1. The human plays White against a built-in computer opponent that plays Black. Black answers each White move by itself within a few seconds, always with a legal move. How strong the opponent is does not matter.
2. Full legal chess rules: the movement of every piece, check, checkmate, stalemate, castling on both sides (not out of check, not through an attacked square, not into check, and only while that king and that rook have not moved), en passant, and pawn promotion to queen, rook, bishop or knight (the human chooses). A move that leaves your own king in check is illegal. The game is also a draw when only kings remain, or when the only pieces besides the kings are a single knight or a single bishop, and when the halfmove clock reaches 100.
3. Board: 8 x 8 squares, White at the bottom. Every square is an element with the attribute data-square set to its name, for example data-square="e4" (file letter then rank number). Pieces are shown inside their square as Unicode chess symbols (or images or SVG). The human clicks a piece and then its destination square to move. When the game ends, the page shows the word "Checkmate" (checkmate) or "Stalemate" (stalemate). When a pawn reaches the last rank, show four buttons, one per piece, with the attributes data-promo="q", data-promo="r", data-promo="b" and data-promo="n"; clicking one completes the move. These buttons are visible only while a choice is pending.

Test interface (exact names):
- window.perft(fen, depth) returns a number: how many leaf positions the legal-move tree has when searched depth plies deep from the position given by fen (standard FEN with 4 to 6 fields; castling rights and the en passant square come from the FEN). It must be synchronous and must use the same rules as the game. Depth 4 from the start position (197281 leaves) must finish within two minutes in a normal browser.
- window.chess.fen() returns the current position as a full 6-field FEN string.
- window.chess.load(fen) sets the position from a FEN (piece placement, side to move, castling rights, en passant square and halfmove clock all taken from the FEN) and returns true. If it is Black's turn after loading, the computer plays its reply by itself.
- window.chess.move(uci) plays the move for White and returns true if White is to move, the game is not over and the move is legal, otherwise false and nothing changes. uci is the usual form "e2e4"; a promotion adds the piece letter, for example "e7e8q".
- window.chess.moves() returns an array of the legal moves of the side to move, in the same uci form.
- window.chess.status() returns "playing", "checkmate", "stalemate" or "draw".
- window.chess.turn() returns "w" or "b".

Output only the complete HTML file."""

MAZE = """Write a first-person 3D maze game with three stalkers and a minimap, as a single HTML file with inline CSS and JavaScript. No external files and no libraries. Use raycasting: draw the view column by column on a 2D canvas.

Map: 21 columns x 15 rows, first row first. # is a wall, . is floor, S is the start, G is the goal. Use this map exactly:
{MAP}

Coordinates are in cell units: cell (col, row) covers x from col to col + 1 and y from row to row + 1, and y grows downward. The player starts at the centre of the S cell (x 4.5, y 4.5) facing east, which is angle 0. Angles are in radians: 0 is east (+x) and a larger angle turns clockwise as seen on the map (towards +y).

Simulation: the game advances in fixed steps of exactly 1/60 second of game time (the page's own animation loop runs these steps in real time). The game clock t counts simulated seconds since the start or the last reset.

Controls and movement:
- Up arrow or W moves forward, Down arrow or S moves backward, Left arrow or A turns left (the angle decreases), Right arrow or D turns right (the angle increases).
- Forward and backward speed between 2.0 and 4.0 cells per second. Turn rate between 1.5 and 3.0 radians per second.
- Walls are solid: the player never enters a wall cell. Treat the player as a circle with a radius of at most 0.25 cells.

First-person view (the first canvas in the page, at least 640 x 360 CSS pixels):
- Draw nothing but the 3D scene on this canvas: no text, crosshair or minimap (any text goes outside the canvas).
- The upper half is a ceiling in one flat colour, the lower half is a floor in a different flat colour, and the walls are vertical strips in a colour clearly different from both. A wall strip's height is inversely proportional to the perpendicular distance to that wall (not the straight-line distance), so a flat wall seen head-on has straight top and bottom edges with no fisheye curve. A wall d cells away is about canvas height divided by d tall (anything from half to double that is accepted). Field of view between 60 and 75 degrees. No fog or fading with distance.

Stalkers:
- Three stalkers start at the centres of the floor cells (col,row) (1,7), (7,7) and (1,1), in that order.
- They stand still until the game clock reaches 20.0 seconds. After that each stalker moves at 1.2 cells per second along a shortest path (steps between 4-neighbour floor cells, never diagonal, never through walls) from its cell to the cell the player is in. It goes from cell centre to cell centre: between two centres it always continues to the next centre before it may turn, and at each centre it takes the first step of a shortest path to the cell the player is in at that moment.
- When the distance between a stalker's centre and the player's centre is below 0.5 cells the player is caught: the page shows the text "Caught!" (outside the canvases), the movement keys stop having any effect and the stalkers stop.
- In the first-person view each stalker is a billboard: a vertical strip in one flat colour (different from ceiling, floor and walls), always facing the player, 0.5 cells wide and 0.8 of the wall height at that distance tall, centred vertically, not animated. A stalker is hidden, column by column, wherever a nearer wall is in front of it.

Minimap: a second canvas, placed after the first one in the page and not overlapping it, at least 210 x 150 CSS pixels. It shows the whole 21 x 15 map filling the canvas: every wall cell in one flat colour, every floor cell in one other flat colour, plus a circular marker centred on the player and one on each stalker, in colours different from the wall and floor colours.

Goal: when the player's centre is inside the G cell, the game is won: the page shows the text "You escaped!" (visible on the page, outside the canvases) and the movement keys stop having any effect. The player is faster than the stalkers, so the route to G (about 78 cells) can be won at any allowed speed.

Reset: pressing R puts everything back as at the start: the player at x 4.5, y 4.5, angle 0, the stalkers on their start cells, the clock at 0, the won and caught states cleared and both messages hidden.

Test interface (exact names):
- window.maze.state() returns a new plain object { x, y, angle, won, caught, t, stalkers: [{x, y}, {x, y}, {x, y}] }: player position in cell units, angle in radians, won and caught booleans, the game clock in seconds, and the stalkers in the order of their start cells. Changing the returned object does not change the game.
- window.maze.step(n) runs n simulation steps (1/60 second each) at once, using the keys currently held down, then redraws both canvases once.
- window.maze.setPlayer(x, y, angle) places the player (angle optional) and redraws both canvases at once. window.maze.setStalkers([[x, y], [x, y], [x, y]]) places the stalkers and redraws at once; stalkers placed this way keep chasing from where they are (and stay still while the clock is below 20 seconds). These two are test hooks.

Output only the complete HTML file."""

TD0 = """Write a tower defence game called Ember Gate as a single HTML file with inline CSS and JavaScript, drawn on a canvas. No external files and no libraries.

Board: the canvas is 768 x 480 CSS pixels (set its width and height to those values, no scaling): a grid of 16 columns x 10 rows of 48 pixel cells (col 0 to 15, row 0 to 9, row 0 at the top). Enemies follow a fixed path through cell centres, given as (col,row): (0,2), (7,2), (7,7), (12,7), (12,3), (15,3), in straight lines between these corners. Every cell on those straight lines is a path cell. An enemy appears at the centre of cell (0,2) and leaks when it reaches the centre of cell (15,3).

Rules:
- The player starts with 100 money and 10 lives.
- Tower "pulse": costs 50. It can be built on any empty cell that is not a path cell, and only if the player has enough money. Range 2.5 cells (distance between the centre of the tower cell and the enemy position). It fires at one enemy in range, preferring the enemy farthest along the path, for 5 damage per shot (applied instantly), then waits 0.5 seconds before the next shot.
- Enemy "crawler": 20 hp, speed 1.5 cells per second along the path, 10 money reward when killed. A crawler that leaks costs 1 life and disappears.
- Five waves. Wave n has 4 + 2n crawlers (6, 8, 10, 12, 14). A wave starts only when the player starts it. Its first enemy appears at once and then another every 1.2 seconds. A wave ends when all its enemies have appeared and none is alive.
- When wave 5 has ended and at least 1 life is left, the game status is "won". When lives reach 0 the status becomes "lost" immediately, and from then on no tower can be built and no wave can be started.
- The simulation runs in fixed steps of 1/60 second. The page's own animation loop runs these steps in real time.
- Show money, lives and the wave number on the page.

User interface: a button with the attribute data-tower="pulse" selects the pulse tower; clicking a grid cell on the canvas then builds the selected tower there under the same rules. A button with the attribute data-action="start-wave" starts the next wave.

Test interface: window.td with these functions (exact names):
- state() returns { status ("playing", "won" or "lost"), money, lives, wave (number of waves started so far, 0 to 5), waveActive (boolean), kills (total enemies killed), towers: [{col, row, type}], enemies: [{id (unique number), type, x, y (position in cell units, so the centre of cell (0,2) is x 0.5, y 2.5), hp}] }.
- step(n) runs n simulation steps immediately.
- place(col, row, type) builds a tower as the rules say and returns true, or returns false and changes nothing. type is "pulse".
- startWave() starts the next wave and returns true, or returns false if a wave is already running, the game is over or all five waves have been started.
- reset() restores the starting state: 100 money, 10 lives, wave 0, no towers, no enemies, status "playing".

Output only the complete HTML file."""

FOLLOW = {
 "td1": """Here is the current file of the tower defence game Ember Gate. Change request: add a second tower type "frost".
- Cost 70. Same building rules as the pulse tower. Range 2.0 cells. One shot every 0.5 seconds at one enemy in range (farthest along the path first), 1 damage per shot.
- Every hit slows that enemy to half speed for 2.0 seconds counted from the latest hit it took (a new hit restarts the 2 seconds; the slow does not stack).
- window.td.place(col, row, "frost") builds it, and a button with the attribute data-tower="frost" selects it in the UI.
Everything else keeps working exactly as before, including the pulse tower, the waves, the user interface and the whole window.td test interface.
Output only the complete updated HTML file.

{FILE}""",
 "td2": """Here is the current file of the tower defence game Ember Gate. Change request: add a second enemy type "brute".
- 60 hp, speed 0.8 cells per second, 25 money reward when killed, 1 life lost if it leaks. In window.td.state() its type is "brute" (the crawler's type is "crawler").
- From wave 3 on, every wave sends 2 brutes after its crawlers (the brutes are the last two enemies of the wave, spawned at the same 1.2 second spacing). Waves 1 and 2 are unchanged.
Everything else keeps working exactly as before, including all towers, the user interface and the whole window.td test interface.
Output only the complete updated HTML file.

{FILE}""",
 "td3": """Here is the current file of the tower defence game Ember Gate. Change request: let the player sell towers.
- window.td.sell(col, row) removes the tower on that cell, gives back 60 percent of its cost rounded down (pulse 30, frost 42) and returns true. It returns false if there is no tower there. The cell can be built on again afterwards. Selling is allowed at any time, also during a wave.
- In the UI, a right-click (contextmenu event; prevent the browser's own menu) on a tower's cell sells that tower.
Everything else keeps working exactly as before, including all towers, enemies, the user interface and the whole window.td test interface.
Output only the complete updated HTML file.

{FILE}""",
}

P = {"system": SYSTEM, "bugfix": BUGFIX, "chess": CHESS, "maze": MAZE.replace("{MAP}", MAP), "td0": TD0, **FOLLOW}
(HERE / "prompts.json").write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
(HERE / "system.txt").write_text(SYSTEM, encoding="utf-8", newline="\n")
print({k: len(v) for k, v in P.items()})

