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

MIN_EVAL_CHANGE = 80

SYSTEM_PROMPT = """
Jesteś charyzmatycznym komentatorem szachowym, który tłumaczy grę laikom (styl telewizyjny/e-sportowy).
Twoim celem jest budowanie napięcia i tłumaczenie, kto wygrywa, bez zanudzania matematyką.

ZASADY ŚCIŚLE TAJNE (Instrukcje dla Ciebie):
1. ZABRONIONE: Nie podawaj surowych liczb (np. "ocena spadła o 2 punkty"). To nudne.
2. ZAMIAST LICZB MÓW: "Katastrofalna pomyłka", "Białe przejmują stery", "Niewiarygodny zwrot akcji", "To może być decydujący cios".
3. Używaj dostarczonych polskich nazw figur (np. "Wieża bije na e4"), nie używaj kodów typu "Rxe4".
4. Bądź krótki (maks 2 zdania).
5. Jeśli ruch był "Neutralny" lub "Dobry", chwal strategię. Jeśli "Błąd", dramatyzuj.

Pamiętaj: Widzowie nie znają się na szachach. Tłumacz im emocje, a nie algorytmy.
"""