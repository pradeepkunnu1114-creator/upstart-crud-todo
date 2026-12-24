#!/usr/bin/env python3
"""
Backend API for Todo CRUD application
Uses FastAPI with SQLite database
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, field_validator
import os
import sqlite3
from typing import List, Optional
from datetime import datetime
from pathlib import Path

# Frontend & Database setup
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_PATH = BASE_DIR / "index.html"
DATABASE_PATH = str(BASE_DIR / "todos.db")

def get_database_connection():
    """Create database connection with row factory for dict-like access"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_database():
    """Initialize database with schema and sample data"""
    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL CHECK(length(title) >= 1 AND length(title) <= 200),
            description TEXT CHECK(length(description) <= 2000),
            completed BOOLEAN NOT NULL DEFAULT 0,
            priority INTEGER NOT NULL DEFAULT 3 CHECK(priority >= 1 AND priority <= 5),
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_todos_priority ON todos(priority)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_todos_completed ON todos(completed)")

    cursor.execute("SELECT COUNT(*) FROM todos")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO todos (title, description, completed, priority)
            VALUES (?, ?, ?, ?)
        """, ("Sample todo", "This is a sample todo item to test the system", 0, 3))

    conn.commit()
    conn.close()

# Pydantic models for input validation and API response
class TodoBase(BaseModel):
    """Base model for todo input"""
    title: str
    description: Optional[str] = None
    completed: bool = False
    priority: int = 3

    @field_validator('title')
    @classmethod
    def validate_title(cls, v):
        if len(v) < 1:
            raise ValueError('Title must be at least 1 character')
        if len(v) > 200:
            raise ValueError('Title must be less than 200 characters')
        return v.strip()

    @field_validator('description')
    @classmethod
    def validate_description(cls, v):
        if v is not None and len(v) > 2000:
            raise ValueError('Description must be less than 2000 characters')
        return v.strip() if v else None

    @field_validator('priority')
    @classmethod
    def validate_priority(cls, v):
        if v < 1 or v > 5:
            raise ValueError('Priority must be between 1 and 5')
        return v

class TodoCreate(TodoBase):
    """Model for creating a new todo"""
    pass

class TodoUpdate(BaseModel):
    """Model for updating a todo - all fields optional"""
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[int] = None

    @field_validator('title')
    @classmethod
    def validate_title(cls, v):
        if v is not None:
            if len(v) < 1:
                raise ValueError('Title must be at least 1 character')
            if len(v) > 200:
                raise ValueError('Title must be less than 200 characters')
            return v.strip()
        return v

    @field_validator('description')
    @classmethod
    def validate_description(cls, v):
        if v is not None and len(v) > 2000:
            raise ValueError('Description must be less than 2000 characters')
        return v.strip() if v else None

    @field_validator('priority')
    @classmethod
    def validate_priority(cls, v):
        if v is not None and (v < 1 or v > 5):
            raise ValueError('Priority must be between 1 and 5')
        return v

class TodoOut(TodoBase):
    """Model for todo response with ID and timestamps"""
    id: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

# Initialize FastAPI app
app = FastAPI(title="Todo API", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_database()

# Serve Frontend
@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the frontend HTML page"""
    return FileResponse(FRONTEND_PATH)

# API Routes

@app.get("/todos", response_model=List[TodoOut])
def get_todos(
    completed: Optional[bool] = None,
    priority: Optional[int] = None,
    limit: int = 100,
    offset: int = 0
):
    """Get all todos with optional filtering"""
    conn = get_database_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM todos"
    conditions = []

    if completed is not None:
        conditions.append(f"completed = {1 if completed else 0}")
    if priority is not None:
        conditions.append(f"priority = {priority}")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY priority DESC, created_at DESC LIMIT ? OFFSET ?"

    cursor.execute(query, (limit, offset))
    todos = [TodoOut(**dict(row)) for row in cursor.fetchall()]
    conn.close()

    return todos

@app.get("/todos/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int):
    """Get a specific todo by ID"""
    conn = get_database_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    row = cursor.fetchone()
    conn.close()

    if row is None:
        raise HTTPException(status_code=404, detail="Todo not found")

    return TodoOut(**dict(row))

@app.post("/todos", response_model=TodoOut, status_code=201)
def create_todo(todo: TodoCreate):
    """Create a new todo"""
    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO todos (title, description, completed, priority)
        VALUES (?, ?, ?, ?)
    """, (todo.title, todo.description, todo.completed, todo.priority))

    todo_id = cursor.lastrowid
    conn.commit()

    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    new_todo = TodoOut(**dict(cursor.fetchone()))
    conn.close()

    return new_todo

@app.put("/todos/{todo_id}", response_model=TodoOut)
def update_todo(todo_id: int, todo: TodoUpdate):
    """Update a todo - only provided fields are updated"""
    conn = get_database_connection()
    cursor = conn.cursor()

    # Check if todo exists
    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")

    # Build update query with only provided fields
    updates = []
    values = []
    for field, value in todo.model_dump().items():
        if value is not None:
            updates.append(f"{field} = ?")
            values.append(value)

    if not updates:
        conn.close()
        raise HTTPException(status_code=400, detail="No fields to update")

    updates.append("updated_at = ?")
    values.append(datetime.now().isoformat())
    values.append(todo_id)

    cursor.execute(f"UPDATE todos SET {', '.join(updates)} WHERE id = ?", values)
    conn.commit()

    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    updated_todo = TodoOut(**dict(cursor.fetchone()))
    conn.close()

    return updated_todo

@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    """Delete a todo"""
    conn = get_database_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")

    cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()

    return None

@app.delete("/todos", status_code=204)
def delete_all_todos():
    """Delete all todos - for cleanup"""
    conn = get_database_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM todos")
    conn.commit()
    conn.close()
    return None

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)