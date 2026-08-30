# Re-export public API (currently, just the main entry point)
class IntegrationPass:
    class func new():
        return load("res://integration_pass/main.gd").new()