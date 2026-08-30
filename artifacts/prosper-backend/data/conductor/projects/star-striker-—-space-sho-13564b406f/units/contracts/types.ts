/**
 * TypeScript type definitions for Star Striker API contracts.
 * These mirror the JSON schemas in schemas/ and the OpenAPI spec.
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
  player: Player;
}

export interface Player {
  id: string; // UUID
  username: string;
  createdAt: string; // ISO date-time
}

export interface ScoreSubmission {
  score: number;
  level: number;
}

export interface Score {
  id: string; // UUID
  playerId: string; // UUID
  score: number;
  level: number;
  createdAt: string; // ISO date-time
}

export interface LeaderboardEntry {
  playerId: string; // UUID
  username: string;
  score: number;
  rank: number;
}

export interface ErrorResponse {
  code: string;
  message: string;
}

// Security-related types (from security.schema.json)
export interface JwtConfig {
  secret: string;
  expiresIn: string;
  issuer: string;
  audience: string;
}

export interface RateLimitConfig {
  windowMs: number;
  max: number;
}

export interface RateLimits {
  auth: RateLimitConfig;
  scores: RateLimitConfig;
  leaderboard: RateLimitConfig;
}

export type Role = 'player' | 'admin';

export interface RbacConfig {
  roles: Role[];
  permissions: {
    player: string[];
    admin: string[];
  };
}

export interface SecurityConfig {
  jwt: JwtConfig;
  rateLimits: RateLimits;
  rbac: RbacConfig;
}