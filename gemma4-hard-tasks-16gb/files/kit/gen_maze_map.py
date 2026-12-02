"""Generates the fixed maze map used in the maze prompt, the checker and the reference (deterministic, seed 7).
21 columns x 15 rows. '#' wall, '.' open floor, 'S' start (centre of a 7x7 room), 'G' goal (the farthest cell by walking)."""
import random
from collections import deque
from pathlib import Path
HERE = Path(__file__).resolve().parent
W, H = 21, 15
g = [["#"] * W for _ in range(H)]
for y in range(1, 8):
    for x in range(1, 8): g[y][x] = "."
visited = {(x, y) for x in (1, 3, 5, 7) for y in (1, 3, 5, 7)}
rng = random.Random(7)
g[1][8] = "."            # door in the east wall of the room, row 1 (rows 2 to 7 of that wall stay solid)
start = (9, 1); g[1][9] = "."; visited.add(start)
stack = [start]
while stack:
    x, y = stack[-1]
    nb = [(x + dx, y + dy, dx, dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)) if 0 < x + dx < W - 1 and 0 < y + dy < H - 1 and (x + dx, y + dy) not in visited]
    if not nb: stack.pop(); continue
    nx, ny, dx, dy = rng.choice(nb)
    g[y + dy // 2][x + dx // 2] = "."; g[ny][nx] = "."; visited.add((nx, ny)); stack.append((nx, ny))
# BFS from the start cell for the farthest open cell
s = (4, 4)
dist = {s: 0}; q = deque([s])
while q:
    x, y = q.popleft()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = (x + dx, y + dy)
        if g[n[1]][n[0]] == "." and n not in dist: dist[n] = dist[(x, y)] + 1; q.append(n)
far = max(dist, key=lambda k: (dist[k], k))
g[4][4] = "S"; g[far[1]][far[0]] = "G"
text = "\n".join("".join(r) for r in g)
(HERE / "games" / "maze_map.txt").write_text(text + "\n", encoding="utf-8")
print(text); print("goal", far, "steps", dist[far])
