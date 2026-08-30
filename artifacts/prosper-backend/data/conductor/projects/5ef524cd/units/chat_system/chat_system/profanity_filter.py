"""
Profanity filter using a configurable list of blocked words.
Replaces blocked words with asterisks of equal length.
"""
import re
from typing import List

class ProfanityFilter:
    def __init__(self, blocked_words: List[str] = None):
        self.blocked_words = blocked_words or ["badword1", "badword2", "badword3"]
        # Build regex pattern with word boundaries
        pattern = r'\b(' + '|'.join(re.escape(w) for w in self.blocked_words) + r')\b'
        self._regex = re.compile(pattern, re.IGNORECASE)

    def sanitize(self, text: str) -> str:
        """Replace blocked words with asterisks."""
        def replace(match):
            word = match.group(0)
            return '*' * len(word)
        return self._regex.sub(replace, text)

# Usage example:
# filter = ProfanityFilter(["badword1"])
# clean = filter.sanitize("This is a badword1 test")