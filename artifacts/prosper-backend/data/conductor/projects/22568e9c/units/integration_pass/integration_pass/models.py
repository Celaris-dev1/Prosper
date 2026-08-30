class IntegrationReport:
    def __init__(self, success: bool, message: str):
        """
        Represents the outcome of an integration pass.
        
        :param success: Whether the integration was successful.
        :param message: Detailed message about the outcome.
        """
        self.success = success
        self.message = message

    def to_dict(self):
        return {"success": self.success, "message": self.message}