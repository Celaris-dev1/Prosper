class CombatSimulationResult:
    def __init__(self, iterations, average_damage, std_dev):
        self.iterations = iterations
        self.average_damage = average_damage
        self.std_dev = std_dev

class TTKOutlierReport:
    def __init__(self, enemy_type, expected_ttk, actual_ttk, deviation):
        self.enemy_type = enemy_type
        self.expected_ttk = expected_ttk
        self.actual_ttk = actual_ttk
        self.deviation = deviation