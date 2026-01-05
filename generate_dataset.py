import random
import os

SAMPLES_PER_CATEGORY = 4000 

# --- BIERKI (BEZ ZMIAN) ---
pieces = {
    'PIECE_P': ['Pion', 'Pionek'], 
    'PIECE_N': ['Skoczek', 'Koń'], 
    'PIECE_B': ['Goniec'],
    'PIECE_R': ['Wieża'], 
    'PIECE_Q': ['Hetman', 'Dama'], 
    'PIECE_K': ['Król'],
}

# --- SZABLONY PROFESJONALNE (NEUTRALNE I ZRÓŻNICOWANE) ---

templates = {
    'PHASE_OPENING': {
        'QUALITY_GREAT': [
            "Bardzo solidne otwarcie . {piece} zajmuje kluczowe pole .",
            "Książkowe rozegranie debiutu . Pełna kontrola centrum .",
            "Teoretyczne przygotowanie na wysokim poziomie . {piece} stoi idealnie .",
            "Dobre tempo gry . Widać pomysł na tę partię .",
            "Agresywnie . {piece} szuka ataku od pierwszych minut .",
            "To jest ten moment, gdzie {piece} ustawia całą strategię .",
            "Profesjonalne wyjście z debiutu . Figury współpracują .",
            "Świetny rozwój . Harmonijne ustawienie figur .",
            "Aktywnie i do przodu . {piece} robi miejsce dla reszty .",
            "Znakomita decyzja na start . Przewaga przestrzeni rośnie .",
            "To ustawienie daje spore perspektywy na grę środkową .",
            "Bardzo ambitne podejście do otwarcia .",
            "{piece} wchodzi do gry w najlepszym możliwym stylu .",
            "Szybki i konkretny rozwój . Presja rośnie .",
            "Wygląda to na głębokie przygotowanie . {piece} zaskakuje .",
            "Ten ruch otwiera drogę do ataku .",
            "Zdecydowana walka o inicjatywę od pierwszych posunięć .",
            "Idealne ustawienie w tej strukturze pionowej .",
            "{piece} kontroluje ważne przekątne ."
        ],
        'QUALITY_BAD': [
            "Zbyt pasywnie . {piece} blokuje rozwój pozostałych figur .",
            "Strata tempa . To się może zemścić w dalszej fazie .",
            "Niezrozumiała decyzja . {piece} stoi na złym polu .",
            "Dziwny wybór w debiucie . Inicjatywa oddana za darmo .",
            "To zagranie nic nie wnosi do pozycji .",
            "Zbyt eksperymentalnie . Druga strona może to wykorzystać .",
            "Błąd w obliczeniach . Rozwój został zatrzymany .",
            "Ryzykowne otwarcie . {piece} jest odsłonięty .",
            "To utrudni koordynację figur w dalszej części gry .",
            "Wygląda na improwizację . Słaby ruch .",
            "Poważne naruszenie zasad debiutowych .",
            "Ten ruch zamyka pozycję własnym figurom .",
            "Opóźniony rozwój może być fatalny w skutkach .",
            "Brak walki o centrum . {piece} na marginesie .",
            "Wątpliwa koncepcja strategiczna na tym etapie .",
            "To posunięcie oddaje pole przeciwnikowi .",
            "Niepotrzebne osłabienie struktury pionowej .",
            "{piece} będzie celem ataku w przyszłości ."
        ],
        'QUALITY_NORMAL': [
            "Spokojny rozwój . {piece} wchodzi do gry .",
            "Standardowe zagranie . Budowanie struktury pionowej .",
            "Solidnie . Obie strony grają uważnie .",
            "Klasyka . Wyprowadzanie lekkich figur .",
            "Pozycja jest stabilna . Gra toczy się powoli .",
            "Bez ryzyka . {piece} poprawia ustawienie .",
            "Badanie terenu . Nikt nie chce popełnić błędu .",
            "Walka o centrum trwa .",
            "Typowy ruch w tej strukturze .",
            "Naturalne posunięcie rozwijające .",
            "Spokojne manewrowanie na początku partii .",
            "{piece} zajmuje logiczną pozycję .",
            "Konsolidacja sił przed walką .",
            "Standardowa odpowiedź w tym wariancie .",
            "Obie strony rozwijają się bez fajerwerków ."
        ]
    },
    'PHASE_MIDGAME': {
        'QUALITY_GREAT': [
            "Doskonały manewr ! {piece} stwarza ogromne problemy .",
            "Ależ wizja gry . Sytuacja na planszy robi się gorąca .",
            "Świetna koordynacja . {piece} dołącza do ataku .",
            "To zmienia obraz gry . Przejęcie inicjatywy .",
            "Dominacja . {piece} kontroluje kluczowe sektory .",
            "Presja rośnie . Brakuje dobrych odpowiedzi na ten ruch .",
            "Tym ruchem jedna ze stron dyktuje warunki gry .",
            "Imponujące . Twardy orzech do zgryzienia dla obrony .",
            "Taktyczny majstersztyk . {piece} robi różnicę .",
            "Precyzyjne uderzenie . O to chodziło .",
            "To otwiera drogę do ataku na króla .",
            "Genialne wyczucie czasu . {piece} wchodzi idealnie .",
            "Bardzo głęboka idea strategiczna .",
            "Ten ruch paraliżuje siły przeciwnika .",
            "Bezbłędna ocena dynamicznej pozycji .",
            "Atak nabiera tempa . {piece} nie do zatrzymania .",
            "Znakomite wykorzystanie słabości rywala .",
            "Ten manewr zasługuje na uznanie ."
        ],
        'QUALITY_BAD': [
            "Błąd w ocenie pozycji . To będzie kosztować .",
            "Niepotrzebne komplikacje . Utrata kontroli nad grą .",
            "Zły plan . {piece} wchodzi prosto pod bicie .",
            "Oddanie pola manewru . Sytuacja się pogarsza .",
            "Niedokładność . Inicjatywa przechodzi na drugą stronę .",
            "To może być punkt zwrotny . Poważny błąd pozycyjny .",
            "Zbyt optymistycznie . {piece} nic tam nie zdziała .",
            "Brak planu . {piece} stoi bezużytecznie .",
            "Strategiczna pomyłka . Struktura pionowa się sypie .",
            "Bardzo ryzykowne . Odsłonięcie króla .",
            "To prośba o kłopoty . Pozycja jest dziurawa .",
            "Ten ruch ignoruje zagrożenia ze strony oponenta .",
            "Zupełnie niepotrzebne osłabienie pozycji .",
            "Decyzja, która może przesądzić o wyniku .",
            "Brak konsekwencji w ataku . {piece} odcięty .",
            "To wygląda na proste przeoczenie .",
            "Strata materiału bez rekompensaty .",
            "Pozycja staje się krytyczna po tym błędzie ."
        ],
        'QUALITY_NORMAL': [
            "Gra toczy się dalej . {piece} szuka lepszego pola .",
            "Cierpliwa gra pozycyjna .",
            "Manewrowanie . Szukanie słabości w obozie wroga .",
            "Sytuacja jest skomplikowana , ale stabilna .",
            "Trwa walka o inicjatywę na skrzydle .",
            "Wymiana ciosów w centrum szachownicy .",
            "Spokojna kontynuacja . {piece} pilnuje ważnych pól .",
            "Typowa gra środkowa . Dużo liczenia wariantów .",
            "Przegrupowanie sił przed decydującym starciem .",
            "Pozycyjne przeciąganie liny .",
            "Oczekiwanie na błąd drugiej strony .",
            "{piece} poprawia swoją pozycję .",
            "Wyrównana walka . Każdy ruch ma znaczenie .",
            "Blokowanie możliwości przeciwnika ."
        ]
    },
    'PHASE_ENDGAME': {
        'QUALITY_GREAT': [
            "Chirurgiczna precyzja . {piece} przybliża do wygranej .",
            "Kluczowy moment i świetna decyzja techniczna .",
            "Technika na wysokim poziomie . Realizacja przewagi .",
            "Zimna krew . To się ceni w końcówkach .",
            "Złoty ruch . {piece} decyduje o losach partii .",
            "Mistrzowskie rozegranie . Brak szans na obronę .",
            "Bez litości . Odcięcie króla od gry .",
            "Ten ruch zamyka sprawę . Punkt dla atakującego .",
            "Idealne wyliczenie wariantu . Czysta matematyka .",
            "Droga do zwycięstwa jest otwarta .",
            "Promocja piona jest już tylko kwestią czasu .",
            "Wzorowe wykorzystanie przewagi materialnej .",
            "Genialne uproszczenie pozycji do wygranej .",
            "{piece} dominuje na całej planszy .",
            "Ten ruch pozbawia rywala wszelkich złudzeń ."
        ],
        'QUALITY_BAD': [
            "W końcówce każdy błąd waży podwójnie .",
            "To może kosztować partię . {piece} traci tempo .",
            "Błąd techniczny . Wypuszczenie wygranej z rąk .",
            "Zła ocena . Należało grać aktywniej .",
            "Ryzykowne . Oddanie pionów za darmo .",
            "Fatalna pomyłka w decydującym momencie .",
            "Niepotrzebna komplikacja wygranej pozycji .",
            "Chyba puszczają nerwy . {piece} zmarnowany .",
            "Niepotrzebna niedokładność . Szansa na remis wraca .",
            "To się zemści . Sytuacja staje się niejasna .",
            "Tragiczne przeoczenie w prostej pozycji .",
            "Złe policzenie tempa w wyścigu pionów .",
            "Ten ruch daje nadzieję na ratunek drugiej stronie .",
            "Utrata koncentracji w końcówce .",
            "Ten błąd może kosztować cały punkt ."
        ],
        'QUALITY_NORMAL': [
            "Techniczna realizacja planu .",
            "Powolne spychanie obrońcy .",
            "Gra na czas i nerwy .",
            "Typowy manewr w końcówce .",
            "Walka o każdy centymetr planszy .",
            "{piece} aktywizuje się .",
            "Piony ruszają do promocji .",
            "Maksymalizacja szans w końcówce .",
            "Szukanie drogi do wygranej .",
            "Cierpliwa gra na wyczekanie ."
        ]
    }
}

# --- SZABLONY SPECJALNE (PROFESJONALNE) ---
general_templates = {
    'QUALITY_BLUNDER': [
        "Fatalny błąd . {piece} podstawiony .",
        "Katastrofa . To może przegrać partię .",
        "Tragiczna pomyłka . Niezrozumiała decyzja .",
        "Niewytłumaczalny błąd . Sytuacja dramatycznie się zmienia .",
        "Co za błąd . Szansa na wygraną maleje .",
        "Szokująca pomyłka na tym poziomie .",
        "Kompletnie nieudane posunięcie .",
        "To wygląda na podstawkę . Prezent dla drugiej strony .",
        "Krytyczny błąd . {piece} jest stracony .",
        "Wielki błąd taktyczny . Pozycja się sypie .",
        "Niesamowite przeoczenie . Materiał tracony za darmo .",
        "Ten ruch przegrywa w jednym wariancie .",
        "Dramat . {piece} wchodzi prosto pod bicie .",
        "Tym ruchem niszczona jest własna pozycja .",
        "Decydująca pomyłka w tej partii ."
    ],
    'MATE_IN_1': [
        "Koniec jest bliski . Mat wisi w powietrzu .", 
        "To prowadzi do mata . Egzekucja .",
        "Nie ma już ratunku . Zaraz będzie koniec .",
        "Definitywny koniec . Mat w jednym .",
        "Rozstrzygnięcie jest natychmiastowe .",
        "To już formalność . Mat na horyzoncie .",
        "Partia dobiega końca . Mat w jednym posunięciu ."
    ],
    'MATE_IN_2': [
        "Mat w dwóch posunięciach . Kwestia czasu .", 
        "Piękna kombinacja matowa . Dwa ruchy do końca .",
        "Wyrok wydany . Mat jest nieuchronny .",
        "Forsowny mat w dwóch ruchach .",
        "Nie ma obrony przed matem w dwóch ruchach ."
    ],
    'MATE_IN_3': [
        "Polowanie zakończone . Mat w trzech ruchach .", 
        "To prowadzi do nieuchronnego finału .",
        "Obrona pękła . Mat w trzech .",
        "Nieunikniony koniec partii w trzech posunięciach .",
        "Kombinacja prowadzi do mata . Trzy ruchy ."
    ],
    'CAPTURE': [
        "{piece} zbija figurę .", 
        "Następuje bicie . Materiał znika z planszy .", 
        "Decyzja o wymianie .",
        "Konkretna decyzja . Znikają figury .", 
        "Wymiana ciosów . {piece} atakuje .",
        "{piece} eliminuje zagrożenie .",
        "Bicie . Sytuacja się upraszcza .",
        "Agresywne bicie .",
        "{piece} bierze co swoje .",
        "Redukcja materiału na szachownicy .",
        "Wymiana korzystna dla strony atakującej .",
        "Pobranie materiału . {piece} aktywny .",
        "Zyskanie piona po wymianie .",
        "Likwidacja niebezpiecznej figury .",
        "Seria wymian na planszy ."
    ]
}

# --- GENEROWANIE ---
data_lines = []
phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']

if not os.path.exists('data'): os.makedirs('data')

print("Generowanie datasetu e-sportowego (Tryb Profesjonalny)...")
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

print(f"Gotowe. Wygenerowano {len(clean_lines)} linii w profesjonalnym stylu e-sportowym.")
print("Teraz uruchom 'python train_model.py'!")