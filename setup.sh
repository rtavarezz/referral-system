#!/bin/bash

echo "Referral System setup script"
echo
echo

# Check prerequisites
echo "Checking prerequisites"

if ! command -v python3 &> /dev/null; then
    echo "Python 3 is required but not installed."
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "Node.js is required but not installed."
    exit 1
fi

if ! command -v psql &> /dev/null; then
    echo "PostgreSQL is required but not installed."
    exit 1
fi

echo "All prerequisites were found"
echo

# Backend setup
echo "Setting up backend"
cd backend

if [ ! -d "venv" ]; then
    echo "Creating virtual environment"
    python3 -m venv venv
fi

echo "Activating virtual environment"
source venv/bin/activate

echo "Installing Python dependencies"
pip install -q -r requirements.txt

if [ ! -f ".env" ]; then
    echo "Creating .env file"
    cp .env.example .env
fi

echo "Backend setup complete"
echo

# Database setup
echo "Setting up database"
echo "Creating database referral_system"

# Try to create database, ignore error if already exists
createdb referral_system 2>/dev/null || echo "Database may already exist, continuing"

echo "Running migrations"
alembic upgrade head

echo "Database setup complete"
echo

cd ..

# Frontend setup
echo "Setting up frontend"
cd frontend

if [ ! -d "node_modules" ]; then
    echo "Installing Node dependencies"
    npm install
fi

echo "Frontend setup complete"
echo

cd ..

# Final instructions
echo
echo "Setup complete"
echo
echo "To run the project"
echo
echo "Terminal 1 Backend"
echo "  cd backend"
echo "  source venv/bin/activate"
echo "  uvicorn app.main:app --reload --port 8000"
echo
echo "Terminal 2 Frontend"
echo "  cd frontend"
echo "  npm run dev"
echo
echo "Then visit http://localhost:3000"
echo "API docs at http://localhost:8000/docs"
echo
echo "To run tests"
echo "  cd backend"
echo "  source venv/bin/activate"
echo "  pytest"
echo
echo
