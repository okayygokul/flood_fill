from dataclasses import dataclass


@dataclass(frozen=True)
class Board:
    n: int
    colours: int
    cells: tuple
    neighbours: tuple


@dataclass
class State:
    flooded: bytearray
    count: int


@dataclass
class SolveResult:
    status: str
    moves: list
    optimal: bool
    nodes: int
    generated: int
    pruned_constraint: int
    pruned_bound: int
    pruned_dominance: int
    stored: int
    greedy_moves: int
    ms: float


PRESETS = {
    "12-easy": (12, 4, 0.55, 5),
    "12-hard": (12, 6, 0.0, 2),
    "16-easy": (16, 4, 0.55, 5),
    "16-hard": (16, 6, 0.0, 2),
}
