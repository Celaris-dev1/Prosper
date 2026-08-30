-- Snake Eater Reborn v12 – Database Schema
-- PostgreSQL dialect

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(20) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'player' CHECK (role IN ('player', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS scores (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    score INTEGER NOT NULL CHECK (score >= 0),
    game_duration INTEGER NOT NULL CHECK (game_duration >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scores_score ON scores(score DESC);
CREATE INDEX IF NOT EXISTS idx_scores_user_id ON scores(user_id);

-- Optional: game configuration table (static, but can be stored)
CREATE TABLE IF NOT EXISTS game_config (
    id SMALLINT PRIMARY KEY DEFAULT 1,
    grid_size INTEGER NOT NULL DEFAULT 20 CHECK (grid_size BETWEEN 10 AND 100),
    initial_snake_length INTEGER NOT NULL DEFAULT 3 CHECK (initial_snake_length >= 1),
    food_spawn_interval INTEGER NOT NULL DEFAULT 1000 CHECK (food_spawn_interval >= 100),
    max_score INTEGER NOT NULL DEFAULT 1000 CHECK (max_score >= 1),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO game_config (id) VALUES (1) ON CONFLICT (id) DO NOTHING;