#!/bin/bash

# Stop AI Talk Server

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${YELLOW}🛑 Stopping AI Talk server...${NC}"

if lsof -ti:8000 > /dev/null 2>&1; then
    lsof -ti:8000 | xargs kill -9 2>/dev/null
    echo -e "${GREEN}✓${NC} Server stopped"
else
    echo -e "${YELLOW}⚠️  No server running on port 8000${NC}"
fi
