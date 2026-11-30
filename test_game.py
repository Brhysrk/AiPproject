import chess
import pytest

from game import apply_move


def test_apply_legal_move():
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")

    apply_move(board, move)

    assert board.piece_at(chess.E2) is None
    assert board.piece_at(chess.E4) == chess.Piece(chess.PAWN, chess.WHITE)
    assert board.turn == chess.BLACK


def test_reject_illegal_move():
    board = chess.Board()
    starting_position = board.fen()
    move = chess.Move.from_uci("e2e5")

    with pytest.raises(ValueError, match="Недопустимый ход: e2e5"):
        apply_move(board, move)

    assert board.fen() == starting_position
    assert board.move_stack == []
