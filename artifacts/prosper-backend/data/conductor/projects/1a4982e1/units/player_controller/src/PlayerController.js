/**
 * PlayerController
 *
 * Owns player movement, keyboard input, the animation state machine,
 * bullet firing, and camera follow behaviour.
 *
 * Deliberately does NOT import Phaser so it can be unit-tested in Node
 * with a lightweight mock scene.
 */
export class PlayerController {
  constructor(scene, player) {
    this.scene = scene;
    this.player = player;

    // Input
    this.cursors = scene.input.keyboard.createCursorKeys();
    this.spaceKey = scene.input.keyboard.addKey('SPACE');

    // Movement tuning
    this.speed = 320;
    this.moveAccel = 0.9; // smoothing factor per frame (0..1)
    this.currentVx = 0;

    // Firing
    this.fireRate = 220; // ms between shots
    this.nextFireTime = 0;
    this.bullets = scene.physics.add.group();

    // Animation FSM
    this.state = 'idle'; // idle | moving | firing
    this.animTime = 0;

    // Camera
    this.cameraFollow = true;

    // Thruster flame (visual feedback for the FSM)
    this.thruster = scene.add.rectangle(player.x, player.y + 22, 10, 14, 0xff8800);
    this.thruster.setVisible(false);
  }

  update(time, delta) {
    this.handleMovement(delta);
    this.handleFiring(time);
    this.updateAnimationState();
    this.updateCamera();
    this.updateThruster();
    this.cleanupBullets();
  }

  handleMovement(delta) {
    const dt = delta / 1000;
    let dir = 0;
    if (this.cursors.left.isDown) dir -= 1;
    if (this.cursors.right.isDown) dir += 1;

    // Smooth velocity toward the target direction.
    const targetVx = dir * this.speed;
    this.currentVx += (targetVx - this.currentVx) * this.moveAccel;

    this.player.x += this.currentVx * dt;

    // Clamp to world bounds.
    const halfW = this.player.displayWidth / 2;
    const minX = halfW;
    const maxX = this.scene.scale.width - halfW;
    this.player.x = Math.max(minX, Math.min(maxX, this.player.x));
  }

  handleFiring(time) {
    if (this.spaceKey.isDown && time >= this.nextFireTime) {
      this.nextFireTime = time + this.fireRate;
      const bullet = this.scene.add.rectangle(
        this.player.x,
        this.player.y - this.player.displayHeight / 2 - 6,
        4,
        14,
        0x00ffff
      );
      this.scene.physics.add.existing(bullet);
      bullet.body.setVelocityY(-420);
      this.bullets.add(bullet);
    }
  }

  updateAnimationState() {
    const moving = this.cursors.left.isDown || this.cursors.right.isDown;
    const firing = this.spaceKey.isDown;

    let nextState = 'idle';
    if (moving) nextState = 'moving';
    if (firing) nextState = 'firing';

    if (nextState !== this.state) {
      this.onStateChange(this.state, nextState);
      this.state = nextState;
    }

    // Per-frame animation tick (pulse while firing).
    if (this.state === 'firing') {
      this.animTime += 0.15;
      const pulse = 1 + Math.sin(this.animTime) * 0.08;
      this.player.setScale(pulse, pulse);
    } else {
      this.player.setScale(1, 1);
    }
  }

  onStateChange(from, to) {
    // Visual feedback for state transitions.
    if (to === 'firing') {
      this.player.setFillStyle(0x88eeff);
    } else if (to === 'moving') {
      this.player.setFillStyle(0x77ddff);
    } else {
      this.player.setFillStyle(0x66ccff);
    }
  }

  updateCamera() {
    if (this.cameraFollow) {
      this.scene.cameras.main.startFollow(this.player, true, 0.12, 0.12);
    }
  }

  updateThruster() {
    const moving = this.cursors.left.isDown || this.cursors.right.isDown;
    this.thruster.setVisible(moving);
    if (moving) {
      this.thruster.x = this.player.x;
      this.thruster.y = this.player.y + this.player.displayHeight / 2 + 8;
      // Flicker the flame.
      this.thruster.height = 12 + Math.random() * 8;
    }
  }

  cleanupBullets() {
    this.bullets.children.iterate((bullet) => {
      if (bullet && bullet.active && bullet.y < -20) {
        bullet.destroy();
      }
    });
  }
}