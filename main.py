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

        # --- ZMIENNE STABILIZACJI ---
        last_seen_fen = ""
        stable_frames_count = 0
        REQUIRED_STABLE_FRAMES = 5  # Musi widzieć to samo przez 5 klatek
        
        # Bufor na błędy (ile razy pozwolić na niezgodność zanim zrobimy Re-Sync)
        resync_patience = 0
        MAX_PATIENCE = 20 # ok. 2-3 sekundy błędu zanim zresetujemy

        try:
            while True:
                full_screen = vision.capture_screen()
                rect = vision.find_board_rect(full_screen)
                preview = full_screen.copy()

                if rect:
                    x, y, w, h = rect
                    cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    
                    # 1. Skanujemy planszę
                    current_raw_fen = vision.scan_board(full_screen, rect)

                    if current_raw_fen is None:
                        continue

                    # 2. STABILIZACJA WIZJI
                    if current_raw_fen == last_seen_fen:
                        stable_frames_count += 1
                    else:
                        last_seen_fen = current_raw_fen
                        stable_frames_count = 0
                    
                    # Działamy tylko, gdy obraz jest stabilny
                    if stable_frames_count >= REQUIRED_STABLE_FRAMES:
                        
                        # Czy to jest w ogóle nowa pozycja względem silnika?
                        engine_fen = engine.board.board_fen().split(' ')[0]
                        
                        if current_raw_fen != engine_fen:
                            # 3. PRÓBA WYKONANIA RUCHU (Standardowa + Fast Forward)
                            result = engine.try_apply_move(current_raw_fen)

                            if result:
                                # SUKCES - ruch znaleziony
                                move_san, move_polish = result
                                resync_patience = 0 # Reset licznika błędów
                                
                                self.update_overlay_signal.emit(f"Ruch: {move_san}\nAnalizuję...")
                                data = engine.analyze()

                                raw_w = data.get('w_score', 50.0)
                                raw_b = data.get('b_score', 50.0)
                                self.scores_signal.emit(f"{raw_w}%", f"{raw_b}%")

                                color = Fore.WHITE
                                if "BŁĄD" in data['quality']: color = Fore.RED
                                elif "Świetny" in data['quality']: color = Fore.GREEN

                                print(f"\n{Back.BLUE}{Fore.WHITE} RUCH: {move_polish} ({move_san}) {Style.RESET_ALL}")
                                print(f"{color}JAKOŚĆ: {data['quality']} ({data['who']}){Style.RESET_ALL}")

                                overlay_text = f"{move_polish} ({move_san})\nOcena: {data['quality']}"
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
                            
                            else:
                                # BRAK RUCHU - Czy to błąd wizji czy desynchronizacja?
                                # Zamiast od razu resetować, zwiększamy licznik cierpliwości
                                resync_patience += 1
                                if resync_patience > MAX_PATIENCE:
                                    print(Fore.YELLOW + f"⚠️ RE-SYNC: Zbyt długa niezgodność. Resetuję.")
                                    print(f"WIDZĘ FEN: {current_raw_fen}")
                                    
                                    if engine.sync_board(current_raw_fen):
                                        print(Fore.GREEN + ">>> Zsynchronizowano pomyślnie.")
                                        self.update_overlay_signal.emit("Zsynchronizowano planszę.")
                                        resync_patience = 0
                                    else:
                                        print(Fore.RED + ">>> Błąd: Pozycja niemożliwa.")
                                        resync_patience = 0 # Reset, spróbujemy znowu za chwilę
                        else:
                            # Widzimy to samo co silnik - jest ok, zerujemy błędy
                            resync_patience = 0

                else:
                    cv2.putText(preview, "Szukam szachownicy...", (50, 50), 1, 2, (0, 0, 255), 2)
                    # print("\rSzukam szachownicy...", end="")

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