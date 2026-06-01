"""Unit tests for the storage layer."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from todo_cli import storage
from todo_cli.models import Todo


class StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "todo.json"

    # --- load ---

    def test_load_missing_file_returns_empty(self) -> None:
        data = storage.load(self.path)
        self.assertEqual(data, {"next_id": 1, "todos": []})

    def test_load_existing_file_round_trips(self) -> None:
        storage.add_todo(self.path, "first")
        data = storage.load(self.path)
        self.assertEqual(len(data["todos"]), 1)
        self.assertEqual(data["next_id"], 2)

    def test_corrupted_json_raises(self) -> None:
        self.path.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            storage.load(self.path)

    # --- save / atomic ---

    def test_atomic_write_leaves_no_tmp_file(self) -> None:
        storage.add_todo(self.path, "x")
        leftover = list(self.path.parent.glob("*.tmp"))
        self.assertEqual(leftover, [])

    def test_save_creates_parent_dirs(self) -> None:
        nested = self.path.parent / "nested" / "deeper" / "todo.json"
        storage.save(nested, {"next_id": 1, "todos": []})
        self.assertTrue(nested.exists())

    # --- add_todo ---

    def test_add_todo_assigns_incrementing_ids(self) -> None:
        t1 = storage.add_todo(self.path, "first")
        t2 = storage.add_todo(self.path, "second")
        self.assertEqual(t1.id, 1)
        self.assertEqual(t2.id, 2)

    def test_add_todo_persists_to_file(self) -> None:
        t1 = storage.add_todo(self.path, "buy milk")
        reloaded = storage.list_todos(self.path)
        self.assertEqual(len(reloaded), 1)
        self.assertEqual(reloaded[0].id, t1.id)
        self.assertEqual(reloaded[0].title, "buy milk")
        self.assertFalse(reloaded[0].done)

    def test_add_todo_strips_whitespace(self) -> None:
        t = storage.add_todo(self.path, "  spaced  ")
        self.assertEqual(t.title, "spaced")

    def test_add_empty_title_raises(self) -> None:
        with self.assertRaises(ValueError):
            storage.add_todo(self.path, "   ")

    # --- list_todos ---

    def test_list_todos_returns_all_sorted(self) -> None:
        storage.add_todo(self.path, "a")
        storage.add_todo(self.path, "b")
        storage.add_todo(self.path, "c")
        todos = storage.list_todos(self.path)
        self.assertEqual([t.id for t in todos], [1, 2, 3])
        self.assertEqual([t.title for t in todos], ["a", "b", "c"])

    # --- mark_done ---

    def test_mark_done_sets_flag(self) -> None:
        t = storage.add_todo(self.path, "task")
        updated = storage.mark_done(self.path, t.id)
        self.assertTrue(updated.done)
        # Confirm persisted
        again = storage.list_todos(self.path)
        self.assertTrue(again[0].done)

    def test_mark_done_unknown_id_raises(self) -> None:
        storage.add_todo(self.path, "task")
        with self.assertRaises(storage.TodoNotFoundError) as ctx:
            storage.mark_done(self.path, 999)
        self.assertEqual(ctx.exception.todo_id, 999)

    # --- delete_todo ---

    def test_delete_todo_removes_entry(self) -> None:
        storage.add_todo(self.path, "a")
        storage.add_todo(self.path, "b")
        storage.delete_todo(self.path, 1)
        todos = storage.list_todos(self.path)
        self.assertEqual([t.id for t in todos], [2])

    def test_delete_todo_unknown_id_raises(self) -> None:
        with self.assertRaises(storage.TodoNotFoundError):
            storage.delete_todo(self.path, 42)

    # --- resolve_path ---

    def test_resolve_path_explicit_wins(self) -> None:
        explicit = Path("/tmp/explicit.json")
        self.assertEqual(storage.resolve_path(explicit), explicit)


if __name__ == "__main__":
    unittest.main()
