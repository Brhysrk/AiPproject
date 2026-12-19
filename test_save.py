import chess
import pytest

from game import (
    get_move_history, load_game, play_turn, resign_game, resume_game,
    save_game,
)


def test_empty_history():
    assert get_move_history(chess.Board()) == ""


def test_save_and_load(tmp_path):
    board = chess.Board()
    board.push_san("e4")
    board.push_san("e5")
    path = tmp_path / "моя партия.pgn"

    save_game(board, path)
    restored, result = load_game(path)

    assert result == "*"
    assert restored.fen() == board.fen()
    assert get_move_history(restored) == "1. e4 e5"


def test_resume_black_turn(tmp_path):
    board = chess.Board()
    board.push_san("e4")
    path = tmp_path / "game.pgn"
    save_game(board, path)

    def computer(position, depth):
        assert position.turn == chess.BLACK
        return chess.Move.from_uci("e7e5")

    def player(position):
        assert get_move_history(position) == "1. e4 e5"
        return "resign"

    result = resume_game(path, player, computer, 1)
    assert result.winner == chess.BLACK


def test_cannot_resume_after_resignation(tmp_path):
    board = chess.Board()
    path = tmp_path / "finished.pgn"
    save_game(board, path, resign_game(board))

    with pytest.raises(ValueError, match="Партия уже завершена"):
        resume_game(path, None, None, 1)