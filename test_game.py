import chess
import pytest

from game import apply_move, claim_draw


def test_apply_legal_move():
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")

    assert apply_move(board, move) is None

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


def test_checkmate():
    board = chess.Board()
    for move in ["f3", "e5", "g4"]:
        board.push_san(move)
    outcome = apply_move(board, chess.Move.from_uci("d8h4"))
    assert outcome.termination == chess.Termination.CHECKMATE
    assert outcome.winner == chess.BLACK


def test_stalemate():
    board = chess.Board("k7/2Q5/2K5/8/8/8/8/8 w - - 0 1")
    outcome = apply_move(board, chess.Move.from_uci("c7b6"))
    assert outcome.termination == chess.Termination.STALEMATE
    assert outcome.winner is None
    with pytest.raises(ValueError, match="Партия уже завершена"):
        claim_draw(board)


def test_claim_repetition():
    board = chess.Board()
    for move in ["g1f3", "g8f6", "f3g1", "f6g8"] * 2:
        assert apply_move(board, chess.Move.from_uci(move)) is None
    assert claim_draw(board).termination == chess.Termination.THREEFOLD_REPETITION


def test_reject_draw_claim():
    with pytest.raises(ValueError, match="Нет оснований"):
        claim_draw(chess.Board())
