import threading
import queue
import asyncio
import edge_tts
import pygame
import os
import time
import re

class CommentatorVoice:
    def __init__(self):
        self.queue = queue.Queue()
        
        #wybor glosu Agnieszka/Zofia/Marek
        self.voice_name = "pl-PL-MarekNeural" 
        
        pygame.mixer.init()
        threading.Thread(target=self._worker, daemon=True).start()

    def clean_text_for_tts(self, text):
        if not text: return ""
        # wycinanie znakow specjalnych
        text = re.sub(r"\(.*?\)", "", text)
        text = re.sub(r"\[.*?\]", "", text)
        text = text.replace('*', '').replace('🎙️', '').replace('"', '').replace('\n', ' ')
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def say(self, text, mood="NORMAL"):
        clean_text = self.clean_text_for_tts(text)
        if len(clean_text) > 1:
            self.queue.put((clean_text, mood))

    def _worker(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        while True:
            item = self.queue.get()
            if item is None: break
            
            text, mood = item
            
            
            #ustawienia glosu ttsa
            rate = "+25%"   
            pitch = "+2Hz"
            volume = "+10%"
            
            
            if mood == "HIGH":
                volume = "+40%" 
            
            try:
                output_file = "commentary_temp.mp3"
                loop.run_until_complete(self._generate_audio(text, output_file, rate, pitch, volume))
                
                if os.path.exists(output_file):
                    pygame.mixer.music.load(output_file)
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                    pygame.mixer.music.unload()
            except Exception as e:
                print(f"[Voice Error]: {e}")
            
            self.queue.task_done()

    async def _generate_audio(self, text, filename, rate, pitch, volume):
        communicate = edge_tts.Communicate(text, self.voice_name, rate=rate, pitch=pitch, volume=volume)
        await communicate.save(filename)