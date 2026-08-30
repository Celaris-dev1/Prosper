import { Game } from './game';
import { BootLoader } from '../boot_loader/BootLoader';
import { MenuSystem } from '../menu_system/MenuSystem';

const bootLoader = new BootLoader();
bootLoader.load().then(() => {
  const game = new Game();
  const menuSystem = new MenuSystem(game);
  menuSystem.start();
});