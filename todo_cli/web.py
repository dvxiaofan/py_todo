"""FastAPI web frontend for the todo tool.

Reuses ``storage.py`` as the business-logic layer. The only HTTP-specific
concerns are path resolution (per-user JSON file) and JSON serialization.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from fastapi import Cookie, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from todo_cli import storage

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="todo-cli web", version="0.2.0")

# Override hook used by tests to redirect to a temp file.
_user_path_resolver = None  # type: Optional[callable]


def _user_path(user: str) -> Path:
    """Resolve the per-user JSON file. Override in tests via set_user_path."""
    if _user_path_resolver is not None:
        return _user_path_resolver(user)
    # Sanitize: only alnum / dash / underscore
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", user or ""):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid user identifier")
    return Path.home() / f".todo-{user}.json"


def set_user_path(resolver) -> None:
    """Install a custom path resolver (test hook)."""
    global _user_path_resolver
    _user_path_resolver = resolver


# --- Pydantic models ---


class TitleBody(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)


class TodoOut(BaseModel):
    id: int
    title: str
    done: bool
    created_at: str


def _to_out(todo) -> TodoOut:
    return TodoOut(
        id=todo.id,
        title=todo.title,
        done=todo.done,
        created_at=todo.created_at,
    )


# --- Routes ---


@app.get("/todos", response_model=list[TodoOut])
def list_todos(user: str = Cookie(default="default")):
    return [_to_out(t) for t in storage.list_todos(_user_path(user))]


@app.post("/todos", response_model=TodoOut, status_code=status.HTTP_201_CREATED)
def create_todo(body: TitleBody, user: str = Cookie(default="default")):
    try:
        todo = storage.add_todo(_user_path(user), body.title)
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    return _to_out(todo)


@app.patch("/todos/{todo_id}/done", response_model=TodoOut)
def mark_done(todo_id: int, user: str = Cookie(default="default")):
    try:
        return _to_out(storage.mark_done(_user_path(user), todo_id))
    except storage.TodoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"todo {todo_id} not found")


@app.delete("/todos/{todo_id}", response_model=TodoOut)
def delete_todo(todo_id: int, user: str = Cookie(default="default")):
    try:
        return _to_out(storage.delete_todo(_user_path(user), todo_id))
    except storage.TodoNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"todo {todo_id} not found")


# --- Static files (Vue SPA) ---


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Convenience entry point: ``python -m todo_cli.web run``."""
    import uvicorn

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the todo-cli web server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run(host=args.host, port=args.port)
