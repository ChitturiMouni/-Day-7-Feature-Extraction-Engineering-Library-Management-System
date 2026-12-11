import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Database:
    def __init__(self, path):
        self.path = str(path)

    @contextmanager
    def connect(self):
        """Open a SQLite connection and always close it after use.

        sqlite3.Connection's context manager commits/rolls back transactions,
        but does not close the connection. Explicitly close it here so temporary
        database files can be removed reliably on Windows.
        """
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self):
        with self.connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    isbn TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    total_copies INTEGER NOT NULL CHECK(total_copies > 0),
                    available_copies INTEGER NOT NULL CHECK(available_copies >= 0 AND available_copies <= total_copies)
                );
                CREATE TABLE IF NOT EXISTS members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE
                );
                CREATE TABLE IF NOT EXISTS loans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL REFERENCES books(id),
                    member_id INTEGER NOT NULL REFERENCES members(id),
                    checkout_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    return_date TEXT,
                    status TEXT NOT NULL CHECK(status IN ('active', 'returned'))
                );
            """)

    def get_book(self, isbn):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM books WHERE isbn = ?", (isbn,)).fetchone()
            return dict(row) if row else None

    def get_member_by_email(self, email):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM members WHERE email = ?", (email,)).fetchone()
            return dict(row) if row else None

    def list_books(self):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM books ORDER BY title")]

    def list_members(self):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM members ORDER BY name")]

    def list_loans(self):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM loans ORDER BY id")]

    def scalar(self, sql):
        with self.connect() as conn:
            return conn.execute(sql).fetchone()[0]
