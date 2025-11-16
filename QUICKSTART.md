# ComfyUI Enterprise - Quick Start Guide

Get ComfyUI Enterprise running in **under 5 minutes**!

## 🚀 Fastest Way (Docker)

```bash
# 1. Clone repository
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI

# 2. Set environment variables
cat > .env << EOF
COMFY_JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
COMFY_MASTER_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
POSTGRES_PASSWORD=change-this-password
REDIS_PASSWORD=change-this-password
GRAFANA_PASSWORD=admin
EOF

# 3. Start everything
docker-compose -f docker-compose.enterprise.yml up -d

# 4. Wait for services to initialize (60 seconds)
sleep 60

# 5. Access ComfyUI
open http://localhost:8188
```

**That's it!** 🎉

## 📦 What You Get

- ✅ ComfyUI Enterprise: http://localhost:8188
- ✅ Grafana Dashboard: http://localhost:3000 (admin/admin)
- ✅ Prometheus Metrics: http://localhost:9090
- ✅ PostgreSQL Database
- ✅ Redis Cache

## 🔧 Manual Setup (Development)

### Prerequisites

- Python 3.9+
- pip
- virtualenv (optional but recommended)

### Steps

```bash
# 1. Clone repository
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI

# 2. Run automated setup
bash scripts/setup.sh

# 3. Activate virtual environment
source venv/bin/activate

# 4. Start server
python main_enterprise.py
```

Access at: http://localhost:8188

## 🎯 Using Makefile

```bash
# Install dependencies
make install

# Run in development mode
make dev

# Run in production mode
make prod

# Run tests
make test

# Start Docker Compose
make docker-compose-up

# View logs
make docker-compose-logs

# Stop everything
make docker-compose-down
```

## 🔑 First Steps After Installation

### 1. Health Check

```bash
curl http://localhost:8188/health
```

Expected output:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "uptime_seconds": 60,
  "checks": [...]
}
```

### 2. Get Metrics

```bash
curl http://localhost:8188/metrics
```

### 3. Create JWT Token (for API access)

```bash
curl -X POST http://localhost:8188/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "your-password"
  }'
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "expires_in": 1800,
  "token_type": "Bearer"
}
```

### 4. Use Token in Requests

```bash
curl http://localhost:8188/api/workflows \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

## ⚙️ Configuration

### Environment Variables

Edit `.env` file:

```bash
# Security
COMFY_JWT_SECRET=your-secret-key
COMFY_MASTER_KEY=your-master-key

# Server
COMFY_ENV=development
COMFY_DEBUG=true
COMFY_HOST=0.0.0.0
COMFY_PORT=8188

# Database
COMFY_DATABASE_URL=postgresql://user:password@localhost:5432/comfyui

# Redis
COMFY_REDIS_ENABLED=true
COMFY_REDIS_URL=redis://localhost:6379/0

# Rate Limiting
COMFY_RATE_LIMIT_ENABLED=true
COMFY_RATE_LIMIT_DEFAULT=60

# Logging
COMFY_LOG_LEVEL=INFO
COMFY_LOG_FORMAT=json
```

### YAML Configuration

For environment-specific configs, edit:
- `enterprise/config/environments/development.yaml`
- `enterprise/config/environments/production.yaml`

## 🐳 Docker Commands

```bash
# Build image
make docker-build

# Run container
make docker-run

# Start all services
make docker-compose-up

# View logs
make docker-compose-logs

# Restart services
make docker-compose-restart

# Stop everything
make docker-compose-down
```

## ☸️ Kubernetes Deployment

```bash
# Deploy to Kubernetes
make k8s-deploy

# Check status
make k8s-status

# View logs
make k8s-logs

# Scale deployment
make k8s-scale REPLICAS=5

# Delete deployment
make k8s-delete
```

## 📊 Monitoring

### Grafana Dashboard

1. Access: http://localhost:3000
2. Login: admin / admin (change on first login)
3. Dashboards are pre-configured

### Prometheus

1. Access: http://localhost:9090
2. Query metrics: `comfyui_requests_total`

### Key Metrics

- `comfyui_requests_total` - Total HTTP requests
- `comfyui_request_duration` - Request duration histogram
- `comfyui_active_users` - Current active users
- `comfyui_errors_total` - Total errors
- `comfyui_cache_hits` - Cache hit rate

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific tests
pytest tests-unit/enterprise/test_auth.py -v

# Run with coverage
pytest --cov=enterprise --cov-report=html

# View coverage report
open htmlcov/index.html
```

## 🔍 Troubleshooting

### Port Already in Use

```bash
# Check what's using port 8188
lsof -i :8188

# Or use different port
COMFY_PORT=8189 python main_enterprise.py
```

### Database Connection Error

```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# Check logs
docker logs comfyui-postgres

# Restart database
docker-compose restart postgres
```

### Redis Connection Error

```bash
# Check if Redis is running
docker ps | grep redis

# Test connection
redis-cli ping

# Restart Redis
docker-compose restart redis
```

### Out of Memory

```bash
# Check memory usage
docker stats

# Increase memory limit in docker-compose.yml
# Or enable lowvram mode:
COMFY_LOWVRAM=true python main_enterprise.py
```

## 📚 Next Steps

1. **Read Documentation**
   - [Architecture Guide](./docs/ENTERPRISE_ARCHITECTURE.md)
   - [Deployment Guide](./docs/DEPLOYMENT_GUIDE.md)
   - [Enterprise README](./ENTERPRISE_README.md)

2. **Configure Security**
   - Change default passwords
   - Generate strong JWT secret
   - Setup TLS/SSL certificates

3. **Setup Monitoring**
   - Configure Grafana dashboards
   - Setup alerting rules
   - Configure log aggregation

4. **Performance Tuning**
   - Configure connection pool sizes
   - Enable Redis caching
   - Optimize database queries

5. **Production Deployment**
   - Follow deployment guide
   - Setup CI/CD pipeline
   - Configure backups

## 🆘 Getting Help

- Documentation: `./docs/`
- Issues: GitHub Issues
- Examples: `./examples/` (coming soon)

## 📝 Useful Commands Cheat Sheet

```bash
# Development
make dev                    # Run development server
make test                   # Run tests
make lint                   # Run linters
make format                 # Format code

# Docker
make docker-compose-up      # Start all services
make docker-compose-down    # Stop all services
make docker-compose-logs    # View logs

# Health Checks
curl localhost:8188/health  # Liveness
curl localhost:8188/ready   # Readiness
curl localhost:8188/metrics # Metrics

# Kubernetes
make k8s-deploy             # Deploy
make k8s-status             # Status
make k8s-logs               # Logs

# Utilities
make clean                  # Clean temp files
make create-env             # Create .env file
make generate-secret        # Generate secret key
make check-ports            # Check port availability
```

## 🎉 Success!

You now have a fully functional ComfyUI Enterprise installation!

- API: http://localhost:8188
- Metrics: http://localhost:8188/metrics
- Health: http://localhost:8188/health
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090

**Happy workflow building!** 🚀
