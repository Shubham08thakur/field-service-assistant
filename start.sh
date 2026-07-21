#!/usr/bin/env bash
# Starts backend (FastAPI, :8000) and frontend (Vite, :5173) together.
# Ctrl+C stops both.
set -e

cd "$(dirname "$0")"

cleanup() {
  echo "Stopping..."
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
}
trap cleanup EXIT

echo "Starting backend..."
(cd backend && uvicorn main:app --reload --port 8000) &
BACKEND_PID=$!

echo "Starting frontend..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

wait
