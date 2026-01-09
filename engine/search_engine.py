# engine/search_engine.py

from datetime import datetime

class SearchEngine:
    def __init__(self, state):
        self.state = state  # holds dicts, modes, toggles, archives

    def search(self, suffix, letter):
        """
        Returns list[ {word, source, color_flags} ] filtered properly.
        No MAX_SUFFIX_LEN limit.
        """
        suffix = suffix.upper() if suffix else ""
        letter = letter.lower() if letter else ""

        mode = self.state.mode

        # pointer mode: letter as suffix if no suffix
        if mode == "pointer" and letter and not suffix:
            suffix = letter.upper()
        elif not suffix and not letter:
            return []

        results = []

        # Get words from all sources; filtering done inside state methods
        results.extend(self.state.get_certain_words(suffix, letter))
        results.extend(self.state.get_api_words(suffix, letter))
        results.extend(self.state.get_dict_words(suffix, letter))
        results.extend(self.state.get_backup_words(suffix, letter))

        # Remove duplicates, archived, add colors, and sort
        results = self.state.finalize(results)

        return results
