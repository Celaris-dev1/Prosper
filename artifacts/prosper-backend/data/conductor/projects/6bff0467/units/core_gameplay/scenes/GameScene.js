import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super('GameScene');
    }

    create() {
        // Background
        this.cameras.main.setBackgroundColor('#000000');

        // Generate textures
        this.createTextures();

        // Player
        this.player = this.physics.add.sprite(400, 550, 'player');
        this.player.setCollideWorldBounds(true);
        this.player.setScale(1.5);

        // Groups
        this.bullets = this.physics.add.group();
        this.enemies = this.physics.add.group();
        this.asteroids = this.physics.add.group();

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();
        this.keyW = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
        this.keyA = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A);
        this.keyS = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
        this.keyD = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D);
        this.space = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
        this.keyR = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.R);

        // HUD
        this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
        this.healthText = this.add.text(16, 40, 'Health: 3', { fontSize: '20px', fill: '#fff' });
        this.waveText = this.add.text(16, 64, 'Wave: 1', { fontSize: '20px', fill: '#fff' });

        // Game state
        this.score = 0;
        this.health = 3;
        this.wave = 1;
        this.maxWaves = 5;
        this.gameOver = false;
        this.win = false;
        this.fireCooldown = 200;
        this.lastFired = 0;

        // Collisions
        this.physics.add.overlap(this.bullets, this.enemies, this.hitEnemy, null, this);
        this.physics.add.overlap(this.bullets, this.asteroids, this.hitAsteroid, null, this);
        this.physics.add.overlap(this.player, this.enemies, this.hitPlayer, null, this);
        this.physics.add.overlap(this.player, this.asteroids, this.hitPlayer, null, this);

        // Start first wave
        this.spawnWave();

        // Game over text (hidden initially)
        this.gameOverText = this.add.text(400, 300, '', { fontSize: '48px', fill: '#fff' }).setOrigin(0.5);
        this.restartText = this.add.text(400, 360, '', { fontSize: '24px', fill: '#fff' }).setOrigin(0.5);
        this.gameOverText.setVisible(false);
        this.restartText.setVisible(false);
    }

    createTextures() {
        if (!this.textures.exists('player')) {
            const g = this.make.graphics({ x: 0, y: 0 });
            g.fillStyle(0x00ff00);
            g.fillTriangle(0, -20, -15, 20, 15, 20);
            g.generateTexture('player', 30, 40);
            g.destroy();
        }
        if (!this.textures.exists('enemy')) {
            const g = this.make.graphics({ x: 0, y: 0 });
            g.fillStyle(0xff0000);
            g.fillRect(-15, -10, 30, 20);
            g.generateTexture('enemy', 30, 20);
            g.destroy();
        }
        if (!this.textures.exists('asteroid')) {
            const g = this.make.graphics({ x: 0, y: 0 });
            g.fillStyle(0x888888);
            g.fillCircle(0, 0, 15);
            g.generateTexture('asteroid', 30, 30);
            g.destroy();
        }
        if (!this.textures.exists('bullet')) {
            const g = this.make.graphics({ x: 0, y: 0 });
            g.fillStyle(0xffff00);
            g.fillRect(-2, -8, 4, 16);
            g.generateTexture('bullet', 4, 16);
            g.destroy();
        }
    }

    update(time, delta) {
        if (this.gameOver) {
            if (Phaser.Input.Keyboard.JustDown(this.keyR)) {
                this.restartGame();
            }
            return;
        }

        // Player movement
        let moveX = 0;
        let moveY = 0;
        if (this.cursors.left.isDown || this.keyA.isDown) moveX = -1;
        else if (this.cursors.right.isDown || this.keyD.isDown) moveX = 1;
        if (this.cursors.up.isDown || this.keyW.isDown) moveY = -1;
        else if (this.cursors.down.isDown || this.keyS.isDown) moveY = 1;

        this.player.setVelocity(moveX * 300, moveY * 300);

        // Clamp player to screen
        this.player.x = Phaser.Math.Clamp(this.player.x, 20, 780);
        this.player.y = Phaser.Math.Clamp(this.player.y, 20, 580);

        // Shooting
        if (this.space.isDown && time > this.lastFired + this.fireCooldown) {
            this.fireBullet();
            this.lastFired = time;
        }

        // Remove off-screen bullets
        this.bullets.children.iterate((bullet) => {
            if (bullet && bullet.y < -20) {
                bullet.destroy();
            }
        });

        // Check wave completion
        if (this.enemies.countActive(true) === 0 && this.asteroids.countActive(true) === 0) {
            if (this.wave >= this.maxWaves) {
                this.endGame(true);
            } else {
                this.wave++;
                this.waveText.setText('Wave: ' + this.wave);
                this.spawnWave();
            }
        }
    }

    fireBullet() {
        const bullet = this.bullets.create(this.player.x, this.player.y - 20, 'bullet');
        bullet.setVelocityY(-500);
        bullet.setActive(true);
        bullet.setVisible(true);
    }

    spawnWave() {
        // Spawn enemies
        const enemyCount = 3 + this.wave * 2;
        for (let i = 0; i < enemyCount; i++) {
            const x = Phaser.Math.Between(50, 750);
            const y = Phaser.Math.Between(-100, -20);
            const enemy = this.enemies.create(x, y, 'enemy');
            enemy.setVelocityY(100 + this.wave * 20);
            enemy.setActive(true);
            enemy.setVisible(true);
        }

        // Spawn asteroids
        const asteroidCount = 2 + this.wave;
        for (let i = 0; i < asteroidCount; i++) {
            const x = Phaser.Math.Between(50, 750);
            const y = Phaser.Math.Between(-150, -50);
            const asteroid = this.asteroids.create(x, y, 'asteroid');
            asteroid.setVelocityY(80 + this.wave * 10);
            asteroid.setActive(true);
            asteroid.setVisible(true);
        }
    }

    hitEnemy(bullet, enemy) {
        bullet.destroy();
        enemy.destroy();
        this.score += 20;
        this.scoreText.setText('Score: ' + this.score);
    }

    hitAsteroid(bullet, asteroid) {
        bullet.destroy();
        asteroid.destroy();
        this.score += 10;
        this.scoreText.setText('Score: ' + this.score);
    }

    hitPlayer(player, object) {
        this.health--;
        this.healthText.setText('Health: ' + this.health);
        object.destroy();
        if (this.health <= 0) {
            this.endGame(false);
        }
    }

    endGame(win) {
        this.gameOver = true;
        this.win = win;
        this.gameOverText.setText(win ? 'YOU WIN!' : 'GAME OVER');
        this.gameOverText.setVisible(true);
        this.restartText.setText('Press R to restart');
        this.restartText.setVisible(true);
        this.physics.pause();
    }

    restartGame() {
        this.scene.restart();
    }
}