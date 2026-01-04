import os
import pickle
import numpy as np
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import load_model

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

class LocalChessAI:
    def __init__(self):
        # ... (bez zmian w __init__)
        print("Inicjalizacja Własnej Sieci Neuronowej...")
        try:
            model_path = os.path.join('models', 'chess_lstm.h5')
            token_path = os.path.join('models', 'tokenizer.pickle')
            self.model = load_model(model_path)
            with open(token_path, 'rb') as handle:
                data = pickle.load(handle)
                self.tokenizer = data['tokenizer']
                self.max_len = data['max_len']
            print("Model załadowany.")
        except Exception as e:
            print(f"BŁĄD MODELU: {e}")
            self.model = None

    # --- NOWA FUNKCJA LOSUJĄCA ---
    def sample(self, preds, temperature=1.0):
        preds = np.asarray(preds).astype('float64')
        preds = np.log(preds + 1e-7) / temperature # 1e-7 dla stabilności
        exp_preds = np.exp(preds)
        preds = exp_preds / np.sum(exp_preds)
        probas = np.random.multinomial(1, preds, 1)
        return np.argmax(probas)

    def generate_content(self, prompt_tag):
        if not self.model: return "AI Error"

        seed_text = prompt_tag.lower()
        generated_words = []
        
        # Ustawiamy temperaturę na np. 0.6 - balans między sensem a różnorodnością
        # Im wyższa (np. 1.0), tym bardziej szalone zdania.
        temperature = 0.6

        for _ in range(20):
            token_list = self.tokenizer.texts_to_sequences([seed_text])[0]
            token_list = pad_sequences([token_list], maxlen=self.max_len-1, padding='pre')
            
            predicted_probs = self.model.predict(token_list, verbose=0)[0]
            
            # ZAMIAST ARGMAX -> UŻYWAMY SAMPLINGU
            predicted_index = self.sample(predicted_probs, temperature)
            
            output_word = ""
            for word, index in self.tokenizer.word_index.items():
                if index == predicted_index:
                    output_word = word
                    break
            
            if output_word == "" or output_word == "|||": break
            if output_word == '.': break
            
            # Prosty filtr anty-powtórzeniowy (nie powtarzaj ostatniego słowa)
            if generated_words and generated_words[-1] == output_word:
                continue

            generated_words.append(output_word)
            seed_text += " " + output_word
        
        return " ".join(generated_words).capitalize()