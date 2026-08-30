/**
 * TypeScript type definitions for the Small Test Breakout API.
 * These mirror the JSON schemas defined in the contracts unit.
 */

export interface RegisterRequest {
  username: string;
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

export interface User {
  id: number;
  username: string;
  role: 'player' | 'admin';
  createdAt: string;
}

export interface ScoreSubmission {
  score: number;
}

export interface Score {
  id: number;
  userId: number;
  score: number;
  createdAt: string;
}

export interface LeaderboardEntry {
  username: string;
  score: number;
  rank: number;
}

export interface Error {
  message: string;
  code: string;
}