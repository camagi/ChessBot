import cv2
import numpy as np
import mss
import os
import time
import math
import sys  # <--- Nowy import do kodowania znaków
import chess
import chess.engine

# --- WYMUSZENIE UTF-8 DLA WINDOWS (Żeby widać było figury ♔♕ zamiast ??) ---
sys.stdout.reconfigure(encoding='utf-8')

# --- KONFIGURACJA ---
ASSETS_PATH = 'assets'
STOCKFISH_PATH = r'stockfish\stockfish-windows-x86-64-avx2.exe' # Sprawdź ścieżkę!
FIXED_SIZE = (64, 64)

PIECE_MAP = {
    'b_bishop': 'b', 'b_king': 'k', 'b_knight': 'n', 'b_pawn': 'p', 'b_queen': 'q', 'b_rook': 'r',
    'w_bishop': 'B', 'w_king': 'K', 'w_knight': 'N', 'w_pawn': 'P', 'w_queen': 'Q', 'w_rook': 'R',
    'empty': None 
}

class ChessBot:
    def __init__(self):
        self.assets = {}
        self.sct = mss.mss()
        self.load_assets()
        
        print("--- Uruchamianie Stockfisha... ---")
        try:
            self.engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
            print("Stockfish gotowy!")
        except Exception as e:
            print(f"BŁĄD STOCKFISHA: {e}")
            exit()
            
        self.board = chess.Board() 
        self.is_white_turn_global = True 

    def load_assets(self):
        if not os.path.exists(ASSETS_PATH): exit()
        for f in os.listdir(ASSETS_PATH):
            if f.endswith('.png') and 'chessboard' not in f:
                path = os.path.join(ASSETS_PATH, f)
                img = cv2.resize(cv2.imread(path), FIXED_SIZE)
                key = f.replace('.png', '')
                self.assets[key] = img

    def find_board(self, screen_img):
        gray = cv2.cvtColor(screen_img, cv2.COLOR_BGRA2GRAY)
        _, thresh = cv2.threshold(gray, 80, 255, cv2.THRESH_BINARY_INV)
        contours, _ = cv2.findContours(thresh, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        best_rect = None; max_area = 0
        for cnt in contours:
            approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
            if len(approx) == 4:
                x, y, w, h = cv2.boundingRect(approx)
                if w > 300 and 0.90 < float(w)/h < 1.10:
                    if w*h > max_area: max_area = w*h; best_rect = (x, y, w, h)
        return best_rect

    def identify_piece(self, square_img, is_white_square):
        min_diff = float('inf')
        best_match_clean = None
        required_color = 'white' if is_white_square else 'green'
        
        square_resized = cv2.resize(square_img, FIXED_SIZE)
        margin = 4; h, w = FIXED_SIZE
        sq_cropped = square_resized[margin:h-margin, margin:w-margin]

        for name, asset_img in self.assets.items():
            if required_color not in name: continue 
            asset_cropped = asset_img[margin:h-margin, margin:w-margin]
            diff = np.mean((sq_cropped - asset_cropped) ** 2)
            if diff < min_diff:
                min_diff = diff
                clean = name.replace('_green', '').replace('_white', '').replace('_yellow', '')
                best_match_clean = clean
        
        return PIECE_MAP.get(best_match_clean, None)

    def get_vision_fen(self, board_matrix):
        fen_rows = []
        for row in board_matrix:
            empty_count = 0
            fen_row = ""
            for cell in row:
                if cell is None:
                    empty_count += 1
                else:
                    if empty_count > 0: fen_row += str(empty_count); empty_count = 0
                    fen_row += cell
            if empty_count > 0: fen_row += str(empty_count)
            fen_rows.append(fen_row)
        return "/".join(fen_rows)

    def calculate_score_0_10(self, score_object):
        if score_object.is_mate():
            mate_moves = score_object.mate()
            cp = 3000 if mate_moves > 0 else -3000
        else:
            cp = score_object.score()
            if cp is None: cp = 0
        win_chance = 1 / (1 + 10 ** (-cp / 400.0))
        white_score = round(win_chance * 10, 1)
        black_score = round(10.0 - white_score, 1)
        return white_score, black_score
    
    # --- NOWA FUNKCJA: Rysowanie w terminalu ---
    def print_visual_board(self, w_score=None, b_score=None):
        print("\n" + "▒"*30)
        if w_score is not None:
            print(f"  BIAŁE: {w_score}/10  |  CZARNE: {b_score}/10")
        print("▒"*30 + "\n")
        
        # Funkcja .unicode(borders=True) rysuje ramki i współrzędne
        # empty_square może zmienić kropki na spacje dla czytelności
        print(self.board.unicode(borders=True, empty_square="·"))
        print("\n" + "▒"*30 + "\n")

    def force_resync(self, vision_fen_part):
        print(f"\n[!!!] WYKRYTO BŁĄD LOGIKI - RESYNCHRONIZACJA [!!!]")
        turn_char = 'w' if self.is_white_turn_global else 'b'
        full_fen = f"{vision_fen_part} {turn_char} KQkq - 0 1"
        try:
            self.board.set_fen(full_fen)
            print("-> Stan naprawiony.")
            self.print_visual_board() # Pokaż planszę po naprawie
        except ValueError:
            print("-> Błąd resynchronizacji.")

    def check_and_apply_move(self, vision_fen_part):
        if self.board.board_fen() == vision_fen_part: return False
        for move in self.board.legal_moves:
            self.board.push(move)
            possible_fen = self.board.board_fen()
            self.board.pop()
            if possible_fen == vision_fen_part:
                print(f"--> Znaleziono legalny ruch: {move}")
                self.board.push(move)
                self.is_white_turn_global = not self.is_white_turn_global 
                return True
        return False

    def run(self):
        print("--- Start Systemu z Wizualizacją ---")
        monitor = self.sct.monitors[1]
        self.board = chess.Board() 
        
        last_raw_fen = ""
        stable_frames = 0
        REQUIRED_STABLE = 2
        desync_counter = 0 
        DESYNC_LIMIT = 5

        while True:
            screenshot = np.array(self.sct.grab(monitor))[:,:,:3]
            rect = self.find_board(screenshot)
            preview = screenshot.copy()
            
            if rect:
                x, y, w, h = rect
                cv2.rectangle(preview, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                cell_w = w // 8; cell_h = h // 8
                matrix = []
                for r in range(8):
                    row_d = []
                    for c in range(8):
                        sq = screenshot[y+r*cell_h : y+(r+1)*cell_h, x+c*cell_w : x+(c+1)*cell_w]
                        is_white = (r + c) % 2 == 0
                        row_d.append(self.identify_piece(sq, is_white))
                    matrix.append(row_d)

                vision_fen_part = self.get_vision_fen(matrix)
                
                if vision_fen_part == last_raw_fen:
                    stable_frames += 1
                else:
                    stable_frames = 0
                    last_raw_fen = vision_fen_part
                    desync_counter = 0

                if stable_frames == REQUIRED_STABLE:
                    if vision_fen_part != self.board.board_fen():
                        move_made = self.check_and_apply_move(vision_fen_part)
                        
                        if move_made:
                            desync_counter = 0
                            info = self.engine.analyse(self.board, chess.engine.Limit(time=0.1))
                            score_obj = info["score"].white()
                            w_score, b_score = self.calculate_score_0_10(score_obj)
                            
                            # --- NOWA WIZUALIZACJA ---
                            self.print_visual_board(w_score, b_score)
                        
                        else:
                            desync_counter += 1
                            if desync_counter > DESYNC_LIMIT:
                                self.force_resync(vision_fen_part)
                                desync_counter = 0

            cv2.imshow('Bot', cv2.resize(preview, (0,0), fx=0.5, fy=0.5))
            if cv2.waitKey(1) & 0xFF == ord('q'): break

        self.engine.quit()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    ChessBot().run()