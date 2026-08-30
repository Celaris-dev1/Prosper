import { SiblingModule } from './sibling_module';

export class EnemyAI {
  private siblingModule: typeof SiblingModule;

  constructor() {
    this.siblingModule = SiblingModule;
    this.siblingModule.init();
  }

  update(): void {
    // Example update logic, ensure to implement actual AI logic here
    console.log('Enemy AI Updated');
  }
}