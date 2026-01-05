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
        
        # PAMIĘĆ DLA UNIKANIA POWTÓRZEŃ
        self._last_intro_template = ""
        self._last_filler = ""
        
        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        force = False
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "Świetny" in data['quality']: force = True
        if '#' in move_san or "+" in move_san: force = True
        if 'x' in move_san or '=' in move_san: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        
        is_pawn = not any(c in move_san[0] for c in ['N','B','R','Q','K'])
        if not is_pawn and data['phase'] != "DEBIUT":
            force = True

        if not force and abs(data['delta']) >= 0.3:
            force = True

        if not force:
            self.history.append(data)
            return

        self.queue.put((move_polish, move_san, data))

    # --- GRAMATYKA I ODMIANA ---
    def _get_instrumental_case(self, piece_name):
        """Mianownik -> Narzędnik (Kim? Czym?)"""
        mapping = {
            "Pion": "pionem", "Skoczek": "skoczkiem", "Goniec": "gońcem",
            "Wieża": "wieżą", "Hetman": "hetmanem", "Król": "królem",
            "Roszada długa": "długą roszadą", "Roszada krótka": "krótką roszadą"
        }
        return mapping.get(piece_name, piece_name)

    def _get_player_genitive(self, who):
        """Mianownik -> Dopełniacz (Kogo? Czego?)"""
        if "Białe" in who: return "Białych"
        if "Czarne" in who: return "Czarnych"
        return who

    def _build_natural_intro(self, who, move_polish, san_move):
        """Tworzy naturalne zdanie z unikaniem powtórzeń"""
        
        parts = move_polish.split(' ')
        piece_nominative = parts[0]
        rest_of_move = " ".join(parts[1:]) 
        
        if "Roszada" in move_polish:
            piece_nominative = move_polish
            rest_of_move = ""

        piece_instrumental = self._get_instrumental_case(piece_nominative)
        player_genitive = self._get_player_genitive(who)
        
        templates = [
            f"{who} grają {piece_instrumental} {rest_of_move}.",
            f"{who}. {move_polish}.",
            f"Teraz {who}. {piece_nominative} wędruje {rest_of_move}.",
            f"Odpowiedź {player_genitive}. {move_polish}.",
            f"I {move_polish} w wykonaniu {player_genitive}.",
            f"{piece_nominative} {player_genitive} {rest_of_move}."
        ]
        
        if 'x' in san_move:
             templates.extend([
                 f"{who} decydują się na bicie {piece_instrumental} {rest_of_move}.",
                 f"{who} atakują! {move_polish}."
             ])

        selected = random.choice(templates)
        for _ in range(5):
            if selected != self._last_intro_template: break
            selected = random.choice(templates)
            
        self._last_intro_template = selected
        return selected

    def _translate_notation(self, san_move):
        if not san_move: return ""
        mapping = {'N': 'Skoczek', 'B': 'Goniec', 'R': 'Wieża', 'Q': 'Hetman', 'K': 'Król'}
        
        if "O-O-O" in san_move: return "Roszada długa"
        if "O-O" in san_move: return "Roszada krótka"
        
        is_capture = 'x' in san_move
        is_check = '+' in san_move
        clean = san_move.replace('+', '').replace('#', '').replace('x', '').replace('=', '')
        
        first = clean[0]
        piece_name = "Pion"
        destination = ""

        if first in mapping:
            piece_name = mapping[first]
            destination = clean[1:] 
        else:
            if is_capture and len(clean) >= 2: destination = clean[-2:] 
            else: destination = clean

        text = f"{piece_name} bije na {destination}" if is_capture else f"{piece_name} na {destination}"
        if is_check: text += " z szachem"
        return text

    def _clean_ai_output(self, text, is_capture):
        if not text: return ""
        bad_patterns = [r"quality_\w+", r"phase_\w+", r"piece_\w+", r"capture", r"blunder", r"mate_in_\d"]
        clean_text = text
        for pattern in bad_patterns:
            clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
        clean_text = clean_text.replace("_", " ").strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)

        capture_keywords = ["zbija", "bicie", "wymian", "materiał", "znika", "usuwa"]
        if not is_capture:
            if any(word in clean_text.lower() for word in capture_keywords):
                return ""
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
        
        white_opts = ["Szala zwycięstwa przechyla się na stronę Białych.", "Białe wychodzą na prowadzenie.", "Inicjatywa po stronie Białych."]
        black_opts = ["Przewaga Czarnych rośnie.", "Czarne przejmują inicjatywę.", "Szala przechyla się na stronę Czarnych."]
        
        if diff > 1.0:
            if curr > 8.0: return "Białe dominują całkowicie."
            elif prev < 6.0 and curr >= 6.0: return random.choice(white_opts)
            else: return "Sytuacja Białych się poprawia."
        elif diff < -1.0:
            if prev > 7.0 and curr < 6.0: return "Białe tracą przewagę."
            elif curr < 3.0: return random.choice(black_opts)
            else: return "Czarne odrabiają straty."
        return ""

    def _worker(self):
        move_counter = 0 
        short_fillers = [
            "Ciekawe posunięcie.", "Zobaczmy co dalej.", "Spokojna gra.", 
            "Obie strony grają uważnie.", "Czekamy na rozwój wypadków.",
            "To mi się podoba.", "Solidne zagranie.", "Klasyka gatunku.",
            "Bez pośpiechu.", "Gra nabiera tempa."
        ]

        while True:
            item = self.queue.get()
            if item is None: break

            move_polish, move_san, data = item
            move_counter += 1
            
            # Wymuszenie fazy
            current_phase = data['phase']
            if move_counter > 16: 
                if current_phase == "DEBIUT": current_phase = "GRA ŚRODKOWA"

            mood_for_voice = "NORMAL"
            if "BŁĄD" in data['quality'] or "Świetny" in data['quality'] or data['mate_in']:
                mood_for_voice = "HIGH"
            if "#" in move_san: mood_for_voice = "HIGH"

            try:
                # 1. INTRO
                intro_sentence = self._build_natural_intro(data['who'], move_polish, move_san)
                full_comment = f"{intro_sentence}"
                
                # 2. AI
                is_capture = 'x' in move_san
                lstm_tag = self._get_lstm_tag(move_san, data['quality'], data['is_check'], data['mate_in'], is_capture, current_phase)

                should_ai_speak = True
                if "QUALITY_NORMAL" in lstm_tag and not data['is_check']: should_ai_speak = False
                if "CAPTURE" in lstm_tag: should_ai_speak = False

                if should_ai_speak:
                    raw_ai = self.model.generate_content(lstm_tag)
                    clean_ai = self._clean_ai_output(raw_ai, is_capture)
                    if clean_ai: full_comment += f" {clean_ai}"
                else:
                    if random.random() < 0.4:
                        selected_filler = random.choice(short_fillers)
                        for _ in range(5):
                            if selected_filler != self._last_filler: break
                            selected_filler = random.choice(short_fillers)
                        self._last_filler = selected_filler
                        full_comment += f" {selected_filler}"

                # 3. PRZEWAGA
                adv_msg = self._get_advantage_comment(data)
                if adv_msg: full_comment += f" {adv_msg}"

                # 4. SUGESTIE (Brak słowa "Silnik")
                was_error = ("BŁĄD" in data['quality'] or "FATALNY" in data['quality'])
                if '#' not in move_san and was_error and data['best_move']:
                    clean_played = move_san.replace('+', '').replace('x', '')
                    clean_best = data['best_move'].replace('+', '').replace('x', '').replace('#', '')
                    
                    if clean_played != clean_best:
                        better_move_pl = self._translate_notation(data['best_move'])
                        piece_word = better_move_pl.split(' ')[0]
                        feminine_pieces = ["Wieża", "Roszada", "Dama"]
                        
                        # Tutaj jest zmiana - frazy eksperckie zamiast "Silnik sugeruje"
                        if piece_word in feminine_pieces:
                             prefixes = [
                                 "Natomiast lepsza byłaby",
                                 "Dużo silniejsza była",
                                 "Należało jednak wybrać",
                                 "Kluczowa tutaj była"
                             ]
                        else:
                             prefixes = [
                                 "Natomiast lepszy byłby",
                                 "Dużo silniejszy był",
                                 "Należało jednak wybrać",
                                 "Kluczowy tutaj był"
                             ]
                             
                        full_comment += f" {random.choice(prefixes)} {better_move_pl}."
                
                print(f"[Neural] Tag: {lstm_tag}")
                print(f"🎙️  KOMENTATOR: {full_comment}\n")
                
                self.voice.say(full_comment, mood=mood_for_voice)
                self.history.append(data)
                
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()