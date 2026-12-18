import chess
import pytest

from evaluate import (
    ENDGAME,
    MIDDLEGAME,
    OPENING,
    STAGE_WEIGHTS,
    doubled_penalty,
    evaluate_position,
    game_stage,
    heavy_material,
    isolated_penalty,
    king_shield,
    passed_bonus,
    pawn_file_counts,
    piece_value,
    resolve_weights,
    score_king_safety,
    score_material,
    score_pawn_structure,
    score_piece_activity,
    square_bonus,
    stage_weights,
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
    board = chess.Board("8/8/3PP3/3K4/8/8/8/7k w - - 0 1")

    assert king_shield(board, chess.WHITE) == 2


def test_king_shield_ignores_pawns_behind_king():
    board = chess.Board("8/8/8/3K4/3PP3/8/8/7k w - - 0 1")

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


def test_stage_weights_for_every_stage():
    for stage in (OPENING, MIDDLEGAME, ENDGAME):
        weights = stage_weights(stage)

        assert set(weights) == {
            "activity", "passed", "doubled", "isolated", "shield"
        }


def test_stage_weights_rejects_unknown_stage():
    with pytest.raises(ValueError, match="Неизвестная стадия"):
        stage_weights("blitz")


def test_stage_tables_differ():
    assert stage_weights(OPENING)["passed"] != stage_weights(ENDGAME)["passed"]
    assert stage_weights(ENDGAME)["shield"] < stage_weights(OPENING)["shield"]


def test_resolve_weights_defaults_to_middlegame():
    assert resolve_weights(None) == STAGE_WEIGHTS[MIDDLEGAME]


def test_resolve_weights_rejects_incomplete_table():
    with pytest.raises(ValueError, match="Нет поля|нет поля"):
        resolve_weights({"activity": {}})


def test_heavy_material_counts_major_pieces():
    board = chess.Board("4k3/8/8/8/8/8/8/4K3 w - - 0 1")

    assert heavy_material(board) == 0


def test_heavy_material_of_starting_position():
    board = chess.Board()

    assert heavy_material(board) == 2 * (2 * 320 + 2 * 330 + 2 * 500 + 900)


def test_game_stage_opening():
    assert game_stage(chess.Board()) == OPENING


def test_game_stage_endgame_for_bare_kings():
    board = chess.Board("4k3/8/4P3/8/8/8/8/4K3 w - - 0 40")

    assert game_stage(board) == ENDGAME


def test_game_stage_middlegame_after_opening_moves():
    board = chess.Board("r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/"
                        "PPPP1PPP/R1BQK2R w KQkq - 6 30")

    assert game_stage(board) == MIDDLEGAME


def test_activity_depends_on_stage():
    board = chess.Board("7k/8/8/8/3N4/8/8/K7 w - - 0 1")
    opening = stage_weights(OPENING)
    endgame = stage_weights(ENDGAME)

    assert score_piece_activity(board, opening) > score_piece_activity(
        board, endgame
    )


def test_king_safety_ignored_in_endgame():
    board = chess.Board("6k1/8/8/8/8/8/5PPP/6K1 w - - 0 1")

    assert score_king_safety(board, stage_weights(ENDGAME)) == 0


def test_pawn_penalties_use_stage_weights():
    squares = {chess.C2, chess.C3}
    opening = stage_weights(OPENING)
    endgame = stage_weights(ENDGAME)

    assert doubled_penalty(squares, opening) > doubled_penalty(
        squares, endgame
    )
    assert isolated_penalty(squares, opening) > isolated_penalty(
        squares, endgame
    )


def test_passed_bonus_grows_in_endgame():
    opening = stage_weights(OPENING)
    endgame = stage_weights(ENDGAME)

    assert passed_bonus(chess.E7, chess.WHITE, set(), endgame) > passed_bonus(
        chess.E7, chess.WHITE, set(), opening
    )


def test_evaluate_position_accepts_explicit_stage():
    board = chess.Board("7k/8/8/8/3N4/8/8/K7 w - - 0 1")
    opening = evaluate_position(board, OPENING)
    endgame = evaluate_position(board, ENDGAME)

    assert opening != endgame


def test_evaluate_position_rejects_unknown_stage():
    with pytest.raises(ValueError, match="Неизвестная стадия"):
        evaluate_position(chess.Board(), "blitz")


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
