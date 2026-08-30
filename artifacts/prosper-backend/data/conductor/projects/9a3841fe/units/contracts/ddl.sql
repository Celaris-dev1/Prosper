-- Iron Peaks Database Schema
-- PostgreSQL DDL for game backend

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Players table
CREATE TABLE players (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(30) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    display_name VARCHAR(50),
    role VARCHAR(10) NOT NULL DEFAULT 'player' CHECK (role IN ('player', 'admin')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    last_login TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT valid_username CHECK (username ~ '^[a-zA-Z0-9_]+$')
);

-- Refresh tokens table
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    is_revoked BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT valid_token CHECK (expires_at > NOW())
);

-- Routes table (climbing routes)
CREATE TABLE routes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    difficulty VARCHAR(20) NOT NULL,
    height_meters INTEGER NOT NULL CHECK (height_meters > 0),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- Scores table
CREATE TABLE scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    route_id UUID NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
    time_seconds INTEGER NOT NULL CHECK (time_seconds >= 0),
    moves INTEGER NOT NULL CHECK (moves >= 0),
    gear_collected INTEGER NOT NULL CHECK (gear_collected >= 0),
    pitons_used INTEGER NOT NULL DEFAULT 0 CHECK (pitons_used >= 0),
    ice_dodged INTEGER NOT NULL DEFAULT 0 CHECK (ice_dodged >= 0),
    score INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    rank INTEGER,
    UNIQUE(player_id, route_id)
);

-- Sessions table
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    route_id UUID NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(10) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'abandoned')),
    CONSTRAINT valid_dates CHECK (ended_at IS NULL OR ended_at > started_at)
);

-- Rate limiting table
CREATE TABLE rate_limits (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    identifier VARCHAR(255) NOT NULL,
    endpoint VARCHAR(100) NOT NULL,
    request_count INTEGER NOT NULL DEFAULT 0,
    last_request TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    reset_at TIMESTAMP WITH TIME ZONE NOT NULL,
    UNIQUE(identifier, endpoint)
);

-- Audit log table
CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID REFERENCES players(id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id UUID,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_players_username ON players(username);
CREATE INDEX idx_players_email ON players(email);
CREATE INDEX idx_scores_player_id ON scores(player_id);
CREATE INDEX idx_scores_route_id ON scores(route_id);
CREATE INDEX idx_scores_score ON scores(score DESC);
CREATE INDEX idx_scores_created_at ON scores(created_at DESC);
CREATE INDEX idx_sessions_player_id ON sessions(player_id);
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_sessions_started_at ON sessions(started_at DESC);
CREATE INDEX idx_rate_limits_identifier ON rate_limits(identifier);
CREATE INDEX idx_rate_limits_endpoint ON rate_limits(endpoint);
CREATE INDEX idx_rate_limits_reset_at ON rate_limits(reset_at);
CREATE INDEX idx_audit_log_player_id ON audit_log(player_id);
CREATE INDEX idx_audit_log_created_at ON audit_log(created_at DESC);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_players_updated_at
BEFORE UPDATE ON players
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_routes_updated_at
BEFORE UPDATE ON routes
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- Function to compute score
CREATE OR REPLACE FUNCTION compute_score(
    time_seconds INTEGER,
    moves INTEGER,
    gear_collected INTEGER,
    pitons_used INTEGER,
    ice_dodged INTEGER
) RETURNS INTEGER AS $$
DECLARE
    base_score INTEGER;
    time_bonus INTEGER;
    gear_bonus INTEGER;
    efficiency_penalty INTEGER;
    dodge_bonus INTEGER;
BEGIN
    -- Base score: 10000 points
    base_score := 10000;

    -- Time bonus: faster is better (max 5000 bonus for < 60 seconds)
    IF time_seconds <= 60 THEN
        time_bonus := 5000;
    ELSIF time_seconds <= 120 THEN
        time_bonus := 3000;
    ELSIF time_seconds <= 180 THEN
        time_bonus := 1000;
    ELSE
        time_bonus := 0;
    END IF;

    -- Gear bonus: 100 points per gear collected
    gear_bonus := gear_collected * 100;

    -- Efficiency penalty: 10 points per move
    efficiency_penalty := moves * 10;

    -- Dodge bonus: 50 points per ice dodged
    dodge_bonus := ice_dodged * 50;

    -- Pitons used: slight penalty (5 points each)
    efficiency_penalty := efficiency_penalty + (pitons_used * 5);

    RETURN GREATEST(0, base_score + time_bonus + gear_bonus + dodge_bonus - efficiency_penalty);
END;
$$ language 'plpgsql';

-- Trigger to compute score on insert
CREATE OR REPLACE FUNCTION compute_score_on_insert()
RETURNS TRIGGER AS $$
BEGIN
    NEW.score := compute_score(
        NEW.time_seconds,
        NEW.moves,
        NEW.gear_collected,
        NEW.pitons_used,
        NEW.ice_dodged
    );
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trg_compute_score
BEFORE INSERT ON scores
FOR EACH ROW
EXECUTE FUNCTION compute_score_on_insert();

-- Function to update ranks when new score is inserted
CREATE OR REPLACE FUNCTION update_score_ranks()
RETURNS TRIGGER AS $$
DECLARE
    rank_counter INTEGER;
BEGIN
    -- Update ranks for all scores on the same route
    rank_counter := 1;
    FOR score_record IN
        SELECT id FROM scores
        WHERE route_id = NEW.route_id
        ORDER BY score DESC, created_at ASC
    LOOP
        UPDATE scores
        SET rank = rank_counter
        WHERE id = score_record.id;
        rank_counter := rank_counter + 1;
    END LOOP;

    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trg_update_score_ranks
AFTER INSERT ON scores
FOR EACH ROW
EXECUTE FUNCTION update_score_ranks();