import chess
import pytest

from evaluate import (
    doubled_penalty,
    evaluate_position,
    isolated_penalty,
    king_shield,
    passed_bonus,
    pawn_file_counts,
    piece_value,
    score_king_safety,
    score_material,
    score_pawn_structure,
    score_piece_activity,
    square_bonus,
)

WHITE_QUEEN = "4k3/8/8/8/8/8/8/3QK3 w - - 0 1"
BLACK_QUEEN = "4k3/8/8/8/8/8/8/3qK3 w - - 0 1"


def test_piece_value_queen():
    queen = chess.Piece(chess.QUEEN, chess.WHITE)

    assert piece_value(queen) == 900


def test_piece_value_for_empty_square():
    assert piece_value(None) == 0


def test_piece_value_rejects_other_object():
    with pytest.raises(TypeError, match="chess.Piece"):
        piece_value("Q")


def test_square_bonus_in_center():
    assert square_bonus(chess.D4) == 9


def test_square_bonus_on_edge():
    assert square_bonus(chess.A1) == 0
    assert square_bonus(chess.H8) == 0


@pytest.mark.parametrize("square", [-1, 64])
def test_square_bonus_rejects_number_outside_board(square):
    with pytest.raises(ValueError, match="вне доски"):
        square_bonus(square)


def test_score_material_extra_white_queen():
    assert score_material(chess.Board(WHITE_QUEEN)) == 900


def test_score_material_extra_black_queen():
    assert score_material(chess.Board(BLACK_QUEEN)) == -900


def test_score_material_starting_position():
    assert score_material(chess.Board()) == 0


def test_activity_knight_in_center_beats_corner():
    center = chess.Board("7k/8/8/8/3N4/8/8/K7 w - - 0 1")
    corner = chess.Board("7k/8/8/8/8/8/8/N6K w - - 0 1")

    assert score_piece_activity(center) > score_piece_activity(corner)


def test_activity_black_knight_in_center_is_negative():
    board = chess.Board("k7/8/8/8/3n4/8/8/7K w - - 0 1")

    assert score_piece_activity(board) < 0


def test_pawn_file_counts_groups_pawns():
    squares = {chess.C2, chess.C3, chess.H2}

    assert pawn_file_counts(squares) == [0, 0, 2, 0, 0, 0, 0, 1]


def test_pawn_file_counts_without_pawns():
    assert pawn_file_counts(set()) == [0] * 8


def test_doubled_penalty_for_two_pawns_on_file():
    assert doubled_penalty({chess.C2, chess.C3}) == 12


def test_doubled_penalty_without_doubled_pawns():
    assert doubled_penalty({chess.C2, chess.D3}) == 0


def test_isolated_penalty_for_lone_pawn():
    assert isolated_penalty({chess.C2}) == 15


def test_isolated_penalty_with_neighbour():
    assert isolated_penalty({chess.C2, chess.D3}) == 0


def test_passed_bonus_for_free_pawn():
    assert passed_bonus(chess.E7, chess.WHITE, set()) == 90


def test_passed_bonus_blocked_by_enemy_pawn():
    assert passed_bonus(chess.E4, chess.WHITE, {chess.D6}) == 0


def test_passed_bonus_uses_black_direction():
    assert passed_bonus(chess.E2, chess.BLACK, set()) == 90


def test_pawn_structure_penalises_doubled_pawns():
    doubled = chess.Board("7k/8/8/8/8/2P5/2P5/K7 w - - 0 1")
    single = chess.Board("7k/8/8/8/8/2P5/8/K7 w - - 0 1")

    assert score_pawn_structure(doubled) < score_pawn_structure(single)


def test_pawn_structure_rewards_passed_pawn():
    far = chess.Board("7k/4P3/8/8/8/8/8/K7 w - - 0 1")
    near = chess.Board("7k/8/8/8/8/8/4P3/K7 w - - 0 1")

    assert score_pawn_structure(far) > score_pawn_structure(near)


def test_pawn_structure_mirror_changes_sign():
    board = chess.Board("7k/5pp1/8/2P5/8/8/1P6/K7 w - - 0 1")

    assert score_pawn_structure(board.mirror()) == -score_pawn_structure(board)


def test_king_shield_counts_covering_pawns():
    board = chess.Board("6k1/8/8/8/8/8/5PPP/6K1 w - - 0 1")

    assert king_shield(board, chess.WHITE) == 3


def test_king_shield_ignores_pawns_behind_king():
    board = chess.Board("6k1/8/8/8/8/8/8/5PPK w - - 0 1")

    assert king_shield(board, chess.WHITE) == 0


def test_king_shield_uses_black_direction():
    board = chess.Board("6k1/5ppp/8/8/8/8/8/6K1 w - - 0 1")

    assert king_shield(board, chess.BLACK) == 3


def test_king_shield_for_side_without_king():
    board = chess.Board("8/8/8/8/8/8/8/6K1 w - - 0 1")

    assert king_shield(board, chess.BLACK) == 0


def test_score_king_safety_rewards_shielded_king():
    safe = chess.Board("6k1/8/8/8/8/8/5PPP/6K1 w - - 0 1")
    open_king = chess.Board("6k1/8/8/8/8/8/8/6K1 w - - 0 1")

    assert score_king_safety(safe) > score_king_safety(open_king)


def test_score_king_safety_mirror_changes_sign():
    board = chess.Board("6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 1")

    assert score_king_safety(board.mirror()) == -score_king_safety(board)


def test_evaluate_position_rewards_white_queen():
    assert evaluate_position(chess.Board(WHITE_QUEEN)) > 0


def test_evaluate_position_rewards_black_queen():
    assert evaluate_position(chess.Board(BLACK_QUEEN)) < 0


def test_evaluate_position_ignores_turn():
    white = chess.Board("4k3/8/8/8/8/8/8/3QK3 w - - 0 1")
    black = chess.Board("4k3/8/8/8/8/8/8/3QK3 b - - 0 1")

    assert evaluate_position(white) == evaluate_position(black)


def test_evaluate_position_mirror_changes_sign():
    board = chess.Board(
        "r3k2r/ppp2ppp/8/8/8/3N4/PPP2PPP/R3K2R w KQkq - 0 1"
    )

    assert evaluate_position(board.mirror()) == -evaluate_position(board)


def test_evaluate_position_keeps_board():
    board = chess.Board()
    position = board.fen()

    evaluate_position(board)

    assert board.fen() == position


def test_evaluate_position_rejects_other_object():
    with pytest.raises(TypeError, match="chess.Board"):
        evaluate_position(chess.STARTING_FEN)
