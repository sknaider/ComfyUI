# ComfyUI Enterprise Architecture

## Overview

ComfyUI Enterprise extends the open-source ComfyUI with production-grade features organized into modular components.

## Architecture Layers

```
┌─────────────────────────────────────────────────────────┐
│                     API Layer                            │
│  ┌──────────┐  ┌───────────┐  ┌──────────────┐         │
│  │  REST    │  │ WebSocket │  │   GraphQL    │         │
│  │  API     │  │  Events   │  │  (Future)    │         │
│  └──────────┘  └───────────┘  └──────────────┘         │
└─────────────────────────────────────────────────────────┘
                         │
┌─────────────────────────────────────────────────────────┐
│                  Middleware Layer                        │
│  ┌─────────┐ ┌──────────┐ ┌───────────┐ ┌─────────┐   │
│  │  Auth   │ │   Rate   │ │   Audit   │ │  Error  │   │
│  │         │ │  Limit   │ │  Logging  │ │ Handler │   │
│  └─────────┘ └──────────┘ └───────────┘ └─────────┘   │
└─────────────────────────────────────────────────────────┘
                         │
┌─────────────────────────────────────────────────────────┐
│                  Business Logic                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Workflow   │  │     Model    │  │    Custom    │  │
│  │  Execution   │  │  Management  │  │    Nodes     │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                         │
┌─────────────────────────────────────────────────────────┐
│              Infrastructure Layer                        │
│  ┌──────────┐  ┌─────────┐  ┌──────────┐  ┌─────────┐ │
│  │ Database │  │  Cache  │  │  Queue   │  │ Storage │ │
│  │(PostgreS)│  │ (Redis) │  │ (Celery) │  │  (S3)   │ │
│  └──────────┘  └─────────┘  └──────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────┘
                         │
┌─────────────────────────────────────────────────────────┐
│               Observability Layer                        │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌──────────┐  │
│  │  Logs   │  │ Metrics │  │ Traces  │  │  Health  │  │
│  │ (JSON)  │  │(Prometh)│  │(Jaeger) │  │  Checks  │  │
│  └─────────┘  └─────────┘  └─────────┘  └──────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Component Breakdown

### 1. Authentication & Authorization

**Location:** `enterprise/auth/`

#### JWT Manager
- Access and refresh tokens
- Configurable expiration
- Token revocation
- HS256/RS256 algorithms

#### API Key Manager
- Secure key generation
- Key rotation
- Per-key permissions
- Usage tracking

#### RBAC Manager
- Role-based permissions
- Permission inheritance
- System and custom roles
- Dynamic role assignment

**Flow:**
```
Request → Auth Middleware → JWT/API Key Validation → User Context → Handler
```

### 2. Security

**Location:** `enterprise/security/`

#### Secrets Manager
- Encrypted storage
- Environment variable loading
- Vault/AWS integration
- Rotation support

#### Input Validator
- Path traversal prevention
- XSS/SQL injection detection
- Type validation
- Pattern matching

#### Rate Limiter
- Token bucket algorithm
- Sliding window algorithm
- Per-user/IP limits
- Burst handling

**Flow:**
```
Request → Input Validation → Rate Limit Check → Business Logic
```

### 3. Observability

**Location:** `enterprise/observability/`

#### Structured Logger
- JSON output
- Correlation IDs
- Context injection
- Performance tracking

#### Metrics Collector
- Prometheus format
- Counters, gauges, histograms
- Custom metrics
- Label support

#### Health Checks
- Liveness probes
- Readiness probes
- System resource monitoring
- Dependency checks

#### Tracing Manager
- Distributed tracing
- Span creation
- Jaeger export
- Function decoration

**Flow:**
```
Request → Trace ID Generation → Span Creation → Logging/Metrics → Export
```

### 4. Error Handling

**Location:** `enterprise/errors/`

#### Custom Exceptions
- Standardized error codes
- HTTP status mapping
- Error details
- Serialization

#### Error Handlers
- Global error middleware
- Stack trace control
- Error logging
- Response formatting

**Flow:**
```
Exception → Error Handler → Log Error → Standardized Response
```

### 5. Configuration

**Location:** `enterprise/config/`

#### Settings Manager
- Pydantic validation
- Environment-based config
- YAML file support
- Type safety

**Loading Priority:**
1. Environment variables (highest)
2. .env file
3. YAML config file
4. Default values (lowest)

### 6. Database

**Location:** `enterprise/database/`

#### PostgreSQL Adapter
- Async operations
- Connection pooling
- Transaction management
- Health checking

**Connection Pool:**
- QueuePool for PostgreSQL
- NullPool for SQLite
- Configurable size and overflow

### 7. Cache

**Location:** `enterprise/cache/`

#### Redis Cache
- Key-value storage
- TTL support
- Async operations
- JSON serialization

**Caching Strategy:**
- Cache-aside pattern
- Write-through for critical data
- TTL-based expiration

### 8. Middleware

**Location:** `enterprise/middleware/`

#### Auth Middleware
- JWT validation
- API key validation
- User context injection
- Public path exemptions

#### Rate Limit Middleware
- Request counting
- Rate enforcement
- Response headers
- Retry-After header

#### Audit Middleware
- Request logging
- Response logging
- Timing information
- Sensitive data redaction

**Middleware Stack:**
```
Request
  → Audit (start)
  → Auth
  → Rate Limit
  → Error Handler
  → Business Logic
  → Audit (end)
  → Response
```

## Data Flow

### Request Flow

```
1. Client Request
   ↓
2. Audit Middleware (log request)
   ↓
3. Auth Middleware (validate token)
   ↓
4. Rate Limit Middleware (check limit)
   ↓
5. Error Handler Middleware (try/catch)
   ↓
6. Business Logic Handler
   ↓
7. Response
   ↓
8. Audit Middleware (log response)
   ↓
9. Client Response
```

### Authentication Flow

```
1. Client → POST /auth/login {email, password}
   ↓
2. Validate credentials
   ↓
3. JWT Manager → Create access + refresh tokens
   ↓
4. Return {access_token, refresh_token, expires_in}
   ↓
5. Client stores tokens
   ↓
6. Subsequent requests → Authorization: Bearer <access_token>
   ↓
7. Auth Middleware validates token
   ↓
8. Inject user context into request
```

### Metric Collection Flow

```
1. Event occurs (request, error, etc.)
   ↓
2. Metrics Collector → Record metric
   ↓
3. Store in memory with labels
   ↓
4. Prometheus scrapes /metrics endpoint
   ↓
5. Metrics exported in Prometheus format
   ↓
6. Grafana visualizes metrics
```

## Security Architecture

### Defense in Depth

```
Layer 1: Network (Firewall, VPN)
Layer 2: TLS/SSL (Encrypted transport)
Layer 3: Authentication (JWT/API Keys)
Layer 4: Authorization (RBAC)
Layer 5: Input Validation (XSS, SQLi prevention)
Layer 6: Rate Limiting (DoS prevention)
Layer 7: Audit Logging (Detection)
```

### Secrets Management

```
Application Code
       ↓
Secrets Manager
       ↓
   ┌──────────────┬──────────────┬──────────────┐
   │              │              │              │
Environment   Encrypted     HashiCorp     AWS Secrets
Variables     File         Vault         Manager
```

## Scalability Architecture

### Horizontal Scaling

```
          Load Balancer
                │
    ┌───────────┼───────────┐
    │           │           │
ComfyUI-1   ComfyUI-2   ComfyUI-3
    │           │           │
    └───────────┼───────────┘
                │
        ┌───────┴───────┐
        │               │
    PostgreSQL       Redis
    (Primary)       (Cache)
```

### Database Scaling

```
Application Servers
        │
        ↓
Connection Pool
        │
    ┌───┴───┐
    │       │
Primary   Replica(s)
(Write)   (Read)
```

## Monitoring Architecture

```
Application
    │
    ├→ Structured Logs → Elasticsearch → Kibana
    │
    ├→ Metrics → Prometheus → Grafana
    │
    ├→ Traces → Jaeger
    │
    └→ Health Checks → Kubernetes
```

## Deployment Architectures

### Single Server (Development)

```
┌─────────────────────────┐
│   ComfyUI Enterprise    │
│  ┌──────────────────┐   │
│  │   Application    │   │
│  └──────────────────┘   │
│  ┌──────────────────┐   │
│  │   SQLite DB      │   │
│  └──────────────────┘   │
└─────────────────────────┘
```

### Multi-Server (Production)

```
┌──────────────────┐
│  Load Balancer   │
└────────┬─────────┘
         │
    ┌────┴────┐
    │         │
┌───┴───┐ ┌──┴────┐
│ App 1 │ │ App 2 │
└───┬───┘ └───┬───┘
    │         │
    └────┬────┘
         │
┌────────┴─────────┐
│   PostgreSQL     │
│   (Primary)      │
└──────────────────┘
         │
┌────────┴─────────┐
│   Redis Cluster  │
└──────────────────┘
```

### Kubernetes (Cloud-Native)

```
Kubernetes Cluster
├── Namespace: comfyui-prod
│   ├── Deployment: comfyui (replicas: 3)
│   ├── Service: comfyui-service
│   ├── Ingress: comfyui-ingress
│   ├── ConfigMap: comfyui-config
│   ├── Secret: comfyui-secrets
│   └── HPA: comfyui-autoscaler
├── Namespace: databases
│   ├── StatefulSet: postgres
│   └── StatefulSet: redis
└── Namespace: monitoring
    ├── Deployment: prometheus
    ├── Deployment: grafana
    └── Deployment: jaeger
```

## Performance Considerations

### Async I/O
- All database operations async
- Non-blocking request handling
- AsyncIO event loop

### Connection Pooling
- Database connection reuse
- Configurable pool size
- Connection lifecycle management

### Caching Strategy
- Redis for distributed cache
- In-memory for hot data
- Cache-aside pattern

### Rate Limiting
- Token bucket for burst handling
- Sliding window for smooth limits
- In-memory state (Redis for distributed)

## Future Enhancements

1. **Multi-tenancy**
   - Tenant isolation
   - Per-tenant databases
   - Resource quotas

2. **Workflow Marketplace**
   - Workflow sharing
   - Version control
   - Marketplace API

3. **Advanced Analytics**
   - Usage analytics
   - Performance insights
   - Cost tracking

4. **GPU Resource Pooling**
   - Shared GPU pool
   - Dynamic allocation
   - Queue management

5. **Horizontal Autoscaling**
   - CPU-based scaling
   - Queue-based scaling
   - Predictive scaling
