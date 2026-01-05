import os
import pickle
import numpy as np
import os

# --- IMPORTY DLA NOWEGO TENSORFLOW ---
from tensorflow.keras.utils import pad_sequences
from tensorflow.keras.models import load_model
# -------------------------------------

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

class LocalChessAI:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.max_len = 0
        self._load_resources()

    def _load_resources(self):
        print("Inicjalizacja Własnej Sieci Neuronowej...")
        try:
            model_path = os.path.join('models', 'chess_lstm.h5')
            token_path = os.path.join('models', 'tokenizer.pickle')
            
            if os.path.exists(model_path) and os.path.exists(token_path):
                self.model = load_model(model_path)
                with open(token_path, 'rb') as handle:
                    data = pickle.load(handle)
                    self.tokenizer = data['tokenizer']
                    self.max_len = data['max_len']
                print("Model załadowany.")
            else:
                print("⚠️ Brak modelu! Uruchom train_model.py")
        except Exception as e:
            print(f"BŁĄD MODELU: {e}")
            self.model = None

    # --- FUNKCJA LOSUJĄCA ---
    def sample(self, preds, temperature=1.0):
        preds = np.asarray(preds).astype('float64')
        preds = np.log(preds + 1e-7) / temperature 
        exp_preds = np.exp(preds)
        preds = exp_preds / np.sum(exp_preds)
        probas = np.random.multinomial(1, preds, 1)
        return np.argmax(probas)

    def generate_content(self, prompt_tag):
        if not self.model: return ""

        seed_text = prompt_tag.lower()
        generated_words = []
        
        # --- ZMIANA: DYNAMICZNA TEMPERATURA ---
        # Losujemy kreatywność od 0.5 (konserwatywny) do 0.8 (kreatywny/szalony)
        temperature = np.random.uniform(0.5, 0.85)
        # --------------------------------------

        for _ in range(20):
            token_list = self.tokenizer.texts_to_sequences([seed_text])[0]
            token_list = pad_sequences([token_list], maxlen=self.max_len-1, padding='pre')
            
            predicted_probs = self.model.predict(token_list, verbose=0)[0]
            
            predicted_index = self.sample(predicted_probs, temperature)
            
            output_word = ""
            for word, index in self.tokenizer.word_index.items():
                if index == predicted_index:
                    output_word = word
                    break
            
            if output_word == "" or output_word == "|||": break
            if output_word == '.': break
            
            if generated_words and generated_words[-1] == output_word:
                continue

            generated_words.append(output_word)
            seed_text += " " + output_word
        
        final_text = " ".join(generated_words)
        if len(final_text) > 1:
            return final_text[0].upper() + final_text[1:] 
        return final_text