/**
 * Main menu: start button and instructions.
 */
export class Menu {
  private container: HTMLElement;
  private menuElement: HTMLElement;
  private startButton: HTMLButtonElement;

  constructor(container: HTMLElement) {
    this.container = container;
    this.menuElement = document.createElement('div');
    this.menuElement.id = 'snake-menu';
    this.menuElement.style.display = 'none';

    const title = document.createElement('h1');
    title.textContent = 'Snake Micro';
    this.menuElement.appendChild(title);

    const instructions = document.createElement('p');
    instructions.textContent = 'Use arrow keys or WASD to move. Eat food to grow. Avoid walls and yourself.';
    this.menuElement.appendChild(instructions);

    this.startButton = document.createElement('button');
    this.startButton.textContent = 'Start Game';
    this.startButton.addEventListener('click', () => {
      this.startButton.dispatchEvent(new CustomEvent('start'));
    });
    this.menuElement.appendChild(this.startButton);

    this.container.appendChild(this.menuElement);
  }

  public show(): void {
    this.menuElement.style.display = 'flex';
  }

  public hide(): void {
    this.menuElement.style.display = 'none';
  }

  public onStart(callback: () => void): void {
    this.startButton.addEventListener('click', callback);
  }

  public destroy(): void {
    this.menuElement.remove();
  }
}