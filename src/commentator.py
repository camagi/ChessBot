import threading
import queue
import google.generativeai as genai
from .config import SYSTEM_PROMPT, GEMINI_API_KEY, MIN_EVAL_CHANGE

class EsportsCommentator:
    def __init__(self):
        self.model = None
        self.queue = queue.Queue()
        
        if "TU_WKLEJ" in GEMINI_API_KEY or len(GEMINI_API_KEY) < 10:
            print("[AI WARNING] Brak klucza API!")
        else:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                self.model = genai.GenerativeModel('gemini-2.5-flash') 
                print(">>> Gemini AI gotowe do działania!")
            except Exception as e:
                print(f"[AI ERROR] {e}")

        threading.Thread(target=self._worker, daemon=True).start()

    # --- TU BYŁ BŁĄD: ZMIENIAMY ARGUMENTY NA (self, move_polish, move_san, data) ---
    def comment_on_move(self, move_polish, move_san, data):
        """
        data = słownik z game_engine (quality, mate_in, opening, best_move itp.)
        """
        # 1. Filtrowanie nudy
        # Zawsze komentuj, jeśli jest MAT, SZACH lub zmiana OTWARCIA lub BŁĄD
        force_comment = False
        if data['mate_in'] is not None and abs(data['mate_in']) <= 3: force_comment = True
        if data['is_check']: force_comment = True
        if data['quality'] in ["FATALNY BŁĄD", "Świetny ruch"]: force_comment = True
        if data['opening'] != "Początek partii": force_comment = True

        # Jeśli nic ciekawego się nie dzieje i delta mała -> pomiń
        if not force_comment and abs(data['delta']) < MIN_EVAL_CHANGE:
            return

        self.queue.put((move_polish, move_san, data))

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break
            if self.model is None: self.queue.task_done(); continue

            move_polish, move_san, data = item
            
            # Budowanie kontekstu
            special_info = ""
            if data['opening'] != "Początek partii":
                special_info += f"\n- Rozgrywane otwarcie: {data['opening']}."
            
            if data['is_check']:
                special_info += "\n- UWAGA: Na planszy jest SZACH!"
            
            if data['mate_in']:
                special_info += f"\n- ALARM: Wykryto MAT w {abs(data['mate_in'])} ruchach!"
            
            if "BŁĄD" in data['quality'] and data['best_move']:
                special_info += f"\n- Silnik sugeruje, że lepsze było: {data['best_move']}."

            status = "Wyrównana gra."
            if data['w_score'] > 7: status = "Białe dominują."
            if data['b_score'] > 7: status = "Czarne dominują."

            user_msg = f"""
            {SYSTEM_PROMPT}
            ---
            RAPORT SZACHOWY:
            Ruch: {data['who']} zagrali "{move_polish}" ({move_san}).
            Jakość ruchu: {data['quality']}.
            Sytuacja punktowa: {status}
            {special_info}
            
            Skomentuj to dynamicznie, nawiązując do tych szczegółów!
            """
            
            print("\n[Studio]: Gemini analizuje...")
            try:
                response = self.model.generate_content(user_msg)
                text = response.text.strip()
                print(f"\n🎙️  KOMENTATOR: \"{text}\"\n")
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()