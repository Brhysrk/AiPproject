import chess
import pytest

from evaluate import evaluate_position
from minimax import (
    get_move_priority,
    minimax_alpha_beta,
    quiescence_search,
    get_move_notation,
    order_moves,
    evaluate_board_basic,
    get_best_move,
    choose_move,
)


def test_search_uses_position_score():
    board = chess.Board()
    board.push_san("Nf3")
    score = minimax_alpha_beta(board, 0, -1000000, 1000000, False)
    assert score == evaluate_position(board)
    assert score != evaluate_board_basic(board)


def test_minimax_rejects_negative_depth():
    board = chess.Board()
    with pytest.raises(ValueError, match="Глубина поиска"):
        minimax_alpha_beta(board, -1, -1000000, 1000000, True)
    assert board.move_stack == []


def test_move_priority_for_quiet_move():
    board = chess.Board()
    assert get_move_priority(board, board.parse_san("e4")) == 0


def test_move_priority_for_capture():
    board = chess.Board()
    board.push_san("e4")
    board.push_san("d5")
    assert get_move_priority(board, board.parse_san("exd5")) > 0


def test_get_move_notation_positive():
    """
    Позитивный тест: корректный перевод хода в нотацию (e2e4 -> e4).
    """
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")
    assert get_move_notation(board, move) == "e4"


def test_get_move_notation_negative():
    """Недопустимый ход сохраняет исходную запись UCI."""
    board = chess.Board()
    illegal_move = chess.Move.from_uci("e2e5")
    assert get_move_notation(board, illegal_move) == "e2e5"


def test_order_moves_positive():
    """В начале игры после сортировки доступны все 20 ходов."""
    board = chess.Board()
    ordered_moves = order_moves(board)
    assert isinstance(ordered_moves, list)
    assert len(ordered_moves) == 20
    assert set(ordered_moves) == set(board.legal_moves)


def test_order_moves_after_mate():
    board = chess.Board()
    for move in ["f3", "e5", "g4", "Qh4#"]:
        board.push_san(move)
    assert order_moves(board) == []


def test_evaluate_board_basic_positive():
    """
    Позитивный тест: оценка начальной доски равна 0.
    """
    board = chess.Board()
    assert evaluate_board_basic(board) == 0


def test_evaluate_board_without_white_queen():
    board = chess.Board()
    board.remove_piece_at(chess.D1)
    assert evaluate_board_basic(board) < 0


def test_evaluate_board_after_mate():
    board = chess.Board()
    for move in ["f3", "e5", "g4", "Qh4#"]:
        board.push_san(move)
    assert evaluate_board_basic(board) < 0
    assert evaluate_board_basic(board.mirror()) > 0


def test_get_best_move_negative_depth():
    """
    Негативный тест: ValueError при глубине < 1.
    """
    board = chess.Board()
    with pytest.raises(ValueError, match="Глубина поиска"):
        get_best_move(board, depth=0)


def test_get_best_move_game_over():
    """При ничьей из-за нехватки материала поиск завершается."""
    board = chess.Board("8/8/8/8/8/8/8/K6k w - - 0 1")
    assert get_best_move(board) is None


def test_find_mate_in_one_white():
    """
    Позитивный тест: поиск мата в один ход за белых (Ладья на e8).
    """
    board = chess.Board("6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1")
    best_move = get_best_move(board, depth=2)
    assert get_move_notation(board, best_move) == "Re8#"


def test_find_mate_in_one_black():
    """
    Позитивный тест: поиск мата в один ход за черных (Ладья на e1).
    """
    board = chess.Board("4r1k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1")
    best_move = get_best_move(board, depth=2)
    assert get_move_notation(board, best_move) == "Re1#"


def test_engine_handles_en_passant():
    """
    Позитивный тест: движок должен видеть взятие на проходе.
    Проверяем, что ход e5f6 генерируется нашей функцией order_moves.
    """
    board = chess.Board(
        "rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3"
    )
    available_moves = order_moves(board)
    en_passant_move = chess.Move.from_uci("e5f6")

    assert en_passant_move in available_moves
    assert board.is_en_passant(en_passant_move)


def test_position_restoration():
    """После поиска исходная позиция сохраняется."""
    board = chess.Board()
    original_fen = board.fen()
    get_best_move(board, depth=2)
    assert board.fen() == original_fen


def test_compatibility_choose_move():
    """
    Позитивный тест: функция-обертка choose_move возвращает ход.
    """
    board = chess.Board()
    move = choose_move(board, depth=1)
    assert move in board.legal_moves


def test_choose_move_rejects_negative_depth():
    board = chess.Board()
    with pytest.raises(ValueError, match="Глубина поиска"):
        choose_move(board, depth=-1)
    assert board.fen() == chess.STARTING_FEN
    assert board.move_stack == []


def test_choose_move_after_stalemate():
    board = chess.Board("k7/8/1QK5/8/8/8/8/8 b - - 0 1")
    assert board.is_stalemate()
    assert choose_move(board) is None


def test_quiescence_profitable_capture():
    """Позитивный тест: выгодное взятие ферзя пешкой."""
    board = chess.Board("4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1")
    static_score = evaluate_position(board)
    score = quiescence_search(board, -1000000, 1000000, True)
    assert score > static_score
    assert score > 0


def test_quiescence_unfavorable_trade():
    """Негативный тест: невыгодный размен ферзя за пешку отсекается."""
    board = chess.Board("3rk3/8/8/8/3p4/8/8/3QK3 w - - 0 1")
    static_score = evaluate_position(board)
    score = quiescence_search(board, -1000000, 1000000, True)
    assert score == static_score


def test_quiescence_no_captures():
    """Позитивный тест: без взятий возвращается статическая оценка."""
    board = chess.Board()
    board.push_san("Nf3")
    score = quiescence_search(board, -1000000, 1000000, False)
    assert score == evaluate_position(board)


def test_quiescence_forced_check_evasion():
    """При шахе поиск учитывает вынужденный ход Kg1."""
    board = chess.Board("7R/8/2q5/8/4B3/6K1/8/7k b - - 0 1")
    static_score = evaluate_position(board)
    score = quiescence_search(board, -1000000, 1000000, False)
    assert score > 500
    assert score > static_score


def test_quiescence_restores_board():
    """Дополнительный поиск сохраняет исходную позицию."""
    board = chess.Board("7R/8/2q5/8/4B3/6K1/8/7k b - - 0 1")
    original_fen = board.fen()
    quiescence_search(board, -1000000, 1000000, False)
    assert board.fen() == original_fen
