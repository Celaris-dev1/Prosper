import * as THREE from 'three';

export class GameScene {
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private renderer: THREE.WebGLRenderer;
  private ship: THREE.Mesh;
  private stepCount: number = 0;
  private inputCount: number = 0;
  private keys: Set<string> = new Set();

  constructor() {
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    document.body.appendChild(this.renderer.domElement);

    // Ship
    const geometry = new THREE.BoxGeometry(1, 1, 1);
    const material = new THREE.MeshBasicMaterial({ color: 0x00ff00 });
    this.ship = new THREE.Mesh(geometry, material);
    this.scene.add(this.ship);

    this.camera.position.z = 5;

    // Asteroids
    for (let i = 0; i < 10; i++) {
      const asteroid = new THREE.Mesh(
        new THREE.SphereGeometry(0.5, 8, 8),
        new THREE.MeshBasicMaterial({ color: 0x888888 })
      );
      asteroid.position.set(
        (Math.random() - 0.5) * 20,
        (Math.random() - 0.5) * 20,
        (Math.random() - 0.5) * 20
      );
      this.scene.add(asteroid);
    }
  }

  step(delta: number) {
    this.stepCount++;
    const speed = 5 * delta;
    if (this.keys.has('ArrowLeft')) this.ship.position.x -= speed;
    if (this.keys.has('ArrowRight')) this.ship.position.x += speed;
    if (this.keys.has('ArrowUp')) this.ship.position.y += speed;
    if (this.keys.has('ArrowDown')) this.ship.position.y -= speed;
    if (this.keys.has('Space')) this.ship.position.z -= speed;
    if (this.keys.has('Enter')) this.ship.scale.set(1.2, 1.2, 1.2);

    this.renderer.render(this.scene, this.camera);
  }

  handleKey(key: string, pressed: boolean) {
    this.inputCount++;
    if (pressed) {
      this.keys.add(key);
    } else {
      this.keys.delete(key);
    }
  }

  getState() {
    return {
      stepCount: this.stepCount,
      inputCount: this.inputCount,
      shipPosition: this.ship.position.clone(),
    };
  }
}