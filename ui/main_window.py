from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QGraphicsView, QGraphicsScene
)
from PyQt6.QtCore import Qt, pyqtSignal
from engine.worker import SearchWorker
from ui.word_item import WordItem
from PyQt6.QtGui import QKeyEvent


class SingleLetterLineEdit(QLineEdit):
    """QLineEdit that keeps only the last letter typed."""
    def keyPressEvent(self, event: QKeyEvent):
        text = event.text()
        if text.isalpha():
            self.setText(text.lower())
        super().keyPressEvent(event)


class ClearOnCtrlALineEdit(QLineEdit):
    """Ctrl+A immediately clears the field."""
    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_A and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.clear()
            event.accept()
            return
        super().keyPressEvent(event)


class MainWindow(QWidget):
    enterPressed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WordBomb Helper")
        self.resize(1200, 800)
        self.setStyleSheet("background:#000;")

        self.worker = None
        self._search_id = 0

        # lock layout between local -> api update
        self._locked_req_id = 0
        self._locked_rows = None

        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        title = QLabel("WordBomb Helper")
        title.setStyleSheet("color:white;font-size:22px;font-weight:bold;")
        root.addWidget(title)

        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setStyleSheet("background:#000;border:none;")
        root.addWidget(self.view, stretch=1)

        card = QWidget()
        card.setStyleSheet("""
            background:#1a1a1a;
            border:2px solid #9c27b0;
        """)
        card_layout = QVBoxLayout(card)

        self.suffix = ClearOnCtrlALineEdit()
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
        self.letter.returnPressed.connect(self.enterPressed.emit)

        row = QHBoxLayout()
        row.addWidget(self.suffix)
        row.addWidget(self.letter)
        card_layout.addLayout(row)

        mode_row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItems(["standard", "pointer"])
        self.mode.setStyleSheet("background:#111827;color:white;")

        def toggle_btn(text):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setStyleSheet("""
                QPushButton { background:#111827;color:white;padding:6px; }
                QPushButton:checked { background:#2563eb; }
            """)
            return b

        self.long_btn = toggle_btn("Long")
        self.variety_btn = toggle_btn("Variety")
        self.chain_btn = toggle_btn("Chain")
        self.suco_btn = toggle_btn("Suco🔧")

        mode_row.addWidget(self.mode)
        mode_row.addWidget(self.long_btn)
        mode_row.addWidget(self.variety_btn)
        mode_row.addWidget(self.chain_btn)
        mode_row.addWidget(self.suco_btn)

        card_layout.addLayout(mode_row)
        root.addWidget(card)

        self.status = QLabel("Ready.")
        self.status.setStyleSheet("color:#b3b3b3;font-size:10px;")
        root.addWidget(self.status)

        self.suffix.setFocus()

        # Focus rules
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

        # sync toggles into engine state
        self.engine.state.mode = self.mode.currentText()
        self.engine.state.long = self.long_btn.isChecked()
        self.engine.state.variety = self.variety_btn.isChecked()
        self.engine.state.chain = self.chain_btn.isChecked()
        self.engine.state.suco = self.suco_btn.isChecked()

        self._search_id += 1
        req_id = self._search_id

        if self.worker and self.worker.isRunning():
            try:
                self.worker.requestInterruption()
            except Exception:
                pass
            self.worker.wait()

        self.status.setText("Searching (local)…")

        if not suffix and not letter:
            self.status.setText("Ready.")
            return

        self.worker = SearchWorker(self.engine, suffix, letter, req_id)
        self.worker.partial.connect(self.render_results_partial)
        self.worker.finished.connect(self.render_results_final)
        self.worker.start()

    def render_results_partial(self, req_id: int, results_with_letter: list, results_suffix_only: list):
        if req_id != self._search_id:
            return

        letter = self.letter.text().strip().lower()
        rows = self._select_rows(results_suffix_only, letter)

        self._locked_req_id = req_id
        self._locked_rows = rows

        self.status.setText("Loaded local results…")
        self._render_rows(rows)

    def render_results_final(self, req_id: int, results_with_letter: list, results_suffix_only: list):
        if req_id != self._search_id:
            return

        letter = self.letter.text().strip().lower()

        if self._locked_rows is not None and self._locked_req_id == req_id:
            rows = self._fill_locked(self._locked_rows, results_suffix_only, letter)
        else:
            rows = self._select_rows(results_suffix_only, letter)

        self.status.setText("Updated with API (no reshuffle).")
        self._render_rows(rows)

    def _select_rows(self, words_no_letter: list, letter: str):
        variety_on = self.variety_btn.isChecked()
        chain_on = self.chain_btn.isChecked()
        suco_on = self.suco_btn.isChecked()

        def punct_group(word: str) -> int:
            """
            Chain OFF:
              0 none, 1 hyphen, 2 apostrophe, 3 both
            Chain ON:
              0 both, 1 apostrophe, 2 hyphen, 3 none
            """
            has_hy = "-" in word
            has_ap = "'" in word

            if chain_on:
                if has_hy and has_ap:
                    return 0
                if has_ap:
                    return 1
                if has_hy:
                    return 2
                return 3
            else:
                if not has_hy and not has_ap:
                    return 0
                if has_hy and not has_ap:
                    return 1
                if has_ap and not has_hy:
                    return 2
                return 3

        def variety_score(word: str) -> int:
            letters = [c for c in word.lower() if c.isalpha()]
            return len(set(letters))

        def sort_red(words):
            def band(wlen: int) -> int:
                if wlen >= 20:
                    return 0
                if wlen >= 15:
                    return 1
                return 2

            def key(r):
                w = r["word"]
                L = len(w)
                pg = punct_group(w)

                if self.long_btn.isChecked():
                    if not variety_on:
                        return (pg, L, w)
                    v = variety_score(w)
                    return (pg, -v, L, w)

                b = band(L)
                if not variety_on:
                    return (pg, b, -L, w)
                v = variety_score(w)
                return (pg, b, -v, -L, w)

            return sorted(words, key=key)

        def sort_orange(words):
            def key(r):
                w = r["word"]
                L = len(w)
                pg = punct_group(w)

                if not variety_on:
                    return (pg, -L, w)

                v = variety_score(w)
                return (pg, -v, -L, w)

            return sorted(words, key=key)

        def sort_blue(words):
            def key(r):
                w = r["word"]
                L = len(w)
                pg = punct_group(w)

                if not variety_on:
                    return (pg, L, w)

                v = variety_score(w)
                return (pg, L, -v, w)

            return sorted(words, key=key)

        # Helper: pick N unique items from candidates
        def pick_unique(cands, used_words: set[str], n: int, key=None):
            out = []
            for r in sorted(cands, key=key) if key else cands:
                w = r["word"]
                if w in used_words:
                    continue
                used_words.add(w)
                out.append(r)
                if len(out) >= n:
                    break
            return out

        # =========================
        # SUCO MODE
        # =========================
        if suco_on:
            used = set()

            # default suco: 6+ for everything
            # exception: if Long ON, red can go down to 2+
            min_all = 6
            min_red = 2 if self.long_btn.isChecked() else 6

            small_key = lambda r: (
                punct_group(r["word"]),         # respects your new chain priorities
                len(r["word"]),
                r["word"]
            )

            # RED: 3 smallest (with red min len)
            red_pool = [r for r in words_no_letter if len(r["word"]) >= min_red]
            hero = pick_unique(red_pool, used, 3, key=small_key)

            # ORANGE: 3 smallest remaining (>=6)
            orange_pool = [r for r in words_no_letter if len(r["word"]) >= min_all]
            power = pick_unique(orange_pool, used, 3, key=small_key)

            # BLUE: 3 smallest remaining (>=6)
            blue_pool = [r for r in words_no_letter if len(r["word"]) >= min_all]
            safe = pick_unique(blue_pool, used, 3, key=small_key)

            # PURPLE: usual buckets, but smallest-first in suco
            purple = []
            if letter:
                purple_rows = [r for r in words_no_letter if letter in r["word"].lower()]

                blue_candidates = [r for r in purple_rows if len(r["word"]) >= 6]
                orange_candidates = [r for r in purple_rows if 10 <= len(r["word"]) <= 15]
                red_candidates = purple_rows

                # smallest-first (and respects punct priority)
                def purple_key(r):
                    return (punct_group(r["word"]), len(r["word"]), r["word"])

                pick_blue = min(blue_candidates, key=purple_key) if blue_candidates else None
                pick_orange = min(orange_candidates, key=purple_key) if orange_candidates else None
                pick_red = min(red_candidates, key=purple_key) if red_candidates else None

                for r in (pick_blue, pick_orange, pick_red):
                    if not r:
                        continue
                    w = r["word"]
                    if w in used:
                        continue
                    used.add(w)
                    purple.append(r)

            return {"hero": hero, "power": power, "safe": safe, "purple": purple}

        # =========================
        # NORMAL MODE (your old logic)
        # =========================

        hero_candidates = sort_red(words_no_letter)
        hero = hero_candidates[:3]

        all_words = self.engine.state.dict_words | self.engine.state.certain_words
        longest_word = max(all_words, key=len, default=None)
        power_candidates = sorted(
            [r for r in words_no_letter if r["word"] != longest_word and 8 <= len(r["word"]) <= 15],
            key=lambda r: len(r["word"]),
            reverse=True
        )
        power = power_candidates[:3]

        safe_candidates = [r for r in words_no_letter if len(r["word"]) >= 6]
        safe_sorted = sort_blue(safe_candidates)
        safe = safe_sorted[:3]

        purple = []
        if letter:
            purple_rows = [r for r in words_no_letter if letter in r["word"].lower()]
            blue_candidates = [r for r in purple_rows if len(r["word"]) >= 6]
            orange_candidates = [r for r in purple_rows if 10 <= len(r["word"]) <= 15]
            red_candidates = purple_rows

            pick_blue = sort_blue(blue_candidates)[0] if blue_candidates else None
            pick_orange = sort_orange(orange_candidates)[0] if orange_candidates else None
            pick_red = sort_red(red_candidates)[0] if red_candidates else None

            picks = [pick_blue, pick_orange, pick_red]
            seen = set()
            for r in picks:
                if not r:
                    continue
                w = r["word"]
                if w in seen:
                    continue
                seen.add(w)
                purple.append(r)

        return {"hero": hero, "power": power, "safe": safe, "purple": purple}

    def _fill_locked(self, locked_rows: dict, final_words_no_letter: list, letter: str):
        rows = {k: list(v) for k, v in locked_rows.items()}
        used = {r["word"] for k in rows for r in rows[k]}

        candidates = self._select_rows(final_words_no_letter, letter)

        def fill_row(row_name: str, max_slots: int = 3):
            cur = rows.get(row_name, [])
            if len(cur) >= max_slots:
                return
            for r in candidates.get(row_name, []):
                if len(cur) >= max_slots:
                    break
                w = r["word"]
                if w in used:
                    continue
                cur.append(r)
                used.add(w)
            rows[row_name] = cur

        fill_row("hero", 3)
        fill_row("power", 3)
        fill_row("safe", 3)
        fill_row("purple", 3)

        return rows

    def _render_rows(self, rows: dict):
        self.scene.clear()

        LEFT_MARGIN = 80
        TOP_MARGIN = 40
        BASE_SCALE = 1.6
        ROW_GAP = 70

        y = TOP_MARGIN

        def place_row(word_datas, color, scale, y):
            if not word_datas:
                return y
            x = LEFT_MARGIN
            max_height = 0

            for wd in word_datas:
                w = wd["word"]
                src = wd.get("source", "dict")
                item = WordItem(w, color, src, self.word_left_clicked, self.word_right_clicked)
                item.setScale(scale)
                self.scene.addItem(item)
                item.setPos(x, y)

                rect = item.boundingRect()
                width = rect.width() * scale
                height = rect.height() * scale

                x += width + 40
                max_height = max(max_height, height)

            return y + max_height + 10

        hero = rows.get("hero", [])
        max_len = max((len(r["word"]) for r in hero), default=0)
        if max_len >= 35:
            hero_scale = 0.75 * BASE_SCALE
        elif max_len >= 25:
            hero_scale = 0.9 * BASE_SCALE
        else:
            hero_scale = 1.15 * BASE_SCALE

        y = place_row(hero, "#ff2b2b", hero_scale, y)
        y += ROW_GAP
        y = place_row(rows.get("power", []), "#ff9f1c", 0.95 * BASE_SCALE, y)
        y += ROW_GAP
        y = place_row(rows.get("safe", []), "#6ecbff", 1.3 * BASE_SCALE, y)
        y += ROW_GAP
        y = place_row(rows.get("purple", []), "#b983ff", 1.0 * BASE_SCALE, y)
        y += ROW_GAP

        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

        shown = sum(len(v) for v in rows.values())
        self.status.setText(f"Showing {shown} placed words (locked).")

    def word_left_clicked(self, word, source):
        if self.mode.currentText() == "pointer":
            self.suffix.setText(word[-1])
            self.run_search()
            return

        w = word.strip().upper()
        self.engine.state.archived_words.add(w)
        self.status.setText(f"Archived {w}")
        self.run_search()

    def word_right_clicked(self, word, source):
        changed = self.engine.state.move_word_to_nah(word, source)
        if changed:
            self.status.setText(f"Moved {word} → nah.txt")
        self.run_search()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.engine.state.archived_words.clear()
            if hasattr(self.engine.state, "_api_cache"):
                self.engine.state._api_cache.clear()

            self.suffix.clear()
            self.letter.clear()
            self.scene.clear()

            self.status.setText("Reset: cache cleared.")
            self.suffix.setFocus()

            event.accept()
            return

        super().keyPressEvent(event)
