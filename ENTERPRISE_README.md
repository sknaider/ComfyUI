# ComfyUI Enterprise Edition

Production-ready enterprise features for ComfyUI with enhanced security, observability, and scalability.

## 🚀 Features

### Security
- ✅ **JWT Authentication** - Secure token-based authentication with refresh tokens
- ✅ **API Key Management** - Secure API keys with rotation and expiration
- ✅ **RBAC** - Role-Based Access Control with fine-grained permissions
- ✅ **Secrets Management** - Encrypted secrets storage with Vault/AWS integration
- ✅ **Input Validation** - Comprehensive validation against XSS, SQL injection, path traversal
- ✅ **Rate Limiting** - Token bucket and sliding window rate limiting

### Observability
- ✅ **Structured Logging** - JSON logs with correlation IDs and context
- ✅ **Prometheus Metrics** - Counters, gauges, histograms for monitoring
- ✅ **Health Checks** - Kubernetes-compatible liveness/readiness probes
- ✅ **Distributed Tracing** - Request tracing across services
- ✅ **Audit Logging** - Complete request/response audit trail

### Infrastructure
- ✅ **PostgreSQL Support** - Production-grade database with connection pooling
- ✅ **Redis Caching** - Distributed caching layer
- ✅ **Error Handling** - Standardized error responses and recovery
- ✅ **Configuration Management** - Environment-based config with validation

### Developer Experience
- ✅ **OpenAPI Documentation** - Auto-generated API documentation
- ✅ **Type Safety** - Full type hints and Pydantic validation
- ✅ **Testing** - Comprehensive test suite with high coverage
- ✅ **CI/CD Ready** - Docker, Kubernetes, and cloud deployment support

## 📦 Installation

### Prerequisites
- Python 3.9+
- PostgreSQL 13+ (optional, SQLite works for development)
- Redis 6+ (optional)

### Install Dependencies

```bash
# Install base ComfyUI
pip install -r requirements.txt

# Install enterprise dependencies
pip install -r requirements-enterprise.txt
```

### Configuration

1. Copy environment template:
```bash
cp .env.example .env
```

2. Edit `.env` with your configuration:
```bash
# Required
COMFY_JWT_SECRET=your-super-secret-key-here
COMFY_MASTER_KEY=your-encryption-key-here

# Optional
COMFY_DATABASE_URL=postgresql://user:password@localhost:5432/comfyui
COMFY_REDIS_URL=redis://localhost:6379/0
COMFY_REDIS_ENABLED=true
```

3. Or use environment-specific YAML:
```bash
# Development
COMFY_ENV=development

# Production
COMFY_ENV=production
```

## 🏃 Quick Start

### Development Mode

```python
from enterprise.config import load_settings
from enterprise.observability import setup_structured_logging
from enterprise.auth import JWTManager
from enterprise.security import RateLimiter

# Load settings
settings = load_settings()

# Setup logging
setup_structured_logging(
    level=settings.log_level,
    format_json=settings.log_format == "json"
)

# Initialize JWT
jwt_manager = JWTManager(
    secret_key=settings.jwt_secret,
    access_token_expire_minutes=settings.jwt_access_token_expire_minutes
)

# Create tokens
token_pair = jwt_manager.create_token_pair(
    user_id="user123",
    email="user@example.com",
    roles=["user"]
)

print(f"Access token: {token_pair.access_token}")
print(f"Refresh token: {token_pair.refresh_token}")
```

### Production Deployment

See [DEPLOYMENT.md](./docs/DEPLOYMENT.md) for complete deployment guides.

## 📖 Documentation

### Core Concepts

- [Architecture Overview](./docs/ARCHITECTURE.md)
- [Security Guide](./docs/SECURITY.md)
- [Configuration Reference](./docs/CONFIGURATION.md)
- [API Documentation](./docs/API.md)

### Guides

- [Deployment Guide](./docs/DEPLOYMENT.md)
- [Monitoring Guide](./docs/MONITORING.md)
- [Troubleshooting](./docs/TROUBLESHOOTING.md)
- [Migration Guide](./docs/MIGRATION.md)

## 🔒 Security

### Authentication

#### JWT Tokens

```python
from enterprise.auth import JWTManager

jwt_manager = JWTManager(secret_key="your-secret")

# Create access token
access_token = jwt_manager.create_access_token(
    user_id="user123",
    roles=["admin"]
)

# Verify token
payload = jwt_manager.verify_token(access_token)
print(payload["sub"])  # user123
```

#### API Keys

```python
from enterprise.auth import APIKeyManager

api_key_manager = APIKeyManager()

# Generate API key
plain_key, key_obj = api_key_manager.generate_api_key(
    user_id="user123",
    name="Production API Key",
    expires_days=90,
    permissions=["workflow:execute", "model:read"]
)

# Save this key securely - it won't be shown again
print(f"API Key: {plain_key}")
```

### RBAC

```python
from enterprise.auth import RBACManager, Permission

rbac = RBACManager()

# Assign role to user
rbac.assign_role("user123", "admin")

# Check permission
has_perm = rbac.has_permission("user123", Permission.WORKFLOW_DELETE)
```

## 📊 Monitoring

### Metrics

```python
from enterprise.observability import get_metrics_collector

metrics = get_metrics_collector()

# Counter
counter = metrics.counter("requests_total", "Total requests")
counter.inc()

# Gauge
active_users = metrics.gauge("active_users", "Active users")
active_users.set(42)

# Histogram
latency = metrics.histogram("request_duration", "Request duration")
latency.observe(0.145)

# Timer context manager
with metrics.timer("process_image", "Image processing time"):
    # Your code here
    pass

# Export Prometheus format
print(metrics.export_prometheus())
```

### Health Checks

```python
from enterprise.observability import get_health_manager, HealthCheck, HealthStatus

health = get_health_manager()

# Register custom health check
def check_database():
    try:
        # Check database connection
        return HealthCheck(
            name="database",
            status=HealthStatus.HEALTHY,
            message="Database connection OK"
        )
    except Exception as e:
        return HealthCheck(
            name="database",
            status=HealthStatus.UNHEALTHY,
            message=str(e)
        )

health.register_health_check("database", check_database)

# Check health
result = health.check_health()
print(result)  # {"status": "healthy", "checks": [...]}
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=enterprise --cov-report=html

# Run specific test file
pytest tests-unit/enterprise/test_auth.py
```

## 🚢 Deployment

### Docker

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt requirements-enterprise.txt ./
RUN pip install -r requirements.txt -r requirements-enterprise.txt

COPY . .

ENV COMFY_ENV=production
ENV COMFY_HOST=0.0.0.0
ENV COMFY_PORT=8188

CMD ["python", "main_enterprise.py"]
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: comfyui-enterprise
spec:
  replicas: 3
  selector:
    matchLabels:
      app: comfyui
  template:
    metadata:
      labels:
        app: comfyui
    spec:
      containers:
      - name: comfyui
        image: comfyui-enterprise:latest
        ports:
        - containerPort: 8188
        env:
        - name: COMFY_ENV
          value: "production"
        - name: COMFY_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: comfyui-secrets
              key: database-url
        - name: COMFY_JWT_SECRET
          valueFrom:
            secretKeyRef:
              name: comfyui-secrets
              key: jwt-secret
        livenessProbe:
          httpGet:
            path: /health
            port: 8188
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8188
          initialDelaySeconds: 10
          periodSeconds: 5
```

## 📈 Performance

### Database Optimization

- Connection pooling configured for high concurrency
- Async operations prevent blocking
- Query optimization with proper indexes

### Caching Strategy

- Redis for distributed caching
- In-memory caching for hot paths
- Cache invalidation strategies

### Rate Limiting

- Token bucket algorithm for burst handling
- Per-user and per-IP limits
- Custom limits for API keys

## 🤝 Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines.

## 📄 License

Same as ComfyUI base project.

## 🆘 Support

- Documentation: `./docs/`
- Issues: GitHub Issues
- Enterprise Support: Contact your account manager

## 🔄 Migration from Open Source

See [MIGRATION.md](./docs/MIGRATION.md) for step-by-step migration guide.

## ⚡ Roadmap

- [ ] Multi-tenant support
- [ ] Workflow marketplace
- [ ] Advanced analytics
- [ ] GPU resource pooling
- [ ] Horizontal autoscaling
- [ ] GraphQL API
- [ ] WebAssembly custom nodes

## 📊 Comparison

| Feature | Open Source | Enterprise |
|---------|-------------|------------|
| JWT Authentication | ❌ | ✅ |
| API Keys | ❌ | ✅ |
| RBAC | ❌ | ✅ |
| Rate Limiting | ❌ | ✅ |
| Structured Logging | ❌ | ✅ |
| Prometheus Metrics | ❌ | ✅ |
| Health Checks | ❌ | ✅ |
| PostgreSQL | ❌ | ✅ |
| Redis Caching | ❌ | ✅ |
| Audit Logging | ❌ | ✅ |
| OpenAPI Docs | ❌ | ✅ |
| Enterprise Support | ❌ | ✅ |

---

**Built with ❤️ for enterprise deployments**
