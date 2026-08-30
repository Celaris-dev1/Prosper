extends Node

var difficulty_scale = 1.0
var scale_rates = {
    "easy": 0.5,
    "normal": 1.0,
    "hard": 1.5
}

func adjust_difficulty(level):
    if level in scale_rates:
        difficulty_scale = scale_rates[level]