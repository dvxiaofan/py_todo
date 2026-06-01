"""Integration tests for the FastAPI web layer."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from todo_cli import web


class WebTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "alice.json"
        # Redirect all per-user paths to our temp file
        self._orig_resolver = web._user_path_resolver
        web.set_user_path(lambda user: self.path)
        self.addCleanup(self._restore)
        self.client = TestClient(web.app)
        self.client.cookies.set("user", "alice")

    def _restore(self) -> None:
        if self._orig_resolver is None:
            web.set_user_path(None)  # type: ignore[arg-type]
        else:
            web.set_user_path(self._orig_resolver)

    # --- Static ---

    def test_index_serves_spa(self) -> None:
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers["content-type"])
        self.assertIn("Todo", r.text)

    def test_static_mount_serves_html(self) -> None:
        r = self.client.get("/static/index.html")
        self.assertEqual(r.status_code, 200)
        self.assertIn("vue@3", r.text)

    # --- CRUD via API ---

    def test_list_empty(self) -> None:
        r = self.client.get("/todos")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_create_and_list(self) -> None:
        r = self.client.post("/todos", json={"title": "买牛奶"})
        self.assertEqual(r.status_code, 201)
        body = r.json()
        self.assertEqual(body["id"], 1)
        self.assertEqual(body["title"], "买牛奶")
        self.assertFalse(body["done"])

        r = self.client.get("/todos")
        self.assertEqual(len(r.json()), 1)

    def test_create_rejects_empty_title(self) -> None:
        # pydantic's min_length=1 will reject the missing/empty field
        r = self.client.post("/todos", json={"title": ""})
        self.assertEqual(r.status_code, 422)

    def test_mark_done(self) -> None:
        self.client.post("/todos", json={"title": "x"})
        r = self.client.patch("/todos/1/done")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["done"])
        # Persisted
        again = self.client.get("/todos").json()
        self.assertTrue(again[0]["done"])

    def test_mark_done_unknown_returns_404(self) -> None:
        r = self.client.patch("/todos/999/done")
        self.assertEqual(r.status_code, 404)
        self.assertIn("999", r.json()["detail"])

    def test_delete_todo(self) -> None:
        self.client.post("/todos", json={"title": "x"})
        r = self.client.delete("/todos/1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get("/todos").json(), [])

    def test_delete_unknown_returns_404(self) -> None:
        r = self.client.delete("/todos/999")
        self.assertEqual(r.status_code, 404)

    def test_ids_increment(self) -> None:
        for t in ["a", "b", "c"]:
            self.client.post("/todos", json={"title": t})
        todos = self.client.get("/todos").json()
        self.assertEqual([t["id"] for t in todos], [1, 2, 3])

    # --- Multi-user ---

    def test_multi_user_isolation(self) -> None:
        # alice uses default self.path; bob gets a different file
        bob_path = Path(self._tmp.name) / "bob.json"
        original = web._user_path_resolver

        def resolver(user: str) -> Path:
            return self.path if user == "alice" else bob_path

        web.set_user_path(resolver)
        try:
            # Add as alice
            self.client.cookies.set("user", "alice")
            self.client.post("/todos", json={"title": "alice's task"})
            # Add as bob
            self.client.cookies.set("user", "bob")
            self.client.post("/todos", json={"title": "bob's task"})

            # Verify isolation
            self.client.cookies.set("user", "alice")
            alice_todos = self.client.get("/todos").json()
            self.client.cookies.set("user", "bob")
            bob_todos = self.client.get("/todos").json()

            self.assertEqual([t["title"] for t in alice_todos], ["alice's task"])
            self.assertEqual([t["title"] for t in bob_todos], ["bob's task"])
        finally:
            web.set_user_path(original)


if __name__ == "__main__":
    unittest.main()
