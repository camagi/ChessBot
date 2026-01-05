import threading
import queue
import random
from collections import deque
import re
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
        # Logika wymuszania komentarza (force)
        force = False
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "Świetny" in data['quality']: force = True
        if '#' in move_san or "+" in move_san: force = True
        if 'x' in move_san: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        
        is_pawn = not any(c in move_san[0] for c in ['N','B','R','Q','K'])
        # Jeśli to nie pionek i nie debiut, warto skomentować
        if not is_pawn and data['phase'] != "DEBIUT":
            force = True

        # Jeśli wynik zmienił się drastycznie (np. o 10%)
        if abs(data['delta']) >= 100: # w centypionach
            force = True

        if not force:
            self.history.append(data)
            return

        self.queue.put((move_polish, move_san, data))

    # --- GRAMATYKA ---
    def _get_instrumental_case(self, piece_name):
        mapping = {
            "Pion": "pionem", "Skoczek": "skoczkiem", "Goniec": "gońcem",
            "Wieża": "wieżą", "Hetman": "hetmanem", "Król": "królem",
            "Roszada długa": "długą roszadą", "Roszada krótka": "krótką roszadą"
        }
        return mapping.get(piece_name, piece_name)

    def _get_player_genitive(self, who):
        if "Białe" in who: return "Białych"
        if "Czarne" in who: return "Czarnych"
        return who

    def _build_natural_intro(self, who, move_polish, san_move):
        """Bogatsza baza szablonów"""
        parts = move_polish.split(' ')
        piece_nominative = parts[0]
        rest_of_move = " ".join(parts[1:]) 
        
        if "Roszada" in move_polish:
            piece_nominative = move_polish
            rest_of_move = ""

        piece_instr = self._get_instrumental_case(piece_nominative)
        player_gen = self._get_player_genitive(who)
        
        # Lista szablonów - im więcej, tym mniej monotonii
        templates = [
            f"{who} grają {piece_instr} {rest_of_move}.",
            f"{who}. {move_polish}.",
            f"Decyzja {player_gen}: {move_polish}.",
            f"Teraz widzimy {piece_instr} {rest_of_move}.",
            f"{piece_nominative} wędruje {rest_of_move}.",
            f"{who} wybierają {piece_instr}.",
            f"Odpowiedź {player_gen}. {move_polish}.",
            f"I {move_polish} w wykonaniu {player_gen}.",
            f"Na szachownicy zmiana: {move_polish}.",
            f"{who} wykonują ruch {piece_instr}."
        ]
        
        if 'x' in san_move:
             templates.extend([
                 f"{who} decydują się na bicie {piece_instr} {rest_of_move}.",
                 f"{who} atakują! {move_polish}.",
                 f"Wymiana. {move_polish}.",
                 f"Agresywne zagranie {player_gen}, bicie na planszy."
             ])
        
        if '+' in san_move:
            templates.extend([
                f"Szach! {move_polish}.",
                f"Król {player_gen} zagrożony. {move_polish}."
            ])

        # Losowanie bez powtórzeń
        selected = random.choice(templates)
        for _ in range(10):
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
        """Filtruje halucynacje AI (oceny wyniku)"""
        if not text: return ""
        
        # 1. Usuwanie technicznych tagów
        bad_patterns = [r"quality_\w+", r"phase_\w+", r"piece_\w+", r"capture", r"blunder", r"mate_in_\d"]
        clean_text = text
        for pattern in bad_patterns:
            clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
            
        # 2. Usuwanie HALUCYNACJI (Słowa zakazane dla AI, bo AI nie zna wyniku)
        # AI ma opisywać styl, a nie kto wygrywa.
        forbidden_words = [
            "dominuje", "dominują", "wygrywa", "przewaga", "przewagę", 
            "straty", "odrabia", "miażdży", "fatalna", "zwycięstwo",
            "szala", "wynik", "przegrywa"
        ]
        
        lower_text = clean_text.lower()
        for word in forbidden_words:
            if word in lower_text:
                return "" # Jeśli AI próbuje zgadywać wynik, uciszamy je dla tego zdania
        
        # 3. Usuwanie tekstów o biciu, jeśli nie było bicia
        capture_keywords = ["zbija", "bicie", "wymian", "materiał", "znika", "usuwa"]
        if not is_capture:
            if any(word in lower_text for word in capture_keywords):
                return ""
                
        clean_text = clean_text.replace("_", " ").replace("|||", "").strip()
        return re.sub(r'\s+', ' ', clean_text)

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
            return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
            
        if "Świetny" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
        if is_capture: return f"{phase_tag} {piece_tag} CAPTURE |||"

        return f"{phase_tag} {piece_tag} QUALITY_NORMAL |||"

    def _get_advantage_comment(self, current_data):
        """Komentuje zmianę wyniku. NAPRAWIONA SKALA (0-100%)"""
        if len(self.history) == 0: return ""
        if current_data['mate_in'] is not None: return ""
        
        prev_data = self.history[-1]
        
        # Wartości są teraz w procentach (np. 58.0)
        curr = float(current_data['w_score']) 
        prev = float(prev_data['w_score'])
        diff = curr - prev # Np. +5.0%
        
        # --- LOGIKA ZMIANY (Dynamika) ---
        if diff > 10.0: # Duży skok dla białych
            return "Białe przejmują inicjatywę."
        elif diff < -10.0: # Duży skok dla czarnych
            return "Czarne przejmują inicjatywę."
            
        # --- LOGIKA DOMINACJI (Statyczna) ---
        # Tylko jeśli wynik jest naprawdę wysoki, a nie 58%
        if curr > 75.0: return "Białe dominują w tej pozycji."
        if curr < 25.0: return "Czarne dominują w tej pozycji."

        return ""

    def _worker(self):
        move_counter = 0 
        short_fillers = [
            "Ciekawe posunięcie.", "Zobaczmy co dalej.", "Spokojna gra.", 
            "Obie strony grają uważnie.", "Czekamy na rozwój wypadków.",
            "To mi się podoba.", "Solidne zagranie.", "Klasyka gatunku.",
            "Bez pośpiechu.", "Gra nabiera tempa.", "Pozycja wygląda stabilnie.",
            "Standardowy rozwój.", "Szukanie słabych punktów.", "Walka o centrum."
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
                full_comment = self._build_natural_intro(data['who'], move_polish, move_san)
                
                # 2. AI (Z filtrowaniem)
                is_capture = 'x' in move_san
                lstm_tag = self._get_lstm_tag(move_san, data['quality'], data['is_check'], data['mate_in'], is_capture, current_phase)

                should_ai_speak = True
                if "QUALITY_NORMAL" in lstm_tag and not data['is_check']: should_ai_speak = False
                if "CAPTURE" in lstm_tag: should_ai_speak = False

                if should_ai_speak:
                    raw_ai = self.model.generate_content(lstm_tag)
                    clean_ai = self._clean_ai_output(raw_ai, is_capture)
                    if clean_ai: 
                        full_comment += f" {clean_ai}"
                    else:
                        # Jeśli AI wygenerowało bzdury i je wycięliśmy -> daj fillera
                        if random.random() < 0.5:
                            full_comment += f" {random.choice(short_fillers)}"
                else:
                    if random.random() < 0.3: # Mniejsza szansa na fillery
                        selected_filler = random.choice(short_fillers)
                        for _ in range(5):
                            if selected_filler != self._last_filler: break
                            selected_filler = random.choice(short_fillers)
                        self._last_filler = selected_filler
                        full_comment += f" {selected_filler}"

                # 3. DYNAMIKA
                adv_msg = self._get_advantage_comment(data)
                if adv_msg: full_comment += f" {adv_msg}"

                # 4. SUGESTIE
                was_error = ("BŁĄD" in data['quality'] or "FATALNY" in data['quality'])
                if '#' not in move_san and was_error and data['best_move']:
                    clean_played = move_san.replace('+', '').replace('x', '')
                    clean_best = data['best_move'].replace('+', '').replace('x', '').replace('#', '')
                    
                    if clean_played != clean_best:
                        better_move_pl = self._translate_notation(data['best_move'])
                        # Prosta logika doboru wstępu
                        prefixes = ["Lepsza była", "Warto było zagrać", "Silnik widzi", "Można było"]
                        full_comment += f" {random.choice(prefixes)} {better_move_pl}."

                # 5. OSTATECZNA WERYFIKACJA SYTUACJI
                situation_text = data.get('situation', '')
                if situation_text and "wyrównana" not in situation_text:
                    # Dodaj tylko jeśli nie kłóci się z tym co już powiedzieliśmy
                    if "dominu" not in full_comment and "przewag" not in full_comment:
                        full_comment += f" {situation_text}"

                print(f"[Neural] Tag: {lstm_tag}")
                print(f"🎙️  KOMENTATOR: {full_comment}\n")
                
                self.voice.say(full_comment, mood=mood_for_voice)
                self.history.append(data)
                
            except Exception as e:
                print(f"[AI Error]: {e}")
            
            self.queue.task_done()