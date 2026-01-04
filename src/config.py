import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_PATH = os.path.join(BASE_DIR, 'assets')
STOCKFISH_PATH = os.path.join(BASE_DIR, 'stockfish', 'stockfish-windows-x86-64-avx2.exe')

FIXED_SIZE = (64, 64)
MIN_EVAL_CHANGE = 60 # Częstotliwość komentowania (zmiana centypionów)