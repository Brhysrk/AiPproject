import chess

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

OPENING = "opening"
MIDDLEGAME = "middlegame"
ENDGAME = "endgame"

STAGE_WEIGHTS = {
    OPENING: {
        "activity": {
            chess.PAWN: 0,
            chess.KNIGHT: 3,
            chess.BISHOP: 2,
            chess.ROOK: 0,
            chess.QUEEN: 1,
            chess.KING: 0,
        },
        "passed": (0, 3, 8, 16, 30, 55, 80, 0),
        "doubled": 15,
        "isolated": 20,
        "shield": 15,
    },
    MIDDLEGAME: {
        "activity": {
            chess.PAWN: 0,
            chess.KNIGHT: 2,
            chess.BISHOP: 1,
            chess.ROOK: 0,
            chess.QUEEN: 1,
            chess.KING: 0,
        },
        "passed": (0, 5, 10, 20, 35, 60, 90, 0),
        "doubled": 12,
        "isolated": 15,
        "shield": 10,
    },
    ENDGAME: {
        "activity": {
            chess.PAWN: 0,
            chess.KNIGHT: 2,
            chess.BISHOP: 2,
            chess.ROOK: 0,
            chess.QUEEN: 0,
            chess.KING: 3,
        },
        "passed": (0, 10, 25, 45, 70, 100, 140, 0),
        "doubled": 5,
        "isolated": 8,
        "shield": 0,
    },
}

CENTER_SQUARES = (chess.D4, chess.E4, chess.D5, chess.E5)

OPENING_MOVES = 10
ENDGAME_MATERIAL = 2600
BOARD_SIZE = 64
FILE_COUNT = 8


def stage_weights(stage):
    """Возвращает таблицу весов для стадии игры.

    Args:
        stage: Стадия OPENING, MIDDLEGAME или ENDGAME.

    Returns:
        Словарь весов activity, passed, doubled, isolated, shield.

    Raises:
        ValueError: Если стадия не известна.
    """
    try:
        return STAGE_WEIGHTS[stage]
    except KeyError as error:
        raise ValueError("Неизвестная стадия игры") from error


def resolve_weights(weights):
    """Проверяет таблицу весов и подставляет веса миттельшпиля.

    Args:
        weights: Словарь весов или None для весов миттельшпиля.

    Returns:
        Словарь с полями activity, passed, doubled, isolated, shield.

    Raises:
        ValueError: Если в таблице не хватает нужного поля.
    """
    if weights is None:
        return stage_weights(MIDDLEGAME)
    for key in ("activity", "passed", "doubled", "isolated", "shield"):
        if key not in weights:
            raise ValueError(f"В весах нет поля {key}")
    return weights


def heavy_material(board):
    """Считает суммарную ценность тяжёлых фигур обеих сторон.

    Args:
        board: Текущая доска.

    Returns:
        Ценность коней, слонов, ладей и ферзей в сотых пешки.
    """
    heavy = (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
    total = 0
    for piece in board.piece_map().values():
        if piece.piece_type in heavy:
            total += PIECE_VALUES[piece.piece_type]
    return total


def game_stage(board):
    """Определяет стадию партии по числу ходов и материалу.

    Args:
        board: Текущая доска.

    Returns:
        OPENING на первых ходах, ENDGAME при малом количестве тяжёлых
        фигур, иначе MIDDLEGAME.
    """
    if heavy_material(board) <= ENDGAME_MATERIAL:
        return ENDGAME
    if board.fullmove_number <= OPENING_MOVES:
        return OPENING
    return MIDDLEGAME


def piece_value(piece):
    """Возвращает материальную ценность фигуры.

    Args:
        piece: Фигура chess.Piece или None для пустой клетки.

    Returns:
        Ценность фигуры в сотых пешки, для None равна 0.

    Raises:
        TypeError: Если передан объект другого типа.
    """
    if piece is None:
        return 0
    if not isinstance(piece, chess.Piece):
        raise TypeError("Ожидается фигура chess.Piece или None")
    return PIECE_VALUES[piece.piece_type]


def square_bonus(square):
    """Оценивает близость клетки к центру доски.

    Args:
        square: Номер клетки от 0 до 63.

    Returns:
        Целое число от 0 на краю доски до 9 в центре.

    Raises:
        ValueError: Если номер клетки вне доски.
    """
    if not 0 <= square < BOARD_SIZE:
        raise ValueError("Номер клетки вне доски")
    nearest = min(
        chess.square_distance(square, center) for center in CENTER_SQUARES
    )
    return 3 * (3 - nearest)


def score_material(board):
    """Считает материальный баланс с точки зрения белых.

    Args:
        board: Текущая доска.

    Returns:
        Разница ценности белых и чёрных фигур в сотых пешки.
    """
    score = 0
    for piece in board.piece_map().values():
        value = piece_value(piece)
        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value
    return score


def score_piece_activity(board, weights=None):
    """Оценивает близость фигур к центру с учётом их подвижности.

    Args:
        board: Текущая доска.
        weights: Таблица весов стадии или None для миттельшпиля.

    Returns:
        Вклад расположения фигур в сотых пешки, выгодный белым.

    Raises:
        ValueError: Если в таблице весов нет поля activity.
    """
    activity = resolve_weights(weights)["activity"]
    score = 0
    for square, piece in board.piece_map().items():
        bonus = activity[piece.piece_type] * square_bonus(square)
        if piece.color == chess.WHITE:
            score += bonus
        else:
            score -= bonus
    return score


def king_shield(board, color):
    """Считает пешки, прикрывающие короля указанного цвета.

    Args:
        board: Текущая доска.
        color: Цвет короля, chess.WHITE или chess.BLACK.

    Returns:
        Число своих пешек на вертикалях короля и соседних с ними,
        стоящих впереди короля по направлению к сопернику.
        Ноль, если короля указанного цвета нет на доске.
    """
    king = board.king(color)
    if king is None:
        return 0
    file = chess.square_file(king)
    rank = chess.square_rank(king)
    files = range(max(file - 1, 0), min(file + 1, FILE_COUNT - 1) + 1)
    shield = 0
    for square in board.pieces(chess.PAWN, color):
        step = chess.square_rank(square) - rank
        if color == chess.BLACK:
            step = -step
        if chess.square_file(square) in files and step > 0:
            shield += 1
    return shield


def score_king_safety(board, weights=None):
    """Оценивает прикрытие королей собственными пешками.

    Args:
        board: Текущая доска.
        weights: Таблица весов стадии или None для миттельшпиля.

    Returns:
        Разница числа прикрывающих пешек в сотых пешки, выгодная белым.

    Raises:
        ValueError: Если в таблице весов нет поля shield.
    """
    shield = resolve_weights(weights)["shield"]
    white = king_shield(board, chess.WHITE)
    black = king_shield(board, chess.BLACK)
    return shield * (white - black)


def pawn_file_counts(squares):
    """Считает пешки на каждой вертикали.

    Args:
        squares: Номера клеток с пешками.

    Returns:
        Список из 8 счётчиков от вертикали a до h.
    """
    counts = [0] * FILE_COUNT
    for square in squares:
        counts[chess.square_file(square)] += 1
    return counts


def doubled_penalty(squares, weights=None):
    """Считает штраф за пешки на одной вертикали.

    Args:
        squares: Номера клеток с пешками одного цвета.
        weights: Таблица весов стадии или None для миттельшпиля.

    Returns:
        Суммарный штраф в сотых пешки, не меньше нуля.

    Raises:
        ValueError: Если в таблице весов нет поля doubled.
    """
    cost = resolve_weights(weights)["doubled"]
    penalty = 0
    for count in pawn_file_counts(squares):
        if count > 1:
            penalty += cost * (count - 1)
    return penalty


def isolated_penalty(squares, weights=None):
    """Считает штраф за пешки без соседей на смежных вертикалях.

    Args:
        squares: Номера клеток с пешками одного цвета.
        weights: Таблица весов стадии или None для миттельшпиля.

    Returns:
        Суммарный штраф в сотых пешки, не меньше нуля.

    Raises:
        ValueError: Если в таблице весов нет поля isolated.
    """
    cost = resolve_weights(weights)["isolated"]
    counts = pawn_file_counts(squares)
    penalty = 0
    for square in squares:
        file = chess.square_file(square)
        left = counts[file - 1] if file > 0 else 0
        right = counts[file + 1] if file < FILE_COUNT - 1 else 0
        if left == 0 and right == 0:
            penalty += cost
    return penalty


def passed_bonus(square, color, enemy, weights=None):
    """Считает премию за проходную пешку.

    Args:
        square: Номер клетки с пешкой.
        color: Цвет пешки, chess.WHITE или chess.BLACK.
        enemy: Номера клеток с пешками соперника.
        weights: Таблица весов стадии или None для миттельшпиля.

    Returns:
        Премия в сотых пешки или 0, если пешка не проходная.

    Raises:
        ValueError: Если в таблице весов нет поля passed.
    """
    bonus = resolve_weights(weights)["passed"]
    file = chess.square_file(square)
    rank = chess.square_rank(square)
    for other in enemy:
        if abs(chess.square_file(other) - file) > 1:
            continue
        other_rank = chess.square_rank(other)
        if color == chess.WHITE:
            ahead = other_rank > rank
        else:
            ahead = other_rank < rank
        if ahead:
            return 0
    relative = rank if color == chess.WHITE else 7 - rank
    return bonus[relative]


def score_pawn_structure(board, weights=None):
    """Оценивает структуру пешек обеих сторон.

    Учитывает сдвоенные и изолированные пешки как недостаток, а
    проходные пешки как преимущество.

    Args:
        board: Текущая доска.
        weights: Таблица весов стадии или None для миттельшпиля.

    Returns:
        Разница премий и штрафов пешек в сотых пешки, выгодная белым.

    Raises:
        ValueError: Если в таблице весов не хватает нужного поля.
    """
    weights = resolve_weights(weights)
    score = 0
    for color in (chess.WHITE, chess.BLACK):
        own = board.pieces(chess.PAWN, color)
        enemy = board.pieces(chess.PAWN, not color)
        weak = doubled_penalty(own, weights) + isolated_penalty(own, weights)
        strong = sum(
            passed_bonus(square, color, enemy, weights) for square in own
        )
        side = strong - weak
        if color == chess.WHITE:
            score += side
        else:
            score -= side
    return score


def evaluate_position(board, stage=None):
    """Оценивает позицию с точки зрения белых.

    Args:
        board: Текущая доска.
        stage: Стадия OPENING, MIDDLEGAME или ENDGAME.
            Если None, стадия определяется по самой позиции.

    Returns:
        Оценка в сотых пешки, положительное значение выгодно белым.
        Завершение партии не учитывается, его разбирает модуль поиска.

    Raises:
        TypeError: Если передан объект другого типа.
        ValueError: Если указана неизвестная стадия.
    """
    if not isinstance(board, chess.Board):
        raise TypeError("Ожидается доска chess.Board")
    weights = stage_weights(game_stage(board) if stage is None else stage)
    score = score_material(board)
    score += score_piece_activity(board, weights)
    score += score_pawn_structure(board, weights)
    score += score_king_safety(board, weights)
    return score
