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
        self.setStyleSheet("""
            QWidget#MainContainer {
                background-color: rgba(15, 15, 20, 230); 
                border: 1px solid rgba(255, 255, 255, 30);
                border-radius: 12px;
            }
            QLabel { color: #E0E0E0; border: none; background: transparent; }
            
            /* Styl wyników */
            QLabel#ScoreWhite { color: #FFFFFF; font-weight: bold; }
            QLabel#ScoreBlack { color: #AAAAAA; font-weight: bold; }
            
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
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.container)

        self.layout_inside = QVBoxLayout(self.container)

        # 1. PASEK GÓRNY (Głośnik | Wyniki | X)
        self.top_bar = QHBoxLayout()
        self.top_bar.setContentsMargins(5, 0, 5, 0)

        # A. Głośnik
        self.speaker_icon = QLabel("🔊")
        self.speaker_icon.setFont(QFont("Segoe UI Emoji", 12))
        self.speaker_icon.setStyleSheet("color: #444;") 
        self.top_bar.addWidget(self.speaker_icon)
        
        self.top_bar.addStretch() # Odstęp

        # B. Wyniki (Nowość!)
        # Białe
        self.lbl_white = QLabel("⚪ 50%")
        self.lbl_white.setObjectName("ScoreWhite")
        self.lbl_white.setFont(QFont("Segoe UI", 10))
        self.top_bar.addWidget(self.lbl_white)
        
        self.top_bar.addSpacing(15) # Odstęp między wynikami

        # Czarne
        self.lbl_black = QLabel("⚫ 50%")
        self.lbl_black.setObjectName("ScoreBlack")
        self.lbl_black.setFont(QFont("Segoe UI", 10))
        self.top_bar.addWidget(self.lbl_black)

        self.top_bar.addStretch() # Odstęp

        # C. Zamknij
        self.btn_close = QPushButton("✕")
        self.btn_close.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_close.clicked.connect(self.close_app)
        self.top_bar.addWidget(self.btn_close)

        self.layout_inside.addLayout(self.top_bar)

        # 2. TREŚĆ AI (Z nową ikoną)
        # Używamy ♞ (Skoczek) jako symbolu AI/Strategii
        self.label = QLabel("♞ System gotowy.\nCzekam na partię...")
        self.label.setFont(QFont("Segoe UI", 13))
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout_inside.addWidget(self.label)

        self.resize(420, 140)
        self.move(100, 100)
        self.oldPos = None

    # --- FUNKCJE AKTUALIZACJI ---
    def set_speaking_state(self, is_speaking):
        if is_speaking:
            self.speaker_icon.setStyleSheet("color: #00FF7F;") 
        else:
            self.speaker_icon.setStyleSheet("color: #444;")

    def update_comment(self, text):
        # Tutaj zmieniamy ikonę w tekście
        self.label.setText(f"♞ {text}")

    def update_scores(self, w_score, b_score):
        """Aktualizuje pasek wyników"""
        self.lbl_white.setText(f"⚪ {w_score}")
        self.lbl_black.setText(f"⚫ {b_score}")

    def close_app(self):
        self.close_signal.emit()
        self.close()

    # --- PRZESUWANIE OKNA ---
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