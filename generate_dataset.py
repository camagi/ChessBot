import random

import os



SAMPLES_PER_CATEGORY = 2500



# Synonimy (krótkie i konkretne)

pieces = {

    'PIECE_P': ['Pion', 'Pionek'],

    'PIECE_N': ['Skoczek', 'Koń'],

    'PIECE_B': ['Goniec'],

    'PIECE_R': ['Wieża'],

    'PIECE_Q': ['Hetman', 'Dama'],

    'PIECE_K': ['Król'],

}



# --- SZABLONY E-SPORTOWE ---

templates = {

    'PHASE_OPENING': {

        'QUALITY_GREAT': [

            "Mocne otwarcie . {piece} zajmuje kluczowe pole .",

            "Bardzo solidnie . Pełna kontrola od pierwszych minut .",

            "Teoria w najlepszym wydaniu . {piece} stoi idealnie .",

            "Dobre tempo . Narzucamy swój styl gry .",

            "Agresywnie . {piece} szuka ataku od samego początku .",

            "To jest ten moment . {piece} ustawia całą strategię .",

            "Profesjonalne wyjście z debiutu .",

            "Świetny rozwój . Figury współpracują wzorowo .",

            "Rywal pod presją już w debiucie .",

            "Aktywnie i do przodu . {piece} robi miejsce dla reszty ."

        ],

        'QUALITY_BAD': [

            "Pasywnie . {piece} blokuje nam rozwój .",

            "Strata tempa . To się może zemścić .",

            "Nie rozumiem tej decyzji . {piece} stoi źle .",

            "Dziwny wybór w debiucie . Oddajemy inicjatywę .",

            "To zagranie nic nie wnosi do pozycji .",

            "Zbyt eksperymentalnie . Rywal to wykorzysta .",

            "Błąd w obliczeniach . Zostajemy w tyle z rozwojem .",

            "Ryzykowne otwarcie . {piece} jest odsłonięty .",

            "To utrudni koordynację figur w dalszej części gry .",

            "Wygląda na improwizację . Słaby ruch ."

        ],

        'QUALITY_NORMAL': [

            "Spokojny rozwój . {piece} wchodzi do gry .",

            "Standardowe zagranie . Budujemy strukturę .",

            "Solidnie . Czekamy na błąd rywala .",

            "Klasyka . Wyprowadzamy figury .",

            "Pozycja jest stabilna . Gramy swoje .",

            "Bez ryzyka . {piece} poprawia ustawienie .",

            "Obie strony grają ostrożnie . Badanie terenu .",

            "Walka o centrum trwa .",

            "Typowy ruch w tej strukturze ."

        ]

    },

    'PHASE_MIDGAME': {

        'QUALITY_GREAT': [

            "Doskonały manewr ! {piece} stwarza ogromne problemy .",

            "Ależ wizja gry . Sytuacja robi się gorąca .",

            "Świetna koordynacja . {piece} dołącza do ataku .",

            "To zmienia obraz gry . Przejmujemy inicjatywę .",

            "Dominacja . {piece} kontroluje całą planszę .",

            "Presja rośnie . Rywal nie ma czym oddychać .",

            "Tym ruchem dyktujemy warunki gry .",

            "Imponujące . Rywal ma twardy orzech do zgryzienia .",

            "Taktyczny majstersztyk . {piece} robi różnicę .",

            "Precyzyjne uderzenie . O to chodziło .",

            "To otwiera drogę do ataku na króla .",

            "Genialne wyczucie czasu . {piece} wchodzi idealnie ."

        ],

        'QUALITY_BAD': [

            "Błąd w ocenie pozycji . To nas będzie kosztować .",

            "Niepotrzebne komplikacje . Tracimy kontrolę .",

            "Zły plan . {piece} wchodzi pod bicie .",

            "Oddajemy pole manewru rywalowi .",

            "Niedokładność . Rywal przejmuje inicjatywę .",

            "To może być punkt zwrotny . Poważny błąd .",

            "Zbyt optymistycznie . {piece} nic tam nie zrobi .",

            "Brak planu . {piece} stoi bezużytecznie .",

            "Strategiczna pomyłka . Struktura się sypie .",

            "Bardzo ryzykowne . Odsłaniamy się .",

            "To prośba o kłopoty . Pozycja jest dziurawa ."

        ],

        'QUALITY_NORMAL': [

            "Gra toczy się dalej . {piece} szuka lepszego pola .",

            "Cierpliwa gra pozycyjna .",

            "Manewrowanie . Szukamy słabości w obozie rywala .",

            "Sytuacja jest skomplikowana , ale pod kontrolą .",

            "Walka o inicjatywę .",

            "Wymiana ciosów w centrum .",

            "Spokojna kontynuacja . {piece} pilnuje ważnych pól .",

            "Typowa gra środkowa . Dużo liczenia wariantów ."

        ]

    },

    'PHASE_ENDGAME': {

        'QUALITY_GREAT': [

            "Chirurgiczna precyzja . {piece} przybliża nas do wygranej .",

            "Kluczowy moment i świetna decyzja .",

            "Technika na wysokim poziomie . Realizujemy przewagę .",

            "Zimna krew . To się ceni w końcówkach .",

            "Złoty ruch . {piece} decyduje o losach partii .",

            "Mistrzowskie rozegranie . Rywal bez szans .",

            "Bez litości . Odcinamy rywala od kontry .",

            "Ten ruch zamyka sprawę .",

            "Idealne wyliczenie wariantu . Czysta matematyka .",

            "Droga do zwycięstwa jest otwarta ."

        ],

        'QUALITY_BAD': [

            "W końcówce każdy błąd waży podwójnie .",

            "To może kosztować partię . {piece} traci tempo .",

            "Błąd techniczny . Wypuszczamy wygraną .",

            "Zła ocena . Należało grać aktywniej .",

            "Ryzykowne . Oddajemy piony za darmo .",

            "Fatalna pomyłka w decydującym momencie .",

            "Komplikujemy sobie wygraną pozycję .",

            "Chyba puszczają nerwy . {piece} zmarnowany .",

            "Niepotrzebna niedokładność . Rywal wraca do gry .",

            "To się zemści . Sytuacja jest niejasna ."

        ],

        'QUALITY_NORMAL': [

            "Techniczna realizacja planu .",

            "Powolne spychanie rywala .",

            "Gra na czas i nerwy .",

            "Typowy manewr w końcówce .",

            "Walka o każdy centymetr planszy .",

            "{piece} aktywizuje się ."

        ]

    }

}



# --- SZABLONY SPECJALNE ---

general_templates = {

    'QUALITY_BLUNDER': [

        "Fatalny błąd . {piece} podstawiony .",

        "Katastrofa . To może przegrać partię .",

        "Tragiczna pomyłka . Nie wiem co to miało być .",

        "Niewytłumaczalny błąd . Sytuacja dramatycznie się zmienia .",

        "Co za błąd . Oddajemy szansę na wygraną .",

        "Szokująca pomyłka na tym poziomie .",

        "Kompletnie nieudane posunięcie . Rywal to wykorzysta .",

        "To wygląda na podstawkę . Prezent dla przeciwnika .",

        "Krytyczny błąd . {piece} jest stracony ."

    ],

    'MATE_IN_1': [

        "Koniec jest bliski . Mat wisi w powietrzu .",

        "To prowadzi do mata . Egzekucja .",

        "Rywal nie ma już ratunku . Zaraz będzie koniec .",

        "Definitywny koniec . Mat w jednym ."

    ],

    'MATE_IN_2': [

        "Mat w dwóch posunięciach . Kwestia czasu .",

        "Piękna kombinacja matowa . Dwa ruchy do końca .",

        "Wyrok wydany . Mat jest nieuchronny ."

    ],

    'MATE_IN_3': [

        "Polowanie zakończone . Mat w trzech ruchach .",

        "To prowadzi do nieuchronnego finału .",

        "Obrona pękła . Mat w trzech ."

    ],

    'CAPTURE': [

        "{piece} zbija figurę .",

        "Mamy bicie . Materiał znika z planszy .",

        "Decyzja o wymianie .",

        "Konkretna decyzja .",

        "Wymiana ciosów . {piece} atakuje .",

        "{piece} eliminuje zagrożenie .",

        "Bicie . Sytuacja się upraszcza .",

        "Agresywne bicie .",

        "{piece} bierze co swoje ."

    ]

}



# --- GENEROWANIE ---

data_lines = []

phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']



if not os.path.exists('data'): os.makedirs('data')



print("Generowanie datasetu e-sportowego...")

for phase in phases:

    for p_tag, p_names in pieces.items():

        for q_tag in ['QUALITY_GREAT', 'QUALITY_BAD', 'QUALITY_NORMAL']:

            for _ in range(SAMPLES_PER_CATEGORY):

                tpl = random.choice(templates[phase][q_tag])

                p_name = random.choice(p_names)

                sentence = tpl.format(piece=p_name)

                input_tag = f"{phase} {p_tag} {q_tag} |||"

                data_lines.append(f"{input_tag} {sentence}")



for phase in phases:

    for s_tag, s_tpls in general_templates.items():

        for p_tag, p_names in pieces.items():

            for _ in range(800):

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



print(f"Gotowe. Wygenerowano {len(clean_lines)} linii w stylu e-sportowym.")

print("Teraz uruchom 'python train_model.py'!")