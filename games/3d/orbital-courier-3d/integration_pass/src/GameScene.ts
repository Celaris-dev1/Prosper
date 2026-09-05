import * as THREE from 'three';
import { PlayerController } from 'player_controller';
import { CombatSystem } from 'combat_system';
import { EconomyEngine } from 'economy_engine';
import { FactionSystem } from 'faction_system';

export class GameScene {
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private playerController: PlayerController;
  private combatSystem: CombatSystem;
  private economyEngine: EconomyEngine;
  private factionSystem: FactionSystem;
  private clock: THREE.Clock;
  private asteroidField: THREE.Group;

  constructor(scene: THREE.Scene, camera: THREE.PerspectiveCamera) {
    this.scene = scene;
    this.camera = camera;
    this.clock = new THREE.Clock();

    // Lighting
    const ambientLight = new THREE.AmbientLight(0x404040);
    this.scene.add(ambientLight);
    const directionalLight = new THREE.DirectionalLight(0xffffff, 1);
    directionalLight.position.set(5, 5, 5);
    this.scene.add(directionalLight);

    // Initialize systems
    this.playerController = new PlayerController(this.scene, this.camera);
    this.combatSystem = new CombatSystem(this.scene);
    this.economyEngine = new EconomyEngine();
    this.factionSystem = new FactionSystem();

    // Create asteroid field
    this.asteroidField = new THREE.Group();
    this.createAsteroidField();
    this.scene.add(this.asteroidField);
  }

  private createAsteroidField() {
    const geometry = new THREE.DodecahedronGeometry(0.5);
    const material = new THREE.MeshStandardMaterial({ color: 0x888888 });
    for (let i = 0; i < 50; i++) {
      const asteroid = new THREE.Mesh(geometry, material);
      asteroid.position.set(
        (Math.random() - 0.5) * 20,
        (Math.random() - 0.5) * 20,
        (Math.random() - 0.5) * 20
      );
      asteroid.rotation.set(Math.random() * Math.PI, Math.random() * Math.PI, Math.random() * Math.PI);
      this.asteroidField.add(asteroid);
    }
  }

  update() {
    const delta = this.clock.getDelta();
    this.playerController.update(delta);
    this.combatSystem.update(delta);
    this.economyEngine.update(delta);
    this.factionSystem.update(delta);

    // Rotate asteroid field
    this.asteroidField.rotation.y += delta * 0.1;
  }
}