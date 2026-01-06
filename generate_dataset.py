import random
import os

# Zwiększamy, bo mamy dużo szablonów i chcemy, żeby model widział każdy wielokrotnie
SAMPLES_PER_CATEGORY = 6000 

pieces = {
    'PIECE_P': ['Pion', 'Pionek'], 
    'PIECE_N': ['Skoczek', 'Koń'], 
    'PIECE_B': ['Goniec'],
    'PIECE_R': ['Wieża'], 
    'PIECE_Q': ['Hetman', 'Dama'], 
    'PIECE_K': ['Król'],
}

templates = {
    'PHASE_OPENING': {
        'QUALITY_GREAT': [
            "Świetny start, {piece} zajmuje idealną pozycję .",
            "Bardzo solidne otwarcie, pełna kontrola centrum od samego początku .",
            "To mi się podoba, {piece} wchodzi w grę z konkretnym planem .",
            "Agresywnie o inicjatywę, {piece} nie bierze jeńców .",
            "Książkowe rozegranie, {piece} stoi tam gdzie powinien według teorii .",
            "Presja od pierwszych minut, {piece} ustawia grę pod dyktando .",
            "Znakomite wyczucie tempa, rywal może mieć kłopoty .",
            "To ustawienie daje spore szanse na atak w przyszłości .",
            "Bardzo konkretna decyzja, walka o przestrzeń na skrzydle .",
            "Profesjonalne wyjście z debiutu, figury współpracują .",
            "Aktywnie! {piece} szuka guza, i to w dobrym tego słowa znaczeniu .",
            "Ten ruch ustawia całą strategię na najbliższe minuty .",
            "Mocne posunięcie, {piece} paraliżuje rozwój przeciwnika .",
            "Wygląda to na głębokie przygotowanie domowe .",
            "Zdecydowanie i do przodu, {piece} zajmuje kluczową placówkę ."
        ],
        'QUALITY_BAD': [
            "Zbyt pasywnie, {piece} blokuje własne figury i zatyka pozycję .",
            "Dziwna decyzja, strata cennego tempa w debiucie .",
            "To wygląda na błąd, {piece} stoi na bardzo złym polu .",
            "Niepotrzebne osłabienie pozycji króla, to się może zemścić .",
            "Ten ruch oddaje inicjatywę przeciwnikowi praktycznie za darmo .",
            "Wygląda na to, że pomylono warianty debiutowe .",
            "Bardzo ryzykowne otwarcie pozycji, król jest odsłonięty .",
            "Brak walki o centrum, rywal to natychmiast wykorzysta .",
            "Niezrozumiałe posunięcie na tym etapie partii .",
            "Trochę to niemrawe, {piece} nie ma tam przyszłości .",
            "Zablokowanie własnego gońca, to jest błąd pozycyjny .",
            "Strata czasu, {piece} wykonuje pusty przelot .",
            "To jest zaproszenie rywala do ataku ."
        ],
        'QUALITY_NORMAL': [
            # NAJWIĘKSZA KATEGORIA - TU POTRZEBA RÓŻNORODNOŚCI
            "Spokojny rozwój, {piece} poprawia swoje statystyki .",
            "Standardowe zagranie, budujemy strukturę pionową .",
            "Gra toczy się swoim rytmem, {piece} wchodzi do akcji .",
            "Klasyka gatunku, wyprowadzanie figur na aktywne pola .",
            "Bez szaleństw, {piece} zajmuje logiczne miejsce na desce .",
            "Trwa badanie sił, nikt nie chce się zbytnio odsłonić .",
            "Solidnie, {piece} pilnuje kluczowych pól w centrum .",
            "Typowy manewr w tym wariancie otwarcia .",
            "Konsolidacja pozycji, czekamy na rozwój wydarzeń .",
            "Naturalny ruch, zgodny z zasadami gry .",
            "Powolne manewrowanie, {piece} szuka perspektyw .",
            "Spokojnie do przodu, {piece} zyskuje nieco przestrzeni .",
            "Cierpliwa gra, budowanie solidnych fundamentów pod atak .",
            "Pozycja jest stabilna, gramy dalej swoje .",
            "Ostrożnie, {piece} nie chce popełnić prostego błędu .",
            "Logiczne posunięcie w tej fazie gry .",
            "Normalny ruch rozwijający, nic dodać nic ująć .",
            "Po prostu rozwój, {piece} wchodzi do gry .",
            "Bez ryzyka, {piece} staje na bezpiecznym polu .",
            "Rutynowe zagranie, znane z wielu partii .",
            "Spokojnie, {piece} robi miejsce dla innych figur .",
            "Kontrola centrum, {piece} wykonuje swoją pracę .",
            "Solidna gra, na razie bez fajerwerków .",
            "Kolejny etap rozwoju, {piece} dołącza do armii ."
        ]
    },
    'PHASE_MIDGAME': {
        'QUALITY_GREAT': [
            "Ależ ruch ! {piece} całkowicie zmienia obraz gry na korzyść .",
            "Genialna wizja, {piece} paraliżuje obronę rywala .",
            "To jest dominacja, przeciwnik nie ma dobrych odpowiedzi .",
            "Kapitalne wejście, {piece} stwarza ogromne zagrożenie matowe .",
            "Znakomite wykorzystanie motywu taktycznego, brawo .",
            "Silnik ocenia to bardzo wysoko, {piece} rządzi na planszy .",
            "Precyzyjne uderzenie w słaby punkt obrony .",
            "Ten ruch otwiera prostą drogę do wygranej .",
            "Majstersztyk pozycyjny, {piece} stoi teraz jak czołg .",
            "Niesamowite wyczucie dynamiki, {piece} wchodzi w tempo .",
            "To może być punkt zwrotny, {piece} przejmuje inicjatywę .",
            "Świetnie policzone, {piece} jest nietykalny ."
        ],
        'QUALITY_BAD': [
            "Poważny błąd pozycyjny, {piece} traci kontrolę nad grą .",
            "To się może zemścić, {piece} wchodzi prosto pod bicie .",
            "Niepotrzebna komplikacja, {piece} gubi wątek gry .",
            "Strategiczna pomyłka, struktura pionowa się sypie .",
            "To wygląda na podstawkę, {piece} jest mocno zagrożony .",
            "Zła ocena pozycji, rywal przejmuje inicjatywę .",
            "Zbyt optymistycznie, {piece} zostaje odcięty od reszty .",
            "Brak planu, {piece} wykonuje ruch bez sensu .",
            "To prośba o kłopoty, pozycja staje się dziurawa .",
            "Krytyczna niedokładność, {piece} marnuje potencjał ."
        ],
        'QUALITY_NORMAL': [
            "Walka w środku pola, {piece} szuka dla siebie miejsca .",
            "Manewrowanie, próba znalezienia słabości u rywala .",
            "Sytuacja jest napięta, następuje wymiana ciosów .",
            "Gra na cierpliwość, {piece} poprawia swoje ustawienie .",
            "Typowa przepychanka pozycyjna w grze środkowej .",
            "Solidna obrona, {piece} trzyma pozycję w ryzach .",
            "Czekamy na błąd przeciwnika, gra jest wyrównana .",
            "Przegrupowanie sił, {piece} zmienia flankę .",
            "Szukanie planu, {piece} bada możliwości ataku .",
            "Spokojna kontynuacja, {piece} pilnuje ważnych linii .",
            "Gra na dwa wyniki, {piece} pozostaje aktywny .",
            "Stabilizacja, {piece} blokuje postępy rywala .",
            "Pozycyjne szachy, {piece} poprawia harmonię figur ."
        ]
    },
    'PHASE_ENDGAME': {
        'QUALITY_GREAT': [
            "Chirurgiczna precyzja w końcówce, to jest wygrana .",
            "Technika na medal, {piece} idzie pewnie po zwycięstwo .",
            "Kluczowy ruch, {piece} przybliża do upragnionego punktu .",
            "Idealne wyliczenie, piony są już nie do zatrzymania .",
            "To decyduje o wyniku partii, {piece} stawia kropkę nad i .",
            "Mistrzowskie rozegranie, {piece} odcina króla od gry .",
            "Bez litości, {piece} wykorzystuje przewagę materialną ."
        ],
        'QUALITY_BAD': [
            "Wypuszczenie wygranej w prosty sposób, co za szkoda .",
            "Fatalna pomyłka w liczeniu tempa, braknie jednego ruchu .",
            "Ten ruch może kosztować całą partię .",
            "Niedokładność, która daje niespodziewaną szansę rywalowi .",
            "Zła ocena, {piece} powinien grać aktywniej .",
            "To prowadzi do remisu, {piece} zmarnował przewagę ."
        ],
        'QUALITY_NORMAL': [
            "Realizacja planu, powolne spychanie rywala .",
            "Walka o każdy centymetr szachownicy trwa .",
            "Techniczne dobijanie przeciwnika w końcówce .",
            "Typowa gra na czas i nerwy .",
            "{piece} się aktywizuje, zaczynamy wyścig pionów .",
            "Szukanie drogi do promocji, {piece} toruje drogę ."
        ]
    }
}

general_templates = {
    'QUALITY_BLUNDER': [
        "O Rany ! Co tu się stało ?! {piece} podstawiony .",
        "Katastrofa ! Taki błąd na tym poziomie gry .",
        "Nie wierzę ! {piece} oddany zupełnie za darmo .",
        "To jest kryminał, {piece} po prostu ginie .",
        "Szokujący błąd, ocena pozycji leci na łeb na szyję .",
        "Co za pomyłka ! {piece} idzie pod nóż .",
        "Darmowy prezent dla rywala, {piece} znika z planszy .",
        "Niewytłumaczalne zaćmienie, to przegrywa partię ."
    ],
    'MATE_IN_1': [
        "Mat w jednym ! To jest koniec tej partii .", 
        "Egzekucja, nie ma już ratunku .",
        "Definitywny koniec, mat na planszy .",
        "Kurtyna w dół, mat w jednym posunięciu .",
        "Koniec emocji, widoczny mat ."
    ],
    'MATE_IN_2': [
        "Mat w dwóch posunięciach, to tylko formalność .",
        "Piękna kombinacja matowa, dwa ruchy do końca .",
        "Wyrok wydany, mat jest nieuchronny ."
    ],
    'MATE_IN_3': [
        "Polowanie zakończone, mat w trzech ruchach .",
        "Obrona pękła, widzę forsownego mata w trzech ."
    ],
    'CAPTURE': [
        "Bicie ! {piece} eliminuje zagrożenie .", 
        "Wymiana, materiał znika z planszy .", 
        "Konkretna decyzja, {piece} bierze figurę .",
        "Agresywne bicie, sytuacja się wyjaśnia .",
        "Zbijamy, {piece} inkasuje materiał .",
        "Wymiana ciosów, {piece} nie pozostaje dłużny .",
        "Redukcja materiału, {piece} bije ."
    ]
}

data_lines = []
phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']

if not os.path.exists('data'): os.makedirs('data')

print(f"Generowanie ULTRA DIVERSE datasetu ({SAMPLES_PER_CATEGORY} próbek)...")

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
            for _ in range(1500): 
                tpl = random.choice(s_tpls)
                p_name = random.choice(p_names)
                sentence = tpl.format(piece=p_name)
                input_tag = f"{phase} {p_tag} {s_tag} |||"
                data_lines.append(f"{input_tag} {sentence}")

clean_lines = []
forbidden = ["Bad", "Great", "Normal", "Quality", "Capture", "Blunder", "Piece", "Phase"]
for line in data_lines:
    parts = line.split("|||")
    if len(parts) == 2:
        if not any(bad in parts[1] for bad in forbidden):
            clean_lines.append(line)

random.shuffle(clean_lines)

with open('data/chess_data_v2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(clean_lines))

print("Gotowe. Wygenerowano dane. Uruchom train_model.py!")