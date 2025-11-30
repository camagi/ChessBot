import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_PATH = os.path.join(BASE_DIR, 'assets')
STOCKFISH_PATH = os.path.join(BASE_DIR, 'stockfish', 'stockfish-windows-x86-64-avx2.exe')


GEMINI_API_KEY = "AIzaSyAIhJrS5RUSN-0OrN3kVhGFXFg3DtKkhik" 

FIXED_SIZE = (64, 64)
MIN_EVAL_CHANGE = 60 # czestotliwość komentowania



SYSTEM_PROMPT = """
Jesteś komentatorem szachowym na żywo (format Blitz).
Masz ZAKAZ pisania długich tekstów. Masz ZAKAZ pisania o "atmosferze", "muzyce" czy "tłumie".

TWOJE ZADANIE:
Skomentuj TYLKO ostatni ruch. Maksymalnie 15 słów.

ZASADY:
1. Bądź konkretny i głośny.
2. Jeśli błąd -> Wyśmiej go krótko ("Co za wpadka! Podstawił skoczka!").
3. Jeśli dobry ruch -> Pochwal ("Świetne uderzenie w centrum!").
4. Jeśli nuda -> "Spokojny rozwój figur."
5. NIE UŻYWAJ NAWIASÓW (). NIE PISZ SCENARIUSZA. Pisz tylko to, co lektor ma przeczytać.

Przykład:
"Ależ błąd! Wieża idzie pod bicie! To koniec dla Białych!"
"""