import argparse
import os
import sys

import chess
import colorama

from game import Resignation, get_captured_pieces, get_game_statistics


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
        Глубина depth, позиция fen и путь к сохранению load.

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
    start = parser.add_mutually_exclusive_group()
    start.add_argument("--fen", help="Начальная позиция в формате FEN.")
    start.add_argument("--load", help="Путь к сохранённой партии PGN.")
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

    В цветном терминале белые фигуры ярко-белые, а чёрные — голубые.
    При перенаправлении вывода или заданном NO_COLOR цвета отключены.

    Args:
        board: Доска с текущим расположением фигур.

    Returns:
        Многострочное изображение доски с координатами и обозначениями.
    """
    use_color = (
        sys.stdout.isatty()
        and os.getenv("TERM") != "dumb"
        and not os.getenv("NO_COLOR")
    )
    board_rows = str(board).splitlines()
    lines = []
    for rank, pieces in zip(reversed(chess.RANK_NAMES), board_rows):
        if use_color:
            cells = []
            for symbol in pieces.split():
                if symbol != ".":
                    color = colorama.Fore.LIGHTWHITE_EX
                    if symbol.islower():
                        color = colorama.Fore.LIGHTCYAN_EX
                    symbol = color + symbol + colorama.Fore.RESET
                cells.append(symbol)
            pieces = " ".join(cells)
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
    """Разбирает ход UCI или команду, сохраняя регистр пути к файлу.

    Args:
        text: Строка, которую ввёл игрок.

    Returns:
        Объект хода или строка команды с её аргументом, если он задан.

    Raises:
        ValueError: Если ввод пустой, ход или команда записаны неверно.
    """
    parts = text.split(maxsplit=1)
    if not parts:
        raise ValueError("Введите ход или команду. Справка: help.")
    command = parts[0].lower()
    if command == "resign" and len(parts) == 2:
        return "resign " + parts[1].strip()
    if command == "save":
        if len(parts) == 1:
            raise ValueError("Укажите путь: save партия.pgn")
        return "save " + parts[1].strip()
    if command == "moves" and len(parts) == 2:
        return "moves " + parts[1].strip().lower()
    if command in (
        "help", "moves", "history", "undo", "draw", "quit",
        "captured", "stats", "resign",
    ):
        if len(parts) > 1:
            raise ValueError(f"Команда {command} не принимает аргументы.")
        return command

    try:
        return chess.Move.from_uci(text.strip().lower())
    except chess.InvalidMoveError as error:
        raise ValueError(
            "Неверный формат хода. Введите, например, e2e4 или e7e8q."
        ) from error


def get_player_move(board: chess.Board) -> chess.Move | str:
    """Показывает позицию и запрашивает ход после просмотра подсказок.

    Args:
        board: Доска с текущей позицией, очередью и номером хода.

    Returns:
        Ход или команда draw, undo, resign либо save для игрового модуля.

    Raises:
        ValueError: Если игрок неверно указал ход, команду или клетку.
        SystemExit: Если игрок ввёл quit.
        EOFError: Если поток ввода закончился.
        KeyboardInterrupt: Если пользователь прервал ввод.
    """
    print(render_board(board))
    if board.move_stack:
        print(format_last_move(board))
    print(format_turn(board))
    while True:
        text = input("Введите ход (e2e4) или команду (help — справка): ")
        action = parse_move_input(text)
        if action == "help":
            print(format_help())
        elif action == "history":
            from game import get_move_history

            print(get_move_history(board) or "В истории нет ходов.")
        elif action == "captured":
            pieces = get_captured_pieces(board)
            sides = [(chess.WHITE, "Белые"), (chess.BLACK, "Чёрные")]
            for color, name in sides:
                lost = [p.symbol() for p in pieces if p.color == color]
                print(f"{name} потеряли: {' '.join(lost) or 'нет потерь'}")
        elif action == "stats":
            stats = get_game_statistics(board)
            print(f"Полуходы: {stats['moves']}, взятия: {stats['captures']}, "
                  f"шахи: {stats['checks']}, рокировки: {stats['castles']}")
        elif action == "moves":
            print(format_legal_moves(board))
        elif isinstance(action, str) and action.startswith("moves "):
            print(format_legal_moves(board, action[6:]))
        elif action == "quit":
            print("Выход из игры.")
            raise SystemExit(0)
        else:
            return action


def format_help() -> str:
    """Формирует краткую справку по вводу хода.

    Returns:
        Примеры ходов и список команд.
    """
    return (
        "Введите ход в формате UCI: исходная и конечная клетки подряд, "
        "например e2e4.\n"
        "При превращении пешки добавьте букву фигуры: q — ферзь, "
        "r — ладья, b — слон, n — конь. Например, e7e8q.\n"
        "help — показать справку.\n"
        "moves — все допустимые ходы, moves e2 — ходы с клетки e2.\n"
        "history — история ходов.\n"
        "captured — потери белых и чёрных.\n"
        "stats — число полуходов, взятий, шахов и рокировок.\n"
        "resign — сдаться, resign итог.pgn — сдаться и записать итог.\n"
        "undo — отменить последний ход игрока и ответ компьютера.\n"
        "draw — заявить ничью.\n"
        "save Моя партия.pgn — сохранить партию в указанный файл.\n"
        "quit — выйти из игры."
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


def format_result(outcome: chess.Outcome | Resignation) -> str:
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

    if isinstance(outcome, Resignation):
        loser = "Чёрные" if outcome.winner == chess.WHITE else "Белые"
        return f"{result}. {loser} сдались."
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


def show_game_result(
    board: chess.Board, outcome: chess.Outcome | Resignation
) -> None:
    """Выводит конечную позицию, последний ход и итог партии.

    Args:
        board: Доска после завершения партии.
        outcome: Результат из run_game(), включая заявленную ничью.
    """
    print(render_board(board))
    print(format_last_move(board))
    print(format_result(outcome))


def show_saved_result(board: chess.Board, result: str) -> None:
    """Показывает итог из PGN, если причина завершения неизвестна.

    Args:
        board: Конечная позиция сохранённой партии.
        result: Счёт завершённой партии из PGN.
    """
    outcome = board.outcome(claim_draw=True)
    if outcome is not None and outcome.result() == result:
        show_game_result(board, outcome)
        return

    results = {
        "1-0": "Победили белые.",
        "0-1": "Победили чёрные.",
        "1/2-1/2": "Ничья.",
    }
    print(render_board(board))
    print(format_last_move(board))
    print(results[result])


def show_error(message: str) -> None:
    """Выводит ошибку хода или сохранения перед повторным запросом.

    Args:
        message: Текст ошибки из игрового модуля.
    """
    print(f"Ошибка: {message}")


def main(args: list[str] | None = None) -> int:
    """Запускает новую партию или открывает сохранение.

    Args:
        args: Аргументы запуска без имени программы или None для консоли.

    Returns:
        Код выхода 0 при завершении игры или 1 при ошибке запуска.

    Raises:
        SystemExit: При выводе справки, ошибке аргументов или команде quit.
    """
    options = parse_arguments(args)
    colorama.just_fix_windows_console()
    try:
        from game import load_game, run_game
        from minimax import choose_move
    except ImportError as error:
        print(f"Не удалось подключить модули игры: {error}")
        return 1

    try:
        if options.load is not None:
            board, result = load_game(options.load)
            if not board.is_valid():
                raise ValueError("Недопустимая позиция в сохранении.")
            if result != "*":
                show_saved_result(board, result)
                return 0
        else:
            board = create_board(options.fen)

        outcome = run_game(
            board, get_player_move, choose_move, options.depth, show_error
        )
        show_game_result(board, outcome)
    except OSError as error:
        print(f"Не удалось открыть сохранение: {error}")
        return 1
    except ValueError as error:
        show_error(str(error))
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nВыход из игры.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
