from flood.engine import apply_move, legal_moves, undo_move


def forced_move(gain, left):
    for k in range(len(left)):
        if left[k] > 0 and gain[k] == left[k]:
            return k
    return None


def order_moves(gain, left):
    forced = forced_move(gain, left)
    if forced is not None:
        return [forced]
    useful = [k for k, g in enumerate(gain) if g > 0]
    useful.sort(key=lambda k: (-gain[k], k))
    return useful


def apply_with_forced(board, work, k, moves, undo_log):
    undo_log.append(apply_move(board, work, k))
    moves.append(k)
    gain, left = legal_moves(board, work)
    k2 = forced_move(gain, left)
    if k2 is None:
        return left
    return apply_with_forced(board, work, k2, moves, undo_log)


def backtrack(work, undo_log):
    for added in reversed(undo_log):
        undo_move(work, added)


def passes_constraint(g, left, U):
    remaining = sum(1 for count in left if count > 0)
    return g + remaining < U


def explore_children(board, work):
    gain, left = legal_moves(board, work)
    for k in order_moves(gain, left):
        moves, undo_log = [], []
        child_left = apply_with_forced(board, work, k, moves, undo_log)
        yield moves, child_left
        backtrack(work, undo_log)
