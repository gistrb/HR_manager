# Multi-Agent HR Management System

Monorepo for the HR attendance system powered by LangChain/LangGraph agents.

## Services

| Service             | Framework | Port  | Purpose                           |
|---------------------|-----------|-------|-----------------------------------|
| `attendance-db`     | Django    | 8000  | Relational DB, REST API, Admin    |
| `attendance-backend`| FastAPI   | 8001  | AI/Agent service (LangChain)      |

## Quick Start

```bash
# 1. Run the setup script
bash setup.sh

# 2. Start Django
cd attendance-db
source venv/Scripts/activate   # or venv/bin/activate on Linux/macOS
cp .env.example .env           # edit with your values
python manage.py runserver

# 3. Start FastAPI (in a separate terminal)
cd attendance-backend
source venv/Scripts/activate
uvicorn main:app --reload
```
