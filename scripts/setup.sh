#!/bin/bash
# ComfyUI Enterprise - Setup Script
# Automated setup for development and production

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}"
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║                                                           ║"
echo "║         ComfyUI Enterprise Edition - Setup                ║"
echo "║                                                           ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check Python version
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
REQUIRED_VERSION="3.9"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)"; then
    echo -e "${RED}Error: Python 3.9+ required. Found: $PYTHON_VERSION${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python $PYTHON_VERSION${NC}"

# Create virtual environment
if [ ! -d "$PROJECT_ROOT/venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$PROJECT_ROOT/venv"
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${YELLOW}Virtual environment already exists${NC}"
fi

# Activate virtual environment
source "$PROJECT_ROOT/venv/bin/activate"

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip > /dev/null
echo -e "${GREEN}✓ Pip upgraded${NC}"

# Install requirements
echo "Installing requirements..."
pip install -r "$PROJECT_ROOT/requirements.txt" > /dev/null
echo -e "${GREEN}✓ Base requirements installed${NC}"

echo "Installing enterprise requirements..."
pip install -r "$PROJECT_ROOT/requirements-enterprise.txt" > /dev/null
echo -e "${GREEN}✓ Enterprise requirements installed${NC}"

# Create .env file if it doesn't exist
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    echo "Creating .env file..."
    cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"

    # Generate secrets
    JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    MASTER_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")

    # Update .env file
    sed -i "s/COMFY_JWT_SECRET=.*/COMFY_JWT_SECRET=$JWT_SECRET/" "$PROJECT_ROOT/.env"
    sed -i "s/COMFY_MASTER_KEY=.*/COMFY_MASTER_KEY=$MASTER_KEY/" "$PROJECT_ROOT/.env"

    echo -e "${GREEN}✓ .env file created with generated secrets${NC}"
else
    echo -e "${YELLOW}.env file already exists${NC}"
fi

# Create necessary directories
echo "Creating directories..."
mkdir -p "$PROJECT_ROOT"/{models,input,output,custom_nodes,user}
mkdir -p "$PROJECT_ROOT/models"/{checkpoints,vae,loras,embeddings,clip,controlnet}
echo -e "${GREEN}✓ Directories created${NC}"

# Install pre-commit hooks (optional)
read -p "Install pre-commit hooks? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    pip install pre-commit > /dev/null
    pre-commit install
    echo -e "${GREEN}✓ Pre-commit hooks installed${NC}"
fi

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Setup complete!${NC}"
echo ""
echo "Next steps:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Review .env configuration: nano .env"
echo "  3. Run development server: python main_enterprise.py"
echo "  4. Or use make: make dev"
echo ""
echo "For Docker deployment:"
echo "  make docker-compose-up"
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
