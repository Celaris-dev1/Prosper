extends Node

signal hazard_activated(hazard_node)
signal hazard_deactivated(hazard_node)

func _ready():
	pass

func register_hazard(hazard: Node):
	hazard.connect("activated", Callable(self, "_on_hazard_activated").bind(hazard))
	hazard.connect("deactivated", Callable(self, "_on_hazard_deactivated").bind(hazard))

func _on_hazard_activated(hazard: Node):
	emit_signal("hazard_activated", hazard)

func _on_hazard_deactivated(hazard: Node):
	emit_signal("hazard_deactivated", hazard)