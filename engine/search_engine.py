# engine/search_engine.py

class SearchEngine:
    def __init__(self, state):
        self.state = state  # holds dicts, modes, toggles, archives

    def search(self, suffix, letter, include_api: bool = True):
        """
        Returns list[ {word, source, color_flags} ] filtered properly.
        include_api=False makes it instant (local only).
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

        # local first
        results.extend(self.state.get_certain_words(suffix, letter))
        results.extend(self.state.get_dict_words(suffix, letter))

        # backup if you have it (safe if returns [])
        if hasattr(self.state, "get_backup_words"):
            results.extend(self.state.get_backup_words(suffix, letter))

        # API last (slow)
        if include_api:
            results.extend(self.state.get_api_words(suffix, letter))

        return self.state.finalize(results)
