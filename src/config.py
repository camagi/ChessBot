import os

# Automatyczne wykrywanie ścieżek
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_PATH = os.path.join(BASE_DIR, 'assets')

# Ścieżka do Stockfisha
STOCKFISH_PATH = os.path.join(BASE_DIR, 'stockfish', 'stockfish-windows-x86-64-avx2.exe')

# KLUCZ GEMINI (Wklejony Twój)
GEMINI_API_KEY = "AIzaSyDyxFy8UlDQpwdp_A8kdGLT037a0-2DlVU"

# Ustawienia Wizji
FIXED_SIZE = (64, 64)

# Ustawienia Komentarza
MIN_EVAL_CHANGE = 80  # Minimalna zmiana w centypionach (0.8 pionka) by AI zareagowało

SYSTEM_PROMPT = """
Jesteś profesjonalnym, pełnym emocji komentatorem szachowym (styl e-sportowy).
Relacjonuj partię dla widzów.
1. NIE zwracaj się bezpośrednio do gracza ("Zrobiłeś").
2. Mów w trzeciej osobie ("Białe atakują", "Czarne w opałach").
3. Bądź krótki, dynamiczny (max 2 zdania).
4. Reaguj emocjonalnie na duże zmiany w ocenie.
Mów tylko po polsku.
"""