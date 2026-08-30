// Shared TypeScript types for Flappy Orbit contracts.
// These mirror the JSON schemas in openapi.yaml and are used by client and server.

export type Role = 'player' | 'admin';

export interface User {
  id: number;
  username: string;
  role: Role;
}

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

export interface ScoreSubmission {
  score: number;
}

export interface Score {
  id: number;
  userId: number;
  score: number;
  createdAt: string; // ISO 8601
}

export interface LeaderboardEntry {
  username: string;
  score: number;
  rank: number;
}

export interface ErrorResponse {
  message: string;
  code?: number;
}

// JWT payload (decoded)
export interface JwtPayload {
  sub: number;          // user id
  username: string;
  role: Role;
  iat: number;
  exp: number;
  iss: string;
  aud: string;
}