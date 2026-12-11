import re
from datetime import date, timedelta
from lms.database import Database


class LibraryService:
    def __init__(self, database: Database):
        self.db = database
        self.db.initialize()

    def add_book(self, isbn, title, author, copies=1):
        if not all(isinstance(v, str) and v.strip() for v in (isbn, title, author)):
            raise ValueError("ISBN, title, and author are required.")
        if not isinstance(copies, int) or isinstance(copies, bool) or copies <= 0:
            raise ValueError("copies must be a positive integer.")
        with self.db.connect() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO books(isbn,title,author,total_copies,available_copies) VALUES(?,?,?,?,?)",
                    (isbn.strip(), title.strip(), author.strip(), copies, copies))
            except Exception as exc:
                if "UNIQUE" in str(exc):
                    raise ValueError("A book with this ISBN already exists.") from exc
                raise
            return cur.lastrowid

    def add_member(self, name, email):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Member name is required.")
        if not isinstance(email, str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
            raise ValueError("A valid email address is required.")
        with self.db.connect() as conn:
            try:
                cur = conn.execute("INSERT INTO members(name,email) VALUES(?,?)", (name.strip(), email.strip().lower()))
            except Exception as exc:
                if "UNIQUE" in str(exc):
                    raise ValueError("A member with this email already exists.") from exc
                raise
            return cur.lastrowid

    def checkout(self, isbn, member_id, days=14, today=None):
        if not isinstance(days, int) or isinstance(days, bool) or days <= 0:
            raise ValueError("Loan duration must be a positive integer.")
        if not isinstance(member_id, int) or isinstance(member_id, bool) or member_id <= 0:
            raise ValueError("member_id must be a positive integer.")
        today = today or date.today()
        if not isinstance(today, date):
            raise ValueError("today must be a date.")
        with self.db.connect() as conn:
            book = conn.execute("SELECT * FROM books WHERE isbn=?", (isbn,)).fetchone()
            member = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if not book:
                raise LookupError("Book ISBN was not found.")
            if not member:
                raise LookupError("Member was not found.")
            if book["available_copies"] < 1:
                raise RuntimeError("No copies are currently available.")
            due = today + timedelta(days=days)
            conn.execute("UPDATE books SET available_copies=available_copies-1 WHERE id=?", (book["id"],))
            cur = conn.execute(
                "INSERT INTO loans(book_id,member_id,checkout_date,due_date,status) VALUES(?,?,?,?, 'active')",
                (book["id"], member_id, today.isoformat(), due.isoformat()))
            return cur.lastrowid

    def return_book(self, loan_id, returned_on=None):
        if not isinstance(loan_id, int) or isinstance(loan_id, bool) or loan_id <= 0:
            raise ValueError("loan_id must be a positive integer.")
        returned_on = returned_on or date.today()
        with self.db.connect() as conn:
            loan = conn.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            if not loan:
                raise LookupError("Loan was not found.")
            if loan["status"] == "returned":
                raise ValueError("This loan has already been returned.")
            if returned_on < date.fromisoformat(loan["checkout_date"]):
                raise ValueError("Return date cannot be before checkout date.")
            conn.execute("UPDATE loans SET return_date=?, status='returned' WHERE id=?",
                         (returned_on.isoformat(), loan_id))
            conn.execute("UPDATE books SET available_copies=available_copies+1 WHERE id=?", (loan["book_id"],))

    def stats(self):
        return {
            "books": self.db.scalar("SELECT COUNT(*) FROM books"),
            "members": self.db.scalar("SELECT COUNT(*) FROM members"),
            "active_loans": self.db.scalar("SELECT COUNT(*) FROM loans WHERE status='active'"),
            "available_copies": self.db.scalar("SELECT COALESCE(SUM(available_copies),0) FROM books"),
        }
