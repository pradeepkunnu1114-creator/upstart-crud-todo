# Todo App - Full Stack CRUD Demo

A simple full-stack todo application demonstrating clean separation between frontend and backend with a real database.

## Features

- **SQLite Database**: Data persists after server restart
- **RESTful API**: Built with FastAPI with full CRUD operations
- **Input Validation**: Pydantic models validate all input before storage
- **Modern Frontend**: Vanilla JavaScript frontend that consumes the API

## Database Schema

The `todos` table contains:

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key, auto-increment |
| title | TEXT | Required, 1-200 characters |
| description | TEXT | Optional, max 2000 characters |
| completed | BOOLEAN | Default: false |
| priority | INTEGER | 1-5 scale, default: 3 |
| created_at | TIMESTAMP | Auto-set on creation |
| updated_at | TIMESTAMP | Auto-updated on changes |

## Project Structure

```
├── backend.py      # FastAPI server with SQLite
├── index.html      # Frontend UI
├── todo_schema.sql # Database schema file
├── requirements.txt# Python dependencies
└── README.md       # This file
```

## Running the Application

### Prerequisites

- Python 3.8+
- pip

### Installation

```bash
pip install -r requirements.txt
```

### Running

1. Start the backend server:

```bash
python backend.py
```

The API will be available at `http://localhost:8000`

2. Open the frontend:

Open `index.html` in your web browser. You can also use a simple HTTP server:

```bash
# From the outputs directory
python -m http.server 3000
# Then open http://localhost:3000
```

### Alternative: Run Frontend from Backend

For convenience, start the frontend directly from the backend:

```bash
# In a separate terminal, after starting backend.py
python -m http.server 3000
```

Then access:
- API: `http://localhost:8000/docs` (Swagger UI)
- Frontend: `http://localhost:3000`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /todos | Get all todos (optional filtering) |
| GET | /todos/{id} | Get a specific todo |
| POST | /todos | Create a new todo |
| PUT | /todos/{id} | Update a todo |
| DELETE | /todos/{id} | Delete a todo |
| DELETE | /todos | Delete all todos |

### Query Parameters

- `completed` (boolean): Filter by completion status
- `priority` (int): Filter by priority (1-5)
- `limit` (int): Pagination limit (default: 100)
- `offset` (int): Pagination offset (default: 0)

## Validation Rules

- **Title**: Required, 1-200 characters, trimmed
- **Description**: Optional, max 2000 characters, trimmed
- **Priority**: Integer 1-5 (Low to Urgent)

## Design Decisions

1. **SQLite**: Chosen for simplicity and file-based persistence. The database file (`todos.db`) is created on first run and stores data between server restarts.

2. **FastAPI**: Chosen for automatic OpenAPI documentation, async support, and excellent validation with Pydantic.

3. **Vanilla JavaScript**: No frontend frameworks to keep dependencies minimal. The frontend directly consumes the REST API.

4. **Priority Color Coding**: Visual indication of priority using left-border colors (red for urgent, orange for high, blue for low).

## Example Usage

### Create a todo

```bash
curl -X POST http://localhost:8000/todos \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy groceries", "description": "Milk, eggs, bread", "priority": 3}'
```

### Mark as completed

```bash
curl -X PUT http://localhost:8000/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'
```

### Filter todos

```bash
curl http://localhost:8000/todos?completed=false&priority=4
```

## License

MIT License