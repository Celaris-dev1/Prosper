import re
from typing import List, Tuple

class ProfanityFilter:
    """
    Filters profanity from text using a configurable list of bad words.
    Replaces each occurrence with asterisks of the same length.
    """

    def __init__(self, bad_words: List[str] = None):
        """
        Initialize the filter with a list of bad words.
        If no list is provided, a small default list is used.
        """
        self.bad_words = bad_words or [
            "badword1",
            "badword2",
            "badword3",
            "profanity",
            "curse"
        ]
        # Build a regex pattern that matches whole words, case-insensitive.
        escaped = [re.escape(word) for word in self.bad_words]
        self.pattern = re.compile(r'\b(' + '|'.join(escaped) + r')\b', re.IGNORECASE)

    def filter(self, text: str) -> Tuple[str, bool]:
        """
        Filter the given text.
        Returns a tuple (filtered_text, contains_profanity).
        """
        if not text:
            return text, False
        contains = bool(self.pattern.search(text))
        filtered = self.pattern.sub(lambda m: '*' * len(m.group(0)), text)
        return filtered, contains