#!/bin/bash
# Health check script for ComfyUI Enterprise
# Can be used in Docker, Kubernetes, or monitoring systems

set -e

HOST="${COMFY_HOST:-localhost}"
PORT="${COMFY_PORT:-8188}"
TIMEOUT="${HEALTH_CHECK_TIMEOUT:-10}"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

check_endpoint() {
    local endpoint=$1
    local name=$2

    if curl -sf --max-time "$TIMEOUT" "http://${HOST}:${PORT}${endpoint}" > /dev/null; then
        echo -e "${GREEN}✓ $name${NC}"
        return 0
    else
        echo -e "${RED}✗ $name${NC}"
        return 1
    fi
}

echo "ComfyUI Enterprise Health Check"
echo "================================"
echo "Host: $HOST:$PORT"
echo ""

EXIT_CODE=0

# Check liveness
if ! check_endpoint "/health" "Liveness"; then
    EXIT_CODE=1
fi

# Check readiness
if ! check_endpoint "/ready" "Readiness"; then
    EXIT_CODE=1
fi

# Check metrics endpoint
if ! check_endpoint "/metrics" "Metrics"; then
    echo -e "${YELLOW}⚠ Metrics (non-critical)${NC}"
fi

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}All health checks passed${NC}"
else
    echo -e "${RED}Some health checks failed${NC}"
fi

exit $EXIT_CODE
