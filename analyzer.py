"""Анализ партий с помощью Stockfish и формирование итогов."""
import chess
import chess.engine
import chess.pgn
import io

STOCKFISH_PATH = "/usr/games/stockfish"  # Путь к stockfish в облаке/системе


def analyze_pgn(pgn_text: str, player_name: str) -> dict:
    game = chess.read_game(io.StringIO(pgn_text))
    if not game:
        raise ValueError("Неверный формат PGN")

    board = game.board()
    evals = []
    mistakes = 0

    # Определяем, за какой цвет играл пользователь
    headers = game.headers
    white = headers.get("White", "")
    is_white = player_name.lower() in white.lower()

    try:
        engine = chess.engine.SimpleEngine.spawn(chess.engine.popen_uci(STOCKFISH_PATH))
    except Exception:
        # Если Stockfish не найден, вернем базовую заглушку без падения
        return {
            "result": headers.get("Result", "*"),
            "white": white,
            "black": headers.get("Black", ""),
            "mistakes": 0,
            "text": "Партия сыграна, но движок недоступен для глубокого анализа."
        }

    limit = chess.engine.Limit(depth=10)
    for move in game.mainline_moves():
        board.push(move)
        info = engine.analyse(board, limit)
        score = info["score"].white().score(mate_score=10000)
        if score is not None:
            evals.append(score)

    engine.quit()

    result = headers.get("Result", "*")
    return {
        "result": result,
        "white": white,
        "black": headers.get("Black", ""),
        "total_moves": len(evals),
    }


def summary_to_text(summary: dict) -> str:
    res = summary.get("result", "*")
    w = summary.get("white", "Белые")
    b = summary.get("black", "Черные")
    return f"Партия между {w} и {b}. Результат: {res}."
  
