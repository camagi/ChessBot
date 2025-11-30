import cv2
import sys
import os
from colorama import init, Fore, Back, Style

# Fix ścieżek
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
        print(Fore.RED + f"BŁĄD STARTU: {e}")
        return
    
    last_raw_fen = ""; stable_frames = 0; desync_counter = 0
    
    # KONFIGURACJA SZYBKOŚCI
    REQUIRED_STABLE = 1  # Wystarczy 1 klatka stabilna (szybsza reakcja)
    MAX_DESYNC = 2       # Szybsza naprawa błędów (po ok. 0.5s)
    
    try:
        while True:
            full_screen = vision.capture_screen()
            rect = vision.find_board_rect(full_screen)
            preview = full_screen.copy()
            
            if rect:
                x, y, w, h = rect
                cv2.rectangle(preview, (x, y), (x+w, y+h), (0, 255, 0), 2)
                current_fen = vision.scan_board(full_screen, rect)
                
                # Stabilizacja obrazu
                if current_fen == last_raw_fen:
                    stable_frames += 1
                else:
                    stable_frames = 0
                    last_raw_fen = current_fen
                    desync_counter = 0
                
                # Logika gry (po ustabilizowaniu obrazu)
                if stable_frames >= REQUIRED_STABLE:
                    # 1. Próba wykonania legalnego ruchu
                    result = engine.try_apply_move(current_fen)
                    
                    if result:
                        # RUCH POPRAWNY
                        move_san, move_polish = result
                        desync_counter = 0 # Reset licznika błędów
                        
                        # Analiza
                        data = engine.analyze()
                        
                        # Kolorowanie logów
                        color = Fore.WHITE
                        if "BŁĄD" in data['quality']: color = Fore.RED
                        elif "Świetny" in data['quality'] or "ZWYCIĘSTWO" in data['quality']: color = Fore.GREEN
                        
                        # Wypisywanie
                        print(f"{Back.BLUE}{Fore.WHITE} RUCH: {move_polish} ({move_san}) {Style.RESET_ALL}")
                        print(f"{color}JAKOŚĆ: {data['quality']} ({data['who']}){Style.RESET_ALL}")
                        print(f"OTWARCIE: {data['opening']} | FAZA: {data['phase']}")
                        
                        if data['is_game_over']:
                            print(Back.RED + Fore.WHITE + f"!!! KONIEC GRY: {data['winner'].upper()} WYGRYWAJĄ !!!" + Style.RESET_ALL)
                        elif data['mate_in']: 
                            print(Back.MAGENTA + Fore.WHITE + f"!!! MAT W {abs(data['mate_in'])} !!!" + Style.RESET_ALL)
                            
                        if data['best_move'] and "BŁĄD" in data['quality']:
                            print(Fore.YELLOW + f"Sugestia silnika: {data['best_move']}")
                            
                        print(f"Wynik: W:{data['w_score']} B:{data['b_score']}")
                        print("-" * 30)

                        # Komentarz AI
                        commentator.comment_on_move(move_polish, move_san, data)
                        
                    elif current_fen != engine.board.board_fen():
                        # WIDZIMY COŚ INNEGO NIŻ W PAMIĘCI (BŁĄD/DESYNC)
                        desync_counter += 1
                        
                        # Debugowanie w konsoli (co 5 klatek)
                        if desync_counter % 5 == 0:
                            print(Fore.YELLOW + f"[?] Widzę (FEN): {current_fen}")
                        
                        # Jeśli błąd trwa za długo -> RESETUJEMY PLANSZĘ
                        if desync_counter > MAX_DESYNC:
                            print(Fore.RED + "[!] WYMUSZAM SYNCHRONIZACJĘ...")
                            if engine.sync_board(current_fen):
                                print(Fore.GREEN + "-> Zresetowano planszę.")
                            else:
                                print(Fore.RED + "-> BŁĄD: Widoczna plansza jest nielegalna!")
                            desync_counter = 0
            else:
                cv2.putText(preview, "Szukam szachownicy...", (50, 50), 1, 2, (0,0,255), 2)
            
            cv2.imshow('AI Commentator Eye', cv2.resize(preview, (0,0), fx=0.5, fy=0.5))
            if cv2.waitKey(1) & 0xFF == ord('q'): break
            
    except KeyboardInterrupt: print("Zamykanie...")
    finally: engine.close(); cv2.destroyAllWindows()

if __name__ == "__main__":
    main()