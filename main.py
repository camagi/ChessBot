import sys
import os
import time
import cv2
import traceback
from colorama import init, Fore, Back, Style

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QThread, pyqtSignal

# Dodanie ścieżki src
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Importujemy funkcję sprawdzającą stan głosu
from src.voice import is_speaking as is_voice_busy 

from src.vision import BoardObserver
from src.game_engine import GameManager
from src.commentator import EsportsCommentator
from src.overlay import ChessOverlay

init(autoreset=True)

# ==========================================
# WĄTEK ROBOCZY (MÓZG BOTA)
# ==========================================
class BotWorker(QThread):
    update_overlay_signal = pyqtSignal(str)       # Tekst główny
    speaking_signal = pyqtSignal(bool)            # Ikonka głośnika
    scores_signal = pyqtSignal(str, str)          # Wynik (Białe, Czarne)

    def run(self):
        print(Style.BRIGHT + Fore.CYAN + "=== WŁASNY SYSTEM AI (LSTM) ===")
        print(Fore.GREEN + ">>> System gotowy.")
        
        self.update_overlay_signal.emit("System startuje...")

        try:
            vision = BoardObserver()
            engine = GameManager()
            commentator = EsportsCommentator()
            
            self.update_overlay_signal.emit("Gotowy. Wykonaj ruch.")

        except Exception as e:
            err_msg = f"BŁĄD STARTU: {e}"
            print(Fore.RED + err_msg)
            self.update_overlay_signal.emit(f"⚠️ {err_msg}")
            return

        last_raw_fen = ""
        stable_frames = 0
        desync_counter = 0

        # KONFIGURACJA
        REQUIRED_STABLE = 3
        MAX_DESYNC = 15

        try:
            while True:
                full_screen = vision.capture_screen()
                rect = vision.find_board_rect(full_screen)
                preview = full_screen.copy()

                if rect:
                    # --- PLANSZA ZNALEZIONA ---
                    x, y, w, h = rect
                    cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    current_fen = vision.scan_board(full_screen, rect)

                    # Stabilizacja
                    if current_fen == last_raw_fen:
                        stable_frames += 1
                    else:
                        stable_frames = 0
                        last_raw_fen = current_fen
                        desync_counter = 0

                    if stable_frames >= REQUIRED_STABLE:
                        # Próba ruchu
                        result = engine.try_apply_move(current_fen)

                        if result:
                            move_san, move_polish = result
                            desync_counter = 0
                            
                            self.update_overlay_signal.emit(f"Ruch: {move_san}\nAnalizuję...")

                            # Analiza
                            data = engine.analyze()

                            # --- WYSYŁANIE WYNIKÓW ---
                            raw_w = data.get('w_score', 50.0)
                            raw_b = data.get('b_score', 50.0)
                            self.scores_signal.emit(f"{raw_w}%", f"{raw_b}%")

                            # --- LOGI KONSOLOWE ---
                            color = Fore.WHITE
                            if "BŁĄD" in data['quality']: color = Fore.RED
                            elif "Świetny" in data['quality'] or "ZWYCIĘSTWO" in data['quality']: color = Fore.GREEN

                            print(f"\n{Back.BLUE}{Fore.WHITE} RUCH: {move_polish} ({move_san}) {Style.RESET_ALL}")
                            print(f"{color}JAKOŚĆ: {data['quality']} ({data['who']}){Style.RESET_ALL}")

                            # --- UPDATE OVERLAY ---
                            overlay_text = f"{move_polish} ({move_san})\nOcena: {data['quality']}"
                            if data['mate_in']:
                                overlay_text = f"MAT W {abs(data['mate_in'])}!\n{overlay_text}"
                            if data['best_move'] and "BŁĄD" in data['quality']:
                                overlay_text += f"\nLepiej: {data['best_move']}"

                            self.update_overlay_signal.emit(overlay_text)

                            # --- GŁOS (ZSYNCHRONIZOWANY) ---
                            # 1. Włączamy zielony głośnik
                            self.speaking_signal.emit(True)
                            
                            # 2. Zlecamy komentarz
                            commentator.comment_on_move(move_polish, move_san, data)
                            
                            # 3. Czekamy chwilę, żeby wątek voice.py zdążył odebrać zadanie i ustawić IS_BUSY na True
                            time.sleep(0.2)
                            
                            # 4. Pętla oczekiwania - trzymaj zielone światło dopóki voice.py pracuje
                            # (Generuje plik gTTS LUB odtwarza dźwięk)
                            while is_voice_busy():
                                time.sleep(0.1)
                            
                            # 5. Wyłączamy zielony głośnik po skończonej pracy
                            self.speaking_signal.emit(False)

                            if data['is_game_over']:
                                print(Back.RED + Fore.WHITE + f"KONIEC: {data['winner'].upper()}" + Style.RESET_ALL)
                            print("-" * 30)

                        elif current_fen != engine.board.board_fen():
                            desync_counter += 1
                            if desync_counter > MAX_DESYNC:
                                engine.sync_board(current_fen)
                                desync_counter = 0

                else:
                    # --- PLANSZA NIEZNALEZIONA ---
                    cv2.putText(preview, "Szukam szachownicy...", (50, 50), 1, 2, (0, 0, 255), 2)
                    print("\rSzukam szachownicy... (Odsłoń planszę)", end="")

                # Podgląd
                cv2.imshow('AI Commentator Eye', cv2.resize(preview, (0, 0), fx=0.5, fy=0.5))
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        except Exception as e:
            print(Fore.RED + "\nKRYTYCZNY BŁĄD:")
            traceback.print_exc()
        finally:
            engine.close()
            cv2.destroyAllWindows()

# ==========================================
# GŁÓWNY START
# ==========================================
def main():
    app = QApplication(sys.argv)

    overlay = ChessOverlay()
    overlay.show()

    worker = BotWorker()
    
    worker.update_overlay_signal.connect(overlay.update_comment)
    worker.speaking_signal.connect(overlay.set_speaking_state)
    worker.scores_signal.connect(overlay.update_scores)
    
    def shutdown_app():
        worker.terminate()
        worker.wait()
        app.quit()
        
    overlay.close_signal.connect(shutdown_app)

    worker.start()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()