import os
import shutil
import pickle
import numpy as np

# --- IMPORTY DLA NOWEGO TENSORFLOW ---
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.utils import pad_sequences, to_categorical
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
# -------------------------------------

# --- 1. CZYSTY START ---
if os.path.exists('models'):
    print("Usuwanie starych modeli i słowników...")
    shutil.rmtree('models')
os.makedirs('models')

print("2. Wczytywanie danych...")
data_file = os.path.join('data', 'chess_data_v2.txt')
if not os.path.exists(data_file):
    print(f"BŁĄD: Nie znaleziono pliku {data_file}. Uruchom najpierw generate_dataset.py")
    exit()

with open(data_file, 'r', encoding='utf-8') as f:
    corpus = [line.strip() for line in f.read().split("\n") if line.strip()]

# --- 3. TOKENIZER ---
tokenizer = Tokenizer(filters='!"#$%&()*+,-/:;<=>?@[\\]^`{|}~\t\n') 
tokenizer.fit_on_texts(corpus)
total_words = len(tokenizer.word_index) + 1

print(f"Nowy słownik: {total_words} słów.")
if 'bad' in tokenizer.word_index:
    print("⚠️ OSTRZEŻENIE: Słowo 'bad' nadal jest w słowniku jako osobne słowo!")
else:
    print("✅ SUKCES: Słowo 'bad' nie istnieje jako osobny token.")

# Sekwencje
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

# --- 4. ARCHITEKTURA MODELU ---
print("3. Budowa modelu...")
model = Sequential()
model.add(Embedding(total_words, 128, input_length=max_sequence_len-1))
model.add(LSTM(128, return_sequences=True))
model.add(Dropout(0.2))
model.add(LSTM(64))
model.add(Dropout(0.2))
model.add(Dense(total_words, activation='softmax'))

model.compile(loss='categorical_crossentropy', optimizer='adam', metrics=['accuracy'])

# --- 5. ZABEZPIECZENIA ---
with open(os.path.join('models', 'tokenizer.pickle'), 'wb') as handle:
    pickle.dump({'tokenizer': tokenizer, 'max_len': max_sequence_len}, handle, protocol=pickle.HIGHEST_PROTOCOL)

checkpoint = ModelCheckpoint(
    os.path.join('models', 'chess_lstm.h5'),
    monitor='loss',
    verbose=1,
    save_best_only=True,
    mode='min'
)

early_stop = EarlyStopping(monitor='loss', patience=3, verbose=1)

print("Start treningu...")
model.fit(X, y, epochs=12, verbose=1, callbacks=[checkpoint, early_stop])

print("Trening zakończony pomyślnie.")