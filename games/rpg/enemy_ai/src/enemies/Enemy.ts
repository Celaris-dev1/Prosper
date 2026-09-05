import Phaser from 'phaser';

export enum EnemyState {
    PATROL = 'PATROL',
    CHASE = 'CHASE',
    ATTACK = 'ATTACK'
}

export interface EnemyConfig {
    hp: number;
    speed: number;
    damage: number;
    aggroRadius: number;
    attackRange: number;
    attackCooldown: number;
    spriteKey: string;
}

export class Enemy extends Phaser.GameObjects.Sprite {
    state: EnemyState = EnemyState.PATROL;
    hp: number;
    maxHp: number;
    speed: number;
    damage: number;
    aggroRadius: number;
    attackRange: number;
    attackCooldown: number;
    lastAttackTime: number = 0;
    patrolTarget: Phaser.Math.Vector2;
    patrolTimer: number = 0;
    patrolInterval: number = 2000; // ms
    isDead: boolean = false;

    constructor(scene: Phaser.Scene, x: number, y: number, config: EnemyConfig) {
        super(scene, x, y, config.spriteKey);
        this.hp = config.hp;
        this.maxHp = config.hp;
        this.speed = config.speed;
        this.damage = config.damage;
        this.aggroRadius = config.aggroRadius;
        this.attackRange = config.attackRange;
        this.attackCooldown = config.attackCooldown;
        this.patrolTarget = new Phaser.Math.Vector2(x, y);
        scene.add.existing(this);
        scene.physics.add.existing(this);
    }

    update(time: number, delta: number, playerPos: Phaser.Math.Vector2) {
        if (this.isDead) return;
        const distToPlayer = Phaser.Math.Distance.Between(this.x, this.y, playerPos.x, playerPos.y);
        if (distToPlayer <= this.aggroRadius) {
            this.state = EnemyState.CHASE;
        } else {
            this.state = EnemyState.PATROL;
        }

        switch (this.state) {
            case EnemyState.PATROL:
                this.patrol(delta);
                break;
            case EnemyState.CHASE:
                this.chase(playerPos, delta);
                break;
            case EnemyState.ATTACK:
                this.attack(playerPos, time);
                break;
        }
    }

    private patrol(delta: number) {
        this.patrolTimer -= delta;
        if (this.patrolTimer <= 0) {
            // pick random point within 100px
            const angle = Math.random() * Math.PI * 2;
            const dist = 50 + Math.random() * 50;
            this.patrolTarget.set(this.x + Math.cos(angle) * dist, this.y + Math.sin(angle) * dist);
            this.patrolTimer = this.patrolInterval;
        }
        const dx = this.patrolTarget.x - this.x;
        const dy = this.patrolTarget.y - this.y;
        const dist = Math.sqrt(dx*dx + dy*dy);
        if (dist > 1) {
            const moveX = (dx / dist) * this.speed * delta / 1000;
            const moveY = (dy / dist) * this.speed * delta / 1000;
            this.x += moveX;
            this.y += moveY;
        }
    }

    private chase(playerPos: Phaser.Math.Vector2, delta: number) {
        const dx = playerPos.x - this.x;
        const dy = playerPos.y - this.y;
        const dist = Math.sqrt(dx*dx + dy*dy);
        if (dist > this.attackRange) {
            const moveX = (dx / dist) * this.speed * delta / 1000;
            const moveY = (dy / dist) * this.speed * delta / 1000;
            this.x += moveX;
            this.y += moveY;
        } else {
            this.state = EnemyState.ATTACK;
        }
    }

    private attack(playerPos: Phaser.Math.Vector2, time: number) {
        if (time - this.lastAttackTime >= this.attackCooldown) {
            // Deal damage to player (we'll emit an event or call a callback)
            this.scene.events.emit('enemy-attack', this, playerPos);
            this.lastAttackTime = time;
        }
        // If player moves out of range, go back to chase
        const dist = Phaser.Math.Distance.Between(this.x, this.y, playerPos.x, playerPos.y);
        if (dist > this.attackRange) {
            this.state = EnemyState.CHASE;
        }
    }

    takeDamage(amount: number) {
        this.hp -= amount;
        if (this.hp <= 0) {
            this.die();
        }
    }

    private die() {
        this.isDead = true;
        this.setActive(false);
        this.setVisible(false);
        this.scene.events.emit('enemy-died', this);
    }
}