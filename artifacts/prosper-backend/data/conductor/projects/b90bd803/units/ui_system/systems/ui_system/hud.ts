/**
 * HUD component: displays current score and game status.
 */
export class HUD {
  private container: HTMLElement;
  private scoreElement: HTMLElement;
  private hudElement: HTMLElement;

  constructor(container: HTMLElement) {
    this.container = container;
    this.hudElement = document.createElement('div');
    this.hudElement.id = 'snake-hud';
    this.scoreElement = document.createElement('span');
    this.scoreElement.id = 'snake-score';
    this.scoreElement.textContent = '0';
    const label = document.createElement('span');
    label.textContent = 'Score: ';
    this.hudElement.appendChild(label);
    this.hudElement.appendChild(this.scoreElement);
    this.hudElement.style.display = 'none';
    this.container.appendChild(this.hudElement);
  }

  public show(): void {
    this.hudElement.style.display = 'block';
  }

  public hide(): void {
    this.hudElement.style.display = 'none';
  }

  public updateScore(score: number): void {
    this.scoreElement.textContent = String(score);
  }

  public destroy(): void {
    this.hudElement.remove();
  }
}