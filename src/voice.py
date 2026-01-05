import threading
import queue
import pygame
import os
import time
import uuid
from gtts import gTTS

# --- GLOBALNA FLAGA STANU ---
# Pozwala main.py sprawdzić, czy wątek głosowy właśnie pracuje
IS_BUSY = False

def is_speaking():
    """Zwraca True, jeśli system właśnie generuje lub odtwarza głos."""
    return IS_BUSY

class CommentatorVoice:
    def __init__(self):
        self.queue = queue.Queue()
        try:
            # Buffer 512 dla minimalnego opóźnienia
            pygame.mixer.quit()
            pygame.mixer.init(frequency=36000, buffer=512) 
        except: pass
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text, mood="NORMAL"):
        if not text: return
        clean_text = text.replace('🎙️', '').replace('*', '').strip()
        if len(clean_text) > 1:
            self.queue.put((clean_text, mood))

    def _worker(self):
        global IS_BUSY
        while True:
            # To blokuje wątek w oczekiwaniu na zadanie
            item = self.queue.get()
            if item is None: break
            
            # --- START PRACY (Generowanie + Odtwarzanie) ---
            IS_BUSY = True
            
            try:
                text, mood = item
                unique_filename = f"tts_{uuid.uuid4().hex}.mp3"
                
                # 1. GENEROWANIE (gTTS)
                try:
                    tts = gTTS(text, lang='pl')
                    tts.save(unique_filename)
                    
                    # --- TURBODOŁADOWANIE PRĘDKOŚCI ---
                    if mood == "HIGH":
                        # Emocje: Głośno (1.0) i Ekstremalnie szybko (38kHz)
                        volume_level = 1.0
                        playback_freq = 38000 
                    else:
                        # Normalnie: Tło (0.7) i Bardzo szybko (36kHz)
                        volume_level = 0.7
                        playback_freq = 36000
                    
                    # 2. ODTWARZANIE (Pygame)
                    try:
                        pygame.mixer.quit()
                        pygame.mixer.init(frequency=playback_freq, buffer=512)
                        
                        if os.path.exists(unique_filename) and os.path.getsize(unique_filename) > 0:
                            pygame.mixer.music.load(unique_filename)
                            pygame.mixer.music.set_volume(volume_level)
                            pygame.mixer.music.play(fade_ms=20)
                            
                            # Czekaj aż skończy grać
                            while pygame.mixer.music.get_busy():
                                time.sleep(0.05)
                            
                            pygame.mixer.music.unload()
                    except Exception as e:
                        print(f"[Audio Play Error]: {e}")

                except Exception as e:
                    print(f"[Voice Critical Error]: {e}")
                
                # Sprzątanie pliku
                if os.path.exists(unique_filename):
                    try:
                        time.sleep(0.05)
                        os.remove(unique_filename)
                    except: pass
            
            finally:
                # --- KONIEC PRACY ---
                IS_BUSY = False
                self.queue.task_done()