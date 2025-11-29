import threading
import queue
import google.generativeai as genai
from .config import SYSTEM_PROMPT, GEMINI_API_KEY, MIN_EVAL_CHANGE

class EsportsCommentator:
    def __init__(self):
        self.model = None
        self.queue = queue.Queue()
        
        # Konfiguracja Gemini
        if "TU_WKLEJ" in GEMINI_API_KEY or len(GEMINI_API_KEY) < 10:
            print("[AI WARNING] Brak poprawnego klucza API w config.py!")
        else:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                print(">>> Gemini 1.5 Flash (Google) gotowe do działania!")
            except Exception as e:
                print(f"[AI ERROR] Błąd połączenia z Google: {e}")

        # Start wątku w tle
        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_san, delta, current_cp):
        """Zleca komentarz, jeśli zmiana oceny jest duża."""
        if abs(delta) > MIN_EVAL_CHANGE:
            self.queue.put((move_san, delta, current_cp))

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break
            
            if self.model is None:
                self.queue.task_done()
                continue

            move_san, delta, cp = item
            
            context = "neutralnie"
            if delta < -250: context = "KATASTROFA! Wielki błąd (Blunder)."
            elif delta < -100: context = "Poważna niedokładność, strata przewagi."
            elif delta > 200: context = "GENIALNE POSUNIĘCIE! Ruch meczu."
            elif delta > 80: context = "Świetny, precyzyjny ruch."
            
            user_msg = f"""
            {SYSTEM_PROMPT}
            ---
            Ruch: {move_san}
            Zmiana oceny: {delta/100:.2f}.
            Aktualna ocena: {cp/100:.2f}.
            Analiza: {context}.
            
            Krótki komentarz:
            """
            
            print("\n[AI]: Gemini myśli...")
            try:
                response = self.model.generate_content(user_msg)
                text = response.text.strip()
                print(f"\n🎙️  KOMENTATOR: \"{text}\"\n")
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()