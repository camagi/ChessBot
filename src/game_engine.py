import chess
import chess.engine
from .config import STOCKFISH_PATH

class GameManager:
    def __init__(self):
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
        except Exception as e:
            raise RuntimeError(f"Błąd Stockfisha (sprawdź ścieżkę w config.py): {e}")
        self.board = chess.Board()
        self.prev_cp = 0
        self.turn_counter = 0

    def sync_board(self, fen_part):
        turn = 'w' if self.turn_counter % 2 == 0 else 'b'
        full_fen = f"{fen_part} {turn} KQkq - 0 1"
        try:
            self.board.set_fen(full_fen)
            return True
        except ValueError: return False

    def try_apply_move(self, vision_fen_part):
        if self.board.board_fen() == vision_fen_part: return None
        for move in self.board.legal_moves:
            self.board.push(move)
            if self.board.board_fen() == vision_fen_part:
                move_san = self.board.san(move) 
                self.board.pop() 
                self.board.push(move)
                self.turn_counter += 1
                return move_san
            self.board.pop()
        return None

    def analyze(self):
        info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
        score_obj = info["score"].white()
        if score_obj.is_mate():
            cp = 3000 if score_obj.mate() > 0 else -3000
        else:
            cp = score_obj.score(mate_score=3000)
            if cp is None: cp = 0

        last_move_white = not self.board.turn
        delta = cp - self.prev_cp
        if not last_move_white: delta = -delta
        self.prev_cp = cp
        
        win_chance = 1 / (1 + 10 ** (-cp / 400.0))
        w_score = round(win_chance * 10, 1)
        b_score = round(10.0 - w_score, 1)
        return w_score, b_score, delta, cp

    def close(self):
        self.engine.quit()