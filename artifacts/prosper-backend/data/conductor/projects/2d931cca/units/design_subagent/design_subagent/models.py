class DesignDocument:
    def __init__(self, title: str, content: str):
        self.title = title
        self.content = content

class BalanceSuggestion:
    def __init__(self, tweak: str, justification: str):
        self.tweak = tweak
        self.justification = justification