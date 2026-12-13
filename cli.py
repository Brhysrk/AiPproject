import argparse

import chess


def parse_depth(value: str) -> int:
    """Проверяет глубину поиска, переданную в командной строке.

    Args:
        value: Текстовое значение параметра --depth.

    Returns:
        Глубина поиска в полуходах.

    Raises:
        argparse.ArgumentTypeError: Если глубина не целая или меньше 1.
    """
    try:
        depth = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "Глубина поиска должна быть целым числом."
        ) from error
    if depth < 1:
        raise argparse.ArgumentTypeError(
            "Глубина поиска должна быть не менее 1."
        )
    return depth


def parse_arguments(args: list[str] | None = None) -> argparse.Namespace:
    """Разбирает параметры запуска шахматной программы.

    Args:
        args: Список аргументов без имени программы или None для чтения
            аргументов командной строки.

    Returns:
        Параметры depth (глубина поиска) и fen (строка позиции или None).

    Raises:
        SystemExit: При запросе справки или ошибке в аргументах.
    """
    parser = argparse.ArgumentParser(description="Шахматы против компьютера")
    parser.add_argument(
        "--depth",
        type=parse_depth,
        default=3,
        help="Глубина поиска в полуходах (по умолчанию 3).",
    )
    parser.add_argument("--fen", help="Начальная позиция в формате FEN.")
    return parser.parse_args(args)


def create_board(fen: str | None = None) -> chess.Board:
    """Создаёт доску для начала партии.

    Args:
        fen: Позиция в формате FEN или None для стандартной расстановки.

    Returns:
        Шахматная доска с заданной позицией и очередью хода.

    Raises:
        ValueError: Если формат FEN неверен или позиция недопустима.
    """
    if fen is None:
        return chess.Board()
    try:
        board = chess.Board(fen)
    except ValueError as error:
        raise ValueError("Неверный формат FEN.") from error
    if not board.is_valid():
        raise ValueError("Недопустимая шахматная позиция в FEN.")
    return board


def render_board(board: chess.Board) -> str:
    """Отображает шахматную доску со стороны белых.

    Args:
        board: Доска с текущим расположением фигур.

    Returns:
        Многострочное изображение доски с координатами и обозначениями.
    """
    board_rows = str(board).splitlines()
    lines = []
    for rank, pieces in zip(reversed(chess.RANK_NAMES), board_rows):
        lines.append(f"{rank} {pieces}")
    lines.append("  " + " ".join(chess.FILE_NAMES))
    lines.append("")
    lines.append("Заглавные — белые, строчные — чёрные, . — пустая клетка.")
    lines.append(
        "K — король, Q — ферзь, R — ладья, B — слон, N — конь, P — пешка."
    )
    return "\n".join(lines)


def format_turn(board: chess.Board) -> str:
    """Описывает очередь хода в текущей позиции.

    Args:
        board: Доска с текущей позицией, очередью и номером хода.

    Returns:
        Строка с номером хода, цветом игрока и состоянием шаха.
    """
    color = "белые" if board.turn == chess.WHITE else "чёрные"
    check = "Шах" if board.is_check() else "Шаха нет"
    return f"Ход {board.fullmove_number}. Очередь: {color}. {check}."


def parse_move_input(text: str) -> chess.Move | str:
    """Разбирает запись хода UCI или команду заявления ничьей.

    Args:
        text: Строка, которую ввёл игрок.

    Returns:
        Объект хода или строка "draw" для заявления ничьей.

    Raises:
        ValueError: Если ввод пустой или формат хода неверный.
    """
    move_text = text.strip().lower()
    if not move_text:
        raise ValueError("Введите ход или команду draw.")
    if move_text == "draw":
        return move_text

    try:
        return chess.Move.from_uci(move_text)
    except chess.InvalidMoveError as error:
        raise ValueError(
            "Неверный формат хода. Введите, например, e2e4 или e7e8q."
        ) from error


def get_player_move(board: chess.Board) -> chess.Move | str:
    """Показывает позицию и запрашивает одно действие игрока.

    Args:
        board: Доска с текущей позицией, очередью и номером хода.

    Returns:
        Объект хода или строка "draw" для заявления ничьей.

    Raises:
        ValueError: Если ввод пустой или формат хода неверный.
        EOFError: Если поток ввода закончился.
        KeyboardInterrupt: Если пользователь прервал ввод.
    """
    print(render_board(board))
    print(format_turn(board))
    text = input("Введите ход (e2e4) или draw для заявления ничьей: ")
    return parse_move_input(text)


def format_help() -> str:
    """Формирует краткую справку по вводу хода.

    Returns:
        Инструкции по записи хода, превращению пешки и заявлению ничьей.
    """
    return (
        "Введите ход в формате UCI: исходная и конечная клетки подряд, "
        "например e2e4.\n"
        "При превращении пешки добавьте букву фигуры: q — ферзь, "
        "r — ладья, b — слон, n — конь. Например, e7e8q.\n"
        "Для заявления ничьей введите draw."
    )


def format_legal_moves(board: chess.Board, square: str | None = None) -> str:
    """Формирует список допустимых ходов в формате UCI.

    Args:
        board: Доска с текущей позицией и очередью хода.
        square: Исходная клетка, например "e2", или None для всех ходов.

    Returns:
        Список ходов либо сообщение об их отсутствии.

    Raises:
        ValueError: Если указано неверное обозначение клетки.
    """
    from_square = None
    if square is not None:
        square = square.strip().lower()
        try:
            from_square = chess.parse_square(square)
        except ValueError as error:
            raise ValueError(
                "Неверное обозначение клетки. Введите, например, e2."
            ) from error

    moves = []
    for move in board.legal_moves:
        if from_square is None or move.from_square == from_square:
            moves.append(move.uci())

    if moves:
        return "Допустимые ходы: " + ", ".join(sorted(moves))
    if square is not None:
        return f"С клетки {square} нет допустимых ходов."
    return "Допустимых ходов нет."


def format_result(outcome: chess.Outcome) -> str:
    """Формирует сообщение об итоге партии и причине её завершения.

    Args:
        outcome: Результат завершённой партии из run_game().

    Returns:
        Сообщение о победителе или ничьей.
    """
    reasons = {
        chess.Termination.CHECKMATE: "Мат",
        chess.Termination.STALEMATE: "Пат",
        chess.Termination.INSUFFICIENT_MATERIAL: "Недостаточно материала",
        chess.Termination.THREEFOLD_REPETITION: (
            "Троекратное повторение позиции"
        ),
        chess.Termination.FIVEFOLD_REPETITION: (
            "Пятикратное повторение позиции"
        ),
        chess.Termination.FIFTY_MOVES: "Правило 50 ходов",
        chess.Termination.SEVENTYFIVE_MOVES: "Правило 75 ходов",
    }
    if outcome.winner is None:
        result = "Ничья"
    elif outcome.winner == chess.WHITE:
        result = "Победили белые"
    else:
        result = "Победили чёрные"

    reason = reasons.get(outcome.termination)
    if reason:
        return f"{result}. {reason}."
    return f"{result}."


def format_last_move(board: chess.Board) -> str:
    """Описывает последний ход в истории доски.

    Args:
        board: Доска с текущей позицией и историей ходов.

    Returns:
        Номер хода, цвет игрока и ход в UCI либо сообщение о пустой истории.
    """
    if not board.move_stack:
        return "В истории нет ходов."

    number = board.fullmove_number
    if board.turn == chess.WHITE:
        color = "чёрные"
        number -= 1
    else:
        color = "белые"
    return f"Последний ход {number} ({color}): {board.peek().uci()}."


def show_game_result(board: chess.Board, outcome: chess.Outcome) -> None:
    """Выводит конечную позицию, последний ход и итог партии.

    Args:
        board: Доска после завершения партии.
        outcome: Результат из run_game(), включая заявленную ничью.
    """
    print(render_board(board))
    print(format_last_move(board))
    print(format_result(outcome))
