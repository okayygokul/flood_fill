import time
import unittest

from flood.bnb import (
    Node,
    cell_distances,
    extend_trail,
    greedy,
    limit_reached,
    lower_bound,
    rebuild_path,
    state_key,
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


class TestBnbHelpers(unittest.TestCase):
    def test_greedy_solves_board_and_preserves_state(self):
        board = make_board(5, 4, seed=11, cluster=0.4)
        state = initial_state(board)
        snapshot = copy_state(state)
        moves = greedy(board, state)
        self.assertEqual(bytes(state.flooded), bytes(snapshot.flooded))
        self.assertEqual(state.count, snapshot.count)
        self.assertGreater(len(moves), 0)
        work = copy_state(state)
        for colour in moves:
            apply_move(board, work, colour)
        self.assertTrue(is_solved(board, work))

    def test_greedy_on_solved_board(self):
        board = Board(n=2, colours=2, cells=(0, 0, 0, 0), neighbours=build_neighbours(2))
        state = initial_state(board)
        self.assertEqual(greedy(board, state), [])

    def test_cell_distances_hand_worked_3x3(self):
        cells = (
            0, 1, 1,
            2, 2, 1,
            0, 2, 0,
        )
        board = Board(n=3, colours=3, cells=cells, neighbours=build_neighbours(3))
        state = initial_state(board)
        expected = [
            0, 1, 1,
            1, 1, 1,
            2, 1, 2,
        ]
        self.assertEqual(cell_distances(board, state), expected)

    def test_lower_bound_solved_and_admissible(self):
        solved_board = Board(n=2, colours=2, cells=(1, 1, 1, 1), neighbours=build_neighbours(2))
        self.assertEqual(lower_bound(solved_board, initial_state(solved_board)), 0)

        cells = (
            0, 1, 1,
            2, 2, 1,
            0, 2, 0,
        )
        board = Board(n=3, colours=3, cells=cells, neighbours=build_neighbours(3))
        state = initial_state(board)
        lb = lower_bound(board, state)
        self.assertEqual(lb, 3)

    def test_state_key_and_node_slots(self):
        board = make_board(3, 3, seed=7)
        s1 = initial_state(board)
        s2 = copy_state(s1)
        self.assertEqual(state_key(s1), state_key(s2))
        apply_move(board, s2, (board.cells[0] + 1) % board.colours)
        if s2.count > s1.count:
            self.assertNotEqual(state_key(s1), state_key(s2))
        node = Node(s1, 0, None)
        self.assertIs(node.state, s1)
        self.assertEqual(node.g, 0)
        self.assertIsNone(node.trail)

    def test_trail_extend_and_rebuild(self):
        t1 = extend_trail(None, [1, 2])
        self.assertEqual(rebuild_path(t1), [1, 2])
        t2 = extend_trail(t1, [0])
        t3 = extend_trail(t1, [3, 1])
        self.assertEqual(rebuild_path(t2), [1, 2, 0])
        self.assertEqual(rebuild_path(t3), [1, 2, 3, 1])
        self.assertEqual(rebuild_path(None), [])

    def test_limit_reached(self):
        now = time.perf_counter()
        self.assertTrue(limit_reached(0, 0, now, 30))
        self.assertFalse(limit_reached(5, 100, now, 30))
        self.assertFalse(limit_reached(5, 100, now, None))
        self.assertTrue(limit_reached(1, 100, now - 2.0, 1.0))


if __name__ == "__main__":
    unittest.main()