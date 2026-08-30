import Phaser from 'phaser';
import { ButtonHandler } from './button_handler';

export class MainMenuScene extends Phaser.Scene {
  constructor() {
    super('MainMenu');
  }

  create() {
    const buttonHandler = new ButtonHandler(this);
    buttonHandler.createStartButton();
  }
}