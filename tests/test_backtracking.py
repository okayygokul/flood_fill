import unittest

from flood.backtracking import (
    apply_with_forced,
    backtrack,
    explore_children,
    forced_move,
    order_moves,
    passes_constraint,
)
from flood.engine import (
    apply_move,
    build_neighbours,
    copy_state,
    initial_state,
    is_solved,
    make_board,
)
from flood.models import Board


class TestBacktracking(unittest.TestCase):
    def test_forced_move_found_and_none(self):
        self.assertEqual(forced_move([0, 2, 1], [0, 2, 3]), 1)
        self.assertIsNone(forced_move([0, 1, 2], [0, 2, 3]))
        self.assertIsNone(forced_move([0, 0, 0], [0, 0, 0]))

    def test_order_moves_forced_and_sorted(self):
        self.assertEqual(order_moves([0, 2, 4], [0, 2, 5]), [1])
        self.assertEqual(order_moves([0, 3, 5, 3, 0], [0, 4, 6, 4, 2]), [2, 1, 3])
        self.assertEqual(order_moves([0, 0, 0], [0, 0, 0]), [])

    def test_apply_with_forced_chain_and_backtrack(self):
        cells = (
            0, 1, 2,
            2, 2, 3,
            3, 3, 3,
        )
        board = Board(n=3, colours=4, cells=cells, neighbours=build_neighbours(3))
        work = initial_state(board)
        snapshot = copy_state(work)
        moves, undo_log = [], []
        left = apply_with_forced(board, work, 1, moves, undo_log)
        self.assertEqual(moves, [1, 2, 3])
        self.assertEqual(len(undo_log), 3)
        self.assertEqual(left, [0, 0, 0, 0])
        self.assertTrue(is_solved(board, work))
        backtrack(work, undo_log)
        self.assertEqual(bytes(work.flooded), bytes(snapshot.flooded))
        self.assertEqual(work.count, snapshot.count)

    def test_passes_constraint(self):
        self.assertTrue(passes_constraint(2, [0, 3, 0, 1], 5))
        self.assertFalse(passes_constraint(2, [0, 3, 0, 1], 4))
        self.assertFalse(passes_constraint(3, [0, 3, 0, 1], 4))
        self.assertTrue(passes_constraint(1, [0, 0, 0], 2))

    def test_explore_children_restores_work_and_matches_children(self):
        board = make_board(5, 4, seed=17, cluster=0.3)
        work = initial_state(board)
        snapshot = copy_state(work)
        seen_moves = []
        for moves, child_left in explore_children(board, work):
            seen_moves.append(list(moves))
            self.assertGreater(len(moves), 0)
            self.assertEqual(len(child_left), 4)
            self.assertGreater(work.count, snapshot.count)
        self.assertGreater(len(seen_moves), 0)
        self.assertEqual(bytes(work.flooded), bytes(snapshot.flooded))
        self.assertEqual(work.count, snapshot.count)

    def test_explore_children_on_solved_board(self):
        cells = (0, 0, 0, 0)
        board = Board(n=2, colours=2, cells=cells, neighbours=build_neighbours(2))
        work = initial_state(board)
        self.assertEqual(list(explore_children(board, work)), [])

    def test_explore_children_with_forced_root(self):
        cells = (
            0, 1, 1,
            2, 2, 2,
            0, 0, 0,
        )
        board = Board(n=3, colours=3, cells=cells, neighbours=build_neighbours(3))
        work = initial_state(board)
        apply_move(board, work, 2)
        children = list(explore_children(board, work))
        self.assertEqual(len(children), 1)
        moves, child_left = children[0]
        self.assertEqual(moves, [0, 1])
        self.assertEqual(child_left, [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
