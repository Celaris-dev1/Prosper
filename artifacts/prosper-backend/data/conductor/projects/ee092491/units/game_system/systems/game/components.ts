import { Entity, Position, Size } from './types';

export class TransformComponent {
    position: Position;
    size: Size;

    constructor(x: number, y: number, width: number, height: number) {
        this.position = { x, y };
        this.size = { width, height };
    }

    move(dx: number, dy: number) {
        this.position.x += dx;
        this.position.y += dy;
    }
}

export class RenderComponent {
    color: string;
    visible: boolean;

    constructor(color: string = '#ffffff') {
        this.color = color;
        this.visible = true;
    }

    setColor(color: string) {
        this.color = color;
    }
}

export class HealthComponent {
    maxHealth: number;
    currentHealth: number;

    constructor(maxHealth: number) {
        this.maxHealth = maxHealth;
        this.currentHealth = maxHealth;
    }

    takeDamage(amount: number) {
        this.currentHealth = Math.max(0, this.currentHealth - amount);
    }

    heal(amount: number) {
        this.currentHealth = Math.min(this.maxHealth, this.currentHealth + amount);
    }
}