import { AudioAssets, AudioAssetKey } from './audio_assets';
import { MusicController } from './music_controller';

export class AudioManager {
    private musicController: MusicController;
    private soundCache: Map<string, HTMLAudioElement> = new Map();

    constructor() {
        this.musicController = new MusicController();
    }

    init(): void {
        this.musicController.init();
        this.preloadSounds();
    }

    private preloadSounds(): void {
        for (const key of Object.keys(AudioAssets) as AudioAssetKey[]) {
            const audio = new Audio();
            audio.src = `assets/${AudioAssets[key]}.mp3`;
            this.soundCache.set(key, audio);
        }
    }

    playSound(key: AudioAssetKey): void {
        const audio = this.soundCache.get(key);
        if (audio) {
            audio.currentTime = 0;
            audio.play().catch(() => {});
        }
    }

    playMusic(): void {
        this.musicController.play();
    }

    stopMusic(): void {
        this.musicController.stop();
    }
}