import { PhaserConfig } from './config';
import { loadAssets } from './loader';

document.addEventListener('DOMContentLoaded', async () => {
    try {
        await loadAssets();
        const game = new Phaser.Game(PhaserConfig);
        // TO DO (next chunk): Initialize scenes after asset load
    } catch (error) {
        console.error('Boot Failed:', error);
        alert('Game failed to load. Check console for details.');
    }
});