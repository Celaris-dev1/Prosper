export interface Position {
    x: number;
    y: number;
}

export interface Size {
    width: number;
    height: number;
}

export interface Entity {
    id: string;
    type: string;
    position: Position;
    size: Size;
    active: boolean;
}

export interface GameState {
    score: number;
    level: number;
    entities: Map<string, Entity>;
    isRunning: boolean;
}

export interface GameEvent {
    type: string;
    payload?: any;
}