import cv2
import sys
import os
from colorama import init, Fore, Back, Style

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
    
    try:
        while True:
            full_screen = vision.capture_screen()
            rect = vision.find_board_rect(full_screen)
            preview = full_screen.copy()
            
            if rect:
                x, y, w, h = rect
                cv2.rectangle(preview, (x, y), (x+w, y+h), (0, 255, 0), 2)
                current_fen = vision.scan_board(full_screen, rect)
                
                if current_fen == last_raw_fen: stable_frames += 1
                else: stable_frames = 0; last_raw_fen = current_fen; desync_counter = 0
                
                if stable_frames == 2:
                    # 1. Próba ruchu
                    result = engine.try_apply_move(current_fen)
                    
                    if result:
                        move_san, move_polish = result
                        desync_counter = 0
                        
                        # 2. Pełna analiza (Otwarcie, Mat, Best Move)
                        data = engine.analyze()
                        
                        # 3. Logi w terminalu
                        color = Fore.WHITE
                        if "BŁĄD" in data['quality']: color = Fore.RED
                        elif "Świetny" in data['quality']: color = Fore.GREEN
                        
                        print(f"{Back.BLUE}{Fore.WHITE} RUCH: {move_polish} ({move_san}) {Style.RESET_ALL}")
                        print(f"{color}JAKOŚĆ: {data['quality']} ({data['who']}){Style.RESET_ALL}")
                        print(f"OTWARCIE: {data['opening']}")
                        if data['mate_in']: 
                            print(Back.RED + Fore.WHITE + f"!!! MAT W {data['mate_in']} !!!")
                        if data['best_move'] and "BŁĄD" in data['quality']:
                            print(Fore.YELLOW + f"Sugestia silnika: {data['best_move']}")
                        print(f"Wynik: W:{data['w_score']} B:{data['b_score']}")
                        print("-" * 30)

                        # 4. Wysyłka do AI
                        commentator.comment_on_move(move_polish, move_san, data)
                        
                    elif current_fen != engine.board.board_fen():
                        desync_counter += 1
                        if desync_counter > 5:
                            print(Fore.RED + "[!] RESYNCHRONIZACJA...")
                            engine.sync_board(current_fen)
                            desync_counter = 0
            else:
                cv2.putText(preview, "Szukam szachownicy...", (50, 50), 1, 2, (0,0,255), 2)
            
            cv2.imshow('AI Commentator Eye', cv2.resize(preview, (0,0), fx=0.5, fy=0.5))
            if cv2.waitKey(1) & 0xFF == ord('q'): break
            
    except KeyboardInterrupt: print("Zamykanie...")
    finally: engine.close(); cv2.destroyAllWindows()

if __name__ == "__main__":
    main()