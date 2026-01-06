import os
import shutil
import pickle
import numpy as np
import math

# --- IMPORTY ---
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.utils import pad_sequences, to_categorical, Sequence
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
# ---------------

# --- KLASA GENERATORA DANYCH (Oszczędza RAM) ---
class DataGenerator(Sequence):
    def __init__(self, x_set, y_set, batch_size, num_classes):
        self.x = x_set
        self.y = y_set
        self.batch_size = batch_size
        self.num_classes = num_classes

    def __len__(self):
        return math.ceil(len(self.x) / self.batch_size)

    def __getitem__(self, idx):
        batch_x = self.x[idx * self.batch_size : (idx + 1) * self.batch_size]
        batch_y_raw = self.y[idx * self.batch_size : (idx + 1) * self.batch_size]
        
        # Konwersja do one-hot w locie (oszczędza gigabajty RAM!)
        batch_y = to_categorical(batch_y_raw, num_classes=self.num_classes)
        
        return np.array(batch_x), np.array(batch_y)

# 1. CZYSTY START
if os.path.exists('models'):
    print("Usuwanie starych modeli i słowników...")
    shutil.rmtree('models')
os.makedirs('models')

print("2. Wczytywanie danych (może chwilę potrwać)...")
data_file = os.path.join('data', 'chess_data_v2.txt')
if not os.path.exists(data_file):
    print(f"BŁĄD: Nie znaleziono pliku {data_file}.")
    exit()

with open(data_file, 'r', encoding='utf-8') as f:
    corpus = [line.strip() for line in f.read().split("\n") if line.strip()]

# 2. TOKENIZER
# Usunąłem '.' i ',' z filtrów, żeby bot nauczył się interpunkcji
tokenizer = Tokenizer(filters='!"#$%&()*+-/:;<=>?@[\\]^`{|}~\t\n') 
tokenizer.fit_on_texts(corpus)
total_words = len(tokenizer.word_index) + 1

print(f"Słownik: {total_words} słów. Przetwarzanie sekwencji...")

input_sequences = []
for line in corpus:
    token_list = tokenizer.texts_to_sequences([line])[0]
    for i in range(1, len(token_list)):
        n_gram_sequence = token_list[:i+1]
        input_sequences.append(n_gram_sequence)

max_sequence_len = max([len(x) for x in input_sequences])
input_sequences = np.array(pad_sequences(input_sequences, maxlen=max_sequence_len, padding='pre'))

# Rozdzielamy dane, ale NIE robimy jeszcze to_categorical dla całego Y (bo to zjada RAM)
X = input_sequences[:, :-1]
y_raw = input_sequences[:, -1]

print(f"Dane gotowe: {len(X)} próbek. Uruchamiam generator...")

# Inicjalizacja generatora (Batch size 2048 dla szybkości)
batch_size = 2048
training_generator = DataGenerator(X, y_raw, batch_size, total_words)

# 3. MODEL
print("3. Budowa modelu...")
model = Sequential()
# Mniejszy embedding (64) dla szybkości przy tak dużym zbiorze
model.add(Embedding(total_words, 64, input_length=max_sequence_len-1))
model.add(LSTM(100, return_sequences=True))
model.add(Dropout(0.2))
model.add(LSTM(64))
model.add(Dropout(0.2))
model.add(Dense(total_words, activation='softmax'))

model.compile(loss='categorical_crossentropy', optimizer='adam', metrics=['accuracy'])

# 4. ZAPIS TOKENIZERA
with open(os.path.join('models', 'tokenizer.pickle'), 'wb') as handle:
    pickle.dump({'tokenizer': tokenizer, 'max_len': max_sequence_len}, handle, protocol=pickle.HIGHEST_PROTOCOL)

# 5. CALLBACKI
checkpoint = ModelCheckpoint(
    os.path.join('models', 'chess_lstm.h5'),
    monitor='loss',
    verbose=1,
    save_best_only=True,
    mode='min'
)

early_stop = EarlyStopping(monitor='loss', patience=2, verbose=1)

# 6. TRENING Z GENERATOREM
print(f"Start treningu (Batch Size: {batch_size})...")

model.fit(training_generator,
          epochs=10, # Mniej epok, bo danych jest mnóstwo
          verbose=1, 
          callbacks=[checkpoint, early_stop])

print("Trening zakończony pomyślnie.")