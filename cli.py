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
