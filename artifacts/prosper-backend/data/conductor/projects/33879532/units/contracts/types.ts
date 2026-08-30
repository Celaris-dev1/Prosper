// TypeScript interfaces for Fruit Catch v2 API contracts.
// These mirror the JSON schemas in schemas/*.json.

export interface RegisterRequest {
  username: string;
  password: string;
}

export interface RegisterResponse {
  id: number;
  username: string;
  role: 'player' | 'admin';
  createdAt: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  tokenType: 'Bearer';
  expiresIn: number; // seconds
}

export interface ScoreSubmission {
  score: number;
}

export interface ScoreSubmissionResponse {
  id: number;
  userId: number;
  score: number;
  createdAt: string;
}

export interface LeaderboardEntry {
  userId: number;
  username: string;
  score: number;
  createdAt: string;
}

export interface LeaderboardResponse {
  entries: LeaderboardEntry[];
}

export interface UserScoresResponse {
  scores: ScoreSubmissionResponse[];
}

export interface ErrorResponse {
  error: string;
  message: string;
  statusCode: number;
}