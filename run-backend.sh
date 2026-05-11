#!/bin/bash

# Run Backend Server - Backend Only
cd /Users/himanshu/deepfake-detection/backend

# Activate venv if not already active
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Running setup first..."
    chmod +x ../setup.sh
    ../setup.sh
    exit 1
fi

source venv/bin/activate

echo ""
echo "======================================"
echo "Starting Deepfake Detection Backend"
echo "======================================"
echo ""
echo "Backend Server: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop"
echo ""

python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
