import { AudioManager } from '../systems/audio/index';
import { AudioAssets } from '../systems/audio/index';

describe('AudioManager', () => {
    let manager: AudioManager;

    beforeEach(() => {
        manager = new AudioManager();
        manager.init();
    });

    test('should have all audio assets defined', () => {
        expect(AudioAssets).toBeDefined();
        expect(Object.keys(AudioAssets).length).toBeGreaterThan(0);
    });

    test('should play a sound without throwing', () => {
        expect(() => manager.playSound('laser')).not.toThrow();
    });

    test('should start and stop music', () => {
        expect(() => manager.playMusic()).not.toThrow();
        expect(() => manager.stopMusic()).not.toThrow();
    });
});