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
        
        try:
            # Buffer 1024 to dobry kompromis między szybkością a jakością
            pygame.mixer.quit()
            pygame.mixer.init(frequency=24000, buffer=1024) 
        except: pass
            
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text, mood="NORMAL"):
        if not text: return
        clean_text = text.replace('🎙️', '').replace('*', '').strip()
        if len(clean_text) > 1:
            self.queue.put((clean_text, mood))

    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None: break
            
            text, mood = item
            unique_filename = f"tts_{uuid.uuid4().hex}.mp3"
            
            try:
                # 1. Generowanie
                tts = gTTS(text, lang='pl')
                tts.save(unique_filename)
                
                # 2. Ustawienia Nastroju
                if mood == "HIGH":
                    # Głośno (1.0) i energicznie (26000 Hz)
                    volume_level = 1.0
                    playback_freq = 26000 
                else:
                    # Tło (0.6) i prawie normalnie (24500 Hz)
                    volume_level = 0.6 
                    playback_freq = 24500
                
                # 3. Odtwarzanie z FADE-IN
                try:
                    pygame.mixer.quit()
                    # buffer=512 dla szybkiej reakcji
                    pygame.mixer.init(frequency=playback_freq, buffer=512)
                    
                    if os.path.exists(unique_filename) and os.path.getsize(unique_filename) > 0:
                        pygame.mixer.music.load(unique_filename)
                        pygame.mixer.music.set_volume(volume_level)
                        
                        # --- TUTAJ ZMIANA: fade_ms=50 ---
                        # Dźwięk zgłośni się od 0 do volume_level w ciągu 50ms.
                        # Eliminuje "pyknięcie" na starcie.
                        pygame.mixer.music.play(fade_ms=50)
                        
                        while pygame.mixer.music.get_busy():
                            time.sleep(0.05)
                        
                        pygame.mixer.music.unload()
                    else:
                        print(f"[Voice Error]: Pusty plik audio")

                except pygame.error as e:
                    print(f"[Audio Play Error]: {e}")

            except Exception as e:
                print(f"[Voice Critical Error]: {e}")
            
            # Sprzątanie
            if os.path.exists(unique_filename):
                try:
                    time.sleep(0.1)
                    os.remove(unique_filename)
                except: pass
            
            self.queue.task_done()