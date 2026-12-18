import chess

from evaluate import (
    PIECE_VALUES,
    evaluate_position,
    piece_value,
    score_material,
)


def get_move_notation(board, move):
    """Возвращает текстовое представление хода.

    Args:
        board: Текущая доска.
        move: Ход.

    Returns:
        str: Ход в формате SAN или UCI.
    """
    if move not in board.legal_moves:
        return move.uci()

    try:
        return board.san(move)
    except ValueError:
        return move.uci()


def get_move_priority(board, move):
    """Определяет приоритет хода для сортировки.

    Args:
        board: Текущая доска.
        move: Ход.

    Returns:
        int: Приоритет хода.
    """
    priority = 0
    if board.is_capture(move):
        priority += 10
        victim = board.piece_at(move.to_square)
        attacker = board.piece_at(move.from_square)
        victim_value = piece_value(victim)
        if board.is_en_passant(move):
            victim_value = PIECE_VALUES[chess.PAWN]
        attacker_value = piece_value(attacker)
        priority += victim_value - attacker_value
    if move.promotion is not None:
        priority += 8
    if board.gives_check(move):
        priority += 5
    return priority


def order_moves(board):
    """Сортирует ходы по убыванию приоритета.

    Args:
        board: Текущая доска.

    Returns:
        list: Отсортированные ходы.
    """
    legal_moves = list(board.legal_moves)
    scored_moves = [
        (get_move_priority(board, move), move) for move in legal_moves
    ]
    scored_moves.sort(key=lambda item: item[0], reverse=True)
    return [move for _, move in scored_moves]


def evaluate_board_basic(board):
    """Базовая оценка позиции для терминальных узлов.

    Args:
        board: Текущая доска.

    Returns:
        int: Оценка позиции.
    """
    if board.is_checkmate():
        if board.turn == chess.WHITE:
            return -99999
        return 99999
    if board.is_game_over():
        return 0
    return score_material(board)


def quiescence_search(board, alpha, beta, maximizing_player, depth=4):
    """Досчитывает взятия и вынужденные ответы на шах.

    Args:
        board: Текущая доска.
        alpha: Нижняя граница окна поиска.
        beta: Верхняя граница окна поиска.
        maximizing_player: Флаг максимизации.
        depth: Предельная глубина дополнительного поиска.

    Returns:
        int: Уточнённая оценка позиции.
    """
    if board.is_game_over():
        return evaluate_board_basic(board)
    if depth <= 0:
        return evaluate_position(board)

    in_check = board.is_check()
    if not in_check:
        stand_pat = evaluate_position(board)
        if maximizing_player:
            if stand_pat >= beta:
                return beta
            alpha = max(alpha, stand_pat)
        else:
            if stand_pat <= alpha:
                return alpha
            beta = min(beta, stand_pat)

    if in_check:
        moves = order_moves(board)
    else:
        moves = [move for move in order_moves(board) if board.is_capture(move)]

    for move in moves:
        board.push(move)
        score = quiescence_search(
            board,
            alpha,
            beta,
            not maximizing_player,
            depth - 1,
        )
        board.pop()
        if maximizing_player:
            if score >= beta:
                return beta
            alpha = max(alpha, score)
        else:
            if score <= alpha:
                return alpha
            beta = min(beta, score)

    if maximizing_player:
        return alpha
    return beta


def minimax_alpha_beta(board, depth, alpha, beta, maximizing_player):
    """Поиск Минимакс с альфа-бета отсечением.

    Args:
        board: Текущая доска.
        depth: Оставшаяся глубина поиска.
        alpha: Нижняя граница окна поиска.
        beta: Верхняя граница окна поиска.
        maximizing_player: Флаг максимизации.

    Returns:
        int: Оценка позиции.

    Raises:
        ValueError: Если оставшаяся глубина отрицательна.
    """
    if depth < 0:
        raise ValueError("Глубина поиска не может быть отрицательной.")
    if board.is_game_over():
        return evaluate_board_basic(board)
    if depth == 0:
        return quiescence_search(board, alpha, beta, maximizing_player)

    legal_moves = order_moves(board)
    if maximizing_player:
        max_eval = -1000000
        for move in legal_moves:
            board.push(move)
            current_eval = minimax_alpha_beta(
                board, depth - 1, alpha, beta, False
            )
            board.pop()
            max_eval = max(max_eval, current_eval)
            alpha = max(alpha, current_eval)
            if beta <= alpha:
                break
        return max_eval

    min_eval = 1000000
    for move in legal_moves:
        board.push(move)
        current_eval = minimax_alpha_beta(board, depth - 1, alpha, beta, True)
        board.pop()
        min_eval = min(min_eval, current_eval)
        beta = min(beta, current_eval)
        if beta <= alpha:
            break
    return min_eval


def get_best_move(board, depth=3):
    """Находит лучший ход с помощью алгоритма minimax.

    Args:
        board: Текущая шахматная доска.
        depth: Глубина поиска в полуходах.

    Returns:
        chess.Move: Лучший ход или None, если игра окончена.

    Raises:
        ValueError: Если глубина поиска меньше единицы.
    """
    if depth < 1:
        message = "Глубина поиска должна быть не менее 1."
        raise ValueError(message)
    if board.is_game_over():
        return None

    legal_moves = order_moves(board)
    if not legal_moves:
        return None

    is_white_turn = board.turn == chess.WHITE
    best_move = None
    best_value = -1000000 if is_white_turn else 1000000
    alpha = -1000000
    beta = 1000000

    for move in legal_moves:
        board.push(move)
        current_value = minimax_alpha_beta(
            board, depth - 1, alpha, beta, not is_white_turn
        )
        board.pop()

        if is_white_turn:
            if current_value > best_value:
                best_value = current_value
                best_move = move
            alpha = max(alpha, best_value)
        else:
            if current_value < best_value:
                best_value = current_value
                best_move = move
            beta = min(beta, best_value)

    if best_move is None:
        return legal_moves[0]
    return best_move


def choose_move(board, depth=3):
    """Обёртка для совместимости с игровым модулем.

    Args:
        board: Текущая шахматная доска.
        depth: Глубина поиска в полуходах.

    Returns:
        chess.Move: Лучший ход или None.
    """
    return get_best_move(board, depth)
