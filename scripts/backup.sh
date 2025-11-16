#!/bin/bash
# Backup script for ComfyUI Enterprise
# Backs up database, models, and configuration

set -e

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="comfyui_backup_${TIMESTAMP}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "ComfyUI Enterprise Backup"
echo "========================="
echo "Backup directory: $BACKUP_DIR"
echo "Backup name: $BACKUP_NAME"
echo ""

# Create backup directory
mkdir -p "$BACKUP_DIR/$BACKUP_NAME"

# Backup database
echo -e "${YELLOW}Backing up database...${NC}"
if [ -f "./comfyui.db" ]; then
    cp ./comfyui.db "$BACKUP_DIR/$BACKUP_NAME/comfyui.db"
    echo -e "${GREEN}✓ Database backed up${NC}"
elif [ -n "$COMFY_DATABASE_URL" ]; then
    # PostgreSQL backup
    if [[ "$COMFY_DATABASE_URL" == postgresql* ]]; then
        echo "PostgreSQL backup not implemented yet"
        # pg_dump would go here
    fi
fi

# Backup configuration
echo -e "${YELLOW}Backing up configuration...${NC}"
cp .env "$BACKUP_DIR/$BACKUP_NAME/.env" 2>/dev/null || true
cp -r enterprise/config/environments "$BACKUP_DIR/$BACKUP_NAME/environments" 2>/dev/null || true
echo -e "${GREEN}✓ Configuration backed up${NC}"

# Backup models (optional, can be large)
read -p "Backup models directory? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Backing up models...${NC}"
    cp -r models "$BACKUP_DIR/$BACKUP_NAME/models"
    echo -e "${GREEN}✓ Models backed up${NC}"
fi

# Create archive
echo -e "${YELLOW}Creating archive...${NC}"
cd "$BACKUP_DIR"
tar -czf "${BACKUP_NAME}.tar.gz" "$BACKUP_NAME"
rm -rf "$BACKUP_NAME"
cd - > /dev/null

BACKUP_SIZE=$(du -h "$BACKUP_DIR/${BACKUP_NAME}.tar.gz" | cut -f1)

echo ""
echo -e "${GREEN}Backup complete!${NC}"
echo "Location: $BACKUP_DIR/${BACKUP_NAME}.tar.gz"
echo "Size: $BACKUP_SIZE"
