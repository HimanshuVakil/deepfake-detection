#!/bin/bash

# Run Frontend Server - Frontend Only
cd /Users/himanshu/deepfake-detection/frontend

echo ""
echo "======================================"
echo "Starting Deepfake Detection Frontend"
echo "======================================"
echo ""
echo "Frontend: http://localhost:3000"
echo ""
echo "Make sure the backend is running on port 8000!"
echo "Press Ctrl+C to stop"
echo ""

npm run dev
