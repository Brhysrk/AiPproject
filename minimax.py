import chess

from evaluate import evaluate_position

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}


def get_piece_value(piece):
    """
    Возвращает ценность фигуры.

    Args:
        piece: Фигура chess.Piece.

    Returns:
        int: Ценность фигуры.
    """
    if piece is None:
        return 0
    return PIECE_VALUES.get(piece.piece_type, 0)


def get_material_score(board, color):
    """
    Считает общую ценность фигур указанного цвета.

    Args:
        board: Текущая доска.
        color: Цвет (chess.WHITE или chess.BLACK).

    Returns:
        int: Сумма ценности фигур.
    """
    score = 0
    for piece_type in PIECE_VALUES:
        count = len(board.pieces(piece_type, color))
        score += count * PIECE_VALUES[piece_type]
    return score


def get_move_notation(board, move):
    """
    Возвращает текстовое представление хода.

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
    """
    Определяет приоритет хода для сортировки.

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
        victim_value = get_piece_value(victim)
        if board.is_en_passant(move):
            victim_value = PIECE_VALUES[chess.PAWN]
        attacker_value = get_piece_value(attacker)
        priority += victim_value - attacker_value
    if move.promotion is not None:
        priority += 8
    if board.gives_check(move):
        priority += 5
    return priority


def order_moves(board):
    """
    Сортирует ходы по убыванию приоритета.

    Args:
        board: Текущая доска.

    Returns:
        list: Отсортированные ходы.
    """
    legal_moves = list(board.legal_moves)
    scored_moves = []
    for move in legal_moves:
        score = get_move_priority(board, move)
        scored_moves.append((score, move))
    scored_moves.sort(key=lambda item: item[0], reverse=True)
    ordered_moves = []
    for score, move in scored_moves:
        ordered_moves.append(move)
    return ordered_moves


def evaluate_board_basic(board):
    """
    Базовая оценка позиции.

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
    white_score = get_material_score(board, chess.WHITE)
    black_score = get_material_score(board, chess.BLACK)
    return white_score - black_score


def minimax_alpha_beta(board, depth, alpha, beta, maximizing_player):
    """
    Поиск Минимакс с альфа-бета отсечением.

    Args:
        board: Текущая доска.
        depth: Глубина.
        alpha: Альфа.
        beta: Бета.
        maximizing_player: Флаг максимизации.

    Returns:
        int: Оценка.
    """
    if board.is_game_over():
        return evaluate_board_basic(board)
    if depth == 0:
        return evaluate_position(board)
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
    else:
        min_eval = 1000000
        for move in legal_moves:
            board.push(move)
            current_eval = minimax_alpha_beta(
                board, depth - 1, alpha, beta, True
            )
            board.pop()
            min_eval = min(min_eval, current_eval)
            beta = min(beta, current_eval)
            if beta <= alpha:
                break
        return min_eval


def get_best_move(board, depth=3):
    """
    Находит лучший ход.

    Args:
        board: Текущая доска.
        depth: Глубина.

    Returns:
        chess.Move: Лучший ход или None, если игра окончена.
    """
    try:
        if depth < 1:
            raise ValueError("Глубина поиска должна быть не менее 1.")
            
        if board.is_game_over():
            return None
            
        legal_moves = order_moves(board)
        if len(legal_moves) == 0:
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
        
    except ValueError as error:
        print(f"Ошибка при поиске хода: {error}")
        raise


def choose_move(board, depth=3):
    """
    Обертка для совместимости с game.py.

    Args:
        board: Текущая доска.
        depth: Глубина.

    Returns:
        chess.Move: Лучший ход.
    """
    return get_best_move(board, depth)
