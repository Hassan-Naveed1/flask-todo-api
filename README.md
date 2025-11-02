# Flask To-Do API (SQLite)

A tiny REST API for personal tasks:
- **Create** tasks
- **List** tasks (open/done/all)
- **Update** (title, notes, done)
- **Delete** by id

## Quick start

```bash
# 1) Create project venv
python -m venv .venv
# Windows (Git Bash)
source .venv/Scripts/activate
# macOS/Linux
# source .venv/bin/activate

# 2) Install deps
pip install -r requirements.txt

# 3) Run
python app.py
