#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Setting up Multi-Agent HR Management System ==="

# ── attendance-db ─────────────────────────────────────────────
echo ""
echo "[1/6] Creating attendance-db directory structure..."
mkdir -p "$ROOT_DIR/attendance-db/core"

echo "[2/6] Creating attendance-db virtual environment..."
python -m venv "$ROOT_DIR/attendance-db/venv"

# Activate (path differs on Windows vs Unix)
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
    source "$ROOT_DIR/attendance-db/venv/Scripts/activate"
else
    source "$ROOT_DIR/attendance-db/venv/bin/activate"
fi

echo "[3/6] Installing Django dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r "$ROOT_DIR/attendance-db/requirements.txt"
deactivate

# Create __init__.py inside core so it's a proper Python package
touch "$ROOT_DIR/attendance-db/core/__init__.py"

# ── attendance-backend ────────────────────────────────────────
echo ""
echo "[4/6] Creating attendance-backend virtual environment..."
python -m venv "$ROOT_DIR/attendance-backend/venv"

if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
    source "$ROOT_DIR/attendance-backend/venv/Scripts/activate"
else
    source "$ROOT_DIR/attendance-backend/venv/bin/activate"
fi

echo "[5/6] Installing FastAPI dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r "$ROOT_DIR/attendance-backend/requirements.txt"
deactivate

# ── Wrap-up ───────────────────────────────────────────────────
echo ""
echo "[6/6] Setup complete!"
echo ""
echo "Directory structure:"
echo "  multi_agent_project/"
echo "  ├── attendance-db/"
echo "  │   ├── core/"
echo "  │   ├── manage.py       # run: django-admin startproject after setup"
echo "  │   ├── venv/"
echo "  │   ├── .env"
echo "  │   └── requirements.txt"
echo "  ├── attendance-backend/"
echo "  │   ├── main.py"
echo "  │   ├── venv/"
echo "  │   ├── .env"
echo "  │   └── requirements.txt"
echo "  ├── .gitignore"
echo "  └── README.md"
echo ""
echo "Next steps:"
echo "  1. cd attendance-db && source venv/bin/activate  (or venv/Scripts/activate on Git Bash)"
echo "  2. django-admin startproject config . && python manage.py startapp core"
echo "  3. cd ../attendance-backend && source venv/bin/activate && uvicorn main:app --reload"
