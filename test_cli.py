import sys
from io import StringIO

import chess
import pytest

from cli import (
    create_board,
    format_help,
    format_last_move,
    format_legal_moves,
    format_result,
    format_turn,
    get_player_move,
    main,
    parse_arguments,
    parse_move_input,
    render_board,
    show_game_result,
)


def test_default_arguments():
    args = parse_arguments([])

    assert args.depth == 3
    assert args.fen is None
    assert args.load is None
    assert create_board(args.fen).fen() == chess.STARTING_FEN


def test_custom_arguments():
    fen = "4k3/4p3/8/8/8/8/4P3/4K3 b - - 0 17"
    args = parse_arguments(["--depth", "1", "--fen", fen])

    assert args.depth == 1
    assert create_board(args.fen).fen() == fen


@pytest.mark.parametrize(
    ("value", "message"),
    [("0", "не менее 1"), ("-2", "не менее 1"), ("1.5", "целым числом")],
)
def test_invalid_depth(value, message, capsys):
    with pytest.raises(SystemExit) as error:
        parse_arguments(["--depth", value])

    assert error.value.code == 2
    assert message in capsys.readouterr().err


def test_invalid_fen_format():
    with pytest.raises(ValueError, match="Неверный формат FEN"):
        create_board("invalid fen")


def test_invalid_board_position():
    with pytest.raises(ValueError, match="Недопустимая шахматная позиция"):
        create_board("8/8/8/8/8/8/8/8 w - - 0 1")


def test_render_starting_board(monkeypatch):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    lines = render_board(chess.Board()).splitlines()

    assert lines[:9] == [
        "8 r n b q k b n r",
        "7 p p p p p p p p",
        "6 . . . . . . . .",
        "5 . . . . . . . .",
        "4 . . . . . . . .",
        "3 . . . . . . . .",
        "2 P P P P P P P P",
        "1 R N B Q K B N R",
        "  a b c d e f g h",
    ]
    assert "пустая клетка" in lines[10]


def test_render_board_after_capture(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    board = chess.Board()
    for move in ("e4", "d5", "exd5"):
        board.push_san(move)
    position = board.fen()

    lines = render_board(board).splitlines()

    assert lines[1] == "7 p p p . p p p p"
    assert lines[3] == "5 . . . P . . . ."
    assert lines[4] == "4 . . . . . . . ."
    assert lines[6] == "2 P P P P . P P P"
    assert board.fen() == position


def test_board_colors_only_cover_pieces(monkeypatch):
    board = chess.Board()
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.delenv("NO_COLOR", raising=False)
    colored = render_board(board)

    monkeypatch.setenv("NO_COLOR", "1")
    plain = render_board(board)
    assert "\033[" not in plain
    assert colored.count("\033[97m") == 16
    assert colored.count("\033[96m") == 16
    for piece in "KQRBNPkqrbnp":
        code = 97 if piece.isupper() else 96
        colored = colored.replace(f"\033[{code}m{piece}\033[39m", piece)
    assert colored == plain


def test_plain_board_in_dumb_terminal(monkeypatch):
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setenv("TERM", "dumb")
    monkeypatch.delenv("NO_COLOR", raising=False)

    assert "\033[" not in render_board(chess.Board())


def test_format_first_white_turn():
    assert format_turn(chess.Board()) == "Ход 1. Очередь: белые. Шаха нет."


def test_format_first_black_turn():
    board = chess.Board()
    board.push_san("e4")

    assert format_turn(board) == "Ход 1. Очередь: чёрные. Шаха нет."


def test_format_turn_after_black_move():
    board = chess.Board()
    board.push_san("e4")
    board.push_san("e5")

    assert format_turn(board) == "Ход 2. Очередь: белые. Шаха нет."


def test_format_turn_in_check():
    board = chess.Board("k7/8/8/8/8/8/4r3/4K3 w - - 0 12")

    assert format_turn(board) == "Ход 12. Очередь: белые. Шах."


@pytest.mark.parametrize(
    ("text", "uci"),
    [("e2e4", "e2e4"), (" \tE7E8Q  ", "e7e8q")],
)
def test_parse_move_input(text, uci):
    assert parse_move_input(text) == chess.Move.from_uci(uci)


def test_parse_draw_command():
    assert parse_move_input("  DRAW ") == "draw"


@pytest.mark.parametrize("text", ["", " \t "])
def test_reject_empty_input(text):
    with pytest.raises(ValueError, match="Введите ход или команду"):
        parse_move_input(text)


@pytest.mark.parametrize("text", ["e2e9", "e2 e4"])
def test_reject_invalid_move_format(text):
    with pytest.raises(ValueError, match="Неверный формат хода"):
        parse_move_input(text)


def test_get_player_move_prints_position_and_reads_move(monkeypatch, capsys):
    board = chess.Board()
    monkeypatch.setattr("sys.stdin", StringIO("e2e4\n"))

    assert get_player_move(board) == chess.Move.from_uci("e2e4")

    output = capsys.readouterr().out
    assert "  a b c d e f g h" in output
    assert "Ход 1. Очередь: белые. Шаха нет." in output
    assert "Введите ход" in output
    assert board.move_stack == []


def test_get_player_move_returns_draw_command(monkeypatch):
    monkeypatch.setattr("sys.stdin", StringIO("draw\n"))

    assert get_player_move(chess.Board()) == "draw"


def test_get_player_move_raises_for_invalid_input(monkeypatch):
    monkeypatch.setattr("sys.stdin", StringIO("e2e9\n"))

    with pytest.raises(ValueError, match="Неверный формат хода"):
        get_player_move(chess.Board())


def test_format_help():
    help_text = format_help()

    assert "UCI" in help_text
    assert "e2e4" in help_text
    assert "e7e8q" in help_text
    assert "draw" in help_text


def test_format_legal_moves_in_starting_position():
    text = format_legal_moves(chess.Board())
    moves = text.removeprefix("Допустимые ходы: ").split(", ")

    assert len(moves) == 20
    assert "e2e4" in moves
    assert "g1f3" in moves
    assert "e2e5" not in moves


def test_format_legal_moves_filters_by_square():
    assert format_legal_moves(chess.Board(), " E2 ") == (
        "Допустимые ходы: e2e3, e2e4"
    )


def test_format_legal_moves_for_blocked_piece():
    assert format_legal_moves(chess.Board(), "a1") == (
        "С клетки a1 нет допустимых ходов."
    )


def test_format_legal_moves_in_checkmate():
    board = chess.Board("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1")

    assert format_legal_moves(board) == "Допустимых ходов нет."


@pytest.mark.parametrize("square", ["i9", " "])
def test_format_legal_moves_rejects_invalid_square(square):
    with pytest.raises(ValueError, match="Неверное обозначение клетки"):
        format_legal_moves(chess.Board(), square)


def test_format_legal_moves_preserves_board():
    board = chess.Board()
    board.push_san("e4")
    position = board.fen()
    history = board.move_stack.copy()

    format_legal_moves(board)
    format_legal_moves(board, "e7")

    assert board.fen() == position
    assert board.move_stack == history


@pytest.mark.parametrize(
    ("winner", "color"), [(chess.WHITE, "белые"), (chess.BLACK, "чёрные")]
)
def test_format_checkmate(winner, color):
    outcome = chess.Outcome(chess.Termination.CHECKMATE, winner)

    assert format_result(outcome) == f"Победили {color}. Мат."


@pytest.mark.parametrize(
    ("termination", "reason"),
    [
        (chess.Termination.STALEMATE, "Пат"),
        (chess.Termination.INSUFFICIENT_MATERIAL, "Недостаточно материала"),
        (chess.Termination.THREEFOLD_REPETITION, "Троекратное повторение"),
        (chess.Termination.FIVEFOLD_REPETITION, "Пятикратное повторение"),
        (chess.Termination.FIFTY_MOVES, "Правило 50 ходов"),
        (chess.Termination.SEVENTYFIVE_MOVES, "Правило 75 ходов"),
    ],
)
def test_format_draw(termination, reason):
    result = format_result(chess.Outcome(termination, None))

    assert result.startswith("Ничья.")
    assert reason in result


def test_format_last_move_without_history():
    assert format_last_move(chess.Board()) == "В истории нет ходов."


def test_format_last_move_for_both_colors():
    board = chess.Board("4k3/8/8/8/8/8/4P3/4K3 w - - 0 12")
    board.push_uci("e2e4")
    assert format_last_move(board) == "Последний ход 12 (белые): e2e4."

    board.push_uci("e8d7")
    assert format_last_move(board) == "Последний ход 12 (чёрные): e8d7."
    assert len(board.move_stack) == 2


def test_show_game_result_for_claimed_draw(capsys):
    board = chess.Board()
    for move in ["Nf3", "Nf6", "Ng1", "Ng8"] * 2:
        board.push_san(move)
    assert board.outcome() is None
    outcome = board.outcome(claim_draw=True)

    show_game_result(board, outcome)

    assert capsys.readouterr().out == (
        f"{render_board(board)}\n"
        "Последний ход 4 (чёрные): f6g8.\n"
        "Ничья. Троекратное повторение позиции.\n"
    )


def test_load_excludes_fen():
    with pytest.raises(SystemExit) as error:
        parse_arguments(["--load", "game.pgn", "--fen", chess.STARTING_FEN])
    assert error.value.code == 2


def test_save_path_and_undo():
    assert parse_move_input(" SAVE  Моя Игра.pgn ") == "save Моя Игра.pgn"
    assert parse_move_input("UNDO") == "undo"
    with pytest.raises(ValueError, match="Укажите путь"):
        parse_move_input("save  ")


def test_hints_do_not_use_a_turn(monkeypatch, capsys):
    board = chess.Board()
    commands = "help\nmoves\nmoves e2\ne2e4\n"
    monkeypatch.setattr("sys.stdin", StringIO(commands))

    assert get_player_move(board) == chess.Move.from_uci("e2e4")
    output = capsys.readouterr().out
    assert format_help() in output
    assert format_legal_moves(board) in output
    assert "Допустимые ходы: e2e3, e2e4" in output
    assert not board.move_stack


def test_stats_and_resign(monkeypatch, capsys, tmp_path):
    from cli import main
    from game import load_game

    path = tmp_path / "итог партии.pgn"
    commands = StringIO(f"stats\ncaptured\nresign {path}\n")
    monkeypatch.setattr("sys.stdin", commands)
    assert main([]) == 0
    output = capsys.readouterr().out
    assert "Полуходы: 0" in output
    assert "Белые потеряли: нет потерь" in output
    assert "Победили чёрные. Белые сдались." in output
    board, result = load_game(path)
    assert result == "0-1"
    assert board.move_stack == []


def test_quit(monkeypatch):
    monkeypatch.setattr("sys.stdin", StringIO("quit\n"))
    with pytest.raises(SystemExit) as error:
        get_player_move(chess.Board())
    assert error.value.code == 0


def test_history_before_move(monkeypatch, capsys):
    pytest.importorskip("game")
    board = chess.Board()
    board.push_san("e4")
    board.push_san("e5")
    monkeypatch.setattr("sys.stdin", StringIO("history\ng1f3\n"))

    assert get_player_move(board) == chess.Move.from_uci("g1f3")
    assert "1. e4 e5" in capsys.readouterr().out


def test_load_finished_game(tmp_path, capsys):
    pytest.importorskip("game")
    pytest.importorskip("minimax")
    path = tmp_path / "Моя партия.pgn"
    path.write_text('[Result "0-1"]\n\n1. e4 e5 0-1\n', encoding="utf-8")

    assert main(["--load", str(path)]) == 0
    output = capsys.readouterr().out
    assert "Победили чёрные." in output
    assert "Последний ход 1 (чёрные): e7e5." in output
    assert "Введите ход" not in output


def test_missing_save(tmp_path, capsys):
    pytest.importorskip("game")
    pytest.importorskip("minimax")
    assert main(["--load", str(tmp_path / "missing.pgn")]) == 1
    assert "Не удалось открыть сохранение" in capsys.readouterr().out
