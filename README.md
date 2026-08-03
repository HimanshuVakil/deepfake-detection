# Deepfake Detection

A full-stack web app for uploading media files and analyzing them for possible deepfake content. The project includes a React frontend and a FastAPI backend.

## Project Structure

- frontend/: React + TypeScript + Vite app
- backend/: FastAPI API and detection logic
- uploads/: stored uploaded and downloaded media files

## Requirements

- Node.js and npm
- Python 3.9+
- A local environment for running the backend and frontend

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend will run locally with Vite.

## Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Useful Commands

- Build frontend:

```bash
cd frontend
npm run build
```

- Run backend:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
