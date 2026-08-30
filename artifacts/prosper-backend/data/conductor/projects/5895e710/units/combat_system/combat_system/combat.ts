import { Scene } from '../scenes/GameScene';
import { SiblingModule } from './sibling_module';

class CombatSystem {
  private scene: Scene;
  private siblingModule: SiblingModule;

  constructor(scene: Scene) {
    this.scene = scene;
    this.siblingModule = new SiblingModule();
  }

  public initiateCombat(): void {
    this.siblingModule.prepareForCombat();
    // Existing combat logic here
  }
}

export { CombatSystem };