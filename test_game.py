import chess
import pytest

from game import (
    apply_move, claim_draw, get_captured_pieces, get_game_statistics,
    play_turn, resign_game, run_game, undo_last_turn,
)


def test_resign_on_black_turn():
    board = chess.Board()
    board.push_san("e4")
    assert resign_game(board).result() == "1-0"
    assert len(board.move_stack) == 1


def test_cannot_resign_after_mate():
    board = chess.Board()
    for move in ["f3", "e5", "g4", "Qh4#"]:
        board.push_san(move)
    with pytest.raises(ValueError):
        resign_game(board)


def test_capture_pawn():
    board = chess.Board()
    board.push_san("e4")
    board.push_san("d5")
    board.push_san("exd5")

    black_pawn = chess.Piece(chess.PAWN, chess.BLACK)
    assert get_captured_pieces(board) == [black_pawn]
    assert get_game_statistics(board)["captures"] == 1


def test_no_captures_at_start():
    board = chess.Board()
    assert get_captured_pieces(board) == []
    stats = get_game_statistics(board)
    assert stats["captures"] == 0
    assert stats["moves"] == 0


def test_castling():
    board = chess.Board()
    for move in ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "O-O"]:
        board.push_san(move)
    assert get_game_statistics(board)["castles"] == 1


def test_undo_last_turn():
    board = chess.Board()
    board.push_san("e4")
    board.push_san("e5")

    undo_last_turn(board)

    assert board.fen() == chess.STARTING_FEN
    assert board.move_stack == []


def test_undo_before_reply():
    board = chess.Board()
    board.push_san("e4")
    undo_last_turn(board)
    assert board.fen() == chess.STARTING_FEN


def test_undo_empty_history():
    board = chess.Board()
    with pytest.raises(ValueError, match="Нет хода игрока"):
        undo_last_turn(board)
    assert board.fen() == chess.STARTING_FEN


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


def test_reject_black_move_on_white_turn():
    board = chess.Board()
    with pytest.raises(ValueError, match="Недопустимый ход"):
        apply_move(board, chess.Move.from_uci("e7e5"))
    assert board.turn == chess.WHITE


def test_reject_unknown_command():
    board = chess.Board()
    with pytest.raises(ValueError, match="Недопустимый ход"):
        apply_move(board, "unknown")
    assert board.move_stack == []


def test_claim_repetition():
    board = chess.Board()
    for move in ["g1f3", "g8f6", "f3g1", "f6g8"] * 2:
        assert apply_move(board, chess.Move.from_uci(move)) is None
    outcome = claim_draw(board)
    assert outcome.termination == chess.Termination.THREEFOLD_REPETITION


def test_reject_draw_claim():
    with pytest.raises(ValueError, match="Нет оснований"):
        claim_draw(chess.Board())


def test_retry_player_move():
    board = chess.Board()
    moves = ["e2e5", "e2e4"]
    errors = []

    def player(position):
        return chess.Move.from_uci(moves.pop(0))

    play_turn(board, player, None, 1, errors.append)
    assert errors == ["Недопустимый ход: e2e5"]
    assert board.peek().uci() == "e2e4"


def test_reject_illegal_computer_move():
    board = chess.Board()
    board.push_san("e4")

    def computer(position, depth):
        return chess.Move.from_uci("e7e4")

    with pytest.raises(ValueError, match="Недопустимый ход: e7e4"):
        run_game(board, None, computer, 1)
    assert board.turn == chess.BLACK
    assert len(board.move_stack) == 1


def test_game_stops_after_resignation():
    board = chess.Board()

    def player(position):
        return "resign"

    result = run_game(board, player, None, 1)
    assert result.winner == chess.BLACK
    assert board.move_stack == []


def test_finished_game_needs_no_moves():
    board = chess.Board()
    for move in ["f3", "e5", "g4", "Qh4#"]:
        board.push_san(move)

    result = run_game(board, None, None, 1)
    assert result.winner == chess.BLACK
    assert get_game_statistics(board)["checks"] == 1
