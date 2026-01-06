import random
import os

# Zwiększamy liczbę próbek, bo mamy ogromną różnorodność zdań
SAMPLES_PER_CATEGORY = 5000 

# --- BIERKI (BEZ ZMIAN) ---
pieces = {
    'PIECE_P': ['Pion', 'Pionek'], 
    'PIECE_N': ['Skoczek', 'Koń'], 
    'PIECE_B': ['Goniec'],
    'PIECE_R': ['Wieża'], 
    'PIECE_Q': ['Hetman', 'Dama'], 
    'PIECE_K': ['Król'],
}

# --- SZABLONY E-SPORTOWE / CASTERKIE ---

templates = {
    'PHASE_OPENING': {
        'QUALITY_GREAT': [
            # Solidne/Profesjonalne
            "Bardzo solidne wejście w partię, {piece} zajmuje kluczowe pole .",
            "Książkowe rozegranie, pełna kontrola centrum od pierwszych minut .",
            "Widać tutaj głębokie przygotowanie teoretyczne, {piece} stoi idealnie .",
            "Dobre tempo gry, widać konkretny pomysł na tę partię .",
            "To jest ten moment, gdzie ustawiana jest cała strategia na grę środkową .",
            "Profesjonalne wyjście z debiutu, figury świetnie ze sobą współpracują .",
            # Agresywne/Dynamiczne
            "Agresywnie ! {piece} szuka ataku i zaczepki już na starcie .",
            "Znakomita decyzja, {piece} wbija się w obóz rywala .",
            "Bardzo ambitne podejście, walka o inicjatywę wrze .",
            "{piece} wchodzi do gry w najlepszym możliwym stylu, z drzwiami .",
            "Szybki i konkretny rozwój, presja na rywalu rośnie z każdą sekundą .",
            "Zdecydowana walka o przewagę, nie ma tu miejsca na nudę .",
            "To ustawienie to autostrada do ataku w przyszłości .",
            "Kapitalne wyczucie pozycji, {piece} paraliżuje plany przeciwnika .",
            "Ależ energia w tym ruchu ! {piece} narzuca swoje warunki ."
        ],
        'QUALITY_BAD': [
            # Analityczne
            "Zbyt pasywnie, {piece} blokuje rozwój i zatyka własną pozycję .",
            "Strata tempa, to się może okrutnie zemścić w dalszej fazie .",
            "Niezrozumiała decyzja, {piece} stoi na bardzo niefortunnym polu .",
            "Dziwny wybór, inicjatywa oddana praktycznie za darmo .",
            "To zagranie niestety nic nie wnosi, marnowanie czasu .",
            "Błąd w obliczeniach, rozwój został kompletnie zatrzymany .",
            # Emocjonalne/Krytyczne
            "Ryzykowne harce, {piece} jest teraz wystawiony na strzał .",
            "To utrudni koordynację, figury zaczynają sobie przeszkadzać .",
            "Wygląda na improwizację i to słabą, {piece} nie ma przyszłości .",
            "Poważne naruszenie zasad, to się prosi o kłopoty .",
            "Ten ruch zamyka pozycję własnym figurom, ciasno się robi .",
            "Tak opóźniony rozwój to proszenie się o egzekucję .",
            "Brak walki o centrum, {piece} zostaje na marginesie wydarzeń .",
            "Wątpliwa koncepcja, rywal zaciera ręce widząc taki ruch ."
        ],
        'QUALITY_NORMAL': [
            "Spokojny rozwój, {piece} wchodzi do gry bez fajerwerków .",
            "Standardowe zagranie, budowanie solidnej struktury pionowej .",
            "Gra toczy się spokojnie, obie strony badają teren .",
            "Klasyka gatunku, wyprowadzanie lekkich figur na aktywne pola .",
            "Pozycja jest stabilna, nikt nie chce się odsłonić .",
            "Bez zbędnego ryzyka, {piece} poprawia swoje ustawienie .",
            "Trwa badanie terenu, ostrożna gra z obu stron .",
            "Walka o centrum trwa, ale na razie bez rozstrzygnięć .",
            "To typowy ruch w tej strukturze, znany z podręczników .",
            "Naturalne posunięcie, po prostu gramy w szachy .",
            "Spokojne manewrowanie, cisza przed burzą .",
            "{piece} zajmuje logiczną pozycję, czekamy na rozwój akcji .",
            "Konsolidacja sił, przygotowanie gruntu pod przyszły atak ."
        ]
    },
    'PHASE_MIDGAME': {
        'QUALITY_GREAT': [
            # Taktyka/Atak
            "Doskonały manewr ! {piece} stwarza gigantyczne problemy obronie .",
            "Ależ wizja gry ! Sytuacja na planszy robi się naprawdę gorąca .",
            "Świetna koordynacja, {piece} dołącza do zmasowanego ataku .",
            "To zmienia obraz gry, pełne przejęcie inicjatywy .",
            "Całkowita dominacja, {piece} kontroluje całą planszę .",
            "Presja jest niesamowita, brakuje dobrych odpowiedzi na ten ruch .",
            "Tym ruchem jedna ze stron dyktuje warunki, to jest dyktat .",
            "Imponujące zagranie, twardy orzech do zgryzienia .",
            "Taktyczny majstersztyk, {piece} robi wielką różnicę w ocenie .",
            "Precyzyjne uderzenie, dokładnie o to chodziło w tej pozycji .",
            # Strategia
            "To otwiera drogę do bezpośredniego ataku na króla, będzie dym .",
            "Genialne wyczucie czasu, {piece} wchodzi idealnie w tempo .",
            "Bardzo głęboka idea, ten ruch paraliżuje siły przeciwnika .",
            "Bezbłędna ocena, silnik by tego lepiej nie wymyślił .",
            "Atak nabiera tempa, {piece} jest nie do zatrzymania .",
            "Znakomite wykorzystanie słabości, rywal w linach ."
        ],
        'QUALITY_BAD': [
            # Błędy
            "Błąd w ocenie, to będzie słono kosztować w końcówce .",
            "Niepotrzebne komplikacje, traci kontrolę nad chaosem .",
            "Zły plan, {piece} wchodzi prosto pod bicie, co za pomyłka .",
            "Oddanie pola manewru, sytuacja gwałtownie się pogarsza .",
            "Niedokładność, inicjatywa przechodzi na drugą stronę stołu .",
            "To może być punkt zwrotny, bardzo poważny błąd pozycyjny .",
            "Zbyt optymistycznie, {piece} nic tam nie zdziała sam .",
            "Brak planu, {piece} stoi teraz bezużytecznie i blokuje .",
            "Strategiczna pomyłka, struktura pionowa sypie się jak domek z kart .",
            "Bardzo ryzykowne, nastąpiło niepotrzebne odsłonięcie króla .",
            "To prośba o kłopoty, pozycja jest dziurawa jak szwajcarski ser .",
            "Ignorowanie zagrożeń, rywal ma teraz autostradę do ataku .",
            "Decyzja, która może przesądzić o wyniku tej partii na niekorzyść .",
            "Brak konsekwencji, {piece} został odcięty od reszty armii ."
        ],
        'QUALITY_NORMAL': [
            "Gra toczy się dalej, {piece} szuka lepszego pola do życia .",
            "Cierpliwa gra pozycyjna, próba zmęczenia rywala .",
            "Manewrowanie, szukanie najmniejszej słabości w obozie wroga .",
            "Sytuacja jest skomplikowana, ale nadal w granicach równowagi .",
            "Trwa zacięta walka o inicjatywę, wymiana ciosów .",
            "Spokojna kontynuacja, {piece} pilnuje ważnych przekątnych .",
            "Typowa gra środkowa, dużo liczenia i mało czasu .",
            "Przegrupowanie sił przed decydującym starciem, chwila oddechu .",
            "Pozycyjne przeciąganie liny, kto pierwszy mrugnie .",
            "Oczekiwanie na błąd drugiej strony, gra na cierpliwość .",
            "{piece} poprawia swoją pozycję, solidne rzemiosło ."
        ]
    },
    'PHASE_ENDGAME': {
        'QUALITY_GREAT': [
            # Technika/Wygrana
            "Chirurgiczna precyzja, {piece} przybliża do upragnionego punktu .",
            "Kluczowy moment i świetna decyzja, technika na medal .",
            "Realizacja przewagi na najwyższym poziomie, to jest szkoła szachów .",
            "Zimna krew, a to się ceni w nerwowych końcówkach .",
            "Złoty ruch, {piece} prawdopodobnie decyduje o losach partii .",
            "Mistrzowskie rozegranie, brak szans na jakąkolwiek obronę .",
            "Bez litości, nastąpiło całkowite odcięcie króla od gry .",
            "Ten ruch zamyka sprawę, punkt wędruje do atakującego .",
            "Idealne wyliczenie wariantu, czysta matematyka i logika .",
            "Droga do zwycięstwa jest już otwarta, autostrada do promocji .",
            "Promocja piona jest już tylko kwestią czasu i techniki .",
            "Wzorowe wykorzystanie przewagi, rywal może tylko patrzeć .",
            "Genialne uproszczenie, przejście do wygranej końcówki pionowej .",
            "{piece} dominuje, ten ruch pozbawia rywala złudzeń ."
        ],
        'QUALITY_BAD': [
            # Dramat/Przegrana
            "W końcówce każdy błąd waży podwójnie, to może boleć .",
            "To może kosztować partię, {piece} traci kluczowe tempo .",
            "Błąd techniczny, wypuszczenie wygranej z rąk w takim momencie .",
            "Zła ocena, należało grać znacznie aktywniej i odważniej .",
            "Ryzykowne, oddanie pionów za darmo to samobójstwo .",
            "Fatalna pomyłka w decydującym momencie, dramat .",
            "Niepotrzebna komplikacja prostej, technicznie wygranej pozycji .",
            "Chyba puszczają nerwy, {piece} został po prostu zmarnowany .",
            "Niepotrzebna niedokładność, szansa na remis wraca do gry .",
            "To się zemści, sytuacja z jasnej robi się bardzo mętna .",
            "Tragiczne przeoczenie, prosta pozycja nagle się sypie .",
            "Złe policzenie tempa w wyścigu pionów, braknie jednego ruchu .",
            "Ten ruch daje nadzieję na ratunek, rywal wraca do żywych ."
        ],
        'QUALITY_NORMAL': [
            "Techniczna realizacja planu, powolne spychanie obrońcy .",
            "Gra na czas i nerwy, walka o każdy centymetr deski .",
            "Typowy manewr w tej fazie, szukanie aktywności .",
            "Walka trwa, {piece} próbuje znaleźć lepsze miejsce .",
            "{piece} aktywizuje się, kluczowe w końcówkach .",
            "Piony ruszają do promocji, zaczyna się wyścig .",
            "Maksymalizacja szans, gra na wynik do samego końca .",
            "Szukanie drogi do wygranej, jeszcze nie wszystko jasne ."
        ]
    }
}

# --- SZABLONY SPECJALNE (SLANG E-SPORTOWY) ---
general_templates = {
    'QUALITY_BLUNDER': [
        "Fatalny błąd ! {piece} został po prostu podstawiony .",
        "Katastrofa, to może przegrać całą partię w jednej chwili .",
        "Tragiczna pomyłka, nie wiem co tu się wydarzyło .",
        "Niewytłumaczalny błąd, sytuacja dramatycznie się zmienia .",
        "Co za błąd ! Szansa na wygraną gwałtownie maleje .",
        "Szokująca pomyłka na tym poziomie, to się nie powinno zdarzyć .",
        "Kompletnie nieudane posunięcie, zaćmienie umysłu .",
        "To wygląda na podstawkę, darmowy prezent dla rywala .",
        "Krytyczny błąd, {piece} jest niestety stracony bezpowrotnie .",
        "Wielki błąd taktyczny, pozycja sypie się w oczach .",
        "Niesamowite przeoczenie, materiał oddany za darmo .",
        "Ten ruch przegrywa partię forsownie, nie ma ratunku .",
        "Auć, to musiało boleć, {piece} wyrzucony do kosza ."
    ],
    'MATE_IN_1': [
        "Koniec jest bliski, mat wisi w powietrzu, zaraz spadnie kurtyna .", 
        "To prowadzi prosto do mata, to jest egzekucja .",
        "Nie ma już ratunku, gra skończona, mat w jednym .",
        "Definitywny koniec, mat w jednym posunięciu, dziękujemy za grę .",
        "Rozstrzygnięcie jest natychmiastowe, piękny finał .",
        "To już formalność, mat jest na horyzoncie, koniec emocji .",
        "Partia dobiega końca, widoczny mat, nie ma co zbierać ."
    ],
    'MATE_IN_2': [
        "Mat w dwóch posunięciach, to tylko kwestia czasu .", 
        "Piękna kombinacja matowa, dwa ruchy i koniec zabawy .",
        "Wyrok wydany, mat jest nieuchronny, nie ma ucieczki .",
        "Forsowny mat w dwóch ruchach, obrona jest niemożliwa ."
    ],
    'MATE_IN_3': [
        "Polowanie zakończone, mat w trzech ruchach, piękna sekwencja .", 
        "To prowadzi do nieuchronnego finału, mat w trzech .",
        "Obrona pękła, widoczny mat, rywal może się poddać .",
        "Nieunikniony koniec, kombinacja prowadzi do mata w trzech ."
    ],
    'CAPTURE': [
        "{piece} zbija figurę i czyści planszę z materiału .", 
        "Następuje bicie, materiał znika, sytuacja się klaruje .", 
        "Decyzja o wymianie, konkretna gra .",
        "Konkret, znikają kolejne figury, uproszczenie pozycji .", 
        "Wymiana ciosów ! {piece} atakuje i bije bez litości .",
        "{piece} eliminuje zagrożenie, proste i skuteczne bicie .",
        "Bicie ! Sytuacja się upraszcza, przechodzimy do konkretów .",
        "Agresywne bicie, walka wręcz na szachownicy .",
        "{piece} bierze co swoje, materiał się musi zgadzać .",
        "Redukcja materiału, wymiana korzystna dla atakującego .",
        "Pobranie materiału, {piece} pozostaje bardzo aktywny .",
        "Zyskanie piona po tej wymianie, małe zwycięstwo .",
        "Likwidacja niebezpiecznej figury, problem rozwiązany ."
    ]
}

# --- GENEROWANIE DANYCH ---
data_lines = []
phases = ['PHASE_OPENING', 'PHASE_MIDGAME', 'PHASE_ENDGAME']

if not os.path.exists('data'): os.makedirs('data')

print(f"Generowanie bogatego datasetu (Wersja HYPE, {SAMPLES_PER_CATEGORY} próbek/kat)...")

# 1. Generowanie standardowych faz
for phase in phases:
    for p_tag, p_names in pieces.items():
        for q_tag in ['QUALITY_GREAT', 'QUALITY_BAD', 'QUALITY_NORMAL']:
            for _ in range(SAMPLES_PER_CATEGORY):
                tpl = random.choice(templates[phase][q_tag])
                p_name = random.choice(p_names)
                # Formatowanie zdania
                sentence = tpl.format(piece=p_name)
                # Tworzenie tagu wejściowego
                input_tag = f"{phase} {p_tag} {q_tag} |||"
                data_lines.append(f"{input_tag} {sentence}")

# 2. Generowanie zdarzeń specjalnych (więcej próbek dla akcji)
for phase in phases:
    for s_tag, s_tpls in general_templates.items():
        for p_tag, p_names in pieces.items():
            # Dajemy więcej próbek "akcji" (bicia, maty), żeby bot był żywszy
            for _ in range(1200): 
                tpl = random.choice(s_tpls)
                p_name = random.choice(p_names)
                sentence = tpl.format(piece=p_name)
                input_tag = f"{phase} {p_tag} {s_tag} |||"
                data_lines.append(f"{input_tag} {sentence}")

# 3. Czyszczenie i zapis
clean_lines = []
# Lista słów, które nie mogą znaleźć się w treści wynikowej (tagi techniczne)
forbidden_fragments = ["Bad", "Great", "Normal", "Quality", "Capture", "Blunder", "Piece", "Phase", "QUALITY", "PHASE"]

for line in data_lines:
    parts = line.split("|||")
    if len(parts) == 2:
        sentence_part = parts[1]
        # Sprawdzenie czy w zdaniu nie ma śmieci technicznych
        if not any(bad in sentence_part for bad in forbidden_fragments):
            clean_lines.append(line)

random.shuffle(clean_lines)

with open('data/chess_data_v2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(clean_lines))

print(f"Gotowe. Wygenerowano {len(clean_lines)} linii w stylu e-sportowym.")
print("PAMIĘTAJ: Uruchom teraz 'python train_model.py'!")