import threading
import queue
import pygame
import os
import time
import subprocess

# --- KONFIGURACJA ŚCIEŻEK DO PIPERA ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPER_DIR = os.path.join(BASE_DIR, 'piper_tts')
PIPER_EXE = os.path.join(PIPER_DIR, 'piper.exe')
MODEL_PATH = os.path.join(PIPER_DIR, 'pl_PL-mc_speech-medium.onnx')

# --- GLOBALNA FLAGA STANU ---
IS_BUSY = False

def is_speaking():
    """Zwraca True, jeśli system właśnie generuje lub odtwarza głos."""
    return IS_BUSY

class CommentatorVoice:
    def __init__(self):
        self.queue = queue.Queue()
        self.temp_file = os.path.join(BASE_DIR, "temp_commentary.wav")
        
        # Inicjalizacja Pygame Mixer
        try:
            pygame.mixer.quit()
            # 22050Hz to natywna jakość modelu medium
            pygame.mixer.init(frequency=22050, buffer=1024)
        except Exception as e:
            print(f"Błąd inicjalizacji audio: {e}")

        # Diagnostyka plików
        if not os.path.exists(PIPER_EXE):
            print(f"⚠️ BŁĄD: Nie widzę pliku {PIPER_EXE}")
        if not os.path.exists(MODEL_PATH):
            print(f"⚠️ BŁĄD: Nie widzę modelu {MODEL_PATH}")

        threading.Thread(target=self._worker, daemon=True).start()

    def say(self, text, mood="NORMAL"):
        if not text: return
        clean_text = text.replace('🎙️', '').replace('*', '').strip()
        
        if len(clean_text) > 1:
            self.queue.put((clean_text, mood))

    def _worker(self):
        global IS_BUSY
        
        while True:
            item = self.queue.get()
            if item is None: break
            
            IS_BUSY = True
            text, mood = item
            
            try:
                # --- ZMIANA PRĘDKOŚCI ---
                # 1.0 = standard modelu (dość szybki)
                # 1.15 = lekko zwolniony (idealny balans)
                
                speed = "1.15" 
                
                if mood == "HIGH":
                    # Przy emocjach wracamy do naturalnej szybkości modelu (1.0)
                    # Będzie to odczuwalne przyspieszenie względem 1.15
                    speed = "1.0" 
                
                # 2. GENEROWANIE
                cmd = [
                    PIPER_EXE,
                    '--model', MODEL_PATH,
                    '--length_scale', speed,
                    '--output_file', self.temp_file
                ]

                startupinfo = None
                if os.name == 'nt':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

                process = subprocess.Popen(
                    cmd, 
                    stdin=subprocess.PIPE, 
                    stdout=subprocess.DEVNULL, 
                    stderr=subprocess.DEVNULL,
                    startupinfo=startupinfo
                )
                process.communicate(input=text.encode('utf-8'))

                # 3. ODTWARZANIE
                if os.path.exists(self.temp_file) and os.path.getsize(self.temp_file) > 0:
                    pygame.mixer.music.load(self.temp_file)
                    
                    # --- ZMIANA GŁOŚNOŚCI ---
                    # 0.3 = 30% mocy (czyli 70% ciszej niż max)
                    pygame.mixer.music.set_volume(0.3) 
                    
                    pygame.mixer.music.play()

                    while pygame.mixer.music.get_busy():
                        time.sleep(0.05)
                    
                    pygame.mixer.music.unload()

            except Exception as e:
                print(f"[Voice Error]: {e}")

            if os.path.exists(self.temp_file):
                try:
                    os.remove(self.temp_file)
                except: pass

            IS_BUSY = False
            self.queue.task_done()