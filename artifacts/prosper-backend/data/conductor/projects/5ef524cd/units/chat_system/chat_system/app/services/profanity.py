# Simple profanity filter - replace with a more comprehensive list in production
BAD_WORDS = {"badword1", "badword2", "badword3"}

def filter_profanity(text: str) -> str:
    words = text.split()
    filtered = []
    for word in words:
        if word.lower() in BAD_WORDS:
            filtered.append("*" * len(word))
        else:
            filtered.append(word)
    return " ".join(filtered)