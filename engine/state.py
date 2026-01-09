# engine/state.py
import os
from pathlib import Path

class AppState:
    MAX_SUFFIX_LEN = 6

    def __init__(self):
        self.mode = "standard"

        # toggles
        self.long = False
        self.variety = False
        self.chain = False
        self.suco = False

        # word sets (loaded from files)
        self.dict_words = set()
        self.certain_words = set()
        self.need_words = set()
        self.backup_words = set()  # Will be replaced with dict_words
        self.constellation_words = set()
        self.archived_words = set()

        # suffix indexes (built during loading)
        self.dict_suffix_index = {}
        self.certain_suffix_index = {}
        
        # Load data files
        self._load_data()

    def _load_data(self):
        """Load word data from files"""
        base_path = Path(__file__).parent.parent / "data"
        
        # Load dictionary (replaces backup.txt)
        dict_file = base_path / "dictionary.txt"
        if dict_file.exists():
            with open(dict_file, 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip().upper()
                    if word:
                        self.dict_words.add(word)
                        self.backup_words.add(word)  # Use dict as backup
        
        # Load certain words
        certain_file = base_path / "certain.txt"
        if certain_file.exists():
            with open(certain_file, 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip().upper()
                    if word:
                        self.certain_words.add(word)
        
        # Build suffix indexes for faster searching
        self._build_suffix_indexes()

    def _build_suffix_indexes(self):
        for word in self.dict_words:
            for i in range(1, min(len(word), self.MAX_SUFFIX_LEN)+1):
                suffix = word[-i:]
                self.dict_suffix_index.setdefault(suffix, []).append(word)

        for word in self.certain_words:
            for i in range(1, min(len(word), self.MAX_SUFFIX_LEN)+1):
                suffix = word[-i:]
                self.certain_suffix_index.setdefault(suffix, []).append(word)


    def get_certain_words(self, suffix, letter):
        """Get words from certain list that match criteria, scanning all words."""
        results = []
        suffix = suffix.upper() if suffix else ""
        letter = letter.lower() if letter else ""

        # scan the full certain_words set, not just suffix index
        for word in self.certain_words:
            if word in self.archived_words:
                continue
            if suffix and suffix not in word:
                continue
            if letter and letter not in word.lower():
                continue
            results.append({"word": word, "source": "certain", "color_flags": []})

        return results



    def get_api_words(self, suffix, letter):
        """Get words from API (placeholder for now)"""
        # TODO: Implement API integration
        return []

    def get_dict_words(self, suffix, letter):
        """Scan all dictionary words, no suffix length limit"""
        suffix = suffix.upper() if suffix else ""
        letter = letter.lower() if letter else ""
        
        results = []
        for word in self.dict_words:
            if word in self.archived_words:
                continue
            if suffix and suffix not in word:
                continue
            if letter and letter not in word.lower():
                continue
            results.append({"word": word, "source": "dict", "color_flags": []})
        
        return results

    def get_backup_words(self, suffix, letter):
        """Get backup words - now using dictionary instead of backup.txt"""
        # This method now returns empty since we're using dict_words as primary
        return []

    def finalize(self, words):
        """Remove duplicates, filter archived, and sort results"""
        seen = set()
        final_results = []
        
        for word_data in words:
            word = word_data["word"]
            if word not in seen and word not in self.archived_words:
                seen.add(word)
                # Add color based on source
                if word_data["source"] == "certain":
                    word_data["color"] = "#00ff00"  # Green for certain
                elif word_data["source"] == "dict":
                    word_data["color"] = "#ffffff"  # White for dictionary
                else:
                    word_data["color"] = "#ffff00"  # Yellow for others
                final_results.append(word_data)
        
        # Sort by word length (longer words first if long mode is on)
        if self.long:
            final_results.sort(key=lambda x: len(x["word"]), reverse=True)
        else:
            final_results.sort(key=lambda x: x["word"])
        
        return final_results