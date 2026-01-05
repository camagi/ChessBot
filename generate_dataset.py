import random
import os

# Zwiększamy liczbę próbek, bo mamy więcej wariacji
SAMPLES_PER_CATEGORY = 4000 

# --- SŁOWNIK ELEMENTÓW (KLOCKI LEGO) ---

pieces = {
    'PIECE_P': ['Pion', 'Pionek', 'Piechur', 'Mały', 'Żołnierz'], 
    'PIECE_N': ['Skoczek', 'Koń', 'Rumak', 'Rycerz'], 
    'PIECE_B': ['Goniec', 'Laufer', 'Snajper'],
    'PIECE_R': ['Wieża', 'Ciężka figura', 'Twierdza'], 
    'PIECE_Q': ['Hetman', 'Dama', 'Królowa', 'Najsilniejsza figura'], 
    'PIECE_K': ['Król', 'Monarcha', 'Szef'],
}

verbs_move = [
    "wchodzi", "wjeżdża", "skacze", "leci", "przesuwa się", "zmierza", 
    "ląduje", "zajmuje pozycję", "atakuje", "napiera", "ustawia się"
]

adjectives_good = [
    "świetne", "genialne", "profesorskie", "znakomite", "bardzo silne", 
    "konkretne", "agresywne", "przemyślane", "kluczowe", "soczyste"
]

adjectives_bad = [
    "słabe", "podejrzane", "dziwne", "pasywne", "wolne", 
    "nieprzemyślane", "fatalne", "tragiczne", "amatorskie", "brzydkie"
]

reactions_good = [
    "to mi się podoba", "rywal ma kłopoty", "pełna dominacja", 
    "czysta poezja", "to jest e-sport", "ale to siedzi", 
    "pięknie to wygląda", "o to chodziło", "perfekcja"
]

reactions_bad = [
    "nie wiem o co chodzi", "to prośba o kłopoty", "strata tempa", 
    "chyba missclick", "to się zemści", "nie rozumiem tego", 
    "to boli od patrzenia", "kompletnie bez sensu", "gdzie tu logika"
]

# --- GENERATORY ZDAŃ ---

def gen_opening_good(piece):
    structure = random.choice([
        f"Mocne otwarcie , {piece} {random.choice(verbs_move)} do gry .",
        f"{random.choice(adjectives_good).capitalize()} wyjście . {piece} stoi idealnie .",
        f"Książkowy debiut . {piece} walczy o centrum .",
        f"Tempo, tempo ! {piece} narzuca warunki .",
        f"Profesjonalnie . {piece} zajmuje kluczowe pole ."
    ])
    return structure

def gen_opening_bad(piece):
    structure = random.choice([
        f"Bardzo {random.choice(adjectives_bad)} otwarcie . {piece} blokuje pozycję .",
        f"Strata czasu . {piece} nic tu nie wnosi .",
        f"Eksperymentalnie . {piece} stoi {random.choice(adjectives_bad)} .",
        f"Dlaczego {piece} ? To wygląda na błąd debiutowy .",
        f"Pasywnie . Oddajemy inicjatywę na starcie ."
    ])
    return structure

def gen_midgame_good(piece):
    structure = random.choice([
        f"{random.choice(adjectives_good).capitalize()} zagranie ! {piece} robi różnicę .",
        f"Ależ wizja ! {piece} {random.choice(verbs_move)} w serce obrony .",
        f"{piece} dominuje na planszy . {random.choice(reactions_good).capitalize()} .",
        f"Taktyczny majstersztyk . {piece} ustawia grę .",
        f"Ofensywa trwa . {piece} stwarza zagrożenie .",
        f"Idealny moment na atak . {piece} wchodzi jak w masło ."
    ])
    return structure

def gen_midgame_bad(piece):
    structure = random.choice([
        f"To błąd . {piece} wchodzi pod bicie .",
        f"{random.choice(adjectives_bad).capitalize()} decyzja . {random.choice(reactions_bad).capitalize()} .",
        f"Po co ten {piece} ? Tracimy kontrolę .",
        f"Strategiczna pomyłka . {piece} jest teraz bezużyteczny .",
        f"Ryzykowne harce . {piece} może zostać odcięty ."
    ])
    return structure

def gen_endgame_good(piece):
    structure = random.choice([
        f"Technika ! {piece} czyści drogę do wygranej .",
        f"Precyzja chirurga . {piece} kończy zabawę .",
        f"Zimna krew . {piece} realizuje przewagę .",
        f"To jest egzekucja . {piece} nie daje szans .",
        f"Droga do awansu piona otwarta ."
    ])
    return structure

def gen_capture(piece):
    return random.choice([
        f"Mamy bicie ! {piece} zdejmuje figurę .",
        f"Wymiana ciosów . {piece} bierze materiał .",
        f"Agresja ! {piece} eliminuje zagrożenie .",
        f"Ciach ! {piece} bije . Sytuacja się upraszcza .",
        f"{piece} zgarnia co swoje . Czysta kalkulacja ."
    ])

def gen_check(piece):
    return random.choice([
        f"Szach ! {piece} atakuje króla .",
        f"Król pod ostrzałem ! {piece} nie odpuszcza .",
        f"Atak na monarchę ! {piece} szuka mata .",
        f"Szachowanie . Rywal musi uciekać ."
    ])

# --- GŁÓWNA PĘTLA ---
data_lines = []

if not os.path.exists('data'): os.makedirs('data')

print("Generowanie bogatego datasetu e-sportowego...")

# 1. FAZY GRY
phases_generators = {
    'PHASE_OPENING': {'QUALITY_GREAT': gen_opening_good, 'QUALITY_BAD': gen_opening_bad, 'QUALITY_NORMAL': gen_opening_good}, # Normal use good mostly
    'PHASE_MIDGAME': {'QUALITY_GREAT': gen_midgame_good, 'QUALITY_BAD': gen_midgame_bad, 'QUALITY_NORMAL': gen_midgame_good},
    'PHASE_ENDGAME': {'QUALITY_GREAT': gen_endgame_good, 'QUALITY_BAD': gen_midgame_bad, 'QUALITY_NORMAL': gen_endgame_good}
}

for phase, quals in phases_generators.items():
    for q_tag, func in quals.items():
        for p_tag, p_names in pieces.items():
            for _ in range(SAMPLES_PER_CATEGORY):
                p_name = random.choice(p_names)
                sentence = func(p_name)
                # Dodajemy losowy filler na końcu dla różnorodności (20% szans)
                if random.random() < 0.2:
                    sentence += " " + random.choice(reactions_good if 'GREAT' in q_tag else reactions_bad).capitalize() + " ."
                
                input_tag = f"{phase} {p_tag} {q_tag} |||"
                data_lines.append(f"{input_tag} {sentence}")

# 2. AKCJE SPECJALNE
for p_tag, p_names in pieces.items():
    # Capture
    for _ in range(3000):
        p_name = random.choice(p_names)
        sentence = gen_capture(p_name)
        input_tag = f"PHASE_MIDGAME {p_tag} CAPTURE |||"
        data_lines.append(f"{input_tag} {sentence}")
        
    # Blunder (Specjalne)
    for _ in range(2000):
        p_name = random.choice(p_names)
        sentence = random.choice([
            f"Fatalny błąd ! {p_name} podstawiony .",
            f"Tragedia . {p_name} idzie na pewną śmierć .",
            f"Co tu się stało ? {p_name} wyrzucony w błoto .",
            f"Kryminał ! Oddajemy {p_name} za darmo ."
        ])
        input_tag = f"PHASE_MIDGAME {p_tag} QUALITY_BLUNDER |||"
        data_lines.append(f"{input_tag} {sentence}")

# Mieszanie i zapis
random.shuffle(data_lines)

# Proste czyszczenie (na wszelki wypadek)
final_lines = []
for line in data_lines:
    if "Bad" not in line.split("|||")[1]: # Usuwamy techniczne śmieci z tekstu wynikowego
        final_lines.append(line)

with open('data/chess_data_v2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(final_lines))

print(f"Gotowe. Wygenerowano {len(final_lines)} unikalnych linii.")
print("Teraz uruchom 'python train_model.py'!")