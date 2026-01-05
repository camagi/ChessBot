import sys
import os
import time
import cv2
import traceback
from colorama import init, Fore, Back, Style

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QThread, pyqtSignal

sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.voice import is_speaking as is_voice_busy 
from src.vision import BoardObserver
from src.game_engine import GameManager
from src.commentator import EsportsCommentator
from src.overlay import ChessOverlay

init(autoreset=True)

class BotWorker(QThread):
    update_overlay_signal = pyqtSignal(str)
    speaking_signal = pyqtSignal(bool)
    scores_signal = pyqtSignal(str, str)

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
        sync_cooldown = 0

        # --- ZWIĘKSZONA STABILNOŚĆ ---
        # Bot musi widzieć identyczną planszę przez 10 klatek, żeby zareagować.
        # To eliminuje "miganie" wizji.
        REQUIRED_STABLE = 10 
        MAX_DESYNC = 5

        try:
            while True:
                full_screen = vision.capture_screen()
                rect = vision.find_board_rect(full_screen)
                preview = full_screen.copy()

                # --- BLOKADA PODCZAS ODDECHU ---
                if sync_cooldown > 0:
                    sync_cooldown -= 1
                    if rect:
                        x, y, w, h = rect
                        cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 255, 255), 2)
                        cv2.putText(preview, f"CZEKAM... {sync_cooldown}", (x, y-10), 1, 1.5, (0, 255, 255), 2)
                    
                    cv2.imshow('AI Commentator Eye', cv2.resize(preview, (0, 0), fx=0.5, fy=0.5))
                    if cv2.waitKey(1) & 0xFF == ord('q'): break
                    time.sleep(0.05) # Oszczędzamy procesor
                    continue 
                # ------------------------------

                if rect:
                    x, y, w, h = rect
                    cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    
                    current_fen = vision.scan_board(full_screen, rect)

                    if current_fen is None:
                        continue

                    # Logika stabilności
                    if current_fen == last_raw_fen:
                        stable_frames += 1
                    else:
                        stable_frames = 0
                        last_raw_fen = current_fen
                        desync_counter = 0

                    # Dopiero gdy obraz jest stabilny
                    if stable_frames >= REQUIRED_STABLE:
                        
                        # 1. Próba wykonania ruchu
                        result = engine.try_apply_move(current_fen)

                        if result:
                            move_san, move_polish = result
                            desync_counter = 0
                            
                            self.update_overlay_signal.emit(f"Ruch: {move_san}\nAnalizuję...")

                            data = engine.analyze()

                            raw_w = data.get('w_score', 50.0)
                            raw_b = data.get('b_score', 50.0)
                            self.scores_signal.emit(f"{raw_w}%", f"{raw_b}%")

                            color = Fore.WHITE
                            if "BŁĄD" in data['quality']: color = Fore.RED
                            elif "Świetny" in data['quality'] or "ZWYCIĘSTWO" in data['quality']: color = Fore.GREEN

                            print(f"\n{Back.BLUE}{Fore.WHITE} RUCH: {move_polish} ({move_san}) {Style.RESET_ALL}")
                            print(f"{color}JAKOŚĆ: {data['quality']} ({data['who']}){Style.RESET_ALL}")

                            overlay_text = f"{move_polish} ({move_san})\nOcena: {data['quality']}"
                            if data['mate_in']:
                                overlay_text = f"MAT W {abs(data['mate_in'])}!\n{overlay_text}"
                            if data['best_move'] and "BŁĄD" in data['quality']:
                                overlay_text += f"\nLepiej: {data['best_move']}"

                            self.update_overlay_signal.emit(overlay_text)

                            self.speaking_signal.emit(True)
                            commentator.comment_on_move(move_polish, move_san, data)
                            time.sleep(0.1)
                            while is_voice_busy():
                                time.sleep(0.05)
                            self.speaking_signal.emit(False)

                            if data['is_game_over']:
                                print(Back.RED + Fore.WHITE + f"KONIEC: {data['winner'].upper()}" + Style.RESET_ALL)
                            print("-" * 30)

                        # 2. Wykrywanie desynchronizacji
                        elif current_fen != engine.board.board_fen().split(' ')[0]:
                            desync_counter += 1
                            
                            if desync_counter > MAX_DESYNC:
                                print(Fore.YELLOW + f"⚠️ RE-SYNC: Wykryto nową pozycję.")
                                # DIAGNOSTYKA: Pokaż co widzi bot
                                print(f"WIDZĘ FEN: {current_fen}")
                                
                                if engine.sync_board(current_fen):
                                    print(Fore.GREEN + ">>> Zsynchronizowano pomyślnie.")
                                    self.update_overlay_signal.emit("Zsynchronizowano planszę.")
                                    desync_counter = 0
                                    sync_cooldown = 40 # Krótka pauza po sukcesie
                                else:
                                    print(Fore.RED + ">>> Błąd: Pozycja niemożliwa (sprawdź czy coś nie zasłania).")
                                    # DŁUGA PAUZA po błędzie, żeby nie spamować
                                    sync_cooldown = 100 
                                    desync_counter = 0

                else:
                    cv2.putText(preview, "Szukam szachownicy...", (50, 50), 1, 2, (0, 0, 255), 2)
                    print("\rSzukam szachownicy... (Odsłoń planszę)", end="")

                cv2.imshow('AI Commentator Eye', cv2.resize(preview, (0, 0), fx=0.5, fy=0.5))
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        except Exception as e:
            print(Fore.RED + "\nKRYTYCZNY BŁĄD:")
            traceback.print_exc()
        finally:
            engine.close()
            cv2.destroyAllWindows()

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