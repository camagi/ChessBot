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
        
        # PROSTA BAZA OTWARĆ (Możesz tu dopisać setki innych)
        # Klucz to sekwencja ruchów w notacji SAN (oddzielona spacjami)
        self.openings = {
            "e4 c5": "Obrona Sycylijska",
            "e4 e5 Nf3 Nc6 Bb5": "Partia Hiszpańska (Ruy Lopez)",
            "e4 e5 Nf3 Nc6 Bc4": "Partia Włoska",
            "d4 d5 c4": "Gambit Hetmański",
            "d4 Nf6 c4 g6": "Obrona Królewsko-Indyjska",
            "e4 e6": "Obrona Francuska",
            "e4 c6": "Obrona Caro-Kann",
            "e4 e5 f4": "Gambit Królewski",
            "Nf3 d5 g3": "Otwarcie Retiego",
            # Dodaj tu więcej wg uznania...
        }
        self.current_opening = "Początek partii"

    def detect_opening(self):
        """Sprawdza, czy obecna sekwencja ruchów pasuje do znanego otwarcia."""
        # Pobieramy historię ruchów z planszy
        move_history = []
        temp_board = chess.Board()
        for move in self.board.move_stack:
            move_history.append(temp_board.san(move))
            temp_board.push(move)
        
        # Tworzymy string np. "e4 c5 Nf3"
        history_str = " ".join(move_history)
        
        # Szukamy najdłuższego pasującego otwarcia
        # (Sprawdzamy czy historia zawiera się w kluczu lub klucz w historii)
        found_name = None
        for seq, name in self.openings.items():
            if history_str.startswith(seq):
                found_name = name
            elif seq == history_str:
                found_name = name
        
        if found_name:
            self.current_opening = found_name
        
        return self.current_opening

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

        if 'x' in target:
            text += " bije na"
            target = target.replace('x', '')
        else:
            text += " na"

        # Pole docelowe (ostatnie 2 znaki)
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
        # Analiza 0.1 sekundy
        info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
        
        # 1. OCENA (CP lub MAT)
        score_obj = info["score"].white()
        mate_in = None
        
        if score_obj.is_mate():
            mate_in = score_obj.mate() # Liczba ruchów do mata (dodatnia=białe, ujemna=czarne)
            current_cp = 3000 if mate_in > 0 else -3000
        else:
            current_cp = score_obj.score(mate_score=3000)
            if current_cp is None: current_cp = 0

        # 2. SUGEROWANY NAJLEPSZY RUCH (Gdybyśmy cofnęli ruch gracza)
        best_move_san = None
        if len(self.board.move_stack) > 0:
            last_move = self.board.pop() # Cofamy ruch gracza
            # Pytamy silnik co było najlepsze w TAMTEJ pozycji
            best_info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
            if "pv" in best_info:
                best_move = best_info["pv"][0] # Najlepszy wariant
                best_move_san = self.board.san(best_move)
            self.board.push(last_move) # Przywracamy ruch gracza

        # 3. DELTA I STATUSY
        last_move_white = not self.board.turn
        delta = current_cp - self.prev_cp
        if not last_move_white: delta = -delta
        
        self.prev_cp = current_cp
        
        # 4. SZACH?
        is_check = self.board.is_check()

        # 5. NAZWA OTWARCIA
        opening_name = self.detect_opening()

        # 6. Interpretacja jakości
        move_quality = "neutralny"
        if last_move_white: # Ruch białych
            if delta < -200: move_quality = "FATALNY BŁĄD"
            elif delta < -80: move_quality = "Błąd"
            elif delta > 50: move_quality = "Dobry ruch"
            elif delta > 150: move_quality = "Świetny ruch"
        else: # Ruch czarnych
            if delta > 200: move_quality = "FATALNY BŁĄD"
            elif delta > 80: move_quality = "Błąd"
            elif delta < -50: move_quality = "Dobry ruch"
            elif delta < -150: move_quality = "Świetny ruch"

        # Skala 0-10
        win_chance = 1 / (1 + 10 ** (-current_cp / 400.0))
        w_score = round(win_chance * 10, 1)
        b_score = round(10.0 - w_score, 1)
        
        # Zwracamy WIELKĄ paczkę danych
        return {
            "w_score": w_score,
            "b_score": b_score,
            "cp": current_cp,
            "delta": delta,
            "quality": move_quality,
            "who": "Białe" if last_move_white else "Czarne",
            "opening": opening_name,
            "is_check": is_check,
            "mate_in": mate_in,
            "best_move": best_move_san
        }

    def close(self):
        self.engine.quit()