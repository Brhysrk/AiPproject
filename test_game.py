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


def test_en_passant_and_undo():
    board = chess.Board()
    for move in ["e4", "a6", "e5", "d5", "exd6", "cxd6"]:
        board.push_san(move)
    original = board.fen()
    assert get_captured_pieces(board) == [
        chess.Piece(chess.PAWN, chess.BLACK),
        chess.Piece(chess.PAWN, chess.WHITE),
    ]
    assert get_game_statistics(board)["captures"] == 2
    assert board.fen() == original
    undo_last_turn(board)
    assert get_captured_pieces(board) == []
    assert get_game_statistics(board) == {
        "moves": 4, "captures": 0, "checks": 0, "castles": 0,
    }


def test_castling_with_check():
    board = chess.Board("5k2/8/8/8/8/8/8/4K2R w K - 0 1")
    board.push_san("O-O+")
    assert get_game_statistics(board) == {
        "moves": 1, "captures": 0, "checks": 1, "castles": 1,
    }


@pytest.mark.parametrize("moves", [["e4"], ["e4", "e5"]])
def test_undo_last_turn(moves):
    board = chess.Board()
    for move in moves:
        board.push_san(move)
    undo_last_turn(board)
    assert board.fen() == chess.STARTING_FEN
    assert board.move_stack == []


def test_undo_without_white_move():
    board = chess.Board()
    board.turn = chess.BLACK
    board.push_san("e5")
    previous = board.fen()
    with pytest.raises(ValueError, match="Нет хода игрока"):
        undo_last_turn(board)
    assert board.fen() == previous
    assert len(board.move_stack) == 1


def test_player_replaces_move_after_undo():
    board = chess.Board()
    board.push_san("e4")
    board.push_san("e5")
    commands = iter(["undo", "undo", chess.Move.from_uci("d2d4")])
    errors = []
    play_turn(board, lambda position: next(commands), None, 1, errors.append)
    assert errors == ["Нет хода игрока для отмены"]
    assert board.move_stack == [chess.Move.from_uci("d2d4")]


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
    outcome = claim_draw(board)
    assert outcome.termination == chess.Termination.THREEFOLD_REPETITION


def test_reject_draw_claim():
    with pytest.raises(ValueError, match="Нет оснований"):
        claim_draw(chess.Board())


def test_retry_player_move():
    board = chess.Board()
    inputs = iter(["draw", "e2e5", "e2e4"])
    errors = []

    def player(position):
        value = next(inputs)
        if value == "draw":
            return value
        return chess.Move.from_uci(value)

    assert play_turn(board, player, None, 2, errors.append) is None
    assert errors == ["Нет оснований для ничьей", "Недопустимый ход: e2e5"]
    assert board.move_stack == [chess.Move.from_uci("e2e4")]


def test_game_stops_after_player_mate():
    board = chess.Board()
    for move in ["e4", "e5", "Bc4", "Nc6"]:
        board.push_san(move)
    moves = iter(["Qh5", "Qxf7#"])

    def player(position):
        return position.parse_san(next(moves))

    def computer(position, depth):
        assert depth == 2
        return position.parse_san("Nf6")

    result = run_game(board, player, computer, 2)
    assert result.winner == chess.WHITE
    assert board.is_checkmate()
    assert run_game(board, None, None, 2) == result


def test_game_stops_on_draw_claim():
    board = chess.Board()
    for move in ["Nf3", "Nf6", "Ng1", "Ng8"] * 2:
        board.push_san(move)

    def player(position):
        return "draw"

    result = run_game(board, player, None, 2)
    assert result.termination == chess.Termination.THREEFOLD_REPETITION
