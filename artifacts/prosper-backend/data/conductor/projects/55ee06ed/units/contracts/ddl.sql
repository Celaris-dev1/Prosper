-- MMO v2 Database Schema

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'player',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Players table
CREATE TABLE players (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    username VARCHAR(20) NOT NULL,
    level INTEGER NOT NULL DEFAULT 1,
    xp INTEGER NOT NULL DEFAULT 0,
    health INTEGER NOT NULL DEFAULT 100,
    location_x DOUBLE PRECISION NOT NULL DEFAULT 0,
    location_y DOUBLE PRECISION NOT NULL DEFAULT 0,
    location_z DOUBLE PRECISION NOT NULL DEFAULT 0,
    faction_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id),
    FOREIGN KEY (faction_id) REFERENCES factions(id) ON DELETE SET NULL
);

-- Factions table
CREATE TABLE factions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(30) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    leader_id UUID NOT NULL REFERENCES players(id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Faction members (many-to-many)
CREATE TABLE faction_members (
    faction_id UUID NOT NULL REFERENCES factions(id) ON DELETE CASCADE,
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (faction_id, player_id)
);

-- Chat messages
CREATE TABLE chat_messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sender_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    channel VARCHAR(20) NOT NULL CHECK (channel IN ('global', 'faction', 'private')),
    message TEXT NOT NULL,
    recipient_id UUID REFERENCES players(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Combat logs
CREATE TABLE combat_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    attacker_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    defender_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    damage_dealt INTEGER NOT NULL,
    defender_health_remaining INTEGER NOT NULL,
    outcome VARCHAR(20) NOT NULL CHECK (outcome IN ('hit', 'miss', 'critical', 'defeated')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Market listings
CREATE TABLE market_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    seller_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    item_type VARCHAR(50) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    price_per_unit NUMERIC(10,2) NOT NULL CHECK (price_per_unit >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Matchmaking queue
CREATE TABLE matchmaking_queue (
    player_id UUID PRIMARY KEY REFERENCES players(id) ON DELETE CASCADE,
    mode VARCHAR(10) NOT NULL CHECK (mode IN ('pvp', 'pve')),
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- World state (singleton row)
CREATE TABLE world_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    players_online INTEGER NOT NULL DEFAULT 0,
    world_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    events JSONB NOT NULL DEFAULT '[]'
);

-- Indexes for performance
CREATE INDEX idx_players_faction ON players(faction_id);
CREATE INDEX idx_chat_messages_channel_created ON chat_messages(channel, created_at DESC);
CREATE INDEX idx_combat_logs_attacker ON combat_logs(attacker_id);
CREATE INDEX idx_combat_logs_defender ON combat_logs(defender_id);
CREATE INDEX idx_market_items_status ON market_items(status);
CREATE INDEX idx_market_items_type ON market_items(item_type);
CREATE INDEX idx_matchmaking_mode ON matchmaking_queue(mode);