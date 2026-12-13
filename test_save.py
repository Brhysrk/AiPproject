import chess
import pytest

from game import (
    claim_draw, get_move_history, load_game, play_turn, resume_game, save_game,
)


def test_move_history():
    board = chess.Board()
    assert get_move_history(board) == ""
    for move in ["e4", "e5", "Nf3"]:
        board.push_san(move)
    position = board.fen()
    moves = board.move_stack.copy()
    assert get_move_history(board) == "1. e4 e5 2. Nf3"
    assert board.fen() == position
    assert board.move_stack == moves


def test_saved_history_starting_with_black(tmp_path):
    board = chess.Board("4k3/4p3/8/8/8/8/4P3/4K3 b - - 0 17")
    board.push_san("e5")
    board.push_san("e4")
    path = tmp_path / "history.pgn"
    save_game(board, path)
    restored, _ = load_game(path)
    assert get_move_history(restored) == get_move_history(board)
    assert get_move_history(restored) == "17...e5 18. e4"


def test_save_during_turn(tmp_path):
    path = tmp_path / "моя партия.pgn"
    board = chess.Board()
    commands = iter([f"save {path}", chess.Move.from_uci("e2e4")])
    play_turn(board, lambda position: next(commands), None, 1)
    restored, result = load_game(path)
    assert restored.fen() == chess.Board().fen()
    assert result == "*"
    assert board.turn == chess.BLACK


def test_resume_black_turn(tmp_path):
    path = tmp_path / "game.pgn"
    board = chess.Board()
    for move in ["f3", "e5", "g4"]:
        board.push_san(move)
    save_game(board, path)

    def computer(position, depth):
        assert position.move_stack == board.move_stack
        return position.parse_san("Qh4#")

    assert resume_game(path, None, computer, 1).winner == chess.BLACK


def test_saved_draw(tmp_path):
    path = tmp_path / "draw.pgn"
    board = chess.Board()
    for move in ["Nf3", "Nf6", "Ng1", "Ng8"] * 2:
        board.push_san(move)
    save_game(board, path, claim_draw(board))
    with pytest.raises(ValueError, match="завершена"):
        resume_game(path, None, None, 1)


@pytest.mark.parametrize("content", ["", "ошибка", '[Result "*"]\n\n1. e5 *'])
def test_invalid_save(tmp_path, content):
    path = tmp_path / "broken.pgn"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_game(path)
