from io import StringIO

import chess
import pytest

from cli import format_turn, get_player_move, parse_move_input, render_board


def test_render_starting_board():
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


def test_render_board_after_capture():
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
    with pytest.raises(ValueError, match="Введите ход или команду draw"):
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
