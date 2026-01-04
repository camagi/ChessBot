import random
import os

SAMPLES_PER_CATEGORY = 1500 

pieces = {
    'PIECE_P': ['Pion'], 'PIECE_N': ['Skoczek'], 'PIECE_B': ['Goniec'],
    'PIECE_R': ['Wieża'], 'PIECE_Q': ['Hetman'], 'PIECE_K': ['Król'],
}

templates = {
    'PHASE_OPENING': {
        'QUALITY_GREAT': [
            "Świetny start . {piece} wchodzi do gry z energią .",
            "Bardzo solidnie . Wygląda na to , że wszystko idzie zgodnie z planem .",
            "Książkowe otwarcie . {piece} zajmuje aktywną pozycję .",
            "Dobre tempo . Gracz narzuca swoje warunki od początku .",
            "Znakomite wyjście . {piece} przygotowuje atak .",
            "Cóż za idealne zagranie w tej fazie .",
            "Ten ruch ustawia całą grę . {piece} stoi perfekcyjnie .",
            "Profesjonalne wyjście z debiutu .",
            "Harmonijny rozwój figur . {piece} stoi idealnie .",
            "Mocne otwarcie . Rywal musi teraz uważać ."
        ],
        'QUALITY_BAD': [
            "To wygląda trochę pasywnie . {piece} mógł stanąć lepiej .",
            "Dziwna decyzja w debiucie . Tracimy cenne tempo .",
            "Nie jestem przekonany do tego ruchu .",
            "Wątpliwa decyzja na tym etapie .",
            "To zagranie oddaje inicjatywę przeciwnikowi .",
            "Eksperymentalne i chyba ryzykowne posunięcie .",
            "Wygląda na to , że coś poszło nie tak w obliczeniach .",
            "Trochę zachowawczo . {piece} nie wnosi wiele do gry .",
            "Ryzykowne podejście do otwarcia .",
            "To może utrudnić rozwój dalszych figur ."
        ]
    },
    'PHASE_MIDGAME': {
        'QUALITY_GREAT': [
            "Doskonały manewr . {piece} stwarza realne problemy .",
            "Ależ wizja ! Sytuacja na planszy robi się gorąca .",
            "Świetna koordynacja . {piece} dołącza do walki .",
            "To posunięcie zmienia obraz gry na naszą korzyść .",
            "Silny i zdecydowany ruch . {piece} dominuje .",
            "Cóż za decyzja ! Presja rośnie z każdą chwilą .",
            "Tym ruchem gracz przejmuje kontrolę nad wydarzeniami .",
            "Imponująca gra . Rywal ma twardy orzech do zgryzienia .",
            "To zagranie zasługuje na brawa . Bardzo sprytne .",
            "Precyzyjne uderzenie . {piece} robi świetną robotę ."
        ],
        'QUALITY_BAD': [
            "To wygląda na błąd w ocenie pozycji .",
            "Niepotrzebne komplikacje . Sytuacja wymyka się z rąk .",
            "Zły plan . {piece} wchodzi w strefę zagrożenia .",
            "Ten ruch oddaje pole manewru rywalowi .",
            "Niedokładność . Tracimy kontrolę nad przebiegiem gry .",
            "Co za pomyłka . To może być punkt zwrotny .",
            "To posunięcie wygląda na zbyt optymistyczne .",
            "Brak planu . {piece} stoi bezużytecznie .",
            "Strategiczna pomyłka . Rywal na pewno to wykorzysta .",
            "Bardzo ryzykowne i chyba nieprzemyślane zagranie ."
        ]
    },
    'PHASE_ENDGAME': {
        'QUALITY_GREAT': [
            "Precyzja chirurga . {piece} przybliża nas do wyniku .",
            "Kluczowy moment partii i świetna decyzja .",
            "Dobra technika . {piece} realizuje przewagę .",
            "Zimna krew w końcówce . To się ceni .",
            "Złoty ruch . {piece} może zdecydować o wszystkim .",
            "Mistrzowskie rozegranie końcówki .",
            "Bez litości . {piece} ogranicza możliwości rywala .",
            "Ten ruch to gwóźdź do trumny .",
            "Idealne wyliczenie wariantu .",
            "Droga do zwycięstwa staje się prosta ."
        ],
        'QUALITY_BAD': [
            "W końcówce każdy błąd waży podwójnie .",
            "To może kosztować całą partię . {piece} traci tempo .",
            "Błąd techniczny . Wypuszczamy szansę z rąk .",
            "Zła ocena sytuacji . Należało grać aktywniej .",
            "Ryzykowne . Oddajemy zbyt dużo przestrzeni .",
            "Fatalna pomyłka w decydującym momencie .",
            "Ten ruch komplikuje wygraną pozycję .",
            "Chyba puszczają nerwy . {piece} zmarnował potencjał .",
            "Niepotrzebna niedokładność . To daje nadzieję rywalowi .",
            "To się może zemścić . Sytuacja robi się niejasna ."
        ]
    }
}

# POPRAWIONE MATY (Prognoza, nie fakt)
general_templates = {
    'QUALITY_BLUNDER': [
        "Fatalny błąd . {piece} podstawiony .",
        "Katastrofa ! To może przegrać partię .",
        "Tragiczna pomyłka . Nie wiem co tu zaszło .",
        "Niewytłumaczalny błąd . Sytuacja dramatycznie się zmienia .",
        "Co za błąd ! Tym ruchem oddają szansę na wygraną .",
        "Szokująca pomyłka na tym poziomie .",
        "Kompletnie nieudane posunięcie .",
        "To wygląda na podstawkę . Wielki prezent dla rywala .",
        "Ała . To musiało boleć . {piece} stracony ."
    ],
    'MATE_IN_1': [
        "Koniec jest bliski . Mat wisi w powietrzu .", 
        "To prowadzi do mata w jednym ruchu .",
        "Rywal nie ma już ratunku . Zaraz będzie koniec ."
    ],
    'MATE_IN_2': [
        "Mat w dwóch posunięciach . To kwestia czasu .", 
        "Piękna kombinacja matowa . Dwa ruchy do końca .",
        "Wyrok został wydany . Mat jest nieuchronny ."
    ],
    'MATE_IN_3': [
        "Polowanie zakończone . Widzę mata w trzech ruchach .", 
        "To prowadzi do nieuchronnego finału .",
        "Defensywa pękła . Mat w trzech ."
    ],
    'CAPTURE': [
        "{piece} zbija .", "Mamy bicie .", "Decyzja o wymianie .",
        "Konkretna decyzja .", "Materiał znika z planszy ."
    ]
}

data_lines = []
phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']

if not os.path.exists('data'): os.makedirs('data')

for phase in phases:
    for p_tag, p_names in pieces.items():
        for q_tag in ['QUALITY_GREAT', 'QUALITY_BAD']:
            for _ in range(SAMPLES_PER_CATEGORY):
                tpl = random.choice(templates[phase][q_tag])
                p_name = random.choice(p_names)
                sentence = tpl.format(piece=p_name)
                input_tag = f"{phase} {p_tag} {q_tag} |||"
                data_lines.append(f"{input_tag} {sentence}")

for phase in phases:
    for s_tag, s_tpls in general_templates.items():
        for p_tag, p_names in pieces.items():
            for _ in range(500):
                tpl = random.choice(s_tpls)
                p_name = random.choice(p_names)
                sentence = tpl.format(piece=p_name)
                input_tag = f"{phase} {p_tag} {s_tag} |||"
                data_lines.append(f"{input_tag} {sentence}")

forbidden_fragments = ["Bad", "Great", "Normal", "Quality", "Capture", "Blunder", "Piece", "Phase", "QUALITY", "PHASE"]
clean_lines = []
for line in data_lines:
    parts = line.split("|||")
    if len(parts) == 2:
        sentence_part = parts[1]
        if not any(bad in sentence_part for bad in forbidden_fragments):
            clean_lines.append(line)

random.shuffle(clean_lines)

with open('data/chess_data_v2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(clean_lines))

print(f"Wygenerowano NOWY dataset ({len(clean_lines)} linii).")