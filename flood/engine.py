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


def initial_state(board):
    n2 = board.n * board.n
    flooded = bytearray(n2)
    start_colour = board.cells[0]
    flooded[0] = 1
    count = 1
    q = deque([0])
    while q:
        curr = q.popleft()
        for nb in board.neighbours[curr]:
            if not flooded[nb] and board.cells[nb] == start_colour:
                flooded[nb] = 1
                count += 1
                q.append(nb)
    return State(flooded=flooded, count=count)


def copy_state(state):
    return State(flooded=bytearray(state.flooded), count=state.count)


def apply_move(board, state, colour):
    flooded = state.flooded
    cells = board.cells
    neighbours = board.neighbours
    q = deque(i for i, flag in enumerate(flooded) if flag)
    added = []
    while q:
        curr = q.popleft()
        for nb in neighbours[curr]:
            if not flooded[nb] and cells[nb] == colour:
                flooded[nb] = 1
                added.append(nb)
                q.append(nb)
    state.count += len(added)
    return added


def undo_move(state, added):
    flooded = state.flooded
    for cell_id in added:
        flooded[cell_id] = 0
    state.count -= len(added)


def legal_moves(board, state):
    c = board.colours
    flooded = state.flooded
    cells = board.cells
    neighbours = board.neighbours
    gain = [0] * c
    left = [0] * c
    seen = bytearray(flooded)
    flooded_cells = []
    for i, flag in enumerate(flooded):
        if flag:
            flooded_cells.append(i)
        else:
            left[cells[i]] += 1
    for i in flooded_cells:
        for nb in neighbours[i]:
            if not seen[nb]:
                col = cells[nb]
                seen[nb] = 1
                size = 1
                q = deque([nb])
                while q:
                    curr = q.popleft()
                    for nxt in neighbours[curr]:
                        if not seen[nxt] and cells[nxt] == col:
                            seen[nxt] = 1
                            size += 1
                            q.append(nxt)
                gain[col] += size
    return gain, left


def is_solved(board, state):
    return state.count == board.n * board.n
