from .models import SystemInteraction, AccessControl
import logging

class DesignSubagent:
    def __init__(self):
        self.system_interactions = []
        self.access_controls = []
        self.logger = logging.getLogger(__name__)

    def monitor_system(self, system_id, interaction_type):
        """Monitors system interaction and generates doc if not already generated."""
        interaction = SystemInteraction(system_id, interaction_type)
        self.system_interactions.append(interaction)
        if not interaction.doc_generated:
            self.generate_doc(interaction)
            interaction.doc_generated = True
            self.logger.info(f"Doc generated for {system_id} - {interaction_type}")

    def generate_doc(self, interaction):
        # TO BE ENHANCED IN NEXT CHUNK WITH ACTUAL DOC GENERATION LOGIC
        # For now, logs the intention
        self.logger.info(f"Generating doc for {interaction.system_id} - {interaction.interaction_type}")

    def set_access_control(self, doc_id, access_level="READ"):
        """Sets access control for a document."""
        control = AccessControl(doc_id, access_level)
        self.access_controls.append(control)
        self.logger.info(f"Access set for Doc {doc_id}: {access_level}")