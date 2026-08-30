export interface User {
  id: number;
  username: string;
  email: string;
  role: 'player' | 'admin';
  created_at: string; // ISO date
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

export interface RefreshRequest {
  refresh_token: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface Score {
  id: number;
  user_id: number;
  score: number;
  created_at: string;
}

export interface ScoreSubmission {
  score: number;
}

export interface UserUpdate {
  email?: string;
  password?: string;
}

export interface ErrorResponse {
  code: string;
  message: string;
}