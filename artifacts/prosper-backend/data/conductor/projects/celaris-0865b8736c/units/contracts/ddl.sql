-- Celaris Database Schema
-- All tables use UUID primary keys, timestamps, and foreign keys with cascade deletes where appropriate.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'player',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Ships table
CREATE TABLE ships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(50) NOT NULL,
    class VARCHAR(20) NOT NULL CHECK (class IN ('Frigate', 'Destroyer', 'Cruiser', 'Battleship', 'Carrier', 'Mother Ship')),
    hull INTEGER NOT NULL DEFAULT 100,
    shields INTEGER NOT NULL DEFAULT 100,
    armor INTEGER NOT NULL DEFAULT 100,
    kinetic INTEGER NOT NULL DEFAULT 10,
    energy INTEGER NOT NULL DEFAULT 10,
    explosive INTEGER NOT NULL DEFAULT 10,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Combat log table
CREATE TABLE combat_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attacker_ship_id UUID NOT NULL REFERENCES ships(id) ON DELETE CASCADE,
    defender_ship_id UUID NOT NULL REFERENCES ships(id) ON DELETE CASCADE,
    weapon_type VARCHAR(20) NOT NULL CHECK (weapon_type IN ('Kinetic', 'Energy', 'Explosive')),
    damage_dealt INTEGER NOT NULL,
    defender_hull_remaining INTEGER NOT NULL,
    victory BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Refresh tokens table (for JWT refresh)
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_ships_owner ON ships(owner_id);
CREATE INDEX idx_combat_logs_attacker ON combat_logs(attacker_ship_id);
CREATE INDEX idx_combat_logs_defender ON combat_logs(defender_ship_id);
CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_expires ON refresh_tokens(expires_at);

-- Trigger to update updated_at automatically
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_ships_updated_at BEFORE UPDATE ON ships
FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();