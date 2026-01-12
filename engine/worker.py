from PyQt6.QtCore import QThread, pyqtSignal


class SearchWorker(QThread):
    # (request_id, results_with_letter, results_suffix_only)
    partial = pyqtSignal(int, list, list)
    finished = pyqtSignal(int, list, list)

    def __init__(self, engine, suffix, letter, request_id: int):
        super().__init__()
        self.engine = engine
        self.suffix = suffix
        self.letter = letter
        self.request_id = request_id

    def run(self):
        # Phase 1: local-only (FAST)
        if self.isInterruptionRequested():
            return

        local_with_letter = self.engine.search(self.suffix, self.letter, include_api=False)
        if self.isInterruptionRequested():
            return

        local_suffix_only = self.engine.search(self.suffix, "", include_api=False)
        if self.isInterruptionRequested():
            return

        self.partial.emit(self.request_id, local_with_letter, local_suffix_only)

        # Phase 2: include API (SLOW)
        if self.isInterruptionRequested():
            return

        final_with_letter = self.engine.search(self.suffix, self.letter, include_api=True)
        if self.isInterruptionRequested():
            return

        final_suffix_only = self.engine.search(self.suffix, "", include_api=True)
        if self.isInterruptionRequested():
            return

        self.finished.emit(self.request_id, final_with_letter, final_suffix_only)
