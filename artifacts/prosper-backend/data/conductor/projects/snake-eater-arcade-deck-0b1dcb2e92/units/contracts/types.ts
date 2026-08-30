/**
 * TypeScript type definitions for the Snake Eater Arcade Deck API.
 * These mirror the JSON schemas in the OpenAPI spec.
 */

export type Role = 'player' | 'admin';

export interface User {
  id: string;
  username: string;
  email: string;
  role: Role;
  createdAt: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  user: User;
}

export interface Point {
  x: number;
  y: number;
}

export type Direction = 'up' | 'down' | 'left' | 'right';

export interface PowerUp {
  type: 'slow' | 'shield';
  position: Point;
}

export interface Game {
  id: string;
  userId: string;
  level: number;
  score: number;
  snake: Point[];
  direction: Direction;
  obstacles: Point[];
  powerups: PowerUp[];
  createdAt: string;
  updatedAt: string;
}

export interface GameCreateRequest {
  level: number;
  score: number;
  snake: Point[];
  direction: Direction;
  obstacles?: Point[];
  powerups?: PowerUp[];
}

export interface GameUpdateRequest {
  level?: number;
  score?: number;
  snake?: Point[];
  direction?: Direction;
  obstacles?: Point[];
  powerups?: PowerUp[];
}

export interface LeaderboardEntry {
  id: string;
  userId: string;
  username: string;
  score: number;
  level: number;
  createdAt: string;
}

export interface LeaderboardSubmitRequest {
  score: number;
  level: number;
}