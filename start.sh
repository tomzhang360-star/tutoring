#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check for API key
if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "ERROR: ANTHROPIC_API_KEY environment variable is not set."
  echo "  export ANTHROPIC_API_KEY=your_key_here"
  exit 1
fi

# Create virtual environment if needed
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

# Install/upgrade dependencies
echo "Installing dependencies..."
pip install -q -r backend/requirements.txt

# Start server
echo ""
echo "======================================"
echo "  Teaching Materials Manager"
echo "  http://localhost:8000"
echo "======================================"
echo ""

cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
