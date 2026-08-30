class SystemInteraction:
    def __init__(self, system_id, interaction_type, doc_generated=False):
        self.system_id = system_id
        self.interaction_type = interaction_type
        self.doc_generated = doc_generated

class AccessControl:
    def __init__(self, doc_id, access_level="READ"):
        self.doc_id = doc_id
        self.access_level = access_level

    def __str__(self):
        return f"Doc {self.doc_id}: {self.access_level}"