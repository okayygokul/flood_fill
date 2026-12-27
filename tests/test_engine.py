import unittest

from flood.engine import (
    apply_move,
    build_neighbours,
    copy_state,
    initial_state,
    is_solved,
    legal_moves,
    make_board,
    undo_move,
)
from flood.models import PRESETS, Board


class TestEngine(unittest.TestCase):
    def test_build_neighbours_3x3(self):
        adj = build_neighbours(3)
        self.assertEqual(len(adj), 9)
        self.assertEqual(set(adj[0]), {1, 3})
        self.assertEqual(set(adj[1]), {0, 2, 4})
        self.assertEqual(set(adj[4]), {1, 3, 5, 7})
        self.assertEqual(set(adj[8]), {5, 7})

    def test_make_board_reproducible(self):
        b1 = make_board(6, 4, seed=42, cluster=0.55)
        b2 = make_board(6, 4, seed=42, cluster=0.55)
        b3 = make_board(6, 4, seed=43, cluster=0.55)
        self.assertEqual(b1.cells, b2.cells)
        self.assertNotEqual(b1.cells, b3.cells)
        self.assertEqual(len(b1.cells), 36)
        self.assertTrue(all(0 <= c < 4 for c in b1.cells))

    def test_presets_produce_valid_boards(self):
        for name, (n, colours, cluster, _) in PRESETS.items():
            board = make_board(n, colours, seed=7, cluster=cluster)
            self.assertEqual(board.n, n, name)
            self.assertEqual(board.colours, colours, name)
            self.assertEqual(len(board.cells), n * n, name)
            self.assertTrue(all(0 <= c < colours for c in board.cells), name)

    def test_initial_state_3x3(self):
        cells = (
            0, 0, 1,
            2, 0, 1,
            2, 2, 0,
        )
        board = Board(n=3, colours=3, cells=cells, neighbours=build_neighbours(3))
        state = initial_state(board)
        self.assertEqual(state.count, 3)
        self.assertEqual(list(state.flooded), [1, 1, 0, 0, 1, 0, 0, 0, 0])

    def test_copy_state_independent(self):
        board = make_board(4, 4, seed=10)
        original = initial_state(board)
        orig_bytes = bytes(original.flooded)
        orig_count = original.count
        clone = copy_state(original)
        clone.flooded[3] = 1 - clone.flooded[3]
        clone.count += 5
        self.assertEqual(bytes(original.flooded), orig_bytes)
        self.assertEqual(original.count, orig_count)

    def test_apply_move_chain(self):
        cells = (
            0, 1, 1,
            2, 2, 0,
            2, 0, 0,
        )
        board = Board(n=3, colours=3, cells=cells, neighbours=build_neighbours(3))
        state = initial_state(board)
        added = apply_move(board, state, 1)
        self.assertEqual(set(added), {1, 2})
        self.assertEqual(state.count, 3)
        self.assertEqual(state.flooded[1], 1)
        self.assertEqual(state.flooded[2], 1)

    def test_apply_move_disconnected_colour_adds_nothing(self):
        cells = (
            0, 1, 2,
            1, 1, 2,
            2, 2, 2,
        )
        board = Board(n=3, colours=3, cells=cells, neighbours=build_neighbours(3))
        state = initial_state(board)
        added = apply_move(board, state, 2)
        self.assertEqual(added, [])
        self.assertEqual(state.count, 1)

    def test_undo_move_restores_state(self):
        board = make_board(5, 4, seed=99, cluster=0.55)
        state = initial_state(board)
        before_flooded = bytes(state.flooded)
        before_count = state.count
        added = apply_move(board, state, (board.cells[0] + 1) % 4)
        undo_move(state, added)
        self.assertEqual(bytes(state.flooded), before_flooded)
        self.assertEqual(state.count, before_count)

    def test_legal_moves_matches_apply_move(self):
        board = make_board(6, 5, seed=123, cluster=0.25)
        state = initial_state(board)
        before_flooded = bytes(state.flooded)
        before_count = state.count
        gain, left = legal_moves(board, state)
        self.assertEqual(bytes(state.flooded), before_flooded)
        self.assertEqual(state.count, before_count)
        expected_left = [0] * board.colours
        for i, c in enumerate(board.cells):
            if not state.flooded[i]:
                expected_left[c] += 1
        self.assertEqual(left, expected_left)
        for k in range(board.colours):
            probe = copy_state(state)
            added = apply_move(board, probe, k)
            self.assertEqual(gain[k], len(added))

    def test_is_solved(self):
        cells = (
            0, 0, 1,
            0, 1, 1,
            0, 0, 1,
        )
        board = Board(n=3, colours=2, cells=cells, neighbours=build_neighbours(3))
        state = initial_state(board)
        self.assertFalse(is_solved(board, state))
        apply_move(board, state, 1)
        self.assertTrue(is_solved(board, state))
        gain, left = legal_moves(board, state)
        self.assertEqual(gain, [0, 0])
        self.assertEqual(left, [0, 0])


if __name__ == "__main__":
    unittest.main()
