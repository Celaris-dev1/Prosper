import Phaser from 'phaser';

class Projectile extends Phaser.GameObjects.Rectangle {
    constructor(scene, x, y, velocityX, velocityY, damage) {
        super(scene, x, y, 8, 8, 0xffff00);
        scene.add.existing(this);
        this.setDepth(15);
        this.velocityX = velocityX;
        this.velocityY = velocityY;
        this.damage = damage;
        this.active = true;
    }

    update(delta) {
        this.x += this.velocityX * (delta / 1000);
        this.y += this.velocityY * (delta / 1000);
        // Deactivate if out of bounds
        if (this.x < -20 || this.x > 820 || this.y < -20 || this.y > 620) {
            this.active = false;
            this.destroy();
        }
    }
}

export class CombatSystem {
    constructor(scene, player, enemies) {
        this.scene = scene;
        this.player = player;
        this.enemies = enemies;
        this.projectiles = [];
        this.fireCooldown = 300; // ms
        this.lastFireTime = 0;
        this.projectileSpeed = 500;
        this.projectileDamage = 10;
    }

    fireWeapon() {
        const now = this.scene.time.now;
        if (now - this.lastFireTime < this.fireCooldown) return;
        this.lastFireTime = now;

        // Fire toward the nearest enemy (simple AI)
        let target = null;
        let minDist = Infinity;
        for (const enemy of this.enemies) {
            if (!enemy.active) continue;
            const dist = Phaser.Math.Distance.Between(this.player.x, this.player.y, enemy.x, enemy.y);
            if (dist < minDist) {
                minDist = dist;
                target = enemy;
            }
        }

        let angle = 0;
        if (target) {
            angle = Phaser.Math.Angle.Between(this.player.x, this.player.y, target.x, target.y);
        } else {
            // Default fire right
            angle = 0;
        }

        const vx = Math.cos(angle) * this.projectileSpeed;
        const vy = Math.sin(angle) * this.projectileSpeed;
        const proj = new Projectile(this.scene, this.player.x, this.player.y, vx, vy, this.projectileDamage);
        this.projectiles.push(proj);
    }

    update(time, delta) {
        // Update projectiles
        for (let i = this.projectiles.length - 1; i >= 0; i--) {
            const proj = this.projectiles[i];
            proj.update(delta);
            if (!proj.active) {
                this.projectiles.splice(i, 1);
                continue;
            }
            // Check collision with enemies
            for (const enemy of this.enemies) {
                if (!enemy.active) continue;
                if (Phaser.Geom.Intersects.RectangleToRectangle(proj.getBounds(), enemy.getBounds())) {
                    this.applyDamage(enemy, proj.damage);
                    proj.active = false;
                    proj.destroy();
                    this.projectiles.splice(i, 1);
                    break;
                }
            }
        }

        // Check enemy collisions with player (simple melee)
        for (const enemy of this.enemies) {
            if (!enemy.active) continue;
            if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), enemy.getBounds())) {
                this.applyDamage(this.player, 5);
                // Knockback enemy slightly
                enemy.x += (enemy.x - this.player.x) * 0.1;
                enemy.y += (enemy.y - this.player.y) * 0.1;
            }
        }

        // Remove dead enemies
        this.enemies = this.enemies.filter(e => e.active);
    }

    applyDamage(target, damage) {
        // Shield absorbs damage first
        if (target.shield > 0) {
            const absorbed = Math.min(target.shield, damage);
            target.shield -= absorbed;
            damage -= absorbed;
        }
        target.health -= damage;
        if (target.health <= 0) {
            target.active = false;
            target.destroy();
            if (target === this.player) {
                // Player death handled in scene
            } else {
                // Increase score (scene will handle via event)
                this.scene.score += 10;
            }
        }
    }
}