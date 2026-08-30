import json
import os
from typing import Dict, List, Optional
from .models import Level, LevelTransition, ProgressUpdate

class LevelManager:
    def __init__(self, data_file: str = None):
        self._levels: Dict[str, Level] = {}
        self._transitions: List[LevelTransition] = []
        self._progress: Dict[str, Dict] = {}
        if data_file is None:
            data_file = os.path.join(os.path.dirname(__file__), 'data', 'levels.json')
        self._load_data(data_file)

    def _load_data(self, data_file: str):
        with open(data_file, 'r') as f:
            data = json.load(f)
        for level_data in data.get('levels', []):
            level = Level(**level_data)
            self._levels[level.id] = level
        for trans_data in data.get('transitions', []):
            self._transitions.append(LevelTransition(**trans_data))

    def get_level(self, level_id: str) -> Optional[Level]:
        return self._levels.get(level_id)

    def list_levels(self) -> List[Level]:
        return list(self._levels.values())

    def get_transitions(self, from_level: str) -> List[LevelTransition]:
        return [t for t in self._transitions if t.from_level == from_level]

    def update_progress(self, update: ProgressUpdate) -> bool:
        if update.level_id not in self._levels:
            return False
        if update.checkpoint_id:
            level = self._levels[update.level_id]
            for cp in level.checkpoints:
                if cp.id == update.checkpoint_id:
                    cp.activated = True
                    break
            else:
                return False
        self._progress[update.level_id] = {
            'completed': update.completed,
            'last_checkpoint': update.checkpoint_id
        }
        return True

    def get_progress(self, level_id: str) -> Optional[Dict]:
        return self._progress.get(level_id)

    def can_transition(self, from_level: str, to_level: str) -> bool:
        for t in self._transitions:
            if t.from_level == from_level and t.to_level == to_level:
                # Check condition if any
                if t.condition:
                    # Simple condition: level completed
                    if t.condition == 'completed':
                        return self._progress.get(from_level, {}).get('completed', False)
                else:
                    return True
        return False