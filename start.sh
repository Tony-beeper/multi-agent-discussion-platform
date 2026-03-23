#!/bin/bash

# AI Talk to Each Other - Server Startup Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  AI Talk — Multi-Agent Business Brainstorm Server   ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  .env file not found. Creating from env.example...${NC}"
    if [ -f env.example ]; then
        cp env.example .env
        echo -e "${YELLOW}   Please edit .env and add your API keys!${NC}"
    else
        echo -e "${RED}❌ env.example not found. Please create .env manually.${NC}"
        exit 1
    fi
fi

# Check if virtual environment exists (optional)
if [ -d "venv" ] || [ -d ".venv" ]; then
    VENV_DIR="venv"
    [ -d ".venv" ] && VENV_DIR=".venv"
    echo -e "${GREEN}✓${NC} Activating virtual environment..."
    source "$VENV_DIR/bin/activate"
fi

# Check dependencies
echo -e "${BLUE}📦 Checking dependencies...${NC}"
if ! python -c "import fastapi, uvicorn, openai, anthropic" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  Missing dependencies. Installing...${NC}"
    pip install -r requirements.txt
fi

# Fail fast on syntax/indentation errors (prevents confusing runtime crashes)
echo -e "${BLUE}🧹 Checking Python syntax...${NC}"
python -m compileall -q . || {
    echo -e "${RED}❌ Python syntax/indentation check failed. Fix errors above and re-run.${NC}"
    exit 1
}
echo -e "${GREEN}✓${NC} Python syntax OK"

# Check if server is already running
if lsof -ti:8000 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Server already running on port 8000${NC}"
    echo -e "${BLUE}   Access it at: http://localhost:8000${NC}"
    echo ""
    read -p "Kill existing server and restart? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}🛑 Stopping existing server...${NC}"
        lsof -ti:8000 | xargs kill -9 2>/dev/null || true
        sleep 1
    else
        echo -e "${GREEN}✓${NC} Keeping existing server running"
        exit 0
    fi
fi

# Start server
echo -e "${GREEN}🚀 Starting server...${NC}"
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✓${NC} Server starting on ${BLUE}http://localhost:8000${NC}"
echo -e "${GREEN}✓${NC} Auto-reload enabled (code changes will refresh)"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop the server${NC}"
echo ""

python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
