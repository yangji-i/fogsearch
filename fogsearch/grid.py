"""地图上的最短路：计算从某个格子到各个格子要走多少步。"""
from collections import deque
import numpy as np

N = 12
MOVES = [(-1, 0), (1, 0), (0, -1), (0, 1)]

def bfs(obst, src):
    """Shortest-path distance from src to every cell (inf = unreachable / obstacle)."""
    d = np.full(obst.shape, np.inf)
    d[src] = 0
    q = deque([src])
    while q:
        r, c = q.popleft()
        for dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if 0 <= nr < N and 0 <= nc < N and not obst[nr, nc] and d[nr, nc] == np.inf:
                d[nr, nc] = d[r, c] + 1
                q.append((nr, nc))
    return d

