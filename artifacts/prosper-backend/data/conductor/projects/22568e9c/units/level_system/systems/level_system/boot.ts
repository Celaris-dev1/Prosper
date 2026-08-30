import { LevelSystem } from './index';
import { LevelData } from './level_data';

document.addEventListener('DOMContentLoaded', () => {
    const levelSystem = new LevelSystem();
    levelSystem.init(LevelData.level1);
});