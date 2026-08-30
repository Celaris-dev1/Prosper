import { PlayerController } from '../player/PlayerController';

/**
 * Main scene entry. Extends PlayerController to inherit all gameplay logic.
 * This keeps the scene wiring simple while ensuring the controller is fully functional.
 */
export class GameScene extends PlayerController {
  constructor() {
    super();
  }
}