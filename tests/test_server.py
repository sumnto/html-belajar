import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_override = patch.object(
            server, "DATABASE", Path(self.temp_dir.name) / "test.sqlite3"
        )
        self.database_override.start()
        server.initialize_db()

    def tearDown(self):
        self.database_override.stop()
        self.temp_dir.cleanup()

    def test_password_hash_is_salted_and_verifiable(self):
        first = server.hash_password("correct horse battery")
        second = server.hash_password("correct horse battery")

        self.assertNotEqual(first, second)
        self.assertTrue(server.verify_password("correct horse battery", first))
        self.assertFalse(server.verify_password("incorrect password", first))
        self.assertNotIn("correct horse battery", first)

    def test_database_enforces_unique_users_and_cascades_sessions(self):
        with server.connect_db() as db:
            user_id = db.execute(
                "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                ("belajar", "siswa@example.com", server.hash_password("a sufficiently long password"), 1),
            ).lastrowid
            db.execute(
                "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                ("hashed-session-token", user_id, 9999999999),
            )
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                    ("lain", "siswa@example.com", "hash", 2),
                )
            db.execute("DELETE FROM users WHERE id = ?", (user_id,))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0], 0)

    def test_quiz_grading_and_course_catalog(self):
        answers = [question["answer"] for question in server.QUIZ]
        result = server.grade_quiz(answers)

        self.assertEqual(result["score"], len(server.QUIZ))
        self.assertTrue(result["passed"])
        self.assertTrue(all(result["feedback"]))
        self.assertEqual(len({lesson["slug"] for lesson in server.LESSONS}), len(server.LESSONS))

        failed = server.grade_quiz(["wrong"] * len(server.QUIZ))
        self.assertEqual(failed["score"], 0)
        self.assertFalse(failed["passed"])


if __name__ == "__main__":
    unittest.main()
