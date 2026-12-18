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


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_game(tmp_path / "missing.pgn")


def test_save_to_missing_folder(tmp_path):
    path = tmp_path / "missing" / "game.pgn"
    with pytest.raises(FileNotFoundError):
        save_game(chess.Board(), path)
    assert not path.exists()


def test_retry_after_save_error(tmp_path):
    board = chess.Board()
    path = tmp_path / "missing" / "game.pgn"
    commands = [f"save {path}", chess.Move.from_uci("e2e4")]
    errors = []

    def player(position):
        return commands.pop(0)

    play_turn(board, player, None, 1, errors.append)
    assert len(errors) == 1
    assert get_move_history(board) == "1. e4"


def test_empty_file(tmp_path):
    path = tmp_path / "empty.pgn"
    path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="не содержит"):
        load_game(path)


def test_illegal_move_in_file(tmp_path):
    path = tmp_path / "illegal.pgn"
    path.write_text('[Result "*"]\n\n1. e5 *', encoding="utf-8")
    with pytest.raises(ValueError, match="корректная партия"):
        load_game(path)


def test_wrong_result_in_file(tmp_path):
    path = tmp_path / "result.pgn"
    path.write_text('[Result "*"]\n\n1. e4 1-0', encoding="utf-8")
    with pytest.raises(ValueError, match="Результаты"):
        load_game(path)


def test_missing_king_in_save(tmp_path):
    board = chess.Board()
    board.remove_piece_at(chess.E1)
    path = tmp_path / "no_king.pgn"
    save_game(board, path)

    with pytest.raises(ValueError, match="Недопустимая начальная позиция"):
        load_game(path)


def test_two_games_in_one_file(tmp_path):
    path = tmp_path / "two_games.pgn"
    game = '[Result "*"]\n\n1. e4 *\n\n'
    path.write_text(game + game, encoding="utf-8")
    with pytest.raises(ValueError, match="одна корректная партия"):
        load_game(path)


@pytest.mark.parametrize("moves", [
    "1. abcd *",
    "1. e4 bad e5 *",
    "1. e4 e5 2. Nf3xyz *",
    "1. e4 e5 2. *",
    "1. e4 {незакрытый комментарий *",
    "1. e4 (1. d4 *",
    "1. e4 * e5 *",
    "1. -- *",
])
def test_corrupt_move_text(tmp_path, moves):
    path = tmp_path / "broken.pgn"
    path.write_text(f'[Result "*"]\n\n{moves}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_game(path)


def test_annotated_game(tmp_path):
    path = tmp_path / "notes.pgn"
    content = (
        '[Event "Турнир"]\n[Result "*"]\n\n'
        '1.e4! {первый ход\nбелых} (1.d4 d5) 1...e5 $1 ; ответ\n'
        '2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O *'
    )
    path.write_text(content, encoding="utf-8-sig")
    board, result = load_game(path)
    assert result == "*"
    assert get_move_history(board) == (
        "1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O"
    )


def test_save_before_first_move(tmp_path):
    path = tmp_path / "start.pgn"
    save_game(chess.Board(), path)
    board, result = load_game(path)
    assert board.fen() == chess.STARTING_FEN
    assert result == "*"
