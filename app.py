import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from engine.search_engine import SearchEngine
from engine.state import AppState

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Initialize state and engine
    state = AppState()
    # load your dict, text files, API keys here EXACTLY as before
    engine = SearchEngine(state)
    
    # Create and setup window
    win = MainWindow()
    win.set_engine(engine)
    
    win.show()
    sys.exit(app.exec())
