# engine/state.py
from __future__ import annotations

from pathlib import Path
from typing import Optional

from engine.wordbomb_api import fetch_wordbomb


class AppState:
    def _norm(self, s: str) -> str:
        return (
            s.replace("-", "-")
            .replace("–", "-")
            .replace("—", "-")
            .replace("−", "-")
            .replace("’", "'")
            .replace("‘", "'")
            .replace("`", "'")
        )

    def __init__(self):
        self.mode = "standard"

        # toggles
        self.long = False
        self.variety = False
        self.chain = False
        self.suco = False

        # word sets
        self.dict_words = set()
        self.certain_words = set()
        self.nah_words = set()
        self.archived_words = set()

        # API cache
        self._api_cache: dict[str, set[str]] = {}

        # file paths
        base_path = Path(__file__).parent.parent / "data"
        self.data_dir = base_path
        self.dict_file = base_path / "dictionary.txt"
        self.certain_file = base_path / "certain.txt"
        self.nah_file = base_path / "nah.txt"

        self._load_data()

    def _load_data(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # dictionary
        if self.dict_file.exists():
            with open(self.dict_file, "r", encoding="utf-8") as f:
                for line in f:
                    w = self._norm(line.strip()).upper()
                    if w:
                        self.dict_words.add(w)

        # certain
        if self.certain_file.exists():
            with open(self.certain_file, "r", encoding="utf-8") as f:
                for line in f:
                    w = self._norm(line.strip()).upper()
                    if w:
                        self.certain_words.add(w)

        # nah
        if self.nah_file.exists():
            with open(self.nah_file, "r", encoding="utf-8") as f:
                for line in f:
                    w = self._norm(line.strip()).upper()
                    if w:
                        self.nah_words.add(w)
        else:
            self.nah_file.write_text("", encoding="utf-8")

        # Auto-sort certain.txt on startup
        self._autosort_file(self.certain_file)

    def _autosort_file(self, path: Path) -> None:
        try:
            if not path.exists():
                return
            words = [
                self._norm(line.strip()).upper()
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            words = sorted(set(words))
            path.write_text("\n".join(words) + ("\n" if words else ""), encoding="utf-8")
        except Exception as e:
            print(f"Warning: Could not auto-sort {path}: {e}")

    # ----------------------------
    # Searching (dict + certain + API)
    # ----------------------------

    def get_certain_words(self, suffix: str, letter: str):
        suffix = self._norm(suffix).upper() if suffix else ""
        letter = self._norm(letter).lower() if letter else ""

        out = []
        for word in self.certain_words:
            if word in self.archived_words or word in self.nah_words:
                continue
            if suffix and suffix not in word:
                continue
            if letter and letter not in word.lower():
                continue
            out.append({"word": word, "source": "certain", "color_flags": []})
        return out

    def get_dict_words(self, suffix: str, letter: str):
        suffix = self._norm(suffix).upper() if suffix else ""
        letter = self._norm(letter).lower() if letter else ""

        out = []
        for word in self.dict_words:
            if word in self.archived_words or word in self.nah_words:
                continue
            if suffix and suffix not in word:
                continue
            if letter and letter not in word.lower():
                continue
            out.append({"word": word, "source": "dict", "color_flags": []})
        return out

    def get_api_words(self, suffix: str, letter: str):
        """
        Pull from WordBomb API and filter like the others.
        """
        suffix = self._norm(suffix).upper() if suffix else ""
        letter = self._norm(letter).lower() if letter else ""

        if not suffix:
            return []

        if suffix not in self._api_cache:
            try:
                api_words = {self._norm(w).upper() for w in fetch_wordbomb(suffix)}
            except Exception as e:
                print(f"[API] fetch_wordbomb failed for suffix={suffix!r}: {e}")
                api_words = set()

            # Auto-save API words into certain.txt
            new_certain = False
            for w in api_words:
                if w not in self.certain_words and w not in self.nah_words:
                    self.certain_words.add(w)
                    new_certain = True

            if new_certain:
                self._rewrite_file(self.certain_file, self.certain_words, autosort=True)

            self._api_cache[suffix] = api_words

        out = []
        for word in self._api_cache[suffix]:
            if word in self.archived_words or word in self.nah_words:
                continue
            if letter and letter not in word.lower():
                continue
            out.append({"word": word, "source": "api", "color_flags": []})
        return out

    def finalize(self, words):
        """
        Remove duplicates, filter archived/nah, and sort with your punctuation priorities.
        """
        seen = set()
        final_results = []
        for wd in words:
            w = wd["word"]
            if w in seen:
                continue
            if w in self.archived_words or w in self.nah_words:
                continue
            seen.add(w)
            final_results.append(wd)

        def _punct_rank(w: str, chain_on: bool) -> int:
            """
            Chain OFF (normal):
              0 none, 1 hyphen, 2 apostrophe, 3 both
            Chain ON:
              0 both, 1 apostrophe, 2 hyphen, 3 none
            """
            has_hy = "-" in w
            has_ap = "'" in w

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

        if self.long:
            final_results.sort(
                key=lambda x: (_punct_rank(x["word"], self.chain), -len(x["word"]), x["word"])
            )
        else:
            final_results.sort(
                key=lambda x: (_punct_rank(x["word"], self.chain), x["word"])
            )

        return final_results

    # ----------------------------
    # Click actions
    # ----------------------------

    def move_word_to_certain(self, word: str) -> bool:
        w = word.strip().upper()
        if not w:
            return False

        changed = False

        if w in self.nah_words:
            self.nah_words.remove(w)
            self._rewrite_file(self.nah_file, self.nah_words)
            changed = True

        if w not in self.certain_words:
            self.certain_words.add(w)
            self._rewrite_file(self.certain_file, self.certain_words, autosort=True)
            changed = True

        return changed

    def move_word_to_nah(self, word: str, source: Optional[str] = None) -> bool:
        w = word.strip().upper()
        if not w:
            return False

        changed = False

        if w in self.certain_words:
            self.certain_words.remove(w)
            self._rewrite_file(self.certain_file, self.certain_words, autosort=True)
            changed = True

        if w not in self.nah_words:
            self.nah_words.add(w)
            self._rewrite_file(self.nah_file, self.nah_words, autosort=True)
            changed = True

        self.archived_words.add(w)
        return changed

    def _rewrite_file(self, path: Path, words: set[str], autosort: bool = False) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = sorted(words) if autosort else list(words)
        path.write_text("\n".join(data) + ("\n" if data else ""), encoding="utf-8")
