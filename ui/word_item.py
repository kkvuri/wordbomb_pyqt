from PyQt6.QtWidgets import QGraphicsTextItem
from PyQt6.QtGui import QCursor, QColor, QFont
from PyQt6.QtCore import Qt

class WordItem(QGraphicsTextItem):
    def __init__(self, word, color, on_click):
        super().__init__(word)
        self.word = word
        self.on_click = on_click

        font = QFont("Segoe UI", 16)
        font.setBold(True)
        self.setFont(font)

        self.setDefaultTextColor(QColor(color))
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def mousePressEvent(self, event):
        self.on_click(self.word)
