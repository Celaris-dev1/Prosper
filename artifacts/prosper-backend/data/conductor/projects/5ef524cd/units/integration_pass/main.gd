extends Node

func _ready():
    # Initialize the integration manager
    var integration = IntegrationManager.new()
    add_child(integration)
    integration.start()