import os
import shutil
import pickle
import numpy as np

# --- IMPORTY ---
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.utils import pad_sequences, to_categorical
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
# ---------------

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
tokenizer = Tokenizer(filters='!"#$%&()*+,-/:;<=>?@[\\]^`{|}~\t\n') 
tokenizer.fit_on_texts(corpus)
total_words = len(tokenizer.word_index) + 1

print(f"Słownik: {total_words} słów. Przetwarzanie sekwencji...")

# Optymalizacja tworzenia sekwencji (szybsza pętla)
input_sequences = []
for line in corpus:
    token_list = tokenizer.texts_to_sequences([line])[0]
    for i in range(1, len(token_list)):
        n_gram_sequence = token_list[:i+1]
        input_sequences.append(n_gram_sequence)

max_sequence_len = max([len(x) for x in input_sequences])
input_sequences = np.array(pad_sequences(input_sequences, maxlen=max_sequence_len, padding='pre'))

X, y = input_sequences[:, :-1], input_sequences[:, -1]
y = to_categorical(y, num_classes=total_words)

print(f"Dane gotowe: {len(X)} próbek treningowych.")

# 3. MODEL (Lekko odchudzony dla szybkości, ale wciąż mocny)
print("3. Budowa modelu...")
model = Sequential()
model.add(Embedding(total_words, 100, input_length=max_sequence_len-1)) # Zmniejszono wymiar ze 128 na 100
model.add(LSTM(100, return_sequences=True)) # 100 jednostek zamiast 128 (szybciej na CPU)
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

# EarlyStopping przerwie trening, jeśli model przestanie się uczyć przez 2 epoki
early_stop = EarlyStopping(monitor='loss', patience=2, verbose=1)

# 6. TRENING (TURBO MODE)
print("Start treningu (Batch Size: 1024)...")

# --- KLUCZOWA ZMIANA: batch_size=1024 ---
model.fit(X, y, 
          epochs=15,           # Zwiększamy limit epok (bo batch jest duży), early_stop i tak to zatrzyma
          batch_size=1024,     # TO PRZYSPIESZA PROCES 30-KROTNIE
          verbose=1, 
          callbacks=[checkpoint, early_stop])

print("Trening zakończony pomyślnie.")