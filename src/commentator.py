import threading
import queue
import random
from collections import deque
import re
from difflib import SequenceMatcher 
from .local_ai import LocalChessAI
from .voice import CommentatorVoice

class EsportsCommentator:
    def __init__(self):
        self.queue = queue.Queue()
        self.voice = CommentatorVoice()
        self.model = LocalChessAI()
        self.history = deque(maxlen=3) 
        
        self._last_intro_template = ""
        self._last_ai_text = ""
        self._last_filler = ""
        
        self._recent_phrases = deque(maxlen=8) 
        
        threading.Thread(target=self._worker, daemon=True).start()

    def comment_on_move(self, move_polish, move_san, data):
        self.queue.put((move_polish, move_san, data))

    def _get_instrumental_case(self, piece_name):
        mapping = {
            "Pion": "pionem", "Pionek": "pionkiem",
            "Skoczek": "skoczkiem", "Koń": "koniem",
            "Goniec": "gońcem", "Laufer": "laufrem",
            "Wieża": "wieżą", 
            "Hetman": "hetmanem", "Królowa": "królową",
            "Król": "królem",
            "Roszada długa": "długą roszadą", "Roszada krótka": "krótką roszadą"
        }
        return mapping.get(piece_name, piece_name)

    def _get_player_genitive(self, who):
        if "Białe" in who: return "Białych"
        if "Czarne" in who: return "Czarnych"
        return who

    def _build_dynamic_intro(self, who, move_polish, san_move, quality):
        parts = move_polish.split(' ')
        piece_nominative = parts[0]
        rest_of_move = " ".join(parts[1:]) 
        if "Roszada" in move_polish:
            piece_nominative = move_polish
            rest_of_move = ""

        piece_instr = self._get_instrumental_case(piece_nominative)
        player_gen = self._get_player_genitive(who)
        is_capture_pl = "bije" in move_polish or 'x' in san_move

        templates = []

        if '#' in san_move: 
            templates = [
                f"Koniec! {piece_nominative} kończy grę!",
                f"I to jest mat! {move_polish}!",
                f"Szach mat na planszy! {who} wygrywają."
            ]
        elif '+' in san_move: 
            templates = [
                f"Szach! {piece_nominative} atakuje króla.",
                f"Ostro! {move_polish} z szachem.",
                f"Atak na monarchę! {piece_nominative} nie odpuszcza."
            ]
        elif "FATALNY" in quality: 
            templates = [
                f"O nie! {move_polish}... Co za pomyłka!",
                f"Co tu się stało? {move_polish}?",
                f"Ajajaj... {piece_nominative} chyba się pomylił.",
                f"Szok! {move_polish}. To nie wygląda dobrze."
            ]
        elif "Świetny" in quality or "Dobry" in quality: 
            templates = [
                f"Brawo! {move_polish}!",
                f"Ależ zagranie! {piece_nominative} wchodzi idealnie.",
                f"Pięknie! {who} grają {piece_instr}.",
                f"Znakomicie! {move_polish}. O to chodziło."
            ]
        elif "Błąd" in quality: 
            templates = [
                f"Chyba błąd... {move_polish}.",
                f"Ryzykowne... {piece_nominative} wchodzi w nieznane.",
                f"Nie jestem pewien tego ruchu. {move_polish}."
            ]
        else: 
            if is_capture_pl:
                target = rest_of_move.replace("bije na ", "").replace("bije ", "")
                templates = [
                    f"Wymiana. {piece_nominative} bije na {target}.",
                    f"Bicie! {piece_nominative} zdejmuje figurę.",
                    f"Mamy bicie, {move_polish}.",
                    f"Agresywnie, {piece_nominative} bierze materiał."
                ]
            else:
                templates = [
                    f"Widzimy {move_polish}.",
                    f"{who} grają {piece_instr}.",
                    f"Teraz {piece_nominative} rusza {rest_of_move}.",
                    f"Odpowiedź {player_gen}: {move_polish}.",
                    f"I {move_polish}. Zobaczmy.",
                    f"Kolejne posunięcie, {move_polish}."
                ]

        selected = random.choice(templates)
        self._last_intro_template = selected
        return selected

    def _translate_notation(self, san_move):
        if not san_move: return ""
        mapping = {'N': 'Skoczek', 'B': 'Goniec', 'R': 'Wieża', 'Q': 'Hetman', 'K': 'Król'}
        is_capture = 'x' in san_move
        clean = san_move.replace('+', '').replace('#', '').replace('x', '').replace('=', '')
        first = clean[0]
        piece_name = "Pion"
        destination = clean
        if first in mapping:
            piece_name = mapping[first]
            destination = clean[1:]
        else:
            if is_capture and len(clean) >= 2: destination = clean[-2:]
        text = f"{piece_name} na {destination}"
        if is_capture: text = f"{piece_name} bije na {destination}"
        return text

    def _clean_ai_output(self, text, is_capture, quality, intro_text):
        if not text: return ""
        bad_patterns = [r"quality_\w+", r"phase_\w+", r"piece_\w+", r"capture", r"blunder", r"mate_in_\d", r"\|\|\|"]
        clean_text = text
        for pattern in bad_patterns:
            clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
        lower_text = clean_text.lower()

        if is_capture and ("bicie" in lower_text or "wymiana" in lower_text) and ("bicie" in intro_text.lower() or "wymiana" in intro_text.lower()):
             return ""
        
        intro_lower = intro_text.lower()
        if "błąd" in intro_lower and "błąd" in lower_text: return ""
        if "świetn" in intro_lower and "świetn" in lower_text: return ""

        forbidden = ["silnik", "komputer", "moim zdaniem", "ja bym", "wariant", "analiza", "my", "nasz"]
        if any(w in lower_text for w in forbidden): return ""
        
        clean_text = clean_text.replace("_", " ").replace("|||", "").strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)
        
        clean_text = clean_text.replace(" .", ".").replace(" ,", ",").replace(" !", "!").replace(" ?", "?")
        
        if len(clean_text) > 1:
            clean_text = clean_text[0].upper() + clean_text[1:]
            if clean_text[-1] not in ['.', '!', '?']:
                clean_text += '.'
        return clean_text

    def _sanitize_hallucinations(self, text, move_polish):
        """Podmienia błędne nazwy figur TYLKO w tekście AI, nie dotyka sugestii."""
        piece_map = {
            "pion": "pion", "pionek": "pion", "piona": "pion", "pionem": "pion",
            "skoczek": "skoczek", "koń": "skoczek", "skoczka": "skoczek", "skoczkiem": "skoczek",
            "goniec": "goniec", "laufer": "goniec", "gońca": "goniec", "gońcem": "goniec",
            "wieża": "wieża", "wieżę": "wieża", "wieżą": "wieża",
            "hetman": "hetman", "dama": "hetman", "hetmana": "hetman", "hetmanem": "hetman", "królowa": "hetman",
            "król": "król", "króla": "król", "królem": "król", "monarcha": "król"
        }

        actual_piece = move_polish.split(' ')[0]
        actual_key = actual_piece.lower()
        if actual_key == "pionek": actual_key = "pion"
        if actual_key == "koń": actual_key = "skoczek"

        lower_text = text.lower()
        
        for word, base_type in piece_map.items():
            if word in lower_text:
                if base_type != actual_key:
                    pattern = re.compile(re.escape(word), re.IGNORECASE)
                    text = pattern.sub(actual_piece, text)
        return text

    def _get_lstm_tag(self, move_san, quality_text, is_check, mate_in, is_capture, phase_text):
        first_char = move_san[0]
        piece_tag = "PIECE_P"
        if first_char in ['N', 'B', 'R', 'Q', 'K']: piece_tag = f"PIECE_{first_char}"

        if '#' in move_san: return f"PHASE_ENDGAME {piece_tag} MATE_IN_1 |||"
        
        phase_tag = "PHASE_MIDGAME" 
        if "DEBIUT" in phase_text: phase_tag = "PHASE_OPENING"
        elif "KOŃCÓWKA" in phase_text: phase_tag = "PHASE_ENDGAME"

        if mate_in: return f"{phase_tag} {piece_tag} MATE_IN_{min(abs(mate_in), 3)} |||"
        if "FATALNY" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BLUNDER |||"
        if is_capture: return f"{phase_tag} {piece_tag} CAPTURE |||"
        if is_check: return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
        if "Błąd" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        if "Niedokładność" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        if "Świetny" in quality_text or "Dobry" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"

        return f"{phase_tag} {piece_tag} QUALITY_NORMAL |||"

    def _get_advantage_comment(self, current_data):
        if len(self.history) == 0: return ""
        if current_data['mate_in'] is not None: return ""
        prev_data = self.history[-1]
        try:
            curr = float(current_data['w_score'].replace('%','')) 
            prev = float(prev_data['w_score'].replace('%',''))
        except: return ""
        diff = curr - prev 
        
        white_opts = ["Białe przejmują stery.", "Szala zwycięstwa przechyla się na stronę Białych.", "Białe dociskają śrubę."]
        black_opts = ["Czarne kontratakują.", "Inicjatywa w rękach Czarnych.", "Czarne budują solidną przewagę."]
        
        if diff > 8.0: 
            if curr > 60.0: return random.choice(white_opts)
        elif diff < -8.0:
            if curr < 40.0: return random.choice(black_opts)
        return ""

    def _is_repetitive(self, text):
        text_clean = re.sub(r'[^\w\s]', '', text.lower())
        for recent in self._recent_phrases:
            recent_clean = re.sub(r'[^\w\s]', '', recent.lower())
            if len(text_clean) > 10 and (text_clean in recent_clean or recent_clean in text_clean):
                return True
            ratio = SequenceMatcher(None, text_clean, recent_clean).ratio()
            if ratio > 0.6: 
                return True
        return False

    def _worker(self):
        backup_fillers = [
            "Pozycja wymaga namysłu.", 
            "Czekamy na rozwój wydarzeń.", 
            "Obie strony grają bardzo uważnie.",
            "Sytuacja na planszy się komplikuje.",
            "To jest moment zwrotny.",
            "Solidne posunięcie."
        ]

        while True:
            item = self.queue.get()
            if item is None: break

            move_polish, move_san, data = item
            
            # --- FILTR GADATLIWOŚCI ---
            is_important = (
                "FATALNY" in data['quality'] or 
                "Błąd" in data['quality'] or 
                "Świetny" in data['quality'] or 
                '#' in move_san or 
                '+' in move_san or 
                'x' in move_san or
                data['mate_in'] is not None
            )

            if not is_important and random.random() < 0.5:
                self.history.append(data)
                self.queue.task_done()
                print(f"🎙️  (Pominięto komentarz dla: {move_san})\n")
                continue

            # --- GENEROWANIE ---
            final_text = ""
            attempts = 0
            
            while attempts < 3:
                skip_intro = random.random() < 0.10 and not is_important
                intro = ""
                if not skip_intro:
                    intro = self._build_dynamic_intro(data['who'], move_polish, move_san, data['quality'])

                is_capture = 'x' in move_san
                lstm_tag = self._get_lstm_tag(move_san, data['quality'], data['is_check'], data['mate_in'], is_capture, data['phase'])
                raw_ai = self.model.generate_content(lstm_tag)
                clean_ai = self._clean_ai_output(raw_ai, is_capture, data['quality'], intro)
                
                # --- NAPRAWA LOGIKI: STRAŻNIK DZIAŁA TYLKO NA AI ---
                # Dzięki temu nie "poprawi" sugestii silnika, które mogą dotyczyć innej figury
                clean_ai = self._sanitize_hallucinations(clean_ai, move_polish)

                parts = [intro]
                if clean_ai: parts.append(clean_ai)
                
                # --- SUGESTIE (Teraz dodawane PO sanitizacji AI) ---
                is_bad = "FATALNY" in data['quality'] or "Błąd" in data['quality']
                if is_bad:
                    if data['best_move']:
                        clean_played = move_san.replace('+', '').replace('x', '')
                        clean_best = data['best_move'].replace('+', '').replace('x', '').replace('#', '')
                        if clean_played != clean_best:
                            should_suggest = "FATALNY" in data['quality'] or ("Błąd" in data['quality'] and random.random() < 0.6)
                            if should_suggest:
                                better_pl = self._translate_notation(data['best_move'])
                                sugg_templates = [
                                    f"Lepsza opcja to {better_pl}.",
                                    f"Alternatywą było zagranie: {better_pl}.",
                                    f"Eksperci wskazaliby tu raczej na {better_pl}.",
                                    f"Znacznie solidniej wyglądało {better_pl}.",
                                    f"Można było zagrać: {better_pl}."
                                ]
                                parts.append(random.choice(sugg_templates))
                else:
                    if not clean_ai and random.random() < 0.3:
                        parts.append(random.choice(backup_fillers))

                if not is_bad and '#' not in move_san:
                    adv_msg = self._get_advantage_comment(data)
                    if adv_msg: parts.append(adv_msg)

                final_parts = []
                for p in parts:
                    if p.strip():
                        seg = p.strip()
                        if seg[-1] not in ['.', '!', '?']: seg += '.'
                        final_parts.append(seg)

                candidate = " ".join(final_parts)

                if not self._is_repetitive(candidate):
                    final_text = candidate
                    break 
                
                attempts += 1
            
            if not final_text or len(final_text) < 5:
                intro = self._build_dynamic_intro(data['who'], move_polish, move_san, data['quality'])
                filler = random.choice(backup_fillers)
                final_text = f"{intro} {filler}"

            if final_text:
                print(f"🎙️  KOMENTATOR: {final_text}\n")
                mood = "HIGH" if (is_important) else "NORMAL"
                self.voice.say(final_text, mood=mood)
                self._recent_phrases.append(final_text)
            
            self.history.append(data)
            self.queue.task_done()