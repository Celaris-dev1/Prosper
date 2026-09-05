class_name Main
extends Node

const Game = preload("res://scripts/scripts/game.gd")
func _ready():
    var game = Game.new()
    add_child(game)