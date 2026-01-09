from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QGraphicsView, QGraphicsScene
)
from PyQt6.QtCore import Qt, pyqtSignal
from engine.worker import SearchWorker
from ui.word_item import WordItem
from PyQt6.QtGui import QKeyEvent  # make sure this import exists at the top
from PyQt6.QtWidgets import QLineEdit
from PyQt6.QtGui import QKeyEvent

class SingleLetterLineEdit(QLineEdit):
    """QLineEdit that keeps only the last letter typed."""
    def keyPressEvent(self, event: QKeyEvent):
        text = event.text()
        if text.isalpha():  # only letters
            self.setText(text.lower())  # replace old text
        super().keyPressEvent(event)  # allow Enter, Backspace, etc.

class MainWindow(QWidget):
    enterPressed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WordBomb Helper")
        self.resize(1200, 800)
        self.setStyleSheet("background:#000;")

        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        # ===== TOP BAR =====
        title = QLabel("WordBomb Helper")
        title.setStyleSheet("color:white;font-size:22px;font-weight:bold;")
        root.addWidget(title)

        # ===== BOARD =====
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setStyleSheet("background:#000;border:none;")
        root.addWidget(self.view, stretch=1)



        # ===== CARD =====
        card = QWidget()
        card.setStyleSheet("""
            background:#1a1a1a;
            border:2px solid #9c27b0;
        """)
        card_layout = QVBoxLayout(card)

        # suffix
        self.suffix = QLineEdit()
        self.suffix.setPlaceholderText("SUFFIX")
        self.suffix.setStyleSheet("""
            background:#2d2d2d;
            color:white;
            font-size:26px;
            padding:6px;
        """)
        self.suffix.returnPressed.connect(self.enterPressed.emit)

        self.letter = SingleLetterLineEdit()
        self.letter.setMaxLength(1)
        self.letter.setPlaceholderText("LETTER")
        self.letter.setStyleSheet("""
            background:#2d2d2d;
            color:white;
            font-size:16px;
            padding:4px;
        """)
        self.letter.returnPressed.connect(self.enterPressed.emit)  # now works like suffix box



        row = QHBoxLayout()
        row.addWidget(self.suffix)
        row.addWidget(self.letter)

        card_layout.addLayout(row)

        # mode + toggles
        mode_row = QHBoxLayout()

        self.mode = QComboBox()
        self.mode.addItems(["standard", "pointer"])
        self.mode.setStyleSheet("background:#111827;color:white;")



        def toggle_btn(text):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setStyleSheet("""
                QPushButton {
                    background:#111827;color:white;padding:6px;
                }
                QPushButton:checked {
                    background:#2563eb;
                }
            """)
            return b

        self.long_btn = toggle_btn("Long")
        self.variety_btn = toggle_btn("Variety")
        self.chain_btn = toggle_btn("Chain")
        self.suco_btn = toggle_btn("Suco")

        mode_row.addWidget(self.mode)
        mode_row.addWidget(self.long_btn)
        mode_row.addWidget(self.variety_btn)
        mode_row.addWidget(self.chain_btn)
        mode_row.addWidget(self.suco_btn)

        card_layout.addLayout(mode_row)

        root.addWidget(card)

        # ===== STATUS =====
        self.status = QLabel("Ready.")
        self.status.setStyleSheet("color:#b3b3b3;font-size:10px;")
        root.addWidget(self.status)

        self.suffix.setFocus()

        # ===== TAB FOCUS SETTINGS =====
        # Only suffix and letter boxes are focusable
        self.suffix.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.letter.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self.mode.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.long_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.variety_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.chain_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.suco_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.status.setFocusPolicy(Qt.FocusPolicy.NoFocus)


    def set_engine(self, engine):
        self.engine = engine
        self.worker = None
        self.enterPressed.connect(self.run_search)

    def run_search(self):
        suffix = self.suffix.text().strip().upper()
        letter = self.letter.text().strip().lower()

        if self.worker and self.worker.isRunning():
            self.worker.finished.disconnect()
            self.worker.terminate()
            self.worker.wait()


        self.status.setText("Searching…")

        self.worker = SearchWorker(self.engine, suffix, letter)
        self.worker.finished.connect(self.render_results)
        self.worker.start()

    def render_results(self, results):
        self.scene.clear()

        if not results:
            self.status.setText("No results")
            return

        letter = self.letter.text().strip().lower()
        suffix = self.suffix.text().strip().upper()

        # ===== LAYOUT CONSTANTS =====
        LEFT_MARGIN = 80
        TOP_MARGIN = 40
        BASE_SCALE = 1.6
        ROW_GAP = 70

        y = TOP_MARGIN

        def place_row(words, color, scale, y):
            if not words:
                return y

            x = LEFT_MARGIN
            max_height = 0

            for w in words:
                item = WordItem(w, color, self.word_clicked)
                item.setScale(scale)
                self.scene.addItem(item)
                item.setPos(x, y)

                rect = item.boundingRect()
                width = rect.width() * scale
                height = rect.height() * scale

                x += width + 40
                max_height = max(max_height, height)

            return y + max_height + 10

        # ===== HERO ROW (RED – SUFFIX PRIORITY) =====
        words_no_letter = [r["word"] for r in self.engine.search(suffix, "")]

        if self.long_btn.isChecked():
            hero = sorted(words_no_letter, key=len)[:3]
        else:
            hero = sorted(words_no_letter, key=len, reverse=True)[:3]
            




        # --- render the red row ---
        max_len = max(len(w) for w in hero) if hero else 0
        if max_len >= 35:
            scale = 0.75 * BASE_SCALE
        elif max_len >= 25:
            scale = 0.9 * BASE_SCALE
        else:
            scale = 1.15 * BASE_SCALE

        y = place_row(hero, "#ff2b2b", scale, y)
        y += ROW_GAP



        # ===== POWER ROW (ORANGE – STRONG PICKS) =====
        all_words = self.engine.state.dict_words | self.engine.state.certain_words
        longest_word = max(all_words, key=len, default=None)
        power = sorted(
            [w for w in words_no_letter if w != longest_word and 8 <= len(w) <= 15],
            key=len,
            reverse=True
        )[:3]


        y = place_row(power, "#ff9f1c", 0.95 * BASE_SCALE, y)
        y += ROW_GAP


        # ===== SAFE ROW (BLUE – RELIABLE) =====
        safe = sorted(
            [w for w in words_no_letter if len(w) >= 6],
            key=len
        )[:3]
        y = place_row(safe, "#6ecbff", 1.3 * BASE_SCALE, y)
        y += ROW_GAP

        # ===== LETTER STRATEGY (PURPLE – CLEAN ROW) =====
        if letter:
            # Filter ONLY for purple row
            purple_words = [r["word"] for r in results if letter in r["word"].lower()]

            # Picks based on length rules
            picks = [
                min([w for w in purple_words if len(w) >= 6], key=len, default=None),
                max([w for w in purple_words if 10 <= len(w) <= 15], key=len, default=None),
                max(purple_words, key=len, default=None),
            ]

            x = LEFT_MARGIN
            max_height = 0

            for w in picks:
                if not w:
                    continue

                item = WordItem(w, "#b983ff", self.word_clicked)
                item.setScale(1.0 * BASE_SCALE)
                self.scene.addItem(item)
                item.setPos(x, y)

                rect = item.boundingRect()
                width = rect.width() * item.scale()
                height = rect.height() * item.scale()

                x += width + 60
                max_height = max(max_height, height)

            y += max_height + ROW_GAP




        # ===== AUTO-CENTER VIEW =====
        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)




    def word_clicked(self, word):
        if self.mode.currentText() == "pointer":
            self.suffix.setText(word[-1])
            self.run_search()
        else:
            self.engine.state.archived_words.add(word)
            self.run_search()
