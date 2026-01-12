from PyQt6.QtWidgets import QGraphicsTextItem
from PyQt6.QtGui import QCursor, QColor, QFont
from PyQt6.QtCore import Qt


class WordItem(QGraphicsTextItem):
    def __init__(self, word: str, color: str, source: str, on_left_click, on_right_click):
        super().__init__(word)
        self.word = word
        self.source = source
        self.on_left_click = on_left_click
        self.on_right_click = on_right_click

        font = QFont("Segoe UI", 16)
        font.setBold(True)
        self.setFont(font)

        self.setDefaultTextColor(QColor(color))
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton | Qt.MouseButton.RightButton)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.on_right_click(self.word, self.source)
            event.accept()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self.on_left_click(self.word, self.source)
            event.accept()
            return

        super().mousePressEvent(event)
