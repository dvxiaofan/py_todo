"""Integration tests for the CLI layer (in-process, no subprocess)."""
import io
import os
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from todo_cli import cli
from todo_cli.storage import TodoNotFoundError  # re-export check


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "todo.json"
        # Clear $TODO_FILE so resolve_path uses --file
        self._old_env = os.environ.pop("TODO_FILE", None)
        self.addCleanup(self._restore_env)

    def _restore_env(self) -> None:
        if self._old_env is not None:
            os.environ["TODO_FILE"] = self._old_env
        else:
            os.environ.pop("TODO_FILE", None)

    def _run(self, *argv: str) -> tuple[int, str, str]:
        """Run cli.main() in-process, capturing stdout and stderr."""
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = cli.main(["--file", str(self.path), *argv])
        return rc, out.getvalue(), err.getvalue()

    # --- add ---

    def test_add_command_prints_added_todo(self) -> None:
        rc, out, _ = self._run("add", "买牛奶")
        self.assertEqual(rc, 0)
        self.assertIn("[1] 买牛奶", out)

    def test_add_assigns_sequential_ids(self) -> None:
        self._run("add", "first")
        _, out, _ = self._run("add", "second")
        self.assertIn("[2] second", out)

    # --- list ---

    def test_empty_list_message(self) -> None:
        rc, out, _ = self._run("list")
        self.assertEqual(rc, 0)
        self.assertIn("（暂无待办）", out)

    def test_list_command_shows_pending_only(self) -> None:
        self._run("add", "open")
        self._run("add", "done-one")
        self._run("done", "2")
        _, out, _ = self._run("list")
        self.assertIn("[1] open", out)
        self.assertNotIn("done-one", out)

    def test_list_command_all_flag_includes_done(self) -> None:
        self._run("add", "open")
        self._run("add", "done-one")
        self._run("done", "2")
        _, out, _ = self._run("list", "--all")
        self.assertIn("[1] open", out)
        self.assertIn("[2] done-one", out)
        self.assertIn("✓", out)

    # --- done ---

    def test_done_command_marks_and_prints(self) -> None:
        self._run("add", "task")
        rc, out, _ = self._run("done", "1")
        self.assertEqual(rc, 0)
        self.assertIn("✓ 已完成: [1] task", out)

    def test_done_unknown_id_exits_1(self) -> None:
        self._run("add", "task")
        rc, _, err = self._run("done", "999")
        self.assertEqual(rc, 1)
        self.assertIn("999", err)

    def test_done_non_integer_id_errors(self) -> None:
        with self.assertRaises(SystemExit):
            self._run("done", "abc")

    # --- delete ---

    def test_delete_command_removes(self) -> None:
        self._run("add", "task")
        rc, out, _ = self._run("delete", "1")
        self.assertEqual(rc, 0)
        self.assertIn("已删除: [1] task", out)
        _, out2, _ = self._run("list")
        self.assertIn("（暂无待办）", out2)

    def test_delete_unknown_id_exits_1(self) -> None:
        rc, _, err = self._run("delete", "999")
        self.assertEqual(rc, 1)
        self.assertIn("999", err)

    # --- --file flag ---

    def test_file_flag_uses_custom_path(self) -> None:
        custom = Path(self._tmp.name) / "custom.json"
        out_buf, err_buf = io.StringIO(), io.StringIO()
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            rc = cli.main(["--file", str(custom), "add", "y"])
        self.assertEqual(rc, 0)
        self.assertTrue(custom.exists())
        self.assertFalse(self.path.exists())
        self.assertIn("[1] y", out_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
