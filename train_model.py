import os
import shutil
import pickle
import numpy as np
import math

# --- IMPORTY ---
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.utils import pad_sequences, to_categorical, Sequence
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout, Bidirectional
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
from tensorflow.keras.optimizers import Adam
# ---------------

# --- KLASA GENERATORA DANYCH ---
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
        
        # One-hot w locie
        batch_y = to_categorical(batch_y_raw, num_classes=self.num_classes)
        return np.array(batch_x), np.array(batch_y)

# 1. CZYSTY START
if os.path.exists('models'):
    print("Usuwanie starych modeli i słowników...")
    shutil.rmtree('models')
os.makedirs('models')

print("2. Wczytywanie danych...")
data_file = os.path.join('data', 'chess_data_v2.txt')
if not os.path.exists(data_file):
    print(f"BŁĄD: Nie znaleziono pliku {data_file}.")
    exit()

with open(data_file, 'r', encoding='utf-8') as f:
    corpus = [line.strip() for line in f.read().split("\n") if line.strip()]

# 2. TOKENIZER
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

X = input_sequences[:, :-1]
y_raw = input_sequences[:, -1]

# WIĘKSZY BATCH DLA SZYBSZEGO TRENINGU
BATCH_SIZE = 2048
training_generator = DataGenerator(X, y_raw, BATCH_SIZE, total_words)

print(f"Dane gotowe: {len(X)} próbek. Batch size: {BATCH_SIZE}")

# 3. MODEL
print("3. Budowa modelu High-Performance...")
model = Sequential()

model.add(Embedding(total_words, 100, input_length=max_sequence_len-1))
# Bidirectional LSTM to absolutna konieczność dla jakości języka
model.add(Bidirectional(LSTM(128, return_sequences=True)))
model.add(Dropout(0.3))
model.add(LSTM(96))
model.add(Dropout(0.3))
model.add(Dense(64, activation='relu')) 
model.add(Dense(total_words, activation='softmax'))

optimizer = Adam(learning_rate=0.005) 
model.compile(loss='categorical_crossentropy', optimizer=optimizer, metrics=['accuracy'])

# 4. ZAPIS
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

# Szybsze zmniejszanie LR (factor 0.2), żeby szybciej dojść do minimum
lr_scheduler = ReduceLROnPlateau(
    monitor='loss', 
    factor=0.2, 
    patience=1, 
    min_lr=0.0001, 
    verbose=1
)

early_stop = EarlyStopping(monitor='loss', patience=2, verbose=1)

# 6. TRENING
print(f"Start treningu...")

model.fit(training_generator,
          epochs=12, 
          verbose=1, 
          callbacks=[checkpoint, lr_scheduler, early_stop])

print("Trening zakończony pomyślnie.")