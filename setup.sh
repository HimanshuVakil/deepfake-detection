#!/bin/bash

# Deepfake Detection - VS Code Terminal Startup Script
# This script is optimized for running in VS Code terminal

set -e  # Exit on error

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║     Deepfake Detection Project - VS Code Terminal Setup        ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python
echo -e "${YELLOW}→ Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3 not found. Please install Python 3.8+${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "${GREEN}✓ Python ${PYTHON_VERSION}${NC}"

# Check Node
echo -e "${YELLOW}→ Checking Node.js installation...${NC}"
if ! command -v node &> /dev/null; then
    echo -e "${RED}✗ Node.js not found. Please install Node.js 16+${NC}"
    exit 1
fi
NODE_VERSION=$(node --version)
echo -e "${GREEN}✓ Node ${NODE_VERSION}${NC}"

echo ""
echo -e "${YELLOW}→ Setting up Backend...${NC}"
echo ""

# Navigate to backend
cd backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}  Creating virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
echo -e "${YELLOW}  Activating virtual environment...${NC}"
source venv/bin/activate

# Install dependencies
echo -e "${YELLOW}  Installing Python dependencies (this may take a few minutes)...${NC}"
pip install -q --upgrade pip setuptools wheel
pip install -q -r requirements.txt 2>&1 | grep -i "error" || true

echo -e "${GREEN}✓ Backend setup complete${NC}"

echo ""
echo -e "${YELLOW}→ Setting up Frontend...${NC}"
echo ""

# Navigate to frontend
cd ../frontend

# Install dependencies
echo -e "${YELLOW}  Installing Node dependencies (this may take a few minutes)...${NC}"
npm install --silent 2>&1 | tail -5

echo -e "${GREEN}✓ Frontend setup complete${NC}"

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    All Setup Complete! ✓                       ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo ""
echo "  1. Open TWO new terminal windows in VS Code"
echo ""
echo "  2. ${GREEN}Terminal 1 - Backend Server${NC}"
echo "     cd /Users/himanshu/deepfake-detection/backend"
echo "     source venv/bin/activate"
echo "     python -m uvicorn app.main:app --reload"
echo ""
echo "  3. ${GREEN}Terminal 2 - Frontend Server${NC}"
echo "     cd /Users/himanshu/deepfake-detection/frontend"
echo "     npm run dev"
echo ""
echo -e "${YELLOW}Then access:${NC}"
echo "  Frontend:  http://localhost:3000"
echo "  Backend:   http://localhost:8000"
echo "  API Docs:  http://localhost:8000/docs"
echo ""
