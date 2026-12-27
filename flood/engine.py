import random
from collections import deque

from flood.models import Board, State


def build_neighbours(n):
    adj = []
    for row in range(n):
        for col in range(n):
            cell_id = row * n + col
            nb = []
            if row > 0:
                nb.append(cell_id - n)
            if row < n - 1:
                nb.append(cell_id + n)
            if col > 0:
                nb.append(cell_id - 1)
            if col < n - 1:
                nb.append(cell_id + 1)
            adj.append(tuple(nb))
    return tuple(adj)


def make_board(n, colours, seed, cluster=0.0):
    rng = random.Random(seed)
    cells = []
    for row in range(n):
        for col in range(n):
            options = []
            if col > 0:
                options.append(cells[-1])
            if row > 0:
                options.append(cells[(row - 1) * n + col])
            if options and cluster > 0.0 and rng.random() < cluster:
                cells.append(rng.choice(options))
            else:
                cells.append(rng.randrange(colours))
    neighbours = build_neighbours(n)
    return Board(n=n, colours=colours, cells=tuple(cells), neighbours=neighbours)
