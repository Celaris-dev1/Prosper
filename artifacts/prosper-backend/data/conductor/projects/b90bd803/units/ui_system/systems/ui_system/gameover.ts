/**
 * Game over screen: shows final score and restart button.
 */
export class GameOverScreen {
  private container: HTMLElement;
  private gameOverElement: HTMLElement;
  private finalScoreElement: HTMLElement;
  private restartButton: HTMLButtonElement;

  constructor(container: HTMLElement) {
    this.container = container;
    this.gameOverElement = document.createElement('div');
    this.gameOverElement.id = 'snake-gameover';
    this.gameOverElement.style.display = 'none';

    const title = document.createElement('h2');
    title.textContent = 'Game Over';
    this.gameOverElement.appendChild(title);

    this.finalScoreElement = document.createElement('p');
    this.finalScoreElement.id = 'snake-final-score';
    this.gameOverElement.appendChild(this.finalScoreElement);

    this.restartButton = document.createElement('button');
    this.restartButton.textContent = 'Play Again';
    this.restartButton.addEventListener('click', () => {
      this.restartButton.dispatchEvent(new CustomEvent('restart'));
    });
    this.gameOverElement.appendChild(this.restartButton);

    this.container.appendChild(this.gameOverElement);
  }

  public show(finalScore: number): void {
    this.finalScoreElement.textContent = `Final Score: ${finalScore}`;
    this.gameOverElement.style.display = 'flex';
  }

  public hide(): void {
    this.gameOverElement.style.display = 'none';
  }

  public onRestart(callback: () => void): void {
    this.restartButton.addEventListener('click', callback);
  }

  public destroy(): void {
    this.gameOverElement.remove();
  }
}