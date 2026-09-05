import Phaser from 'phaser';
import { gameConfig } from './config';
import { GameScene } from './scenes/GameScene';

gameConfig.scene = [GameScene];

new Phaser.Game(gameConfig);