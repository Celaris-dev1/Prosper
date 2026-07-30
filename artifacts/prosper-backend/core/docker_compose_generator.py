"""Docker Compose Generator for different scopes (CC2-5)
Enhanced to produce complete multi-server config with 4 services for epic scope.
"""
from typing import Dict, List, Optional
from core.gdd_parser import GDDBuildSpec, ServerService


def generate_docker_compose(title: str, scope: str = "medium", server_count: int = 1) -> str:
    """Generate docker-compose.yml based on game scope.
    Epic scope: 4 services (one per server), Large: 3, Medium: 2, Small: 1
    """
    slug = title.lower().replace(" ", "-")
    
    # Define services based on scope
    if scope == "epic" or server_count >= 4:
        services = _generate_epic_services(slug)
    elif scope == "large" or server_count >= 3:
        services = _generate_large_services(slug)
    elif scope == "medium" or server_count >= 2:
        services = _generate_medium_services(slug)
    else:
        services = _generate_small_services(slug)
    
    yaml_content = f"""version: "3.9"
services:\n"""
    yaml_content += services
    yaml_content += """\nvolumes:
  game-data:
  redis-data:
  postgres-data:
"""
    return yaml_content


def _generate_epic_services(slug: str) -> str:
    """4 services for epic scope - one per server"""
    return """  auth-service:
    build: ./server/auth
    ports:
      - "3001:3001"
    environment:
      - NODE_ENV=production
      - PORT=3001
      - JWT_SECRET=${JWT_SECRET}
      - DATABASE_URL=postgresql://prosper:${POSTGRES_PASSWORD}@postgres:5432/auth
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

  world-service:
    build: ./server/world
    ports:
      - "3002:3002"
    environment:
      - NODE_ENV=production
      - PORT=3002
      - JWT_SECRET=${JWT_SECRET}
      - DATABASE_URL=postgresql://prosper:${POSTGRES_PASSWORD}@postgres:5432/world
      - AUTH_SERVICE_URL=http://auth-service:3001
    depends_on:
      - postgres
      - redis
      - auth-service
    restart: unless-stopped

  persistence-service:
    build: ./server/persistence
    ports:
      - "3003:3003"
    environment:
      - NODE_ENV=production
      - PORT=3003
      - JWT_SECRET=${JWT_SECRET}
      - DATABASE_URL=postgresql://prosper:${POSTGRES_PASSWORD}@postgres:5432/persistence
    depends_on:
      - postgres
    restart: unless-stopped

  game-service:
    build: ./server/game
    ports:
      - "3004:3004"
    environment:
      - NODE_ENV=production
      - PORT=3004
      - JWT_SECRET=${JWT_SECRET}
      - AUTH_SERVICE_URL=http://auth-service:3001
      - WORLD_SERVICE_URL=http://world-service:3002
      - PERSISTENCE_SERVICE_URL=http://persistence-service:3003
    depends_on:
      - postgres
      - redis
      - auth-service
      - world-service
      - persistence-service
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=prosper
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-prosper_dev_password}
      - POSTGRES_DB=prosper
    volumes:
      - postgres-data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U prosper"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
"""


def _generate_large_services(slug: str) -> str:
    """3 services for large scope"""
    return """  backend:
    build: ./server
    ports:
      - "${PORT:-3002}:3002"
    environment:
      - NODE_ENV=production
      - PORT=3002
      - JWT_SECRET=${JWT_SECRET}
      - DATABASE_URL=postgresql://prosper:${POSTGRES_PASSWORD}@postgres:5432/prosper
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=prosper
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-prosper_dev_password}
      - POSTGRES_DB=prosper
    volumes:
      - postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U prosper"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
"""


def _generate_medium_services(slug: str) -> str:
    """2 services for medium scope"""
    return """  backend:
    build: ./server
    ports:
      - "${PORT:-3002}:3002"
    environment:
      - NODE_ENV=production
      - PORT=3002
      - JWT_SECRET=${JWT_SECRET}
      - DATABASE_URL=${DATABASE_URL:-./data/game.db}
    volumes:
      - game-data:/app/data
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=prosper
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-prosper_dev_password}
      - POSTGRES_DB=prosper
    volumes:
      - postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U prosper"]
      interval: 10s
      timeout: 5s
      retries: 5
"""


def _generate_small_services(slug: str) -> str:
    """1 service for small scope"""
    return """  game-server:
    build: ./server
    ports:
      - "${PORT:-3002}:3002"
    environment:
      - NODE_ENV=production
      - PORT=3002
      - JWT_SECRET=${JWT_SECRET}
      - DATABASE_URL=${DATABASE_URL:-./data/game.db}
    volumes:
      - game-data:/app/data
    restart: unless-stopped
"""
