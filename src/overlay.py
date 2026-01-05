import sys
from PyQt6.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QFont, QCursor

class ChessOverlay(QWidget):
    close_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        
        # --- KONFIGURACJA OKNA ---
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # --- STYLIZACJA ---
        # Usunięto 'text-shadow', dodano poprawne style dla QLabel
        self.setStyleSheet("""
            QWidget#MainContainer {
                background-color: rgba(15, 15, 20, 245); 
                border: 1px solid rgba(255, 255, 255, 30);
                border-radius: 12px;
            }
            QLabel { color: #E0E0E0; border: none; background: transparent; }
            
            /* Styl wyników */
            QLabel#ScoreWhite { color: #FFFFFF; font-weight: bold; }
            QLabel#ScoreBlack { color: #AAAAAA; font-weight: bold; }
            
            /* Styl Króla w TLE */
            QLabel#BackgroundKing { 
                color: rgba(255, 215, 0, 35); 
                background: transparent;
            }

            /* Przycisk X */
            QPushButton {
                background-color: transparent;
                color: rgba(255, 255, 255, 150);
                border: none;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover { color: #FF5555; }
        """)

        # --- UKŁAD GŁÓWNY ---
        self.container = QWidget()
        self.container.setObjectName("MainContainer")
        
        # IKONA TŁA
        self.bg_king = QLabel("♚", self.container)
        self.bg_king.setObjectName("BackgroundKing")
        self.bg_king.setFont(QFont("Segoe UI Symbol", 120)) 
        self.bg_king.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bg_king.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        # Layouty
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.container)

        self.layout_inside = QVBoxLayout(self.container)
        self.layout_inside.setContentsMargins(15, 10, 15, 15)

        # 1. PASEK GÓRNY
        self.top_bar = QHBoxLayout()
        
        self.lbl_white = QLabel("⚪ 50%")
        self.lbl_white.setObjectName("ScoreWhite")
        self.lbl_white.setFont(QFont("Segoe UI", 10))
        self.top_bar.addWidget(self.lbl_white)
        
        self.top_bar.addSpacing(15)

        self.lbl_black = QLabel("⚫ 50%")
        self.lbl_black.setObjectName("ScoreBlack")
        self.lbl_black.setFont(QFont("Segoe UI", 10))
        self.top_bar.addWidget(self.lbl_black)

        self.top_bar.addStretch()

        self.btn_close = QPushButton("✕")
        self.btn_close.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_close.clicked.connect(self.close_app)
        self.top_bar.addWidget(self.btn_close)

        self.layout_inside.addLayout(self.top_bar)

        # 2. TREŚĆ GŁÓWNA
        self.content_layout = QHBoxLayout()

        self.label = QLabel("System gotowy.\nCzekam na partię...")
        self.label.setFont(QFont("Segoe UI", 13))
        self.label.setWordWrap(True)
        # POPRAWKA: Usunięto błędny text-shadow
        self.label.setStyleSheet("color: #FFFFFF; background-color: transparent;")
        self.label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.content_layout.addWidget(self.label, stretch=1)

        # IKONA GŁOŚNIKA JAKO SYMBOL SYSTEMOWY
        self.speaker_icon = QLabel("\uE767")
        self.speaker_icon.setFont(QFont("Segoe MDL2 Assets", 24))
        self.speaker_icon.setStyleSheet("color: #555555;") 
        self.speaker_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.content_layout.addWidget(self.speaker_icon)

        self.layout_inside.addLayout(self.content_layout)

        self.resize(420, 140)
        self.move(50, 30)
        self.oldPos = None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'bg_king') and hasattr(self, 'container'):
             self.bg_king.resize(self.container.size())

    # --- FUNKCJE LOGICZNE ---
    
    def set_speaking_state(self, is_speaking):
        if is_speaking:
            # Bot mówi: ZIELONY
            self.speaker_icon.setStyleSheet("color: #00FF7F;") 
        else:
            # Bot milczy: SZARY
            self.speaker_icon.setStyleSheet("color: #555555;")

    def update_comment(self, text):
        self.label.setText(text)

    def update_scores(self, w_score, b_score):
        self.lbl_white.setText(f"⚪ {w_score}")
        self.lbl_black.setText(f"⚫ {b_score}")

    def close_app(self):
        self.close_signal.emit()
        self.close()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.oldPos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.oldPos:
            delta = QPoint(event.globalPosition().toPoint() - self.oldPos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.oldPos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.oldPos = None

if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = ChessOverlay()
    overlay.show()
    sys.exit(app.exec())