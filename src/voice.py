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
        # Inicjalizacja audio
        try:
            pygame.mixer.quit()
            pygame.mixer.init(frequency=24000)
        except pygame.error as e:
            print(f"[Audio Init Error]: {e}")
            
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text, mood="NORMAL"):
        if not text: return
        # Czyścimy tekst
        clean_text = text.replace('🎙️', '').replace('*', '').strip()
        if len(clean_text) > 1:
            self.queue.put(clean_text)

    def _worker(self):
        while True:
            text = self.queue.get()
            if text is None: break
            
            unique_filename = f"tts_{uuid.uuid4().hex}.mp3"
            
            try:
                # Generowanie pliku z gTTS
                tts = gTTS(text, lang='pl')
                tts.save(unique_filename)
                
                # Odtwarzanie
                if os.path.exists(unique_filename) and os.path.getsize(unique_filename) > 0:
                    try:
                        pygame.mixer.music.load(unique_filename)
                        pygame.mixer.music.play()
                        
                        while pygame.mixer.music.get_busy():
                            time.sleep(0.1)
                            
                        pygame.mixer.music.unload()
                    except pygame.error as e:
                        print(f"[Audio Play Error]: {e}")
                else:
                    print(f"[Voice Error]: Pusty plik audio dla tekstu: {text}")

            except Exception as e:
                print(f"[Voice Critical Error]: {e}")
            
            # Czyszczenie
            if os.path.exists(unique_filename):
                try:
                    time.sleep(0.1)
                    os.remove(unique_filename)
                except: pass
            
            self.queue.task_done()

