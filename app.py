"""
Personal Task Tracker API — Flask + SQLite
Endpoints:
- GET    /health                  → simple health check
- GET    /tasks?status=[all|open|done]
- POST   /tasks                   → JSON: { "title": "Buy milk", "notes": "optional" }
- PATCH  /tasks/<id>              → JSON (any of): { "title": "...", "notes": "...", "done": true/false }
- DELETE /tasks/<id>

DB file: tasks.db (auto-created)
"""

from __future__ import annotations
import sqlite3
from flask import Flask, jsonify, request, abort
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).with_name("tasks.db")

app = Flask(__name__)

# ---------- DB helpers ----------
def get_db():
    # Here I am opening a connection per request; Flask will reuse within the handler.
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    # Here I am creating the tasks table if it doesn’t exist.
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                title      TEXT NOT NULL,
                notes      TEXT DEFAULT '',
                done       INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

def row_to_dict(row: sqlite3.Row) -> dict:
    # Here I convert a SQLite row to a clean JSON-friendly dict.
    return {
        "id": row["id"],
        "title": row["title"],
        "notes": row["notes"],
        "done": bool(row["done"]),
        "created_at": row["created_at"],
    }

# Ensure DB exists at startup
init_db()

# ---------- Routes ----------
@app.get("/health")
def health():
    return {"ok": True, "service": "flask-todo-api"}

@app.get("/tasks")
def list_tasks():
    """
    Query param:
      status=all|open|done  (default: open)
    """
    status = request.args.get("status", "open")
    query = "SELECT * FROM tasks"
    args = []

    if status == "open":
        query += " WHERE done = 0"
    elif status == "done":
        query += " WHERE done = 1"
    elif status == "all":
        pass
    else:
        abort(400, description="Invalid status. Use all|open|done.")

    query += " ORDER BY id DESC"
    with get_db() as db:
        rows = db.execute(query, args).fetchall()
    return jsonify([row_to_dict(r) for r in rows])

@app.post("/tasks")
def add_task():
    """
    JSON body: { "title": "Buy milk", "notes": "optional" }
    title is required (non-empty).
    """
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not title:
        abort(400, description="Field 'title' is required.")

    with get_db() as db:
        cur = db.execute(
            "INSERT INTO tasks (title, notes, done, created_at) VALUES (?, ?, ?, ?)",
            (title, notes, 0, datetime.utcnow().isoformat(timespec="seconds") + "Z"),
        )
        new_id = cur.lastrowid
        row = db.execute("SELECT * FROM tasks WHERE id = ?", (new_id,)).fetchone()
    return row_to_dict(row), 201

@app.patch("/tasks/<int:task_id>")
def update_task(task_id: int):
    """
    JSON body can include any of:
      - title (str)
      - notes (str)
      - done (bool)
    """
    data = request.get_json(silent=True) or {}
    fields = []
    args = []

    if "title" in data:
        title = (data.get("title") or "").strip()
        if not title:
            abort(400, description="Field 'title' cannot be empty.")
        fields.append("title = ?")
        args.append(title)

    if "notes" in data:
        fields.append("notes = ?")
        args.append((data.get("notes") or "").strip())

    if "done" in data:
        done_val = 1 if bool(data.get("done")) else 0
        fields.append("done = ?")
        args.append(done_val)

    if not fields:
        abort(400, description="No valid fields to update (title, notes, done).")

    args.append(task_id)

    with get_db() as db:
        cur = db.execute(f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?", args)
        if cur.rowcount == 0:
            abort(404, description="Task not found.")
        row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()

    return row_to_dict(row)

@app.delete("/tasks/<int:task_id>")
def delete_task(task_id: int):
    with get_db() as db:
        cur = db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            abort(404, description="Task not found.")
    return {"ok": True, "deleted_id": task_id}

if __name__ == "__main__":
    # Here I start the dev server.
    app.run(debug=True)
