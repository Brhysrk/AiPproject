from dataclasses import dataclass

import chess
import chess.pgn


@dataclass(frozen=True)
class Resignation:
    """Результат сдачи партии.

    Attributes:
        winner: Цвет победителя.
    """

    winner: chess.Color

    def result(self) -> str:
        """Возвращает результат сдачи в формате PGN."""
        return "1-0" if self.winner == chess.WHITE else "0-1"


def resign_game(board: chess.Board) -> Resignation:
    """Завершает партию сдачей стороны, которой принадлежит ход.

    Args:
        board: Текущая доска.

    Returns:
        Результат с победой соперника без добавления хода на доску.

    Raises:
        ValueError: Если партия уже завершена по правилам шахмат.
    """
    if board.is_game_over():
        raise ValueError("Партия уже завершена")
    return Resignation(winner=not board.turn)


def save_game(board, path, outcome=None):
    """Сохраняет одну партию в файл PGN в кодировке UTF-8.

    Args:
        board: Доска с историей ходов.
        path: Путь к файлу сохранения.
        outcome: Итог партии, включая заявление ничьей или сдачу.

    Raises:
        OSError: Если файл невозможно записать.
    """
    game = chess.pgn.Game.from_board(board)
    if outcome is not None:
        game.headers["Result"] = outcome.result()
    with open(path, "w", encoding="utf-8") as file:
        print(game, file=file)


def load_game(path):
    """Восстанавливает партию из файла сохранения.

    Args:
        path: Путь к файлу PGN.

    Returns:
        Доска с историей и строка результата ("*" для текущей игры).

    Raises:
        OSError: Если файл невозможно открыть.
        ValueError: Если сохранение повреждено.
    """
    with open(path, encoding="utf-8-sig") as file:
        content = file.read().strip()
        if not content.startswith("[") or content.split()[-1] not in (
            "*", "1-0", "0-1", "1/2-1/2"
        ):
            raise ValueError("Файл не содержит полного сохранения PGN")

        # read_game может заменить "*" в заголовке итогом из ходов.
        file.seek(0)
        headers = chess.pgn.read_headers(file)
        file.seek(0)
        game = chess.pgn.read_game(file)
        if headers is None or game is None or game.errors:
            raise ValueError("Ожидалась одна корректная партия")
        if chess.pgn.read_game(file) is not None:
            raise ValueError("Ожидалась одна корректная партия")

    result = game.headers["Result"]
    header_result = headers.get("Result", result)
    if header_result != result or content.split()[-1] != result:
        raise ValueError("Результаты в заголовке и записи ходов различаются")

    board = game.board()
    if not board.is_valid():
        raise ValueError("Недопустимая начальная позиция в сохранении")
    for move in game.mainline_moves():
        board.push(move)
    return board, result


def resume_game(path, get_player_move, choose_move, depth, show_error=print):
    """Загружает сохранение и запускает игровой цикл.

    Args:
        path: Путь к сохранению.
        get_player_move: Функция ввода хода.
        choose_move: Функция выбора хода компьютера.
        depth: Глубина поиска компьютера.
        show_error: Функция вывода ошибки игрока.

    Returns:
        Итог продолженной партии.

    Raises:
        OSError: Если файл невозможно открыть.
        ValueError: Если сохранение повреждено или партия закончена.
    """
    board, result = load_game(path)
    if result != "*" or board.outcome() is not None:
        raise ValueError("Партия уже завершена")
    return run_game(board, get_player_move, choose_move, depth, show_error)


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
    if not isinstance(move, chess.Move) or move not in board.legal_moves:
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
        ValueError: Партия завершена или нет оснований для ничьей.
    """
    if board.outcome() is not None:
        raise ValueError("Партия уже завершена")

    outcome = board.outcome(claim_draw=True)
    if outcome is None:
        raise ValueError("Нет оснований для ничьей")

    return outcome


def get_move_history(board: chess.Board) -> str:
    """Возвращает историю ходов в стандартной шахматной записи.

    Args:
        board: Игровая доска с историей ходов.

    Returns:
        Строка вида «1. e4 e5 2. Nf3» или пустая строка до первого хода.
    """
    starting_position = board.root()
    return starting_position.variation_san(board.move_stack)


def get_captured_pieces(board: chess.Board) -> list[chess.Piece]:
    """Находит взятые фигуры по истории партии.

    Args:
        board: Доска с историей ходов.

    Returns:
        Список снятых с доски фигур в порядке взятия.
    """
    position = board.root()
    captured = []
    for move in board.move_stack:
        if position.is_en_passant(move):
            captured.append(chess.Piece(chess.PAWN, not position.turn))
        elif position.is_capture(move):
            captured.append(position.piece_at(move.to_square))
        position.push(move)
    return captured


def get_game_statistics(board: chess.Board) -> dict[str, int]:
    """Считает события в сыгранной части партии.

    Args:
        board: Доска с историей ходов.

    Returns:
        Словарь с числом полуходов (moves), взятий (captures),
        шахов с учётом мата (checks) и рокировок (castles).
    """
    position = board.root()
    captures = 0
    checks = 0
    castles = 0
    for move in board.move_stack:
        if position.is_capture(move):
            captures += 1
        if position.is_castling(move):
            castles += 1
        position.push(move)
        if position.is_check():
            checks += 1
    return {
        "moves": len(board.move_stack),
        "captures": captures,
        "checks": checks,
        "castles": castles,
    }


def undo_last_turn(board: chess.Board) -> None:
    """Возвращает доску к позиции перед последним ходом белых.

    Args:
        board: Игровая доска с историей ходов.

    Raises:
        ValueError: Если в истории ещё нет хода белых.
    """
    moves_to_undo = 1
    if board.turn == chess.WHITE:
        moves_to_undo = 2
    if len(board.move_stack) < moves_to_undo:
        raise ValueError("Нет хода игрока для отмены")
    for _ in range(moves_to_undo):
        board.pop()


def play_turn(board, get_player_move, choose_move, depth, show_error=print):
    """Проводит один ход человека или компьютера в текущей партии.

    Args:
        board: Игровая доска.
        get_player_move: Функция, принимающая доску и возвращающая
            chess.Move или команду undo, draw, save либо resign.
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
            if move == "resign":
                return resign_game(board)
            if isinstance(move, str) and move.startswith("resign "):
                outcome = resign_game(board)
                save_game(board, move[7:].strip(), outcome)
                return outcome
            if move == "undo":
                undo_last_turn(board)
                continue
            if isinstance(move, str) and move.startswith("save "):
                save_game(board, move[5:].strip())
                continue
            if move == "draw":
                return claim_draw(board)
            return apply_move(board, move)
        except (ValueError, OSError) as error:
            show_error(str(error))


def run_game(board, get_player_move, choose_move, depth, show_error=print):
    """Ведёт партию с заданной позиции. Человек играет белыми.

    Args:
        board: Доска, на которой будут выполняться ходы.
        get_player_move: Функция ввода хода или команды игрока.
        choose_move: Функция выбора хода компьютера.
        depth: Глубина поиска компьютера.
        show_error: Функция вывода текста ошибки игрока.

    Returns:
        Итог партии в виде chess.Outcome или Resignation.

    Raises:
        ValueError: Если компьютер выбрал недопустимый ход.
    """
    outcome = board.outcome()
    while outcome is None:
        outcome = play_turn(
            board, get_player_move, choose_move, depth, show_error
        )
    return outcome
