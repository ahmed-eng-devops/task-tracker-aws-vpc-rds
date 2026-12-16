import os
import time
from contextlib import asynccontextmanager
from datetime import datetime

import psycopg
from fastapi import FastAPI, HTTPException, Response
from psycopg.rows import dict_row
from pydantic import BaseModel, Field


def get_conn():
    """Open a new database connection. All settings come from environment variables."""
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode=os.getenv("DB_SSLMODE", "prefer"),
        connect_timeout=5,
        row_factory=dict_row,
    )


def init_db(retries: int = 30, delay: int = 2) -> None:
    """Wait for the database to be reachable, then create the table if it does not exist."""
    for attempt in range(1, retries + 1):
        try:
            with get_conn() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS tasks (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(200) NOT NULL,
                        description TEXT,
                        done BOOLEAN NOT NULL DEFAULT FALSE,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
            print("Database ready", flush=True)
            return
        except psycopg.OperationalError as err:
            print(f"Database not ready ({attempt}/{retries}): {err}", flush=True)
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Task Tracker API", version="1.0.0", lifespan=lifespan)


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None


class TaskUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    done: bool = False


class Task(BaseModel):
    id: int
    title: str
    description: str | None
    done: bool
    created_at: datetime


@app.get("/")
def root():
    return {"message": "Task Tracker API. Open /docs to try it."}


@app.get("/health")
def health():
    """Checks the app AND the database, so a broken database shows up as unhealthy."""
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="database unreachable")
    return {"status": "ok", "database": "ok"}


@app.get("/tasks", response_model=list[Task])
def list_tasks():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()


@app.post("/tasks", response_model=Task, status_code=201)
def create_task(task: TaskCreate):
    with get_conn() as conn:
        return conn.execute(
            "INSERT INTO tasks (title, description) VALUES (%s, %s) RETURNING *",
            (task.title, task.description),
        ).fetchone()


@app.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = %s", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return row


@app.put("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, task: TaskUpdate):
    with get_conn() as conn:
        row = conn.execute(
            "UPDATE tasks SET title = %s, description = %s, done = %s "
            "WHERE id = %s RETURNING *",
            (task.title, task.description, task.done, task_id),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return row


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    with get_conn() as conn:
        deleted = conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,)).rowcount
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return Response(status_code=204)
