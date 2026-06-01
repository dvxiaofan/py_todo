"""JSON storage layer for todo items."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from todo_cli.models import Todo

DEFAULT_PATH = Path.home() / ".todo.json"
ENV_VAR = "TODO_FILE"

EMPTY_DATA = {"next_id": 1, "todos": []}


class TodoNotFoundError(KeyError):
    """Raised when a todo with the given ID does not exist."""

    def __init__(self, todo_id: int) -> None:
        super().__init__(todo_id)
        self.todo_id = todo_id

    def __str__(self) -> str:
        return f"未找到 ID 为 {self.todo_id} 的待办"


def resolve_path(explicit: Optional[Path] = None) -> Path:
    """Resolve the storage file path.

    Priority: explicit arg > $TODO_FILE env > default ~/.todo.json
    """
    if explicit is not None:
        return Path(explicit)
    env = os.environ.get(ENV_VAR)
    if env:
        return Path(env)
    return DEFAULT_PATH


def load(path: Path) -> dict:
    """Load the JSON file, returning empty data if it does not exist."""
    if not path.exists():
        return {"next_id": 1, "todos": []}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    # Defensive: ensure required keys
    data.setdefault("next_id", 1)
    data.setdefault("todos", [])
    return data


def save(path: Path, data: dict) -> None:
    """Atomically write JSON to ``path``.

    Writes to ``path + ".tmp"`` first, then ``os.replace`` for crash safety.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _parse_todo(raw: dict) -> Todo:
    return Todo(
        id=int(raw["id"]),
        title=str(raw["title"]),
        done=bool(raw.get("done", False)),
        created_at=str(raw.get("created_at", Todo.now_iso())),
    )


def _find_index(todos: list[dict], todo_id: int) -> int:
    for i, item in enumerate(todos):
        if int(item["id"]) == todo_id:
            return i
    return -1


def add_todo(path: Path, title: str) -> Todo:
    """Add a new todo with an auto-incremented ID and persist it."""
    title = title.strip()
    if not title:
        raise ValueError("标题不能为空")
    data = load(path)
    todo = Todo(
        id=int(data["next_id"]),
        title=title,
        done=False,
        created_at=Todo.now_iso(),
    )
    data["todos"].append(todo.to_dict())
    data["next_id"] = todo.id + 1
    save(path, data)
    return todo


def list_todos(path: Path) -> list[Todo]:
    """Return all todos sorted by ID."""
    data = load(path)
    return [_parse_todo(item) for item in sorted(data["todos"], key=lambda x: int(x["id"]))]


def mark_done(path: Path, todo_id: int) -> Todo:
    """Mark the todo with the given ID as done."""
    data = load(path)
    idx = _find_index(data["todos"], todo_id)
    if idx < 0:
        raise TodoNotFoundError(todo_id)
    data["todos"][idx]["done"] = True
    save(path, data)
    return _parse_todo(data["todos"][idx])


def delete_todo(path: Path, todo_id: int) -> Todo:
    """Delete the todo with the given ID."""
    data = load(path)
    idx = _find_index(data["todos"], todo_id)
    if idx < 0:
        raise TodoNotFoundError(todo_id)
    removed = data["todos"].pop(idx)
    save(path, data)
    return _parse_todo(removed)
