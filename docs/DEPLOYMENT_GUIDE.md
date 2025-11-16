# ComfyUI Enterprise Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Development Deployment](#development-deployment)
3. [Docker Deployment](#docker-deployment)
4. [Kubernetes Deployment](#kubernetes-deployment)
5. [Cloud Deployments](#cloud-deployments)
6. [Production Checklist](#production-checklist)
7. [Monitoring Setup](#monitoring-setup)
8. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

**Minimum:**
- 4 CPU cores
- 8GB RAM
- 50GB disk space
- Python 3.9+

**Recommended (Production):**
- 8+ CPU cores
- 16GB+ RAM
- 100GB+ SSD
- GPU (NVIDIA with CUDA support)

### Software Requirements

- Python 3.9 or higher
- PostgreSQL 13+ (recommended for production)
- Redis 6+ (optional but recommended)
- Docker & Docker Compose (for container deployment)
- Kubernetes 1.25+ (for K8s deployment)

## Development Deployment

### 1. Clone and Setup

```bash
# Clone repository
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-enterprise.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

Minimum `.env` configuration:
```bash
COMFY_ENV=development
COMFY_DEBUG=true
COMFY_JWT_SECRET=change-this-secret-key
COMFY_DATABASE_URL=sqlite:///./comfyui.db
```

### 3. Initialize Database

```bash
# Run migrations
alembic upgrade head
```

### 4. Start Application

```bash
# Development mode
python main.py

# Or with enterprise features
python main_enterprise.py
```

Access at: `http://localhost:8188`

## Docker Deployment

### 1. Create Dockerfile

```dockerfile
# Dockerfile.enterprise
FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    wget \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy and install Python dependencies
COPY requirements.txt requirements-enterprise.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-enterprise.txt

# Copy application code
COPY . .

# Create directories
RUN mkdir -p models/checkpoints models/vae input output

# Expose port
EXPOSE 8188

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s \
  CMD python -c "import requests; requests.get('http://localhost:8188/health')"

# Start application
CMD ["python", "main_enterprise.py"]
```

### 2. Create Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  comfyui:
    build:
      context: .
      dockerfile: Dockerfile.enterprise
    ports:
      - "8188:8188"
    environment:
      - COMFY_ENV=production
      - COMFY_DATABASE_URL=postgresql://comfyui:password@postgres:5432/comfyui
      - COMFY_REDIS_URL=redis://redis:6379/0
      - COMFY_JWT_SECRET=${JWT_SECRET}
    volumes:
      - ./models:/app/models
      - ./input:/app/input
      - ./output:/app/output
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=comfyui
      - POSTGRES_USER=comfyui
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U comfyui"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./config/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./config/grafana:/etc/grafana/provisioning
    depends_on:
      - prometheus
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
  prometheus_data:
  grafana_data:
```

### 3. Deploy

```bash
# Build and start
docker-compose up -d

# Check logs
docker-compose logs -f comfyui

# Scale application
docker-compose up -d --scale comfyui=3
```

## Kubernetes Deployment

### 1. Create Namespace

```yaml
# namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: comfyui-prod
```

### 2. Create Secrets

```yaml
# secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: comfyui-secrets
  namespace: comfyui-prod
type: Opaque
stringData:
  jwt-secret: "your-super-secret-jwt-key"
  database-url: "postgresql://user:password@postgres:5432/comfyui"
  redis-url: "redis://redis:6379/0"
  master-key: "your-encryption-master-key"
```

### 3. Create ConfigMap

```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: comfyui-config
  namespace: comfyui-prod
data:
  COMFY_ENV: "production"
  COMFY_DEBUG: "false"
  COMFY_LOG_LEVEL: "INFO"
  COMFY_METRICS_ENABLED: "true"
```

### 4. Create Deployment

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: comfyui
  namespace: comfyui-prod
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
        image: your-registry/comfyui-enterprise:latest
        ports:
        - containerPort: 8188
          name: http
        envFrom:
        - configMapRef:
            name: comfyui-config
        env:
        - name: COMFY_JWT_SECRET
          valueFrom:
            secretKeyRef:
              name: comfyui-secrets
              key: jwt-secret
        - name: COMFY_DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: comfyui-secrets
              key: database-url
        - name: COMFY_REDIS_URL
          valueFrom:
            secretKeyRef:
              name: comfyui-secrets
              key: redis-url
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "8Gi"
            cpu: "4"
        livenessProbe:
          httpGet:
            path: /health
            port: 8188
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8188
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
```

### 5. Create Service

```yaml
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: comfyui-service
  namespace: comfyui-prod
spec:
  selector:
    app: comfyui
  ports:
  - port: 80
    targetPort: 8188
    protocol: TCP
  type: ClusterIP
```

### 6. Create Ingress

```yaml
# ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: comfyui-ingress
  namespace: comfyui-prod
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - comfyui.yourdomain.com
    secretName: comfyui-tls
  rules:
  - host: comfyui.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: comfyui-service
            port:
              number: 80
```

### 7. Deploy to Kubernetes

```bash
# Apply configurations
kubectl apply -f namespace.yaml
kubectl apply -f secrets.yaml
kubectl apply -f configmap.yaml
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl apply -f ingress.yaml

# Check status
kubectl get pods -n comfyui-prod
kubectl logs -f deployment/comfyui -n comfyui-prod

# Scale deployment
kubectl scale deployment/comfyui --replicas=5 -n comfyui-prod
```

## Production Checklist

### Security

- [ ] Strong JWT secret (32+ characters)
- [ ] Master encryption key configured
- [ ] TLS/SSL certificates installed
- [ ] Database credentials in secrets
- [ ] API keys rotated regularly
- [ ] Rate limiting enabled
- [ ] CORS properly configured
- [ ] Firewall rules configured

### Performance

- [ ] Database connection pooling configured
- [ ] Redis caching enabled
- [ ] Image/file storage optimized
- [ ] GPU properly configured
- [ ] Resource limits set
- [ ] Horizontal autoscaling configured

### Monitoring

- [ ] Structured logging enabled
- [ ] Prometheus metrics exposed
- [ ] Grafana dashboards configured
- [ ] Health checks responding
- [ ] Alerts configured
- [ ] Log aggregation setup

### Backup & Recovery

- [ ] Database backups automated
- [ ] Model files backed up
- [ ] Configuration backed up
- [ ] Disaster recovery plan documented
- [ ] Backup restoration tested

### Documentation

- [ ] Architecture documented
- [ ] Deployment process documented
- [ ] Runbooks created
- [ ] Emergency contacts listed
- [ ] Troubleshooting guide available

## Monitoring Setup

### Prometheus Configuration

```yaml
# config/prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'comfyui'
    static_configs:
      - targets: ['comfyui:8188']
    metrics_path: '/metrics'
```

### Grafana Dashboard

Import dashboard from `config/grafana/dashboards/comfyui.json`

Key metrics to monitor:
- Request rate
- Response time (p50, p95, p99)
- Error rate
- Active users
- Memory/CPU usage
- Database connection pool
- Cache hit rate

## Troubleshooting

### Application Won't Start

```bash
# Check logs
docker-compose logs comfyui
# or
kubectl logs -f deployment/comfyui -n comfyui-prod

# Common issues:
# 1. Database not accessible
# 2. Missing environment variables
# 3. Port already in use
# 4. Insufficient permissions
```

### High Memory Usage

```bash
# Check current usage
docker stats
# or
kubectl top pods -n comfyui-prod

# Solutions:
# 1. Reduce batch size
# 2. Enable lowvram mode
# 3. Increase swap
# 4. Scale horizontally
```

### Database Connection Errors

```bash
# Test database connectivity
psql -h localhost -U comfyui -d comfyui

# Check connection pool
# Look for "connection pool exhausted" in logs

# Solutions:
# 1. Increase pool size
# 2. Check max connections in PostgreSQL
# 3. Enable connection pooling (PgBouncer)
```

### Performance Issues

```bash
# Profile application
python -m cProfile -o profile.stats main_enterprise.py

# Analyze profile
python -m pstats profile.stats

# Check slow queries
# Enable PostgreSQL slow query log

# Solutions:
# 1. Add database indexes
# 2. Enable Redis caching
# 3. Optimize workflow
# 4. Use CDN for static files
```

---

For additional help, consult the [Architecture Guide](./ENTERPRISE_ARCHITECTURE.md) or [Troubleshooting Guide](./TROUBLESHOOTING.md).
