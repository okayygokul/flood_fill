import time
from collections import deque

from flood.engine import apply_move, copy_state, is_solved, legal_moves


def greedy(board, state):
    work = copy_state(state)
    moves = []
    while not is_solved(board, work):
        gain, _ = legal_moves(board, work)
        best_colour = max(range(board.colours), key=lambda k: gain[k])
        apply_move(board, work, best_colour)
        moves.append(best_colour)
    return moves


def cell_distances(board, state):
    n2 = board.n * board.n
    inf = n2 + 1
    dist = [inf] * n2
    flooded = state.flooded
    cells = board.cells
    neighbours = board.neighbours
    dq = deque()
    for i, flag in enumerate(flooded):
        if flag:
            dist[i] = 0
            dq.append(i)
    while dq:
        u = dq.popleft()
        d = dist[u]
        u_flooded = flooded[u]
        u_col = cells[u]
        for v in neighbours[u]:
            cost = 0 if (not u_flooded and cells[v] == u_col) else 1
            nd = d + cost
            if nd < dist[v]:
                dist[v] = nd
                if cost == 0:
                    dq.appendleft(v)
                else:
                    dq.append(v)
    return dist


def lower_bound(board, state):
    if is_solved(board, state):
        return 0
    dist = cell_distances(board, state)
    farthest = [0] * board.colours
    flooded = state.flooded
    cells = board.cells
    for i, flag in enumerate(flooded):
        if not flag:
            col = cells[i]
            if dist[i] > farthest[col]:
                farthest[col] = dist[i]
    active = [f for f in farthest if f > 0]
    if not active:
        return 0
    active.sort(reverse=True)
    return max(f + idx for idx, f in enumerate(active))


def state_key(state):
    return bytes(state.flooded)


class Node:
    __slots__ = ("state", "g", "trail")

    def __init__(self, state, g, trail):
        self.state = state
        self.g = g
        self.trail = trail


def extend_trail(trail, moves):
    for colour in moves:
        trail = (trail, colour)
    return trail


def rebuild_path(trail):
    moves = []
    while trail is not None:
        trail, colour = trail
        moves.append(colour)
    moves.reverse()
    return moves


def limit_reached(nodes, node_limit, start, time_limit_s):
    if nodes >= node_limit:
        return True
    if time_limit_s is not None and time.perf_counter() - start >= time_limit_s:
        return True
    return False
