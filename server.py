#!/usr/bin/env python3
"""Small, dependency-free web server and API for the HTML learning app."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", ROOT / "data" / "app.sqlite3"))
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
SESSION_DAYS = 14
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "").lower() in {"1", "true", "yes"}
PASSWORD_ROUNDS = 310_000
MAX_BODY_SIZE = 16_384
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")

LESSONS = [
    {
        "slug": "structure",
        "title": "Struktur Dokumen HTML",
        "summary": "Kenali kerangka dasar yang dimiliki setiap halaman web.",
        "duration": "8 menit",
        "content": "Dokumen HTML dimulai dengan deklarasi doctype. Elemen html membungkus seluruh halaman, head berisi metadata, dan body berisi konten yang ditampilkan di browser.",
        "code": '<!doctype html>\n<html lang="id">\n  <head>\n    <meta charset="utf-8">\n    <title>Halaman Saya</title>\n  </head>\n  <body>\n    <h1>Halo, dunia!</h1>\n  </body>\n</html>',
    },
    {
        "slug": "text",
        "title": "Judul, Paragraf & Semantik Teks",
        "summary": "Susun isi dengan heading, paragraf, dan penekanan yang tepat.",
        "duration": "10 menit",
        "content": "Gunakan heading h1 sampai h6 secara berurutan untuk membentuk struktur dokumen. p digunakan untuk paragraf, strong untuk penekanan penting, dan em untuk penekanan ucapan.",
        "code": "<h1>Belajar HTML</h1>\n<h2>Struktur teks</h2>\n<p>HTML menyusun konten untuk <strong>web</strong>.</p>\n<p>Ini adalah <em>penekanan</em>.</p>",
    },
    {
        "slug": "links-media",
        "title": "Tautan & Gambar",
        "summary": "Hubungkan halaman dan tambahkan gambar yang aksesibel.",
        "duration": "9 menit",
        "content": "Elemen a membuat tautan dan atribut href menentukan tujuannya. Gambar memakai img dengan src dan teks alternatif alt yang menjelaskan informasi visualnya.",
        "code": '<a href="https://example.com">Kunjungi situs</a>\n\n<img src="kucing.jpg" alt="Kucing tidur di kursi">',
    },
    {
        "slug": "lists-tables",
        "title": "Daftar & Tabel",
        "summary": "Pilih daftar atau tabel sesuai bentuk informasi.",
        "duration": "10 menit",
        "content": "Gunakan ul untuk daftar tanpa urutan, ol untuk langkah berurutan, dan li untuk setiap item. Tabel cocok untuk data tabular: gunakan caption, thead, tbody, th, dan td.",
        "code": "<ol>\n  <li>Buka editor</li>\n  <li>Tulis HTML</li>\n</ol>\n\n<table>\n  <caption>Nilai latihan</caption>\n  <tr><th>Nama</th><th>Nilai</th></tr>\n  <tr><td>Ani</td><td>95</td></tr>\n</table>",
    },
    {
        "slug": "forms",
        "title": "Formulir & Input",
        "summary": "Kumpulkan informasi menggunakan form yang mudah digunakan.",
        "duration": "12 menit",
        "content": "Form mengelompokkan kontrol input. Hubungkan label dengan id input agar mudah diakses, pilih tipe input yang tepat, dan gunakan button untuk mengirim formulir.",
        "code": '<form action="/daftar" method="post">\n  <label for="nama">Nama</label>\n  <input id="nama" name="nama" required>\n  <button type="submit">Daftar</button>\n</form>',
    },
    {
        "slug": "semantic-accessibility",
        "title": "HTML Semantik & Aksesibilitas",
        "summary": "Buat struktur halaman yang jelas untuk semua pengguna.",
        "duration": "12 menit",
        "content": "Elemen semantik seperti header, nav, main, article, dan footer menjelaskan peran konten. Gunakan alt untuk gambar informatif, label untuk input, serta urutan heading yang masuk akal.",
        "code": "<header><h1>Jurnal Web</h1></header>\n<nav aria-label=\"Utama\">...</nav>\n<main>\n  <article>\n    <h2>HTML semantik</h2>\n    <p>Konten artikel.</p>\n  </article>\n</main>\n<footer>Hak cipta</footer>",
    },
]

QUIZ = [
    {
        "prompt": "Deklarasi apa yang menandai dokumen sebagai HTML modern?",
        "options": [
            {"id": "doctype", "label": "<!doctype html>"},
            {"id": "head", "label": "<head>"},
            {"id": "charset", "label": "<meta charset>"},
        ],
        "answer": "doctype",
    },
    {
        "prompt": "Elemen mana yang menjadi judul utama konten halaman?",
        "options": [
            {"id": "h1", "label": "<h1>"},
            {"id": "title", "label": "<title>"},
            {"id": "p", "label": "<p>"},
        ],
        "answer": "h1",
    },
    {
        "prompt": "Atribut apa yang menentukan alamat tujuan tautan?",
        "options": [
            {"id": "src", "label": "src"},
            {"id": "href", "label": "href"},
            {"id": "alt", "label": "alt"},
        ],
        "answer": "href",
    },
    {
        "prompt": "Elemen apa yang digunakan untuk menghubungkan teks label dengan input?",
        "options": [
            {"id": "for", "label": "for"},
            {"id": "value", "label": "value"},
            {"id": "target", "label": "target"},
        ],
        "answer": "for",
    },
    {
        "prompt": "Elemen semantik mana yang membungkus konten utama halaman?",
        "options": [
            {"id": "main", "label": "<main>"},
            {"id": "span", "label": "<span>"},
            {"id": "small", "label": "<small>"},
        ],
        "answer": "main",
    },
]


def connect_db() -> sqlite3.Connection:
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def initialize_db() -> None:
    with connect_db() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires_at);
            CREATE TABLE IF NOT EXISTS progress (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                lesson_slug TEXT NOT NULL,
                completed_at INTEGER NOT NULL,
                PRIMARY KEY (user_id, lesson_slug)
            );
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                attempted_at INTEGER NOT NULL
            );
            """
        )


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ROUNDS)
    return f"pbkdf2_sha256${PASSWORD_ROUNDS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds, salt_hex, digest_hex = encoded.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(rounds)
        )
        return hmac.compare_digest(candidate.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def public_user(row: sqlite3.Row) -> dict[str, object]:
    return {"id": row["id"], "username": row["username"], "email": row["email"]}


def grade_quiz(answers: list[str]) -> dict[str, object]:
    feedback = [answer == question["answer"] for answer, question in zip(answers, QUIZ)]
    score = sum(feedback)
    return {
        "score": score,
        "total": len(QUIZ),
        "passed": score >= 4,
        "feedback": feedback,
    }


class AppHandler(BaseHTTPRequestHandler):
    server_version = "BelajarHTML/1.0"

    def log_message(self, fmt: str, *args: object) -> None:
        logging.info("%s - %s", self.address_string(), fmt % args)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
        super().end_headers()

    def send_json(self, status: int, payload: dict[str, object], headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, object]:
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Ukuran request tidak valid.") from exc
        if size < 0 or size > MAX_BODY_SIZE:
            raise ValueError("Ukuran request terlalu besar.")
        raw = self.rfile.read(size)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Format JSON tidak valid.") from exc
        if not isinstance(payload, dict):
            raise ValueError("Format request tidak valid.")
        return payload

    def request_origin_valid(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        parsed = urlparse(origin)
        host = self.headers.get("Host", "")
        return parsed.netloc == host and parsed.scheme in {"http", "https"}

    def session_user(self, db: sqlite3.Connection) -> sqlite3.Row | None:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            return None
        morsel = cookie.get("session")
        if not morsel:
            return None
        token_hash = hashlib.sha256(morsel.value.encode("utf-8")).hexdigest()
        row = db.execute(
            """SELECT users.id, users.username, users.email
               FROM sessions JOIN users ON users.id = sessions.user_id
               WHERE sessions.token_hash = ? AND sessions.expires_at > ?""",
            (token_hash, int(time.time())),
        ).fetchone()
        return row

    def set_session_cookie(self, token: str, max_age: int) -> str:
        cookie = f"session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}"
        if COOKIE_SECURE:
            cookie += "; Secure"
        return cookie

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        try:
            if path.startswith("/api/"):
                with connect_db() as db:
                    self.handle_api_get(path, db)
            else:
                self.serve_static(path)
        except Exception:
            logging.exception("GET request failed for %s", path)
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Terjadi kesalahan server."})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if not self.request_origin_valid():
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "Origin request tidak diizinkan."})
            return
        try:
            payload = self.read_json()
            with connect_db() as db:
                self.handle_api_post(path, payload, db)
        except ValueError as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except sqlite3.IntegrityError:
            self.send_json(HTTPStatus.CONFLICT, {"error": "Email sudah terdaftar."})
        except Exception:
            logging.exception("POST request failed for %s", path)
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Terjadi kesalahan server."})

    def handle_api_get(self, path: str, db: sqlite3.Connection) -> None:
        if path == "/api/health":
            db.execute("SELECT 1")
            self.send_json(HTTPStatus.OK, {"status": "ok"})
            return
        if path == "/api/me":
            user = self.session_user(db)
            if user:
                self.send_json(HTTPStatus.OK, {"authenticated": True, "user": public_user(user)})
            else:
                self.send_json(HTTPStatus.OK, {"authenticated": False})
            return

        user = self.require_user(db)
        if user is None:
            return
        if path == "/api/lessons":
            progress = {
                row["lesson_slug"]
                for row in db.execute("SELECT lesson_slug FROM progress WHERE user_id = ?", (user["id"],))
            }
            self.send_json(
                HTTPStatus.OK,
                {"lessons": [{**lesson, "completed": lesson["slug"] in progress} for lesson in LESSONS]},
            )
        elif path == "/api/quiz":
            self.send_json(HTTPStatus.OK, {"questions": self.public_quiz()})
        elif path == "/api/progress":
            completed = [
                row["lesson_slug"]
                for row in db.execute(
                    "SELECT lesson_slug FROM progress WHERE user_id = ? ORDER BY completed_at",
                    (user["id"],),
                )
            ]
            attempt = db.execute(
                """SELECT score, total, attempted_at FROM quiz_attempts
                   WHERE user_id = ? ORDER BY attempted_at DESC, id DESC LIMIT 1""",
                (user["id"],),
            ).fetchone()
            self.send_json(
                HTTPStatus.OK,
                {
                    "completed": completed,
                    "totalLessons": len(LESSONS),
                    "latestQuiz": dict(attempt) if attempt else None,
                },
            )
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint tidak ditemukan."})

    def public_quiz(self) -> list[dict[str, object]]:
        return [
            {"id": str(index), "prompt": question["prompt"], "options": question["options"]}
            for index, question in enumerate(QUIZ)
        ]

    def require_user(self, db: sqlite3.Connection) -> sqlite3.Row | None:
        user = self.session_user(db)
        if user is None:
            self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Silakan masuk terlebih dahulu."})
        return user

    def handle_api_post(
        self, path: str, payload: dict[str, object], db: sqlite3.Connection
    ) -> None:
        if path == "/api/register":
            self.register(payload, db)
        elif path == "/api/login":
            self.login(payload, db)
        elif path == "/api/logout":
            self.logout(db)
        elif path == "/api/quiz/submit":
            self.submit_quiz(payload, db)
        elif path.startswith("/api/progress/"):
            self.complete_lesson(path, db)
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint tidak ditemukan."})

    def register(self, payload: dict[str, object], db: sqlite3.Connection) -> None:
        username = payload.get("username")
        email = payload.get("email")
        password = payload.get("password")
        if not all(isinstance(value, str) for value in (username, email, password)):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Lengkapi semua kolom."})
            return
        username = username.strip()
        email = email.strip().lower()
        if not USERNAME_RE.fullmatch(username):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Username 3–32 karakter: huruf, angka, atau garis bawah."})
            return
        if not EMAIL_RE.fullmatch(email):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Alamat email tidak valid."})
            return
        if len(password) < 10 or len(password) > 128:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Kata sandi harus 10–128 karakter."})
            return
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            self.send_json(HTTPStatus.CONFLICT, {"error": "Email sudah terdaftar."})
            return
        cursor = db.execute(
            "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (username, email, hash_password(password), int(time.time())),
        )
        user = db.execute("SELECT id, username, email FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
        self.create_session(db, user)

    def login(self, payload: dict[str, object], db: sqlite3.Connection) -> None:
        email = payload.get("email")
        password = payload.get("password")
        if not isinstance(email, str) or not isinstance(password, str):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Masukkan email dan kata sandi."})
            return
        user_row = db.execute(
            "SELECT id, username, email, password_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
        valid = user_row is not None and verify_password(password, user_row["password_hash"])
        if not valid:
            self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Email atau kata sandi salah."})
            return
        self.create_session(db, user_row)

    def create_session(self, db: sqlite3.Connection, user: sqlite3.Row) -> None:
        token = secrets.token_urlsafe(32)
        expires_at = int(time.time()) + SESSION_DAYS * 24 * 60 * 60
        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(time.time()),))
        db.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (hashlib.sha256(token.encode("utf-8")).hexdigest(), user["id"], expires_at),
        )
        db.commit()
        self.send_json(
            HTTPStatus.OK,
            {"authenticated": True, "user": public_user(user)},
            {"Set-Cookie": self.set_session_cookie(token, SESSION_DAYS * 24 * 60 * 60)},
        )

    def logout(self, db: sqlite3.Connection) -> None:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            cookie = SimpleCookie()
        morsel = cookie.get("session")
        if morsel:
            token_hash = hashlib.sha256(morsel.value.encode("utf-8")).hexdigest()
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
        db.commit()
        self.send_json(
            HTTPStatus.OK,
            {"authenticated": False},
            {"Set-Cookie": self.set_session_cookie("", 0)},
        )

    def complete_lesson(self, path: str, db: sqlite3.Connection) -> None:
        user = self.require_user(db)
        if user is None:
            return
        slug = unquote(path.removeprefix("/api/progress/"))
        if slug not in {lesson["slug"] for lesson in LESSONS}:
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Materi tidak ditemukan."})
            return
        db.execute(
            """INSERT INTO progress (user_id, lesson_slug, completed_at) VALUES (?, ?, ?)
               ON CONFLICT(user_id, lesson_slug) DO NOTHING""",
            (user["id"], slug, int(time.time())),
        )
        db.commit()
        self.send_json(HTTPStatus.OK, {"completed": True, "lesson": slug})

    def submit_quiz(self, payload: dict[str, object], db: sqlite3.Connection) -> None:
        user = self.require_user(db)
        if user is None:
            return
        answers = payload.get("answers")
        if not isinstance(answers, list) or len(answers) != len(QUIZ) or not all(
            isinstance(answer, str) for answer in answers
        ):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Jawab semua pertanyaan sebelum mengirim kuis."})
            return
        result = grade_quiz(answers)
        db.execute(
            "INSERT INTO quiz_attempts (user_id, score, total, attempted_at) VALUES (?, ?, ?, ?)",
            (user["id"], result["score"], result["total"], int(time.time())),
        )
        db.commit()
        self.send_json(HTTPStatus.OK, result)

    def serve_static(self, path: str) -> None:
        relative = unquote(path).lstrip("/") or "index.html"
        if relative not in {"index.html", "styles.css", "script.js"}:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        requested = ROOT / relative
        if not requested.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        content = requested.read_bytes()
        content_type = "text/html; charset=utf-8" if requested.suffix == ".html" else None
        content_type = content_type or {
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
        }.get(requested.suffix, "application/octet-stream")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    initialize_db()
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    logging.info("Belajar HTML berjalan di http://%s:%s", HOST, PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Server dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
