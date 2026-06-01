"""Command-line interface for the todo tool."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from todo_cli import storage
from todo_cli.models import Todo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todo",
        description="一个极简的待办事项 CLI 工具。",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="存储文件路径（覆盖 $TODO_FILE 和默认 ~/.todo.json）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="添加一条待办")
    p_add.add_argument("title", help="待办内容")

    p_list = sub.add_parser("list", help="列出待办")
    p_list.add_argument(
        "--all",
        dest="show_all",
        action="store_true",
        help="同时显示已完成的待办",
    )

    p_done = sub.add_parser("done", help="标记为完成")
    p_done.add_argument("id", type=int, help="待办 ID")

    p_del = sub.add_parser("delete", help="删除一条待办")
    p_del.add_argument("id", type=int, help="待办 ID")

    return parser


def _format_todo(todo: Todo) -> str:
    suffix = " ✓" if todo.done else ""
    return f"[{todo.id}] {todo.title}{suffix}"


def cmd_add(path: Path, title: str) -> int:
    todo = storage.add_todo(path, title)
    print(_format_todo(todo))
    return 0


def cmd_list(path: Path, show_all: bool) -> int:
    todos = storage.list_todos(path)
    if not show_all:
        todos = [t for t in todos if not t.done]
    if not todos:
        print("（暂无待办）")
    else:
        for t in todos:
            print(_format_todo(t))
    return 0


def cmd_done(path: Path, todo_id: int) -> int:
    try:
        todo = storage.mark_done(path, todo_id)
    except storage.TodoNotFoundError as e:
        print(str(e), file=sys.stderr)
        return 1
    print(f"✓ 已完成: {_format_todo(todo)}")
    return 0


def cmd_delete(path: Path, todo_id: int) -> int:
    try:
        todo = storage.delete_todo(path, todo_id)
    except storage.TodoNotFoundError as e:
        print(str(e), file=sys.stderr)
        return 1
    print(f"已删除: {_format_todo(todo)}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point. Returns a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    path = storage.resolve_path(args.file)

    if args.command == "add":
        return cmd_add(path, args.title)
    if args.command == "list":
        return cmd_list(path, args.show_all)
    if args.command == "done":
        return cmd_done(path, args.id)
    if args.command == "delete":
        return cmd_delete(path, args.id)

    parser.error(f"未知命令: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
