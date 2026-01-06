import random
import os

# Duża liczba próbek dla płynności modelu
SAMPLES_PER_CATEGORY = 6000 

# Twoja lista figur (STANDARDOWA)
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
            "Świetny start, {piece} wchodzi idealnie w tempo .",
            "Bardzo solidne otwarcie, pełna kontrola środka .",
            "To mi się podoba, {piece} wchodzi w grę z pomysłem .",
            "Agresywnie o inicjatywę, bez zbędnego czekania .",
            "Książkowe rozegranie, {piece} stoi tam gdzie powinien .",
            "Presja od pierwszych minut, gra ustawiona pod dyktando .",
            "Znakomite wyczucie tempa .",
            "To ustawienie daje spore szanse na atak .",
            "Bardzo konkretna decyzja, walka o miejsce na planszy .",
            "Profesjonalne wyjście z debiutu, figury grają razem .",
            "Aktywnie! Szukanie dymu już na starcie .",
            "Ten ruch ustawia grę na najbliższe minuty .",
            "Mocne posunięcie, paraliż rozwoju rywala .",
            "Wygląda to na głębokie przygotowanie w domu .",
            "Zdecydowanie i do przodu, kluczowe pole zajęte .",
            "Kapitalne otwarcie, {piece} od razu ciśnie .",
            "To jest właśnie nowoczesna gra .",
            "Zero strachu, {piece} wchodzi w centrum .",
            "Znakomita koordynacja, wszystko tu pasuje .",
            "Rywal zepchnięty do defensywy już na starcie ."
        ],
        'QUALITY_BAD': [
            "Zbyt pasywnie, zatykanie własnych figur .",
            "Dziwna decyzja, strata tempa .",
            "To wygląda na błąd, {piece} stoi słabo .",
            "Niepotrzebne osłabienie pozycji króla .",
            "Ten ruch oddaje inicjatywę przeciwnikowi .",
            "Chyba pomylono warianty debiutowe .",
            "Bardzo ryzykowne otwarcie, to się prosi o kłopoty .",
            "Brak walki o środek, rywal to wykorzysta .",
            "Niezrozumiałe posunięcie na tym etapie .",
            "Trochę to niemrawe, brak perspektyw .",
            "Zablokowanie gońca, to jest błąd .",
            "Strata czasu, pusty przelot tą figurą .",
            "To jest zaproszenie rywala do ataku .",
            "Opóźniony rozwój, to się zemści .",
            "Niefortunne ustawienie, {piece} nie ma czym oddychać .",
            "Tym ruchem oddano przewagę .",
            "Eksperymentalne zagranie, ale słabe .",
            "Co to za wymysł ? To nie wygląda dobrze ."
        ],
        'QUALITY_NORMAL': [
            "Spokojny rozwój, {piece} poprawia pozycję .",
            "Standardowe zagranie, budujemy strukturę .",
            "Gra toczy się swoim rytmem, {piece} wchodzi do akcji .",
            "Klasyka, wyprowadzanie figur na aktywne pola .",
            "Bez szaleństw, logiczne miejsce na desce .",
            "Trwa badanie sił, nikt nie chce się odsłonić .",
            "Solidnie, {piece} pilnuje ważnych pól .",
            "Typowy manewr w tym wariancie .",
            "Konsolidacja, czekamy na rozwój wydarzeń .",
            "Naturalny ruch, zgodny z zasadami .",
            "Powolne manewrowanie, szukanie szans .",
            "Spokojnie do przodu, zyskiwanie przestrzeni .",
            "Cierpliwa gra, budowanie fundamentów .",
            "Pozycja jest stabilna, gra toczy się dalej .",
            "Ostrożnie, unikanie prostych błędów .",
            "Logiczne posunięcie w tej fazie .",
            "Normalny ruch rozwijający .",
            "Po prostu rozwój, wejście do gry .",
            "Bez ryzyka, bezpieczne pole dla figury .",
            "Rutynowe zagranie .",
            "Spokojnie, robienie miejsca dla innych figur .",
            "Kontrola centrum, {piece} robi swoje .",
            "Solidna gra, na razie bez fajerwerków .",
            "Kolejny etap rozwoju, dołączenie do gry .",
            "Standardowa procedura w debiucie .",
            "Pozycja jest równa .",
            "Rozsądna kontynuacja, {piece} patrzy na centrum .",
            "Kolejna cegiełka do budowy pozycji .",
            "Bezpiecznie i solidnie .",
            "Typowy ruch, znany z wielu partii ."
        ]
    },
    'PHASE_MIDGAME': {
        'QUALITY_GREAT': [
            "Ależ ruch ! Całkowita zmiana sytuacji .",
            "Genialna wizja, paraliż obrony rywala .",
            "To jest dominacja, brak dobrych odpowiedzi .",
            "Kapitalne wejście, ogromne zagrożenie .",
            "Znakomite wykorzystanie taktyki .",
            "Bardzo silny ruch, dominacja na planszy .",
            "Precyzyjne uderzenie w słaby punkt .",
            "Ten ruch otwiera drogę do wygranej .",
            "Majstersztyk, {piece} stoi idealnie .",
            "Niesamowite wyczucie dynamiki .",
            "To może być punkt zwrotny, przejęcie gry .",
            "Świetnie policzone, {piece} jest nietykalny .",
            "Fenomenalne zagranie, brawo .",
            "Komputerowy ruch, człowiek by tego nie wymyślił .",
            "Totalny paraliż pozycji przeciwnika .",
            "Prawdziwy cios, obrona pęka .",
            "Znakomite wyczucie momentu .",
            "Atak nabiera tempa, robi się gorąco ."
        ],
        'QUALITY_BAD': [
            "Poważny błąd, utrata kontroli .",
            "To się zemści, wejście pod bicie .",
            "Niepotrzebna komplikacja, zgubienie wątku .",
            "Strategiczna pomyłka, to się sypie .",
            "To wygląda na podstawkę, figura zagrożona .",
            "Zła ocena pozycji, oddanie inicjatywy .",
            "Zbyt optymistycznie, odcięcie od reszty sił .",
            "Brak planu, ruch bez sensu .",
            "To prośba o kłopoty, dziurawa pozycja .",
            "Krytyczna niedokładność, zmarnowany potencjał .",
            "Tym ruchem wypuszcza się przewagę .",
            "Zupełnie niepotrzebne ryzyko .",
            "To ułatwia zadanie przeciwnikowi .",
            "Figura ląduje na słabym polu, szkoda .",
            "Plan gry uległ załamaniu ."
        ],
        'QUALITY_NORMAL': [
            "Walka w środku pola, szukanie miejsca .",
            "Manewrowanie, próba znalezienia słabości .",
            "Sytuacja jest napięta, wymiana ciosów .",
            "Gra na cierpliwość, poprawa ustawienia .",
            "Typowa przepychanka w grze środkowej .",
            "Solidna obrona, trzymanie pozycji .",
            "Oczekiwanie na błąd przeciwnika .",
            "Przegrupowanie sił, zmiana flanki .",
            "Szukanie planu, badanie możliwości .",
            "Spokojna kontynuacja, pilnowanie linii .",
            "Gra na dwa wyniki, zachowanie aktywności .",
            "Stabilizacja, blokowanie rywala .",
            "Pozycyjne szachy, poprawa harmonii .",
            "Cisza przed burzą, {piece} zmienia pozycję .",
            "Szachy to gra błędów, na razie ich nie widać .",
            "Konsolidacja, uszczelnienie obrony .",
            "Próba przejęcia inicjatywy, ale ostrożna .",
            "Wciąż wszystko jest możliwe .",
            "Gra toczy się na skrzydle ."
        ]
    },
    'PHASE_ENDGAME': {
        'QUALITY_GREAT': [
            "Chirurgiczna precyzja w końcówce .",
            "Technika na medal, pewny marsz po zwycięstwo .",
            "Kluczowy ruch, przybliżenie do wygranej .",
            "Idealne wyliczenie, piony nie do zatrzymania .",
            "To decyduje o wyniku partii .",
            "Mistrzowskie rozegranie, odcięcie króla .",
            "Bez litości, wykorzystanie przewagi .",
            "Piękna realizacja planu .",
            "To jest autostrada do promocji .",
            "Kwestia techniki, punkt jest blisko ."
        ],
        'QUALITY_BAD': [
            "Wypuszczenie wygranej w prosty sposób .",
            "Fatalna pomyłka w liczeniu .",
            "Ten ruch może kosztować partię .",
            "Niedokładność dająca szansę rywalowi .",
            "Zła ocena, należało grać aktywniej .",
            "To prowadzi do remisu, zmarnowana przewaga .",
            "W końcówkach takie błędy bolą podwójnie .",
            "Brak precyzji w decydującym momencie ."
        ],
        'QUALITY_NORMAL': [
            "Realizacja planu, spychanie rywala .",
            "Walka o każdy centymetr .",
            "Techniczne dobijanie przeciwnika .",
            "Typowa gra na czas i nerwy .",
            "Aktywizacja figury, wyścig pionów .",
            "Szukanie drogi do promocji .",
            "Powolne duszenie przeciwnika .",
            "Manewry królem, szukanie opozycji ."
        ]
    }
}

general_templates = {
    'QUALITY_BLUNDER': [
        "Jezus Maria ! Co tu się stało ?! Podstawka .",
        "Katastrofa ! Taki błąd na tym poziomie .",
        "Nie wierzę ! Materiał oddany za darmo .",
        "To jest kryminał, figura ginie .",
        "Szokujący błąd, ocena leci w dół .",
        "Co za pomyłka ! Figura idzie pod nóż .",
        "Darmowy prezent, {piece} znika .",
        "Niewytłumaczalne zaćmienie .",
        "To jest po prostu niemożliwe, co za błąd .",
        "Kompletne załamanie pozycji po tym ruchu .",
        "Auć, to musiało boleć .",
        "Ten ruch przegrywa partię ."
    ],
    'MATE_IN_1': [
        "Mat w jednym ! To koniec .", 
        "Egzekucja, nie ma ratunku .",
        "Definitywny koniec, mat na planszy .",
        "Kurtyna w dół, mat w jednym .",
        "Koniec zabawy, szach i mat .",
        "Ostatni cios, dziękujemy za grę ."
    ],
    'MATE_IN_2': [
        "Mat w dwóch, to tylko formalność .",
        "Piękna kombinacja, dwa ruchy do końca .",
        "Wyrok wydany, mat nieuchronny .",
        "Forsowna sekwencja, nie ma ucieczki ."
    ],
    'MATE_IN_3': [
        "Polowanie zakończone, mat w trzech .",
        "Obrona pękła, widzę mata w trzech .",
        "Piękna sekwencja prowadząca do mata ."
    ],
    'CAPTURE': [
        "Bicie ! Eliminacja zagrożenia .", 
        "Wymiana, materiał znika .", 
        "Konkretna decyzja, pobranie figury .",
        "Agresywne bicie, sytuacja się wyjaśnia .",
        "Zbijamy, inkasowanie materiału .",
        "Wymiana ciosów, odpowiedź biciem .",
        "Redukcja materiału .",
        "Pobranie, {piece} robi porządek .",
        "Decyzja o uproszczeniu pozycji .",
        "Bierzemy co nasze ."
    ]
}

# --- GENEROWANIE ---
data_lines = []
phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']

if not os.path.exists('data'): os.makedirs('data')

print(f"Generowanie CLEAN DATASET V3 (Wersja 'Modern Streamer', {SAMPLES_PER_CATEGORY} próbek/kat)...")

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

print(f"Gotowe. Wygenerowano {len(clean_lines)} linii. Możesz trenować!")