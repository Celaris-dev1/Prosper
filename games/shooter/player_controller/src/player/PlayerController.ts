import Phaser from 'phaser';

export class PlayerController {
  constructor(scene, x, y) {
    this.scene = scene;
    this.x = x;
    this.y = y;
    this.speed = 300;
    this.fireCooldown = 200; // ms
    this.lastFired = 0;
    this.state = 'idle'; // FSM: idle, moving, firing
  }

  create() {
    // Create player sprite (placeholder rectangle)
    this.player = this.scene.add.rectangle(this.x, this.y, 40, 40, 0x66ccff);
    this.scene.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);

    // Bullet group
    this.bullets = this.scene.physics.add.group({
      defaultKey: 'bullet',
      maxSize: 20
    });

    // Input
    this.cursors = this.scene.input.keyboard.createCursorKeys();
    this.spaceKey = this.scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Set camera follow target
    this.scene.cameras.main.startFollow(this.player);
  }

  update(time, delta) {
    // Movement
    let moving = false;
    if (this.cursors.left.isDown) {
      this.player.x -= this.speed * (delta / 1000);
      moving = true;
    } else if (this.cursors.right.isDown) {
      this.player.x += this.speed * (delta / 1000);
      moving = true;
    }

    // Clamp player within world bounds (already handled by physics, but keep safe)
    this.player.x = Phaser.Math.Clamp(this.player.x, 20, 780);
    this.player.y = Phaser.Math.Clamp(this.player.y, 20, 580);

    // Firing
    if (this.spaceKey.isDown && time > this.lastFired + this.fireCooldown) {
      this.fire();
      this.lastFired = time;
      this.state = 'firing';
    } else if (moving) {
      this.state = 'moving';
    } else {
      this.state = 'idle';
    }

    // Update bullets
    this.bullets.children.iterate((bullet) => {
      if (bullet && bullet.active) {
        bullet.y -= 400 * (delta / 1000);
        if (bullet.y < -20) {
          bullet.setActive(false);
          bullet.setVisible(false);
        }
      }
    });
  }

  fire() {
    const bullet = this.bullets.get(this.player.x, this.player.y - 30);
    if (bullet) {
      bullet.setActive(true);
      bullet.setVisible(true);
      bullet.body.reset(this.player.x, this.player.y - 30);
      bullet.body.setVelocityY(-400);
    }
  }

  followCamera() {
    this.scene.cameras.main.startFollow(this.player);
  }
}