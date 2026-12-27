# M2 Documentation: Data Models, Flood Engine, and Backtracking

This document covers the M2 codebase (`flood/models.py`, `flood/engine.py`, and `flood/backtracking.py`). Since we keep the Python files clean of comments and docstrings, this guide explains what each data structure and function does, how it works under the hood, and what M3 and M4 should expect when calling into it.

---

## 1. Shared Data Models (`flood/models.py`)

`models.py` holds the shared contract types used across the engine, solver, and Flask API.

### `Board` (frozen dataclass)
Represents a static game board. Once created, nothing in `Board` changes during a game or search.
- `n` (`int`): Grid side length (e.g. `12` or `16`). Total cells $N = n^2$.
- `colours` (`int`): Number of colours, indexed `0` to `colours - 1`.
- `cells` (`tuple[int, ...]`): Flat tuple of length $n^2$ in row-major order (`cell_id = row * n + col`).
- `neighbours` (`tuple[tuple[int, ...], ...]`): Precomputed 4-directional adjacency list so no other module needs to do row/column math.

### `State` (dataclass)
Represents a mutable board position during play or search.
- `flooded` (`bytearray`): Length $n^2$. `1` means the cell belongs to the flooded region, `0` means it is still outside.
- `count` (`int`): Total number of flooded cells (`sum(flooded)`), cached so win checks are $O(1)$.

### `SolveResult` (dataclass)
Returned by `solve_bnb` in M3 and consumed by M4's `/solve` route.
- `status`: `"solved"` or `"limit_hit"`.
- `moves`: List of colour IDs for the best sequence found (`[]` if already solved).
- `optimal`: `True` only when the search proved no shorter sequence exists.
- `nodes`: Number of E-nodes expanded.
- `generated`: Total child positions tried (and then undone).
- `pruned_constraint`, `pruned_bound`, `pruned_dominance`: Counts for each pruning rule.
- `stored`: Number of entries in the `seen` dominance table.
- `greedy_moves`: Length of the initial greedy upper bound.
- `ms`: Elapsed solver time in milliseconds.

### `PRESETS`
Dictionary mapping dropdown keys to `(n, colours, cluster, extra_moves)`:
- `"12-easy"`: `(12, 4, 0.55, 5)`
- `"12-hard"`: `(12, 6, 0.0, 2)`
- `"16-easy"`: `(16, 4, 0.55, 5)`
- `"16-hard"`: `(16, 6, 0.0, 2)`

---

## 2. Flood Engine (`flood/engine.py`)

`engine.py` owns grid creation, flood-fill rules, state cloning, undo support, and single-pass move lookahead.

### `build_neighbours(n) -> tuple[tuple[int, ...], ...]`
Builds the adjacency list for an $n \times n$ grid once at board creation.
- **How it works:** Loops over every `(row, col)` and checks the four orthogonal directions (up, down, left, right). Any neighbour inside `[0, n)` is added to that cell's tuple. Corner cells have 2 neighbours, edge cells have 3, and interior cells have 4.
- **Complexity:** $O(N)$ time and $O(N)$ space.

### `make_board(n, colours, seed, cluster=0.0) -> Board`
Generates a deterministic starting board from `seed`.
- **How it works:** Uses `random.Random(seed)` and fills cells row by row. When a left or upper neighbour exists and `rng.random() < cluster`, it copies the colour of one of those existing neighbours (chosen at random). Otherwise, it picks a uniform random colour in `0..colours - 1`. Higher `cluster` values (like `0.55` for Easy) create larger same-colour patches; `0.0` produces a purely random board.
- **Complexity:** $O(N)$ time and $O(N)$ space.

### `initial_state(board) -> State`
Computes the starting flooded region before the player makes any move.
- **How it works:** Starts a BFS from cell `0` (top-left) and absorbs all connected cells that already share `board.cells[0]`. Marks them as `1` in a fresh `bytearray(n * n)` and tracks `count`.
- **Complexity:** $O(N)$ time and $O(N)$ space.

### `copy_state(state) -> State`
Creates an independent copy of a `State` (`bytearray(state.flooded)` and `state.count`).
- **Why it exists:** Used before running the solver or queuing nodes in Branch and Bound so mutations on a working board never affect the player's session or already-queued nodes.
- **Complexity:** $O(N)$ time and $O(N)$ space.

### `apply_move(board, state, colour) -> list[int]`
Plays one colour on `state` in place and returns the list of newly absorbed cell IDs.
- **How it works:** Seeds a BFS queue with all currently flooded cells. Whenever an unflooded neighbour has `board.cells[nb] == colour`, it marks `flooded[nb] = 1`, appends `nb` to `added`, and pushes `nb` onto the queue so chains of that colour are absorbed in one move. Updates `state.count += len(added)`.
- **Note for M4:** If `colour` does not touch any cell on the border of the region, `added` is `[]` and `state.count` stays unchanged.
- **Complexity:** $O(N)$ time and $O(N)$ space.

### `undo_move(state, added) -> None`
Reverses a single `apply_move` call in place.
- **How it works:** Sets `state.flooded[cell_id] = 0` for every ID in `added` and subtracts `len(added)` from `state.count`.
- **Complexity:** $O(|\text{added}|)$ time and $O(1)$ extra space.

### `legal_moves(board, state) -> tuple[list[int], list[int]]`
Computes `(gain, left)` for all `board.colours` in a single pass without modifying `state`.
- `left[k]`: Total number of unflooded cells with colour `k`.
- `gain[k]`: Exact number of cells that playing colour `k` right now would add to the region.
- **How it works:** Copies `flooded` into a `seen` `bytearray` and scans all cells once to build `left` and collect the current flooded frontier. Then, for each neighbour of a flooded cell that is not yet `seen`, it runs a BFS through same-colour unflooded cells, marking them `seen` and adding the component size to `gain[col]`. Because `seen` persists across components, a component touching the region at multiple points is only counted once, and every cell is visited at most once.
- **Complexity:** $O(N + c)$ time and $O(N + c)$ space.

### `is_solved(board, state) -> bool`
Returns `True` when `state.count == board.n * board.n`. Runs in $O(1)$ time.

---

## 3. Backtracking Module (`flood/backtracking.py`)

`backtracking.py` generates child positions for M3's Branch and Bound search on a single working `State`, applying forced moves depth-first and undoing everything before moving to the next sibling.

### `forced_move(gain, left) -> int | None`
Checks if any remaining colour can be wiped off the board in a single move.
- **How it works:** Scans `0..c-1` and returns the first colour `k` where `left[k] > 0` and `gain[k] == left[k]`. Returns `None` if no such colour exists.
- **Why it is safe:** If all remaining cells of colour `k` already touch the region, `k` must be played eventually, and playing it immediately cannot leave a smaller flooded region than playing it later.
- **Complexity:** $O(c)$ time, $O(1)$ space.

### `order_moves(gain, left) -> list[int]`
*(Concepts: `BT-CHOOSE`, `BB-BRANCH`)*
Decides which child moves to try from the current E-node and in what order.
- **How it works:** If `forced_move(gain, left)` finds a colour, returns `[forced]` so we skip all other branches. Otherwise, keeps only colours with `gain[k] > 0` (moves that add nothing are useless) and sorts them by largest `gain[k]` first, breaking ties by lowest colour ID.
- **Complexity:** $O(c \log c)$ time, $O(c)$ space.

### `apply_with_forced(board, work, k, moves, undo_log) -> list[int]`
*(Concept: `BT-EXPLORE`)*
Applies colour `k` to `work` in place, then recursively applies any forced moves that open up, returning the `left` counts of the final position.
- **How it works:** Calls `apply_move(board, work, k)`, appends the added cells to `undo_log`, and appends `k` to `moves`. Then calls `legal_moves(board, work)` and checks `forced_move`. If another forced move `k2` exists, it recurses on `k2`; otherwise it returns `left`. Since each forced move eliminates at least one colour, recursion depth is at most `c`.
- **Complexity:** $O(c \cdot N)$ time, $O(N + c)$ space.

### `backtrack(work, undo_log) -> None`
*(Concept: `BT-BACKTRACK`)*
Restores `work` to its state before `apply_with_forced` ran.
- **How it works:** Iterates over `undo_log` in reverse order and calls `undo_move(work, added)` on each entry.
- **Complexity:** $O(N + c)$ time, $O(1)$ extra space.

### `passes_constraint(g, left, U) -> bool`
*(Concept: `BT-CONSTRAINT`)*
Cheap bounding check used before computing the more expensive 0-1 BFS lower bound.
- **How it works:** Counts `remaining`, the number of colours with `left[k] > 0`. Each remaining colour requires at least one move, and we already have a complete solution of length `U`, so we only keep positions where `g + remaining < U`.
- **Complexity:** $O(c)$ time, $O(1)$ space.

### `explore_children(board, work)` (generator)
*(Concepts: `BT-CHOOSE`, `BB-BRANCH`, `BT-EXPLORE`, `BT-BACKTRACK`)*
The single interface between M2 (`backtracking.py`) and M3 (`bnb.py`).
- **How it works:** Computes `(gain, left)` for `work` and iterates over `order_moves(gain, left)`. For each candidate `k`, it applies `k` and its forced chain via `apply_with_forced`, yields `(moves, child_left)` while `work` is in the child state, and then runs `backtrack(work, undo_log)` when the caller asks for the next child.
- **Important for M3:** Inside `for moves, left in explore_children(board, work):`, always use `continue` rather than `break` or `return` so the generator resumes and runs `backtrack` to clean up `work`.
- **Complexity:** $O(b \cdot c \cdot N)$ total across all children of one E-node, $O(N + c)$ scratch space.

---

## 4. Running M2 Tests

From the repository root:

```bash
python3 -m unittest discover -s tests -v
```

If `pytest` is installed in your environment:

```bash
python -m pytest
```
