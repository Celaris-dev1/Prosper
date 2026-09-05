export class MusicController {
    private audio: HTMLAudioElement | null = null;

    init(): void {
        this.audio = new Audio('assets/bgm.mp3');
        this.audio.loop = true;
    }

    play(): void {
        if (this.audio) {
            this.audio.play().catch(() => {});
        }
    }

    stop(): void {
        if (this.audio) {
            this.audio.pause();
            this.audio.currentTime = 0;
        }
    }
}