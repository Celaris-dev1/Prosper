/**
 * TypeScript contracts for the Void Patrol Space Shooter API.
 * These types mirror the JSON schemas and are used by client and server code.
 */

export type Role = 'player' | 'admin';

export interface User {
  id: string;
  username: string;
  email: string;
  role: Role;
  created_at: string; // ISO 8601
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

export interface AuthResponse {
  token: string;
  user: User;
}

export interface ScoreSubmitRequest {
  score: number;
  level: number;
}

export interface Score {
  id: string;
  user_id: string;
  score: number;
  level: number;
  created_at: string;
}

export interface ScoreResponse {
  score: Score;
}

export interface LeaderboardEntry {
  username: string;
  score: number;
  level: number;
  created_at: string;
}

export interface LeaderboardResponse {
  scores: LeaderboardEntry[];
}

export interface ErrorResponse {
  error: string;
  message: string;
  status: number;
}