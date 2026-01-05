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
        
        # --- FILTRY: KIEDY KOMENTOWAĆ ---
        if data['mate_in'] or data['is_check']: force = True
        if "BŁĄD" in data['quality'] or "FATALNY" in data['quality'] or "Niedokładność" in data['quality']: force = True
        if "Świetny" in data['quality']: force = True
        if '#' in move_san or "+" in move_san or 'x' in move_san: force = True
        if data['phase'] == "KOŃCÓWKA": force = True
        
        # W debiucie komentuj, ale nie każde pchnięcie piona
        if data['phase'] == "DEBIUT":
            is_pawn = not any(c in move_san[0] for c in ['N','B','R','Q','K'])
            # Komentuj figury, bicia, szachy i błędy
            if not is_pawn or 'x' in move_san or '+' in move_san: force = True
            if "BŁĄD" in data['quality'] or "Niedokładność" in data['quality']: force = True
        else:
            force = True 

        if abs(data['delta']) >= 80: force = True

        if not force:
            self.history.append(data)
            return

        self.queue.put((move_polish, move_san, data))

    # --- JĘZYK POLSKI ---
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
        
        is_capture_pl = "bije" in move_polish or 'x' in san_move
        
        templates = []
        if is_capture_pl:
            # Bicia - dynamicznie (Play-by-play)
            target = rest_of_move.replace("bije na ", "").replace("bije ", "")
            templates = [
                f"I ciach! {piece_nominative} bierze na {target}.",
                f"Wymiana. {piece_nominative} zdejmuje figurę.",
                f"Bez czekania, {move_polish}.",
                f"No i {piece_nominative} sprząta materiał.",
                f"Mamy bicie, {move_polish}.",
                f"Agresywnie, {move_polish}."
            ]
        else:
            # Zwykłe ruchy - usunięto "Odpowiedź:", "Decyzja:"
            templates = [
                f"I widzimy {move_polish}.",
                f"Okej, {move_polish}.",
                f"Teraz {piece_nominative} wędruje {rest_of_move}.",
                f"{who} wybierają {piece_instr}.",
                f"Poszło. {move_polish}.",
                f"I {move_polish}. Zobaczmy.",
                f"{who} przestawiają {piece_instr}.",
                f"Jest reakcja. {move_polish}."
            ]
        
        if '+' in san_move:
            templates.append(f"Szach! {piece_nominative} atakuje króla.")

        selected = random.choice(templates)
        for _ in range(5):
            if selected != self._last_intro_template: break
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

    def _clean_ai_output(self, text, is_capture, quality):
        if not text: return ""
        
        bad_patterns = [r"quality_\w+", r"phase_\w+", r"piece_\w+", r"capture", r"blunder", r"mate_in_\d"]
        clean_text = text
        for pattern in bad_patterns:
            clean_text = re.sub(pattern, "", clean_text, flags=re.IGNORECASE)
            
        lower_text = clean_text.lower()

        # Filtry anty-bzdury
        if is_capture:
            if any(w in lower_text for w in ["pasywnie", "rozwój", "zachowawczo", "blokuje"]): return ""

        if "BŁĄD" in quality or "Niedokładność" in quality:
            if any(w in lower_text for w in ["świetny", "dobry", "solidnie", "perfekcyjnie", "planem", "znakomite"]): return ""

        if "Świetny" in quality or "Dobry" in quality:
            if any(w in lower_text for w in ["błąd", "pomyłka", "ryzykowne", "zły", "nieprzemyślane", "pasywnie"]): return ""

        if "silnik" in lower_text or "komputer" in lower_text: return ""

        forbidden_general = [
            "dominuje", "dominują", "wygrywa", "przewaga", "przewagę", 
            "odrabia", "miażdży", "zwycięstwo", "szala", "wynik", "przegrywa"
        ]
        if any(w in lower_text for w in forbidden_general): return ""
        
        clean_text = clean_text.replace("_", " ").replace("|||", "").strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)
        
        if len(clean_text) > 1:
            clean_text = clean_text[0].upper() + clean_text[1:]
            if clean_text[-1] not in ['.', '!', '?']:
                clean_text += '.'
        return clean_text

    def _get_lstm_tag(self, move_san, quality_text, is_check, mate_in, is_capture, phase_text):
        phase_tag = "PHASE_MIDGAME" 
        if "DEBIUT" in phase_text: phase_tag = "PHASE_OPENING"
        elif "KOŃCÓWKA" in phase_text: phase_tag = "PHASE_ENDGAME"

        first_char = move_san[0]
        piece_tag = "PIECE_P"
        if first_char in ['N', 'B', 'R', 'Q', 'K']: piece_tag = f"PIECE_{first_char}"
            
        if "FATALNY" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BLUNDER |||"
        if "Błąd" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        if "Niedokładność" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_BAD |||"
        
        if "Świetny" in quality_text: return f"{phase_tag} {piece_tag} QUALITY_GREAT |||"
        if is_capture: return f"{phase_tag} {piece_tag} CAPTURE |||"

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
        
        white_opts = ["Białe zaczynają cisnąć.", "Robi się niebezpiecznie dla Czarnych.", "Białe łapią rytm."]
        black_opts = ["Czarne przejmują stery.", "Inicjatywa po stronie Czarnych.", "Czarne budują przewagę."]
        
        if diff > 6.0: 
            if curr > 60.0: return random.choice(white_opts)
        elif diff < -6.0:
            if curr < 40.0: return random.choice(black_opts)
        return ""

    def _worker(self):
        short_fillers = [
            "Zobaczymy co z tego wyjdzie.", "Gra się zaostrza.", 
            "Obie strony bardzo uważnie.", "Na razie spokojnie.",
            "Podoba mi się to.", "Solidna pozycja.", "Klasyczne granie.",
            "Szukamy planu.", "Robi się ciekawie."
        ]

        while True:
            item = self.queue.get()
            if item is None: break

            move_polish, move_san, data = item
            
            full_parts = []
            
            # 1. INTRO
            intro = self._build_natural_intro(data['who'], move_polish, move_san)
            full_parts.append(intro)

            # 2. AI
            is_capture = 'x' in move_san
            lstm_tag = self._get_lstm_tag(move_san, data['quality'], data['is_check'], data['mate_in'], is_capture, data['phase'])
            
            raw_ai = self.model.generate_content(lstm_tag)
            clean_ai = self._clean_ai_output(raw_ai, is_capture, data['quality'])
            
            ai_spoken = False
            if clean_ai:
                full_parts.append(clean_ai)
                ai_spoken = True
            
            # --- 3. ANALIZA BŁĘDÓW (FILTROWANA!) ---
            is_bad = "FATALNY" in data['quality'] or "Błąd" in data['quality'] or "Niedokładność" in data['quality']
            
            if is_bad:
                # Reakcja (Filler)
                if not ai_spoken:
                    if "FATALNY" in data['quality']:
                        bad_fillers = ["Ojej, to może boleć.", "Krytyczny moment.", "Chyba missclick.", "To nie wygląda dobrze."]
                    else:
                        bad_fillers = ["Ryzykowne.", "Trochę dziwne.", "Nie jestem przekonany.", "Podejrzany ruch."]
                    
                    full_parts.append(random.choice(bad_fillers))
                
                # --- SUGESTIA (TERAZ RZADZIEJ) ---
                if data['best_move']:
                    clean_played = move_san.replace('+', '').replace('x', '')
                    clean_best = data['best_move'].replace('+', '').replace('x', '').replace('#', '')
                    
                    if clean_played != clean_best:
                        should_suggest = False
                        
                        # LOGIKA PRAWDOPODOBIEŃSTWA
                        if "FATALNY" in data['quality']:
                            should_suggest = True # Zawsze sugeruj przy katastrofie
                        elif "Błąd" in data['quality']:
                            if random.random() < 0.4: should_suggest = True # 40% szans przy błędzie
                        elif "Niedokładność" in data['quality']:
                            if random.random() < 0.1: should_suggest = True # Tylko 10% szans przy niedokładności

                        if should_suggest:
                            better_pl = self._translate_notation(data['best_move'])
                            sugg_templates = [
                                f"Naturalniej wyglądało {better_pl}.",
                                f"Wolałbym zagrać {better_pl}.",
                                f"Chyba lepiej było iść w {better_pl}.",
                                f"Szkoda, że nie poszło {better_pl}.",
                                f"Aż się prosiło o {better_pl}.",
                                f"Trzeba było grać {better_pl}."
                            ]
                            full_parts.append(random.choice(sugg_templates))

            else:
                # Filler dla dobrych ruchów
                if not ai_spoken and random.random() < 0.3:
                    filler = random.choice(short_fillers)
                    if filler != self._last_filler:
                        full_parts.append(filler)
                        self._last_filler = filler

            # 4. DYNAMIKA WYNIKU
            if not is_bad:
                adv_msg = self._get_advantage_comment(data)
                if adv_msg: full_parts.append(adv_msg)

            # 5. STAN GRY
            situation = data.get('situation', '')
            is_boring_sit = "wyrównana" in situation or "nieco lepiej" in situation
            if not is_boring_sit and random.random() < 0.3:
                full_parts.append(situation)

            final_text = " ".join(full_parts)
            final_text = re.sub(r'\s+', ' ', final_text).strip()
            
            print(f"🎙️  KOMENTATOR: {final_text}\n")
            
            mood = "HIGH" if (is_bad or "Świetny" in data['quality'] or '#' in move_san) else "NORMAL"
            self.voice.say(final_text, mood=mood)
            
            self.history.append(data)
            self.queue.task_done()