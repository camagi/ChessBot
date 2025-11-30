import threading
import queue
import asyncio
import edge_tts
import pygame
import os
import time

class CommentatorVoice:
    def __init__(self):
        self.queue = queue.Queue()
        
        # Wybór głosu (MarekNeural jest świetny do sportu, ZofiaNeural też dobra)
        self.voice_name = "pl-PL-MarekNeural" 
        self.rate = "+10%" # Lekkie przyspieszenie (e-sportowe tempo)
        
        # Inicjalizacja odtwarzacza
        pygame.mixer.init()
        
        # Start wątku
        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text):
        """Dodaje tekst do kolejki."""
        if not text: return
        # Czyścimy tekst
        clean_text = text.replace('*', '').replace('🎙️', '').replace('"', '').replace('\n', ' ')
        self.queue.put(clean_text)

    def _worker(self):
        # Tworzymy osobną pętlę zdarzeń dla tego wątku (potrzebne dla edge-tts)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        while True:
            text = self.queue.get()
            if text is None: break
            
            try:
                # 1. Generowanie pliku audio (async)
                output_file = "commentary_temp.mp3"
                
                # Uruchamiamy asynchroniczne zadanie w synchronicznym wątku
                loop.run_until_complete(self._generate_audio(text, output_file))
                
                # 2. Odtwarzanie
                if os.path.exists(output_file):
                    pygame.mixer.music.load(output_file)
                    pygame.mixer.music.play()
                    
                    # Czekamy aż skończy mówić, żeby nie nakładać głosów
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                        
                    # Zwalniamy plik, żeby można go było nadpisać
                    pygame.mixer.music.unload()
                    
            except Exception as e:
                print(f"[Voice Error]: {e}")
            
            self.queue.task_done()

    async def _generate_audio(self, text, filename):
        """Komunikuje się z chmurą Microsoft Edge."""
        communicate = edge_tts.Communicate(text, self.voice_name, rate=self.rate)
        await communicate.save(filename)