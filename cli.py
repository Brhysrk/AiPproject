import chess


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
