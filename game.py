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


def play_turn(board, get_player_move, choose_move, depth, show_error=print):
    """Проводит один ход человека или компьютера в текущей партии.

    Args:
        board: Игровая доска.
        get_player_move: Функция, принимающая доску и возвращающая
            chess.Move или строку "draw" для заявления ничьей.
        choose_move: Функция выбора хода по доске и глубине поиска.
        depth: Глубина поиска компьютера.
        show_error: Функция вывода текста ошибки игрока.

    Returns:
        Итог партии или None, если игра продолжается.

    Raises:
        ValueError: Если компьютер выбрал недопустимый ход.
    """
    if board.turn == chess.BLACK:
        move = choose_move(board.copy(), depth)
        return apply_move(board, move)

    while True:
        try:
            move = get_player_move(board.copy())
            if move == "draw":
                return claim_draw(board)
            return apply_move(board, move)
        except ValueError as error:
            show_error(str(error))


def run_game(board, get_player_move, choose_move, depth, show_error=print):
    """Ведёт партию с заданной позиции. Человек играет белыми.

    Args:
        board: Доска, на которой будут выполняться ходы.
        get_player_move: Функция ввода хода игрока или команды "draw".
        choose_move: Функция выбора хода компьютера.
        depth: Глубина поиска компьютера.
        show_error: Функция вывода текста ошибки игрока.

    Returns:
        Итог партии в виде chess.Outcome.

    Raises:
        ValueError: Если компьютер выбрал недопустимый ход.
    """
    outcome = board.outcome()
    while outcome is None:
        outcome = play_turn(
            board, get_player_move, choose_move, depth, show_error
        )
    return outcome
