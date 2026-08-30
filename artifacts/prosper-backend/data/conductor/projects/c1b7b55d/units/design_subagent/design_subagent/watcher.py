from .services import DesignSubagentService
import time
import logging

class SystemWatcher:
    def __init__(self, service):
        self.service = service
        self.logger = logging.getLogger(__name__)

    def start_watching(self, system_ids, interval=60):  # Interval in seconds
        while True:
            for system_id in system_ids:
                try:
                    # Simulate checking for system interactions or state changes
                    # Actual implementation depends on the system's notification mechanism
                    current_state = self.simulate_system_state_check(system_id)
                    if current_state:
                        self.service.monitor_inconsistencies(system_id, current_state)
                except Exception as e:
                    self.logger.error(f"Error watching {system_id}: {e}")
            time.sleep(interval)

    @staticmethod
    def simulate_system_state_check(system_id):
        # Placeholder for actual system state checking logic
        # For demonstration, assumes a static 'change' every other check
        static_counter = SystemWatcher.static_counter
        SystemWatcher.static_counter = not static_counter
        if SystemWatcher.static_counter:
            return {"status": "changed"}
        return None
    static_counter = False

# Example usage (would typically be initiated from an external entry point)
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    service = DesignSubagentService()
    watcher = SystemWatcher(service)
    watcher.start_watching(["system1", "system2"])