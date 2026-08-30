-- Create players table
CREATE TABLE IF NOT EXISTS players (
  id SERIAL PRIMARY KEY,
  name VARCHAR(255) NOT NULL
);

-- Create auth table for JWT tokens (simplified, in real scenarios, store hashed passwords and use secure token storage)
CREATE TABLE IF NOT EXISTS auth (
  id SERIAL PRIMARY KEY,
  username VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL
);