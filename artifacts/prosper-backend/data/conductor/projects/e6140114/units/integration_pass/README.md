# Coop Arena Shooter v5 - Integration

## Overview
This is the integration layer that wires all sub-systems (auth, player, combat, enemy AI, inventory, economy, balance, world) into a single FastAPI application.

## Setup

### Prerequisites
- Python 3.10+
- PostgreSQL (or any SQLAlchemy-supported DB) with a database created
- Environment variables (see below)

### Installation
1. Clone the repository.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set environment variables (see `.env` example below).
5. Run the server:
   ```bash
   python main.py
   ```

### Environment Variables
| Variable | Description | Required |
|----------|-------------|----------|
| `JWT_SECRET` | Secret key for JWT signing | Yes |
| `API_KEY` | Internal API key for service-to-service calls | Yes |
| `DATABASE_URL` | SQLAlchemy database URL (e.g., `postgresql://user:pass@localhost/db`) | Yes |
| `HOST` | Bind host (default `0.0.0.0`) | No |
| `PORT` | Bind port (default `8000`) | No |
| `DEBUG` | Enable debug mode (default `false`) | No |
| `LOG_LEVEL` | Logging level (default `INFO`) | No |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins (default `http://localhost:3000`) | No |
| `ENABLE_DOCS` | Enable Swagger UI at `/docs` (default `true`) | No |

Example `.env`:
```
JWT_SECRET=change-me
API_KEY=change-me
DATABASE_URL=postgresql://user:pass@localhost/coop_arena
```

## Deployment

### Using Docker
A `Dockerfile` and `docker-compose.yml` are provided for containerized deployment.

```bash
docker-compose up -d
```

### Manual Deployment
1. Set environment variables in your deployment environment.
2. Run with a production ASGI server:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
   ```

## Security Notes
- All endpoints (except `/health`) require JWT authentication.
- Rate limiting is applied globally (default 5 requests/minute per IP for health; sub-routers can override).
- Input validation is enforced via Pydantic models in each sub-system.
- No secrets are hardcoded; all are loaded from environment variables.
- Database access uses SQLAlchemy ORM to prevent SQL injection.

## Testing
Run integration tests:
```bash
pytest tests/
```

## API Documentation
When `ENABLE_DOCS=true`, interactive Swagger docs are available at `/docs`.