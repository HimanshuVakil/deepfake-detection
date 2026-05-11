#!/bin/bash

# Deepfake Detection Project - Startup Script

echo "=========================================="
echo "Deepfake Detection Project"
echo "Startup Script"
echo "=========================================="
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check Python
if ! command_exists python3; then
    echo "❌ Python 3 is not installed. Please install Python 3.8+"
    exit 1
fi

# Check Node
if ! command_exists node; then
    echo "❌ Node.js is not installed. Please install Node.js 16+"
    exit 1
fi

echo "✓ Python found: $(python3 --version)"
echo "✓ Node found: $(node --version)"
echo ""

# Backend setup
echo "Setting up Backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing dependencies..."
pip install -q -r requirements.txt

echo "Starting FastAPI server..."
python -m uvicorn app.main:app --reload &
BACKEND_PID=$!

echo "✓ Backend started (PID: $BACKEND_PID)"
echo "  - API: http://localhost:8000"
echo "  - Docs: http://localhost:8000/docs"
echo ""

# Frontend setup
echo "Setting up Frontend..."
cd ../frontend

echo "Installing dependencies..."
npm install -q

echo "Starting React development server..."
npm run dev &
FRONTEND_PID=$!

echo "✓ Frontend started (PID: $FRONTEND_PID)"
 echo "  - URL: http://localhost:3000"
echo ""

echo "=========================================="
echo "✓ Both servers are running!"
echo "=========================================="
echo ""
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all servers"
echo ""

# Wait for both processes
wait
