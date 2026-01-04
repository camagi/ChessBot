import random
import os

# ILOŚĆ DANYCH (Solidna dawka dla dobrego treningu)
SAMPLES_PER_CATEGORY = 800 

pieces = {
    'PIECE_P': ['Pion', 'Pionek'],
    'PIECE_N': ['Skoczek', 'Koń'],
    'PIECE_B': ['Goniec',],
    'PIECE_R': ['Wieża'],
    'PIECE_Q': ['Hetman', 'Dama'],
    'PIECE_K': ['Król'],
}

# SZABLONY (Czysty Polski, Mianownik, Spacje przed kropkami)
templates = {
    # --- DEBIUT ---
    'PHASE_OPENING': {
        'QUALITY_GREAT': [
            "Świetny rozwój . {piece} zajmuje idealne pole .",
            "Bardzo solidnie . {piece} kontroluje centrum .",
            "Książkowe otwarcie . {piece} wchodzi do gry .",
            "Dobre tempo . {piece} wywiera presję od początku .",
            "Znakomite wyjście . {piece} przygotowuje atak ."
        ],
        'QUALITY_BAD': [
            "Strata tempa . {piece} porusza się niepotrzebnie .",
            "To błąd w debiucie . {piece} blokuje rozwój .",
            "Zbyt pasywnie . {piece} stoi niedokładnie .",
            "Wątpliwa decyzja . {piece} powinien walczyć o centrum .",
            "Ryzykowne otwarcie . {piece} osłabia strukturę ."
        ]
    },
    
    # --- GRA ŚRODKOWA ---
    'PHASE_MIDGAME': {
        'QUALITY_GREAT': [
            "Doskonały manewr . {piece} poprawia pozycję .",
            "Ależ wizja . {piece} stwarza ogromne zagrożenie .",
            "Świetna koordynacja . {piece} dołącza do ataku .",
            "To posunięcie otwiera ważne linie . {piece} jest aktywny .",
            "Silny i pozycyjny ruch . {piece} stoi doskonale ."
        ],
        'QUALITY_BAD': [
            "To wygląda na błąd pozycyjny . {piece} zostaje odcięty .",
            "Niepotrzebne osłabienie . {piece} staje się celem .",
            "Zły plan . {piece} wchodzi w tłok .",
            "Ten ruch oddaje inicjatywę . {piece} stoi źle .",
            "Niedokładność . {piece} traci kontrolę nad polem ."
        ]
    },

    # --- KOŃCÓWKA ---
    'PHASE_ENDGAME': {
        'QUALITY_GREAT': [
            "Precyzja chirurga . {piece} przybliża do wygranej .",
            "Kluczowy ruch w końcówce . {piece} dominuje .",
            "Dobra technika . {piece} toruje drogę do promocji .",
            "Świetna gra . {piece} ogranicza ruchy oponenta .",
            "Złoty ruch . {piece} może zdecydować o losach partii ."
        ],
        'QUALITY_BAD': [
            "W końcówce każdy ruch jest ważny . {piece} traci tempo .",
            "To może kosztować wygraną . {piece} gra pasywnie .",
            "Błąd techniczny . {piece} wypuszcza przewagę .",
            "Zła ocena sytuacji . {piece} powinien być aktywniejszy .",
            "Ryzykowne . {piece} oddaje zbyt dużo przestrzeni ."
        ]
    }
}

general_templates = {
    'QUALITY_BLUNDER': [
        "Fatalny błąd . {piece} podstawiony .",
        "Katastrofa . {piece} idzie pod bicie .",
        "Tragiczna pomyłka . To może przegrać partię .",
        "Niewytłumaczalny błąd . {piece} jest stracony ."
    ],
    'MATE_IN_1': [
        "Szach mat . Koniec gry .", 
        "Egzekucja . Mat w jednym ruchu ."
    ],
    'MATE_IN_2': [
        "Nie ma ratunku . Mat w dwóch ruchach .", 
        "Piękna kombinacja . Mat w dwa ."
    ],
    'MATE_IN_3': [
        "Polowanie zakończone . Mat w trzech ruchach .", 
        "To prowadzi do mata w trzech ."
    ],
    'CAPTURE': [
        "{piece} zbija .",
        "Mamy bicie .",
        "{piece} eliminuje zagrożenie .",
        "Decyzja o biciu . {piece} czyści pole .",
        "Następuje bicie ."
    ]
}

data_lines = []
phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']

if not os.path.exists('data'):
    os.makedirs('data')

# 1. Generowanie fazowe
for phase in phases:
    for p_tag, p_names in pieces.items():
        for q_tag in ['QUALITY_GREAT', 'QUALITY_BAD']:
            for _ in range(SAMPLES_PER_CATEGORY):
                tpl = random.choice(templates[phase][q_tag])
                p_name = random.choice(p_names)
                sentence = tpl.format(piece=p_name)
                input_tag = f"{phase} {p_tag} {q_tag} |||"
                line = f"{input_tag} {sentence}"
                data_lines.append(line)

# 2. Generowanie ogólne
for phase in phases:
    for s_tag, s_tpls in general_templates.items():
        for p_tag, p_names in pieces.items():
            for _ in range(200):
                tpl = random.choice(s_tpls)
                p_name = random.choice(p_names)
                sentence = tpl.format(piece=p_name)
                input_tag = f"{phase} {p_tag} {s_tag} |||"
                line = f"{input_tag} {sentence}"
                data_lines.append(line)

# 3. FILTR BEZPIECZEŃSTWA (Usuwa angielskie śmieci)
forbidden_words = ["Bad", "Great", "Normal", "Quality", "Capture", "Blunder", "Piece"]
clean_lines = []

for line in data_lines:
    # Sprawdzamy tylko część tekstową (po |||)
    sentence_part = line.split("|||")[1]
    if not any(bad in sentence_part for bad in forbidden_words):
        clean_lines.append(line)

random.shuffle(clean_lines)

with open('data/chess_data_v2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(clean_lines))

print(f"Wygenerowano CZYSTY dataset ({len(clean_lines)} linii).")