from PyQt6.QtCore import QThread, pyqtSignal

class SearchWorker(QThread):
    finished = pyqtSignal(list)

    def __init__(self, engine, suffix, letter):
        super().__init__()
        self.engine = engine
        self.suffix = suffix
        self.letter = letter

    def run(self):
        results = self.engine.search(self.suffix, self.letter)
        self.finished.emit(results)
