import cv2
import sys
import os
from colorama import init, Fore, Back, Style

# Dodanie folderu src do ścieżki (dla pewności)
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.vision import BoardObserver
from src.game_engine import GameManager
from src.commentator import EsportsCommentator

init(autoreset=True)

def main():
    print(Style.BRIGHT + Fore.CYAN + "=== SYSTEM KOMENTATORSKI AI (GEMINI) ===")
    
    try:
        vision = BoardObserver()
        engine = GameManager()
        commentator = EsportsCommentator()
    except Exception as e:
        print(Fore.RED + f"BŁĄD KRYTYCZNY PODCZAS STARTU: {e}")
        input("Naciśnij Enter, aby zamknąć...")
        return
    
    last_raw_fen = ""; stable_frames = 0; desync_counter = 0
    
    try:
        while True:
            # 1. Pobierz obraz
            full_screen = vision.capture_screen()
            
            # 2. Znajdź planszę
            rect = vision.find_board_rect(full_screen)
            preview = full_screen.copy()
            
            if rect:
                x, y, w, h = rect
                cv2.rectangle(preview, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                # 3. Zeskanuj figury
                current_fen = vision.scan_board(full_screen, rect)
                
                # 4. Stabilizacja (Debouncing)
                if current_fen == last_raw_fen:
                    stable_frames += 1
                else:
                    stable_frames = 0
                    last_raw_fen = current_fen
                    desync_counter = 0
                
                # Jeśli obraz stabilny przez 2-3 klatki
                if stable_frames == 2:
                    # 5. Sprawdź czy to legalny ruch
                    move_san = engine.try_apply_move(current_fen)
                    
                    if move_san:
                        # RUCH UDANY!
                        desync_counter = 0
                        w_s, b_s, delta, cp = engine.analyze()
                        
                        # Wypisz w terminalu
                        print(f"{Back.BLUE}{Fore.WHITE} RUCH: {move_san} {Style.RESET_ALL} -> Ocena: W:{w_s} B:{b_s}")
                        
                        # Wyślij do Gemini
                        commentator.comment_on_move(move_san, delta, cp)
                        
                    elif current_fen != engine.board.board_fen():
                        # Widzimy coś innego niż w pamięci i nie jest to ruch
                        desync_counter += 1
                        if desync_counter > 5:
                            print(Fore.RED + "[!] RESYNCHRONIZACJA...")
                            engine.sync_board(current_fen)
                            desync_counter = 0
            else:
                cv2.putText(preview, "Szukam szachownicy...", (50, 50), 1, 2, (0,0,255), 2)
            
            # Podgląd
            cv2.imshow('AI Commentator Eye', cv2.resize(preview, (0,0), fx=0.5, fy=0.5))
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
    except KeyboardInterrupt:
        print("Zamykanie...")
    finally:
        engine.close()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()