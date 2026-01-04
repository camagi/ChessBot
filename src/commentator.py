import threading
import queue
import random
from collections import deque
import re
from .config import MIN_EVAL_CHANGE
from .local_ai import LocalChessAI
from .voice import CommentatorVoice

class EsportsCommentator:
    def __init__(self):
        self.queue = queue.Queue()
        self.voice = CommentatorVoice()
        self.model = LocalChessAI()
        self.history = deque(maxlen=2) 
        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        force = False
        
        # 1. Zawsze komentuj ważne momenty
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "Świetny" in data['quality']: force = True
        if '#' in move_san or "+" in move_san: force = True
        if 'x' in move_san or '=' in move_san: force = True
        
        # 2. W końcówce komentuj KAŻDY ruch (bo jest ich mało i są ważne)
        if data['phase'] == "KOŃCÓWKA": force = True
        
        # 3. Jeśli rusza się figura (nie pion), to też warto skomentować dla dynamiki
        # (Chyba że to nudny debiut)
        is_pawn = not any(c in move_san[0] for c in ['N','B','R','Q','K'])
        if not is_pawn and data['phase'] != "DEBIUT":
            force = True

        # 4. Jeśli ocena zmieniła się choć trochę (0.3), to mów
        if not force and abs(data['delta']) >= 0.3:
            force = True

        if not force:
            self.history.append(data)
            return

        self.queue.put((move_polish, move_san, data))

    def _translate_notation(self, san_move):
        if not san_move: return ""
        mapping = {'N': 'Skoczek', 'B': 'Goniec', 'R': 'Wieża', 'Q': 'Hetman', 'K': 'Król'}
        
        # Roszady
        if "O-O-O" in san_move: return "Roszada długa"
        if "O-O" in san_move: return "Roszada krótka"
        
        # Czy to bicie?
        is_capture = 'x' in san_move
        
        # Czyścimy ze znaczków szachowych (+, #, =, x)
        clean = san_move.replace('+', '').replace('#', '').replace('x', '').replace('=', '')
        
        first = clean[0] # Pierwsza litera (N, B, K...) lub pole (e, d...)
        
        piece_name = "Pion"
        destination = ""

        if first in mapping:
            # Figura (np. Ne4 -> e4)
            piece_name = mapping[first]
            destination = clean[1:] 
        else:
            # Pion (np. e4 -> e4)
            # Przy biciu pionem (dxe5 -> de5) clean to 'de5'. Chcemy 'e5'.
            if is_capture and len(clean) >= 2:
                destination = clean[-2:] # Ostatnie dwa znaki to pole docelowe
            else:
                destination = clean

        # Składanie zdania
        if is_capture:
            # "Hetman bije na e4"
            return f"{piece_name} bije na {destination}"
        else:
            # "Hetman na e4"
            return f"{piece_name} na {destination}"

    def _clean_ai_output(self, text):
        if not text: return ""
        bad_patterns = [r"quality_\w+", r"phase_\w+", r"piece_\w+", r"capture", r"blunder", r"mate_in_\d"]
        clean_text = text
        for pattern in bad_patterns:
            clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
        clean_text = clean_text.replace("_", " ").strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)
        return clean_text

    def _get_lstm_tag(self, move_san, quality_text, is_check, mate_in, is_capture, phase_text):
        phase_tag = "PHASE_MIDGAME" 
        if "DEBIUT" in phase_text: phase_tag = "PHASE_OPENING"
        elif "KOŃCÓWKA" in phase_text: phase_tag = "PHASE_ENDGAME"

        first_char = move_san[0]
        piece_tag = "PIECE_P"
        if first_char in ['N', 'B', 'R', 'Q', 'K']: piece_tag = f"PIECE_{first_char}"
            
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
        if is_capture: return f"{phase_tag} {piece_tag} CAPTURE |||"

        return f"{phase_tag} {piece_tag} QUALITY_NORMAL |||"

    def _get_advantage_comment(self, current_data):
        if len(self.history) == 0: return ""
        if current_data['mate_in'] is not None: return ""
        prev_data = self.history[-1]
        curr = current_data['w_score']; prev = prev_data['w_score']; diff = curr - prev
        
        if diff > 1.0:
            if curr > 8.0: return random.choice(["Białe dominują całkowicie.", "Pełna kontrola Białych."])
            elif prev < 6.0 and curr >= 6.0: return "Szala zwycięstwa przechyla się na stronę Białych."
            else: return "Sytuacja Białych się poprawia."
        elif diff < -1.0:
            if prev > 7.0 and curr < 6.0: return "Białe tracą przewagę."
            elif curr < 3.0: return "Przewaga Czarnych rośnie."
            else: return "Czarne odrabiają straty."     
        return ""

    def _worker(self):
        move_counter = 0 # Licznik ruchów lokalnie
        
        short_fillers = [
            "Ciekawe posunięcie.", "Zobaczmy co dalej.", "Spokojna gra.", 
            "Obie strony grają uważnie.", "Czekamy na rozwój wypadków."
        ]

        while True:
            item = self.queue.get()
            if item is None: break

            move_polish, move_san, data = item
            move_counter += 1 # Zwiększamy licznik
            
            # WYMUSZENIE FAZY
            current_phase = data['phase']
            if move_counter > 20: # 10 ruchów białych + 10 czarnych = 20 półruchów
                if current_phase == "DEBIUT":
                    current_phase = "GRA ŚRODKOWA"

            player_prefix = f"{data['who']}:"
            
            mood_for_voice = "NORMAL"
            if "BŁĄD" in data['quality'] or "Świetny" in data['quality'] or data['mate_in']:
                mood_for_voice = "HIGH"
            if "#" in move_san: mood_for_voice = "HIGH"

            try:
                full_comment = f"{player_prefix} {move_polish}."
                
                is_capture = 'x' in move_san
                lstm_tag = self._get_lstm_tag(
                    move_san, data['quality'], data['is_check'], 
                    data['mate_in'], is_capture, current_phase 
                )

                should_ai_speak = True
                if "QUALITY_NORMAL" in lstm_tag and not data['is_check']:
                    should_ai_speak = False
                if "CAPTURE" in lstm_tag:
                    should_ai_speak = False

                if should_ai_speak:
                    raw_ai = self.model.generate_content(lstm_tag)
                    clean_ai = self._clean_ai_output(raw_ai)
                    if clean_ai: full_comment += f" {clean_ai}"
                else:
                    # Jeśli AI milczy, a ruch nie jest "nudny" (przepuszczony przez filtr),
                    # dodaj losowy krótki komentarz z szansą 30%
                    if random.random() < 0.3:
                        full_comment += f" {random.choice(short_fillers)}"

                adv_msg = self._get_advantage_comment(data)
                if adv_msg: full_comment += f" {adv_msg}"

                # Sugestie (Naprawione: brak sugestii przy macie)
                was_error = ("BŁĄD" in data['quality'] or "FATALNY" in data['quality'])
                # Jeśli zagraliśmy mata (#), to nie sugeruj niczego, bo wygraliśmy
                if '#' not in move_san and was_error and data['best_move']:
                    # Upewniamy się, że sugestia nie jest tym samym ruchem
                    clean_played = move_san.replace('+', '').replace('x', '')
                    clean_best = data['best_move'].replace('+', '').replace('x', '').replace('#', '')
                    
                    if clean_played != clean_best:
                        better_move_pl = self._translate_notation(data['best_move'])
                        piece_word = better_move_pl.split(' ')[0]
                        feminine_pieces = ["Wieża", "Roszada", "Dama"] 
                        prefixes = ["Natomiast lepsza byłaby", "Lepszym zagraniem byłaby"] if piece_word in feminine_pieces else ["Natomiast lepszy byłby", "Lepszym zagraniem byłby"]
                        full_comment += f" {random.choice(prefixes)} {better_move_pl}."
                
                print(f"[Neural] Tag: {lstm_tag}")
                print(f"🎙️  KOMENTATOR: {full_comment}\n")
                
                self.voice.say(full_comment, mood=mood_for_voice)
                self.history.append(data)
                
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()