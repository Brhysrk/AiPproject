import chess

def apply_move(board: chess.Board, move: chess.Move) -> None:
    """Проверяет ход и применяет его к текущей доске.

    Args:
        board: Доска с текущей позицией и очередью хода.
        move: Ход, который нужно сделать.

    Raises:
        ValueError: Если ход запрещён в текущей позиции.
    """
    if move not in board.legal_moves:
        raise ValueError(f"Недопустимый ход: {move}")

    board.push(move)
