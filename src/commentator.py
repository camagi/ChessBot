import threading
import queue
import google.generativeai as genai
from collections import deque
from .config import SYSTEM_PROMPT, GEMINI_API_KEY, MIN_EVAL_CHANGE

class EsportsCommentator:
    def __init__(self):
        self.model = None
        self.queue = queue.Queue()
        
        # Pamięć (opcjonalna, na razie nieużywana w prostym prompcie, ale zostawiam na przyszłość)
        self.history = deque(maxlen=2) 
        
        if "TU_WKLEJ" in GEMINI_API_KEY or len(GEMINI_API_KEY) < 10:
            print("[AI WARNING] Brak klucza API!")
        else:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                # Używamy wersji 2.5 zgodnie z życzeniem
                self.model = genai.GenerativeModel('gemini-2.5-flash')
                print(">>> Gemini AI gotowe!")
            except Exception as e:
                print(f"[AI ERROR] {e}")

        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        # Filtrowanie - jeśli nic się nie dzieje, nie wysyłaj do AI
        # (Chyba że to mat, szach, błąd lub zmiana fazy)
        force = False
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "Świetny" in data['quality']: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        
        # Jeśli delta jest mała i nic specjalnego się nie dzieje -> IGNORUJ
        if not force and abs(data['delta']) < MIN_EVAL_CHANGE:
            return

        self.queue.put((move_polish, move_san, data))

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break
            if self.model is None: self.queue.task_done(); continue

            move_polish, move_san, data = item
            
            # --- KONTEKST ---
            score_diff = data['w_score'] - data['b_score']
            game_status = "Gra wyrównana."
            if score_diff > 4: game_status = "Białe wygrywają."
            elif score_diff < -4: game_status = "Czarne wygrywają."

            tactical_hint = ""
            if "BŁĄD" in data['quality']:
                tactical_hint = f"Powinno być: {data['best_move']}."
            
            # --- ZMIENNA "TEMPERATURA EMOCJI" ---
            emotion_level = "SPOKOJNY, ANALITYCZNY"
            if "BŁĄD" in data['quality'] or "Świetny" in data['quality'] or data['mate_in']:
                emotion_level = "EKSCYTACJA, EMOCJE"

            if "#" in move_san:
                data['quality'] = "SZACH MAT! (GENIALNE ZAKOŃCZENIE)"
                emotion_level = "MAKSYMALNA EKSCYTACJA, KRZYK, EUFORIA"
                tactical_hint = "Partia dobiegła końca. Wspaniały finisz."
                game_status = f"Koniec gry. Wygrywają {data['who']}."

            user_msg = f"""
            Jesteś komentatorem szachowym.
            
            SYTUACJA: {game_status}
            RUCH: {data['who']} -> "{move_polish}" ({move_san}).
            OCENA RUCHU: {data['quality']}.
            TAKTYKA: {tactical_hint}
            
            INSTRUKCJA DLA CIEBIE:
            1. Ton wypowiedzi: {emotion_level}.
            2. Maksymalnie 2 zdania.
            3. Wyjaśnij sens ruchu, zamiast lać wodę.
            4. Nie używaj cyfr.
            
            Komentarz:
            """
            
            print("\n[Studio]: Gemini analizuje...")
            try:
                response = self.model.generate_content(user_msg)
                text = response.text.strip()
                
                # Tylko wypisujemy w terminalu
                print(f"\n🎙️  KOMENTATOR: {text}\n")
                
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()