import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from engine.search_engine import SearchEngine
from engine.state import AppState

if __name__ == "__main__":
    app = QApplication(sys.argv)

    state = AppState()
    engine = SearchEngine(state)

    win = MainWindow()
    win.set_engine(engine)

    win.show()
    sys.exit(app.exec())
