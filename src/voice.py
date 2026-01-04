import threading
import queue
import pygame
import os
import time
import uuid
from gtts import gTTS

class CommentatorVoice:
    def __init__(self):
        self.queue = queue.Queue()
        # Domyślna inicjalizacja
        try:
            pygame.mixer.quit()
            pygame.mixer.init(frequency=24000)
        except pygame.error as e:
            print(f"[Audio Init Error]: {e}")
            
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text, mood="NORMAL"):
        if not text: return
        # Czyścimy tekst z emotikon i gwiazdek
        clean_text = text.replace('🎙️', '').replace('*', '').strip()
        
        if len(clean_text) > 1:
            # Wrzucamy do kolejki KROTKĘ (tekst, nastrój)
            self.queue.put((clean_text, mood))

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break
            
            # Rozpakowanie danych (tekst i nastrój)
            text, mood = item
            
            unique_filename = f"tts_{uuid.uuid4().hex}.mp3"
            
            try:
                # 1. Generowanie (zawsze standardowe gTTS)
                tts = gTTS(text, lang='pl')
                tts.save(unique_filename)
                
                # 2. Ustalanie prędkości poprzez zmianę częstotliwości (Hack)
                # Standard gTTS to ok. 24000 Hz.
                # Zwiększenie tej wartości w mixerze przyspiesza odtwarzanie.
                
                if mood == "HIGH":
                    # Bardzo szybko i wysoko (Ekscytacja)
                    playback_freq = 32000 
                else:
                    # Szybciej niż standard, żeby było dynamicznie
                    playback_freq = 28000 
                
                # 3. Restart mixera z nową częstotliwością
                try:
                    pygame.mixer.quit()
                    pygame.mixer.init(frequency=playback_freq)
                    
                    if os.path.exists(unique_filename) and os.path.getsize(unique_filename) > 0:
                        pygame.mixer.music.load(unique_filename)
                        pygame.mixer.music.play()
                        
                        while pygame.mixer.music.get_busy():
                            time.sleep(0.05)
                        
                        pygame.mixer.music.unload()
                    else:
                        print(f"[Voice Error]: Pusty plik audio dla: {text}")

                except pygame.error as e:
                    print(f"[Audio Play Error]: {e}")

            except Exception as e:
                print(f"[Voice Critical Error]: {e}")
            
            # Sprzątanie
            if os.path.exists(unique_filename):
                try:
                    # Mały sleep żeby zwolnić plik
                    time.sleep(0.1)
                    os.remove(unique_filename)
                except: pass
            
            self.queue.task_done()