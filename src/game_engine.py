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
        self.turn_counter = 0
        self.last_known_opening = "Początek partii"
        
        # --- BIBLIOTEKA OTWARĆ ---
        self.openings = {
            "e4 e5 Nf3 Nc6 Bb5": "Partia Hiszpańska",
            "e4 e5 Nf3 Nc6 Bc4": "Partia Włoska",
            "e4 e5 Nf3 Nc6 d4": "Partia Szkocka",
            "e4 e5 Nf3 Nf6": "Obrona Rosyjska",
            "e4 e5 f4": "Gambit Królewski",
            "e4 e5 Nc3": "Partia Wiedeńska",
            "e4 c5": "Obrona Sycylijska",
            "e4 e6": "Obrona Francuska",
            "e4 c6": "Obrona Caro-Kann",
            "e4 d5": "Obrona Skandynawska",
            "e4 d6": "Obrona Pirca",
            "d4 d5 c4": "Gambit Hetmański",
            "d4 d5 Bf4": "System Londyński",
            "d4 Nf6 c4 g6": "Obrona Królewsko-Indyjska",
            "d4 Nf6 c4 e6": "Obrona Nimzowitscha",
            "Nf3 d5": "Debiut Retiego",
            "f4": "Debiut Birda",
            "b3": "Debiut Larsena"
        }

    def _get_material_score(self):
        """Liczy wartość materiału na planszy (bez króli)."""
        values = {
            chess.PAWN: 1,
            chess.KNIGHT: 3,
            chess.BISHOP: 3,
            chess.ROOK: 5,
            chess.QUEEN: 9
        }
        
        total_val = 0
        for piece in self.board.piece_map().values():
            if piece.piece_type != chess.KING:
                total_val += values.get(piece.piece_type, 0)
                
        return total_val

    def determine_phase_and_opening(self):
        total_material = self._get_material_score()
        move_number = self.board.fullmove_number 

        # 1. KOŃCÓWKA
        if total_material < 28:
            return "KOŃCÓWKA", "Faza finałowa"

        # 2. GRA ŚRODKOWA
        has_queens = len(self.board.pieces(chess.QUEEN, chess.WHITE)) > 0 or len(self.board.pieces(chess.QUEEN, chess.BLACK)) > 0
        if move_number > 15 or (not has_queens and move_number > 10):
            return "GRA ŚRODKOWA", "Gra manewrowa"

        # 3. DEBIUT (Próba odtworzenia historii)
        try:
            move_history = []
            temp_board = chess.Board() # Czysta plansza
            
            # --- FIX: BEZPIECZNE ODTWARZANIE RUCHÓW ---
            for move in self.board.move_stack:
                # Jeśli po resyncu mamy ruch, który jest niemożliwy na czystej planszy, przerywamy
                if move not in temp_board.legal_moves:
                    raise ValueError("Historia niespójna (po resyncu)")
                
                move_history.append(temp_board.san(move))
                temp_board.push(move)
            # -------------------------------------------
            
            history_str = " ".join(move_history)
            
            found_opening = None
            for seq, name in self.openings.items():
                if history_str.startswith(seq):
                    if found_opening is None or len(seq) > len(found_opening[0]):
                        found_opening = (seq, name)
            
            if found_opening:
                self.last_known_opening = found_opening[1]
                return "DEBIUT", self.last_known_opening
                
        except Exception:
            # Jeśli historia jest zepsuta (np. po Resyncu), zwracamy to co mamy
            return "GRA (PO BŁĘDZIE)", self.last_known_opening
        
        if move_number <= 2:
            return "DEBIUT", "Początek partii"
            
        return "DEBIUT", "Debiut niestandardowy / Rozwój"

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

        best_move_san = None
        if len(self.board.move_stack) > 0:
            last = self.board.pop()
            try:
                best_info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
                if "pv" in best_info:
                    best_move_san = self.board.san(best_info["pv"][0])
            except: pass
            self.board.push(last)

        last_move_white = not self.board.turn
        delta = current_cp - self.prev_cp
        if not last_move_white: delta = -delta
        self.prev_cp = current_cp
        
        phase, opening_context = self.determine_phase_and_opening()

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
        
        is_game_over = self.board.is_game_over()
        winner = None
        if is_game_over:
            res = self.board.outcome()
            if res.winner == chess.WHITE: winner = "Białe"
            elif res.winner == chess.BLACK: winner = "Czarne"
            else: winner = "Remis"

        return {
            "w_score": w_score, "b_score": b_score, "cp": current_cp,
            "delta": delta, "quality": quality,
            "who": "Białe" if last_move_white else "Czarne",
            "opening": opening_context,
            "phase": phase,
            "is_check": self.board.is_check(), "mate_in": mate_in,
            "best_move": best_move_san,
            "is_game_over": is_game_over, "winner": winner
        }

    def sync_board(self, fen_part):
        full_fen = f"{fen_part} w KQkq - 0 1" 
        try: self.board.set_fen(full_fen); return True
        except ValueError:
            full_fen = f"{fen_part} b KQkq - 0 1"
            try: self.board.set_fen(full_fen); return True
            except: return False
    
    def close(self): self.engine.quit()