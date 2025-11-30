import chess
import chess.engine
from .config import STOCKFISH_PATH

class GameManager:
    def __init__(self):
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
        except Exception as e:
            raise RuntimeError(f"Błąd Stockfisha: {e}")
        self.board = chess.Board()
        self.prev_cp = 0
        self.turn_counter = 0 # Licznik półruchów
        
        # Baza otwarć
        self.openings = {
            "e4 c5": "Obrona Sycylijska",
            "e4 e5 Nf3 Nc6 Bb5": "Partia Hiszpańska",
            "e4 e5 Nf3 Nc6 Bc4": "Partia Włoska",
            "d4 d5 c4": "Gambit Hetmański",
            "d4 Nf6 c4": "Obrona Królewsko-Indyjska",
            "e4 e6": "Obrona Francuska",
            "e4 c6": "Obrona Caro-Kann",
            # ... (możesz dodać więcej)
        }
        self.detected_opening = "Początek partii"

    def get_game_phase(self):
        """Określa fazę gry: Debiut / Gra Środkowa / Końcówka"""
        # 1. Liczymy figury (bez pionów i króli)
        piece_map = self.board.piece_map()
        major_pieces = 0
        for sq, piece in piece_map.items():
            if piece.piece_type not in [chess.PAWN, chess.KING]:
                major_pieces += 1
        
        # Ruchy (turn_counter to półruchy, więc dzielimy przez 2)
        full_moves = self.turn_counter // 2

        # Logika faz
        if full_moves < 15:
            return "DEBIUT"
        elif major_pieces <= 6:
            return "KOŃCÓWKA"
        else:
            return "GRA ŚRODKOWA"

    def detect_opening(self):
        # Jeśli gra wyszła poza fazę debiutu (np. 15 ruch), nie pokazujemy już nazwy otwarcia
        if self.turn_counter > 30: 
            return None

        move_history = []
        temp_board = chess.Board()
        for move in self.board.move_stack:
            move_history.append(temp_board.san(move))
            temp_board.push(move)
        
        history_str = " ".join(move_history)
        
        for seq, name in self.openings.items():
            if history_str.startswith(seq):
                self.detected_opening = name
                return name
        
        return self.detected_opening

    def translate_to_polish(self, move_san):
        pieces = {'N': 'Skoczek', 'B': 'Goniec', 'R': 'Wieża', 'Q': 'Hetman', 'K': 'Król'}
        text = ""
        clean_san = move_san.replace('+', '').replace('#', '')
        
        if clean_san == 'O-O': return "Krótka roszada"
        if clean_san == 'O-O-O': return "Długa roszada"

        first = clean_san[0]
        if first in pieces:
            text += pieces[first]
            target = clean_san[1:]
        else:
            text += "Pion"
            target = clean_san

        if 'x' in target: text += " bije na"
        else: text += " na"

        text += f" {target[-2:]}"
        return text

    def try_apply_move(self, vision_fen_part):
        if self.board.board_fen() == vision_fen_part: return None

        for move in self.board.legal_moves:
            self.board.push(move)
            if self.board.board_fen() == vision_fen_part:
                self.board.pop()
                move_san = self.board.san(move)
                move_polish = self.translate_to_polish(move_san)
                self.board.push(move)
                self.turn_counter += 1
                return move_san, move_polish
            self.board.pop()
        return None

    def analyze(self):
        info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
        score_obj = info["score"].white()
        
        mate_in = None
        if score_obj.is_mate():
            mate_in = score_obj.mate()
            current_cp = 3000 if mate_in > 0 else -3000
        else:
            current_cp = score_obj.score(mate_score=3000)
            if current_cp is None: current_cp = 0

        # Best Move
        best_move_san = None
        if len(self.board.move_stack) > 0:
            last = self.board.pop()
            best_info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
            if "pv" in best_info:
                best_move_san = self.board.san(best_info["pv"][0])
            self.board.push(last)

        # Delta
        last_move_white = not self.board.turn
        delta = current_cp - self.prev_cp
        if not last_move_white: delta = -delta
        self.prev_cp = current_cp
        
        # Faza gry
        phase = self.get_game_phase()
        opening = self.detect_opening()
        if phase != "DEBIUT": opening = phase # Nadpisujemy nazwę otwarcia fazą gry

        # Jakość
        quality = "neutralny"
        if last_move_white:
            if delta < -200: quality = "FATALNY BŁĄD"
            elif delta < -80: quality = "Błąd"
            elif delta > 50: quality = "Dobry ruch"
            elif delta > 150: quality = "Świetny ruch"
        else:
            if delta > 200: quality = "FATALNY BŁĄD"
            elif delta > 80: quality = "Błąd"
            elif delta < -50: quality = "Dobry ruch"
            elif delta < -150: quality = "Świetny ruch"

        win_chance = 1 / (1 + 10 ** (-current_cp / 400.0))
        w_score = round(win_chance * 10, 1)
        b_score = round(10.0 - w_score, 1)
        
        return {
            "w_score": w_score, "b_score": b_score, "cp": current_cp,
            "delta": delta, "quality": quality,
            "who": "Białe" if last_move_white else "Czarne",
            "opening": opening, "phase": phase,
            "is_check": self.board.is_check(), "mate_in": mate_in,
            "best_move": best_move_san
        }

    def sync_board(self, fen_part):
        turn = 'w' if self.turn_counter % 2 == 0 else 'b'
        full_fen = f"{fen_part} {turn} KQkq - 0 1"
        try: self.board.set_fen(full_fen); return True
        except ValueError: return False
    
    def close(self): self.engine.quit()