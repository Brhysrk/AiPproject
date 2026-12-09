import chess

from cli import format_turn, render_board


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
