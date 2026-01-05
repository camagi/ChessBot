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
        
        self._last_intro_template = ""
        self._last_filler = ""
        
        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        force = False
        
        # 1. ZAWSZE KOMENTUJ:
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "FATALNY" in data['quality']: force = True
        if "Świetny" in data['quality']: force = True
        if '#' in move_san or "+" in move_san or 'x' in move_san: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        
        # 2. SPECJALNE ZASADY DLA DEBIUTU:
        # Zawsze komentuj ruchy Królem (K) w debiucie
        if 'K' in move_san and data['phase'] == "DEBIUT": force = True
        
        # Komentuj "Niedokładność", chyba że to zwykły pionek
        is_pawn = not any(c in move_san[0] for c in ['N','B','R','Q','K'])
        if "Niedokładność" in data['quality'] and not is_pawn: force = True

        # Komentuj figury (nie piony) częściej
        if not is_pawn and data['phase'] != "DEBIUT":
            force = True

        # Jeśli wynik zmienił się wyraźnie (np. o 0.8 piona = 80cp)
        if abs(data['delta']) >= 80: force = True

        if not force:
            self.history.append(data)
            return

        self.queue.put((move_polish, move_san, data))

    # --- FUNKCJE POMOCNICZE ---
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
        parts = move_polish.split(' ')
        piece_nominative = parts[0]
        rest_of_move = " ".join(parts[1:]) 
        
        if "Roszada" in move_polish:
            piece_nominative = move_polish
            rest_of_move = ""

        piece_instr = self._get_instrumental_case(piece_nominative)
        player_gen = self._get_player_genitive(who)
        
        # --- ZMIANA: Wykrywanie bić w polskiej nazwie ---
        is_capture_pl = "bije" in move_polish
        
        if is_capture_pl:
            # Szablony specjalnie dla bić (żeby unikać "grają pionem bije")
            templates = [
                f"{who}: {move_polish}.",
                f"{piece_nominative} {player_gen} zbija {rest_of_move.replace('bije ', '')}.",
                f"Mamy bicie: {move_polish}.",
                f"Wymiana na planszy: {move_polish}.",
                f"{who} decydują się na bicie {piece_instr}.",
                f"Agresywne zagranie {player_gen} - {move_polish}."
            ]
        else:
            # Standardowe szablony dla ruchów cichych
            templates = [
                f"{who} grają {piece_instr} {rest_of_move}.",
                f"{who}. {move_polish}.",
                f"Decyzja {player_gen}: {move_polish}.",
                f"Teraz {piece_nominative} {rest_of_move}.",
                f"{who} wybierają ruch {piece_instr}.",
                f"Odpowiedź {player_gen}. {move_polish}.",
                f"{move_polish}.",
                f"{who} wykonują ruch {piece_instr}."
            ]
        
        if 'x' in san_move and not is_capture_pl: # Zabezpieczenie dla en passant itp
             templates.append(f"Bicie! {move_polish}.")
        
        if '+' in san_move:
            templates.append(f"Szach! {move_polish}.")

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
        return text

    def _clean_ai_output(self, text, is_capture):
        if not text: return ""
        bad_patterns = [r"quality_\w+", r"phase_\w+", r"piece_\w+", r"capture", r"blunder", r"mate_in_\d"]
        clean_text = text
        for pattern in bad_patterns:
            clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
            
        forbidden_words = [
            "dominuje", "dominują", "wygrywa", "przewaga", "przewagę", 
            "straty", "odrabia", "miażdży", "fatalna", "zwycięstwo", 
            "szala", "wynik", "przegrywa", "książkowe", "teoria", "teoretyczne"
        ]
        
        lower_text = clean_text.lower()
        for word in forbidden_words:
            if word in lower_text: return "" 
        
        clean_text = clean_text.replace("_", " ").replace("|||", "").strip()
        return re.sub(r'\s+', ' ', clean_text)

    def _get_lstm_tag(self, move_san, quality_text, is_check, mate_in, is_capture, phase_text):
        phase_tag = "PHASE_MIDGAME" 
        if "DEBIUT" in phase_text: phase_tag = "PHASE_OPENING"
        elif "KOŃCÓWKA" in phase_text: phase_tag = "PHASE_ENDGAME"

        first_char = move_san[0]
        piece_tag = "PIECE_P"
        if first_char in ['N', 'B', 'R', 'Q', 'K']: piece_tag = f"PIECE_{first_char}"
            
        if "FATALNY" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BLUNDER |||"
        if "Błąd" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        
        # ZMIANA: Niedokładność też traktujemy jako 'złą jakość' dla AI, 
        # żeby wygenerowała coś ciekawszego niż ciszę.
        if "Niedokładność" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        
        if "Świetny" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
        if is_capture: return f"{phase_tag} {piece_tag} CAPTURE |||"

        return f"{phase_tag} {piece_tag} QUALITY_NORMAL |||"

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break

            move_polish, move_san, data = item
            
            # --- ZMIENNA "REŻYSERA" ---
            has_error = "FATALNY" in data['quality'] or "Błąd" in data['quality']
            # Niedokładność też traktujemy poważniej
            has_inaccuracy = "Niedokładność" in data['quality']
            has_great = "Świetny" in data['quality']
            
            full_parts = []
            
            # 1. WSTĘP
            intro = self._build_natural_intro(data['who'], move_polish, move_san)
            full_parts.append(intro)

            # 2. AI
            is_capture = 'x' in move_san
            lstm_tag = self._get_lstm_tag(move_san, data['quality'], data['is_check'], data['mate_in'], is_capture, data['phase'])
            
            should_ai = True
            # AI nie mówi, jeśli to zwykły pionek w debiucie bez błędu
            if "QUALITY_NORMAL" in lstm_tag and not data['is_check'] and data['phase'] == "DEBIUT": should_ai = False
            
            # ZAWSZE mów przy ruchu Królem w debiucie
            if 'K' in move_san and data['phase'] == "DEBIUT": should_ai = True

            if should_ai:
                raw_ai = self.model.generate_content(lstm_tag)
                clean_ai = self._clean_ai_output(raw_ai, is_capture)
                if clean_ai: 
                    full_parts.append(clean_ai)
                else:
                    # Jeśli AI milczy, a to ruch królem w debiucie - dodaj filler
                    if 'K' in move_san and data['phase'] == "DEBIUT":
                        full_parts.append("Odważny spacer królem.")

            # --- 3. LOGIKA KOMENTARZA ---
            if has_error or has_inaccuracy:
                if has_error:
                    error_msg = "To chyba pomyłka." if "Błąd" in data['quality'] else "Ojej, to wygląda na poważny błąd."
                else:
                    error_msg = "To ryzykowne zagranie." # Dla niedokładności

                full_parts.append(error_msg)
                
                # Sugeruj lepszy ruch tylko przy faktycznych błędach lub dużej stracie
                if has_error and data['best_move']:
                    clean_played = move_san.replace('+', '').replace('x', '')
                    clean_best = data['best_move'].replace('+', '').replace('x', '').replace('#', '')
                    if clean_played != clean_best:
                        better_pl = self._translate_notation(data['best_move'])
                        full_parts.append(f"Bezpieczniej było {better_pl}.")
                        
            elif has_great:
                full_parts.append("Znakomite posunięcie!")
                situation = data.get('situation', '')
                if situation and "wyrównana" not in situation:
                    full_parts.append(situation)
                    
            else:
                situation = data.get('situation', '')
                is_boring = "wyrównana" in situation or "nieco lepiej" in situation
                
                if not is_boring and random.random() < 0.5:
                    full_parts.append(situation)

            final_text = " ".join(full_parts)
            
            print(f"[Neural] Tag: {lstm_tag}")
            print(f"🎙️  KOMENTATOR: {final_text}\n")
            
            mood = "HIGH" if (has_error or has_great) else "NORMAL"
            self.voice.say(final_text, mood=mood)
            self.history.append(data)
            
            self.queue.task_done()