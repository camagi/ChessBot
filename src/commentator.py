import threading
import queue
import google.generativeai as genai
from collections import deque
from .config import SYSTEM_PROMPT, GEMINI_API_KEY, MIN_EVAL_CHANGE

# --- 1. IMPORT MODUŁU GŁOSU ---
from .voice import CommentatorVoice

class EsportsCommentator:
    def __init__(self):
        self.model = None
        self.queue = queue.Queue()
        
        # --- 2. INICJALIZACJA GŁOSU ---
        self.voice = CommentatorVoice()
        
        # Pamięć (dla kontekstu)
        self.history = deque(maxlen=2) 
        
        if "TU_WKLEJ" in GEMINI_API_KEY or len(GEMINI_API_KEY) < 10:
            print("[AI WARNING] Brak klucza API!")
        else:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                # Model 2.5 Flash
                self.model = genai.GenerativeModel('gemini-2.5-flash')
                print(">>> Gemini AI gotowe!")
            except Exception as e:
                print(f"[AI ERROR] {e}")

        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        # Logika filtrowania (żeby nie komentował nudy)
        force = False
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "Świetny" in data['quality']: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        if "#" in move_san: force = True
        
        if not force and abs(data['delta']) < MIN_EVAL_CHANGE:
            return

        self.queue.put((move_polish, move_san, data))

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break
            if self.model is None: self.queue.task_done(); continue

            move_polish, move_san, data = item
            
            # --- ANALIZA SYTUACJI ---
            score_diff = data['w_score'] - data['b_score']
            game_status = "Gra wyrównana."
            if score_diff > 4: game_status = "Białe wygrywają."
            elif score_diff < -4: game_status = "Czarne wygrywają."

            tactical_hint = ""
            if "BŁĄD" in data['quality']:
                tactical_hint = f"Lepsze było: {data['best_move']}."
            
            # --- USTALANIE EMOCJI DLA GŁOSU ---
            mood_for_voice = "NORMAL"
            emotion_level = "SPOKOJNY"
            
            # Jeśli dzieje się coś ważnego -> Tryb HIGH (Agnieszka mówi szybciej i wyżej)
            if "BŁĄD" in data['quality'] or "Świetny" in data['quality'] or data['mate_in']:
                mood_for_voice = "HIGH"
                emotion_level = "EKSCYTACJA"

            # --- SPECJALNA OBSŁUGA MATA ---
            if "#" in move_san:
                data['quality'] = "SZACH MAT (ZWYCIĘSTWO)!"
                emotion_level = "EUFORIA, KRZYK"
                mood_for_voice = "HIGH"
                tactical_hint = "Koniec gry."
                game_status = f"Wygrywają {data['who']}."

            # --- PROMPT DLA GEMINI ---
            user_msg = f"""
            {SYSTEM_PROMPT}
            
            RAPORT:
            Ruch: {data['who']} -> "{move_polish}".
            Ocena ruchu: {data['quality']}.
            Sytuacja punktowa: {game_status}
            Taktyka: {tactical_hint}
            
            INSTRUKCJA:
            1. Ton: {emotion_level}.
            2. Max 2 zdania.
            3. Wyjaśnij błąd/sukces.
            
            Komentarz:
            """
            
            print("\n[Studio]: Gemini analizuje...")
            try:
                response = self.model.generate_content(user_msg)
                text = response.text.strip()
                
                # Wypisz w terminalu
                print(f"\n🎙️  KOMENTATOR: {text}\n")
                
                # --- 3. POWIEDZ NA GŁOS (Z EMOCJAMI) ---
                self.voice.say(text, mood=mood_for_voice)
                
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()