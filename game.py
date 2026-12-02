import chess


def apply_move(board: chess.Board, move: chess.Move):
    """Проверяет ход и применяет его к текущей доске.

    Args:
        board: Доска с текущей позицией и очередью хода.
        move: Ход, который нужно сделать.

    Returns:
        Итог завершённой партии или None, если игра продолжается.

    Raises:
        ValueError: Если ход запрещён в текущей позиции.
    """
    if move not in board.legal_moves:
        raise ValueError(f"Недопустимый ход: {move}")

    board.push(move)
    return board.outcome()


def claim_draw(board: chess.Board) -> chess.Outcome:
    """Проверяет заявление игрока о ничьей.

    Args:
        board: Текущая доска с историей ходов.

    Returns:
        Итог партии при принятом заявлении.

    Raises:
        ValueError: Если партия закончена или оснований для заявления нет.
    """
    if board.outcome() is not None:
        raise ValueError("Партия уже завершена")

    outcome = board.outcome(claim_draw=True)
    if outcome is None:
        raise ValueError("Нет оснований для ничьей")

    return outcome
