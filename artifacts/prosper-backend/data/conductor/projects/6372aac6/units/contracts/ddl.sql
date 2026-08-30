-- Celaris Database Schema

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table (authentication)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username VARCHAR(30) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'player' CHECK (role IN ('admin', 'moderator', 'player')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Player profiles (extends users)
CREATE TABLE players (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    display_name VARCHAR(50) NOT NULL,
    credits DECIMAL(15,2) NOT NULL DEFAULT 1000.00,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Ship classes (static data)
CREATE TABLE ship_classes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) UNIQUE NOT NULL CHECK (name IN ('Frigate', 'Destroyer', 'Cruiser', 'Battleship', 'Carrier', 'Mother Ship')),
    hull INTEGER NOT NULL,
    shield INTEGER NOT NULL,
    armor INTEGER NOT NULL,
    kinetic INTEGER NOT NULL,
    energy INTEGER NOT NULL,
    explosive INTEGER NOT NULL
);

-- Ships owned by players
CREATE TABLE ships (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    class_id UUID NOT NULL REFERENCES ship_classes(id),
    name VARCHAR(50) NOT NULL,
    hull INTEGER NOT NULL,
    shield INTEGER NOT NULL,
    armor INTEGER NOT NULL,
    kinetic INTEGER NOT NULL,
    energy INTEGER NOT NULL,
    explosive INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Inventory items (generic)
CREATE TABLE inventory_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL CHECK (type IN ('weapon', 'shield', 'armor', 'engine', 'cargo')),
    base_price DECIMAL(15,2) NOT NULL
);

-- Player inventory
CREATE TABLE player_inventory (
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    item_id UUID NOT NULL REFERENCES inventory_items(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    PRIMARY KEY (player_id, item_id)
);

-- Market listings
CREATE TABLE market_listings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    item_id UUID NOT NULL REFERENCES inventory_items(id),
    seller_id UUID NOT NULL REFERENCES players(id),
    price DECIMAL(15,2) NOT NULL CHECK (price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Combat logs
CREATE TABLE combat_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    attacker_ship_id UUID NOT NULL REFERENCES ships(id),
    defender_ship_id UUID NOT NULL REFERENCES ships(id),
    winner_ship_id UUID NOT NULL REFERENCES ships(id),
    damage_dealt INTEGER NOT NULL,
    damage_taken INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Refresh tokens (optional, could be stored in memory)
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_ships_player_id ON ships(player_id);
CREATE INDEX idx_market_listings_item_id ON market_listings(item_id);
CREATE INDEX idx_combat_logs_attacker ON combat_logs(attacker_ship_id);
CREATE INDEX idx_combat_logs_defender ON combat_logs(defender_ship_id);
CREATE INDEX idx_refresh_tokens_user_id ON refresh_tokens(user_id);