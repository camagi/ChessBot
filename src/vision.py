import cv2
import numpy as np
import mss
import os
from .config import ASSETS_PATH, FIXED_SIZE

class BoardObserver:
    def __init__(self):
        self.sct = mss.mss()
        self.assets = {}
        self.piece_map = {
            'b_bishop': 'b', 'b_king': 'k', 'b_knight': 'n', 'b_pawn': 'p', 'b_queen': 'q', 'b_rook': 'r',
            'w_bishop': 'B', 'w_king': 'K', 'w_knight': 'N', 'w_pawn': 'P', 'w_queen': 'Q', 'w_rook': 'R',
            'empty': None 
        }
        self.load_assets()

    def load_assets(self):
        if not os.path.exists(ASSETS_PATH):
            raise FileNotFoundError(f"Brak folderu assets: {ASSETS_PATH}")
        for f in os.listdir(ASSETS_PATH):
            if f.endswith('.png') and 'chessboard' not in f:
                path = os.path.join(ASSETS_PATH, f)
                img = cv2.resize(cv2.imread(path), FIXED_SIZE)
                key = f.replace('.png', '')
                self.assets[key] = img

    def capture_screen(self, monitor_idx=1):
        monitor = self.sct.monitors[monitor_idx]
        img = np.array(self.sct.grab(monitor))
        return img[:, :, :3]

    def find_board_rect(self, screen_img):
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

    def scan_board(self, screen_img, rect):
        x, y, w, h = rect
        cell_w = w // 8; cell_h = h // 8
        matrix = []
        for r in range(8):
            row_data = []
            for c in range(8):
                sq = screen_img[y+r*cell_h : y+(r+1)*cell_h, x+c*cell_w : x+(c+1)*cell_w]
                is_white = (r + c) % 2 == 0
                piece = self._identify_piece(sq, is_white)
                row_data.append(piece)
            matrix.append(row_data)
        return self._matrix_to_fen_part(matrix)

    def _identify_piece(self, square_img, is_white_square):
        min_diff = float('inf'); best_match = None
        required_color = 'white' if is_white_square else 'green'
        sq_resized = cv2.resize(square_img, FIXED_SIZE)
        margin = 4; h, w = FIXED_SIZE
        sq_cropped = sq_resized[margin:h-margin, margin:w-margin]

        for name, asset_img in self.assets.items():
            if required_color not in name: continue
            asset_cropped = asset_img[margin:h-margin, margin:w-margin]
            diff = np.mean((sq_cropped - asset_cropped) ** 2)
            if diff < min_diff:
                min_diff = diff
                best_match = name.replace('_green', '').replace('_white', '').replace('_yellow', '')
        return self.piece_map.get(best_match, None)

    def _matrix_to_fen_part(self, matrix):
        rows = []
        for row in matrix:
            empty = 0; line = ""
            for cell in row:
                if cell is None: empty += 1
                else:
                    if empty > 0: line += str(empty); empty = 0
                    line += cell
            if empty > 0: line += str(empty)
            rows.append(line)
        return "/".join(rows)