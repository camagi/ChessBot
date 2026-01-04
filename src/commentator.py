import threading
import queue
import random
from collections import deque
from .config import MIN_EVAL_CHANGE
from .local_ai import LocalChessAI
from .voice import CommentatorVoice

class EsportsCommentator:
    def __init__(self):
        self.queue = queue.Queue()
        
        # --- 1. INICJALIZACJA GŁOSU ---
        self.voice = CommentatorVoice()
        
        # --- 2. INICJALIZACJA TWOJEGO MODELU ---
        self.model = LocalChessAI()
        
        # Pamięć historii
        self.history = deque(maxlen=2) 
        
        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        # --- LOGIKA FILTROWANIA ---
        force = False
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "Świetny" in data['quality']: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        if "#" in move_san or "+" in move_san: force = True
        if 'x' in move_san or '=' in move_san: force = True
        
        # Analiza trendu (tylko jeśli nie ma mata)
        if not data['mate_in'] and len(self.history) > 0:
            prev_data = self.history[-1]
            score_diff = abs(data['w_score'] - prev_data['w_score'])
            if score_diff >= 1.0: force = True

        if not force and abs(data['delta']) < MIN_EVAL_CHANGE:
            # Aktualizujemy historię nawet przy braku komentarza
            self.history.append(data)
            return

        self.queue.put((move_polish, move_san, data))

    def _translate_notation(self, san_move):
        """Pomocnicza funkcja: Zamienia 'Nd5' -> 'Skoczek na d5'"""
        if not san_move: return ""
        mapping = {'N': 'Skoczek', 'B': 'Goniec', 'R': 'Wieża', 'Q': 'Hetman', 'K': 'Król'}
        
        if "O-O-O" in san_move: return "Roszada długa"
        if "O-O" in san_move: return "Roszada krótka"
        
        clean = san_move.replace('+', '').replace('#', '').replace('x', ' bije ')
        first = clean[0]
        
        if first in mapping:
            piece = mapping[first]
            rest = clean[1:]
            return f"{piece} {rest}" if 'bije' in rest else f"{piece} na {rest}"
        else:
            return f"Pion {clean}" if 'bije' in clean else f"Pion na {clean}"

    def _get_lstm_tag(self, move_san, quality_text, is_check, mate_in, is_capture, phase_text):
        phase_tag = "PHASE_MIDGAME" 
        if "DEBIUT" in phase_text: phase_tag = "PHASE_OPENING"
        elif "KOŃCÓWKA" in phase_text: phase_tag = "PHASE_ENDGAME"

        first_char = move_san[0]
        piece_tag = "PIECE_P"
        if first_char in ['N', 'B', 'R', 'Q', 'K']:
            piece_tag = f"PIECE_{first_char}"
            
        # PRIORYTETY
        if '#' in move_san: return f"{phase_tag} {piece_tag} MATE_IN_1 |||"
        if "FATALNY" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BLUNDER |||"
        if "Błąd" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        
        if mate_in:
            abs_mate = abs(mate_in)
            if abs_mate == 1: return f"{phase_tag} {piece_tag} MATE_IN_1 |||"
            if abs_mate == 2: return f"{phase_tag} {piece_tag} MATE_IN_2 |||"
            if abs_mate == 3: return f"{phase_tag} {piece_tag} MATE_IN_3 |||"
            return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
            
        if "Świetny" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
        if 'x' in move_san: return f"{phase_tag} {piece_tag} CAPTURE |||"

        return f"{phase_tag} {piece_tag} QUALITY_NORMAL |||"

    def _get_advantage_comment(self, current_data):
        if len(self.history) == 0: return ""
        
        # WAŻNE: Nie komentuj przewagi przy macie, bo wynik skacze do 0 lub MAX
        if current_data['mate_in'] is not None: return ""
            
        prev_data = self.history[-1]
        curr = current_data['w_score']
        prev = prev_data['w_score']
        diff = curr - prev
        THRESHOLD = 1.0 # 10% szansy na wygraną
        
        white_gains = ["Białe zyskują wyraźną przewagę.", "Szala zwycięstwa przechyla się na stronę Białych.", "Sytuacja Białych znacznie się poprawia."]
        white_loses = ["Białe tracą przewagę.", "Czarne wracają do gry.", "Sytuacja na planszy się wyrównuje."]
        black_gains = ["Czarne powiększają przewagę.", "Czarne dominują w tej pozycji.", "Przewaga Czarnych rośnie."]
        
        comment = ""
        if diff > THRESHOLD:
            comment = random.choice(white_gains)
        elif diff < -THRESHOLD:
            if prev > 6.0: comment = random.choice(white_loses)
            else: comment = random.choice(black_gains)
                
        return comment

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break

            move_polish, move_san, data = item
            player_prefix = f"{data['who']}:" 
            
            mood_for_voice = "NORMAL"
            if "BŁĄD" in data['quality'] or "Świetny" in data['quality'] or data['mate_in']:
                mood_for_voice = "HIGH"
            if "#" in move_san: mood_for_voice = "HIGH"

            try:
                # 1. BAZA
                full_comment = f"{player_prefix} {move_polish}."

                is_capture = 'x' in move_san
                lstm_tag = self._get_lstm_tag(
                    move_san, data['quality'], data['is_check'], 
                    data['mate_in'], is_capture, data['phase']
                )

                # 2. DECYZJA O AI
                should_ai_speak = True
                if "QUALITY_NORMAL" in lstm_tag and not data['is_check'] and not is_capture:
                    should_ai_speak = False

                if should_ai_speak:
                    ai_text = self.model.generate_content(lstm_tag)
                    full_comment += f" {ai_text}"

                # 3. ANALIZA PRZEWAGI
                advantage_msg = self._get_advantage_comment(data)
                if advantage_msg:
                    full_comment += f" {advantage_msg}"

                # 4. SUGESTIA (Naprawiona: nie sugeruje ruchu, który zagraliśmy)
                was_error = ("BŁĄD" in data['quality'] or "FATALNY" in data['quality'])
                
                # Czyścimy ruchy z dodatków (#, +) żeby porównać
                clean_played = move_san.replace('#', '').replace('+', '')
                clean_best = data['best_move'].replace('#', '').replace('+', '') if data['best_move'] else ""
                
                # Warunek: Jest błąd, mamy sugestię, i sugestia jest INNA niż to co zagraliśmy
                if was_error and clean_played != clean_best and data['best_move']:
                    better_move_pl = self._translate_notation(data['best_move'])
                    
                    piece_word = better_move_pl.split(' ')[0]
                    feminine_pieces = ["Wieża", "Roszada", "Dama"] 
                    
                    if piece_word in feminine_pieces:
                        prefixes = ["Natomiast lepsza byłaby", "Lepszym zagraniem byłaby", "Należało jednak zagrać"]
                    else:
                        prefixes = ["Natomiast lepszy byłby", "Lepszym zagraniem byłby", "Należało jednak zagrać"]
                    
                    prefix = random.choice(prefixes)
                    full_comment += f" {prefix} {better_move_pl}."
                
                print(f"[Neural] Tag: {lstm_tag}")
                print(f"🎙️  KOMENTATOR: {full_comment}\n")
                
                self.voice.say(full_comment, mood=mood_for_voice)
                
                self.history.append(data)
                
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()