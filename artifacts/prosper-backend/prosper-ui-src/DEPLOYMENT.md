# Prosper 4.0 - Production Deployment Guide

## Quick Start (Docker Compose)

```bash
# 1. Clone/extract repository
cd prosper_v4

# 2. Setup environment
cp .env.example .env
# Edit .env with your LLM provider keys

# 3. Start services
docker-compose up -d

# 4. Run migrations
docker-compose exec prosper-api alembic upgrade head

# 5. Create admin user
docker-compose exec prosper-api python -c "
from core.auth import _users, create_api_key
_users['admin']['password_hash'] = 'hashed_password'
print('Admin user ready')
"

# 6. Access
# API: http://localhost:8000
# Health: http://localhost:8000/health
# Dashboard: http://localhost
```

---

## Architecture

```
┌─────────────────────────────────────────┐
│         Nginx Reverse Proxy             │ ← Rate limit, SSL, compression
├─────────────────────────────────────────┤
│  FastAPI Backend (Prosper)              │ ← 4 workers, health checks
├──────────────┬──────────────┬───────────┤
│ PostgreSQL   │ Redis Queue  │ Conductor │ ← Database, job queue, orchestration
└──────────────┴──────────────┴───────────┘
```

---

## Production Checklist

### 🔐 Security
- [ ] Change JWT_SECRET_KEY in .env (use strong random string)
- [ ] Enable HTTPS/SSL certificates (configure in nginx.conf)
- [ ] Set CORS_ORIGINS to your domain only
- [ ] Create admin API key (`POST /auth/api-key`)
- [ ] Enable database encryption at rest
- [ ] Setup fail2ban for brute-force protection

### 📊 Database
- [ ] Run migrations: `alembic upgrade head`
- [ ] Setup PostgreSQL backups (daily)
- [ ] Enable connection pooling (20-30 connections)
- [ ] Monitor query performance
- [ ] Setup replication for HA

### 📈 Monitoring
- [ ] Setup Sentry for error tracking (set SENTRY_DSN)
- [ ] Configure Datadog/CloudWatch for metrics
- [ ] Setup log aggregation (ELK stack)
- [ ] Configure alert thresholds:
  - High error rate (>5%)
  - Queue depth (>1000 jobs)
  - Response time (p95 > 5s)

### 🚀 Performance
- [ ] Increase worker count based on CPU cores
- [ ] Configure Redis for queue caching
- [ ] Enable gzip compression in Nginx
- [ ] Setup CDN for static assets
- [ ] Use connection pooling for database

### 🔄 Scaling
- [ ] Docker: Increase `--workers` in uvicorn command
- [ ] Kubernetes: Deploy with replicas=3+
- [ ] Load balance requests across instances
- [ ] Share Redis instance across all workers

### 💾 Backups
- [ ] Database: Daily dumps to S3
- [ ] Configuration: Version control .env (encrypted)
- [ ] Artifacts: S3 with lifecycle policies
- [ ] Recovery test: Monthly restore drill

---

## Docker Compose Commands

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f prosper-api

# Stop services
docker-compose down

# Database operations
docker-compose exec postgres psql -U prosper -d prosper
docker-compose exec prosper-api alembic upgrade head

# Health check
curl http://localhost:8000/health

# Scale Prosper API (creates prosper-api_1, prosper-api_2, ...)
docker-compose up -d --scale prosper-api=3 --no-deps --build prosper-api
```

---

## Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prosper-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: prosper-api
  template:
    metadata:
      labels:
        app: prosper-api
    spec:
      containers:
      - name: prosper-api
        image: prosper:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: prosper-secrets
              key: database-url
        - name: REDIS_URL
          value: redis://redis-service:6379
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 20
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: prosper-api-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: prosper-api
```

---

## Environment Variables (Production)

```bash
# MUST change these
JWT_SECRET_KEY=<generate: openssl rand -hex 32>
DB_PASSWORD=<strong password>

# Should configure
DEEPSEEK_API_KEY=<from provider>
TOKENMIX_API_KEY=<from provider>
SENTRY_DSN=<from Sentry>

# Can keep defaults
PROSPER_ENV=production
LOG_LEVEL=INFO
RATE_LIMIT_FREE_JOBS_PER_HOUR=100
```

---

## Monitoring Endpoints

```
GET  /health              → System status
GET  /metrics/dashboard   → Full dashboard
GET  /health/llm          → Provider status
GET  /alerts              → Active alerts
GET  /queue/stats         → Job queue depth
```

---

## Troubleshooting

### API not starting
```bash
# Check logs
docker-compose logs prosper-api

# Verify environment
docker-compose exec prosper-api env | grep DATABASE_URL

# Check database connectivity
docker-compose exec prosper-api python -c "
import os
from sqlalchemy import create_engine
engine = create_engine(os.getenv('DATABASE_URL'))
print(engine.execute('SELECT 1'))
"
```

### High memory usage
```bash
# Increase Redis memory limit
# Restart worker processes periodically
# Monitor queue depth - may need more workers
```

### Slow responses
```bash
# Check database query performance
# Monitor queue depth
# Increase worker count
# Enable Redis caching
```

---

## Security Best Practices

1. **Secrets Management**: Use external service (Vault, AWS Secrets Manager)
2. **Encryption**: Enable PostgreSQL SSL connections
3. **Rate Limiting**: Already configured (see rate_limiter.py)
4. **Input Validation**: All FastAPI routes use Pydantic models
5. **CORS**: Restricted to configured origins only
6. **Logging**: Structured JSON logs for auditing
7. **API Keys**: Use strong random keys (minimum 32 chars)

---

## Performance Targets

- **API Response Time**: p95 < 200ms
- **Job Submission**: < 100ms
- **Queue Processing**: 100+ jobs/second
- **Error Rate**: < 0.1%
- **Uptime**: 99.9%

---

## Getting Help

- Documentation: https://docs.prosper.ai
- Issues: https://github.com/prosper/issues
- Discord: https://discord.gg/prosper
