# -*- coding: utf-8 -*-
import sqlite3
import os
import datetime
import hashlib

from utils.prefix_generator import arabic_to_latin_prefix
from utils.code_generator import (
    ensure_dir,
    generate_barcode_png,
    generate_qrcode_png,
    build_pdf,
)


class Database:
    def __init__(self, db_name="library.db"):
        self.db_name = db_name
        self.current_user = "system"
        self.dashboard_refresh = None
        self._init_db()

        self.backfill_missing_prefixes()

    # ---------------- اتصال به دیتابیس ----------------
    def connect(self):
        conn = sqlite3.connect(self.db_name)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
        except:
            pass
        return conn

    # ---------------- ایجاد جداول ----------------
    def _init_db(self):
        db_dir = os.path.dirname(self.db_name) or "."
        os.makedirs(db_dir, exist_ok=True)

        with self.connect() as conn:
            c = conn.cursor()

            # --- کاربران ---
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT DEFAULT 'user',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # --- کتاب‌ها ---
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT,
                    category TEXT,
                    copies INTEGER DEFAULT 0,
                    barcode TEXT,
                    qrcode TEXT,
                    notes TEXT,
                    prefix TEXT,                                  -- ✅ NEW
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # ✅ اگر دیتابیس قدیمی است و prefix ندارد
            try:
                c.execute("SELECT prefix FROM books LIMIT 1")
            except:
                try:
                    c.execute("ALTER TABLE books ADD COLUMN prefix TEXT")
                except:
                    pass

            # --- نسخه‌ها ---
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS copies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    serial_code TEXT UNIQUE,
                    status TEXT DEFAULT 'متوفر',
                    qr_text TEXT,
                    active INTEGER DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_update DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
                )
            """
            )

            # اگر دیتابیس قدیمی active ندارد → اضافه کن
            try:
                c.execute("SELECT active FROM copies LIMIT 1")
            except:
                try:
                    c.execute("ALTER TABLE copies ADD COLUMN active INTEGER DEFAULT 1")
                except:
                    pass

            # --- تراکنش‌ها ---
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    copy_id INTEGER NOT NULL,
                    action TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    user TEXT,
                    note TEXT,
                    FOREIGN KEY(copy_id) REFERENCES copies(id) ON DELETE CASCADE
                )
            """
            )

            # --- آرشیو کتاب‌ها ---
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS deleted_books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER,
                    title TEXT,
                    author TEXT,
                    category TEXT,
                    copies INTEGER,
                    deleted_by TEXT,
                    deleted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT
                )
            """
            )

            conn.commit()

            # کاربر اولیه
            c.execute("SELECT COUNT(*) FROM users")
            if c.fetchone()[0] == 0:
                self.add_user("admin", "admin", "admin")

    # ---------------- لاگ ----------------
    def log_action(self, user, action, details=""):
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        os.makedirs("logs", exist_ok=True)
        with open("logs/actions.log", "a", encoding="utf-8") as f:
            f.write(f"[{now}] ({user}) - {action}: {details}\n")

    # ---------------- کاربران ----------------
    def hash_password(self, password):
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def add_user(self, username, password, role="user"):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT 1 FROM users WHERE username=?", (username,))
            if c.fetchone():
                raise Exception("المستخدم موجود مسبقاً.")
            c.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, self.hash_password(password), role),
            )
            conn.commit()

    def verify_user(self, username, password):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT password, role FROM users WHERE username=?", (username,))
            row = c.fetchone()
            if not row:
                return False, None

            stored, role = row
            if stored == self.hash_password(password):
                self.current_user = username
                self.log_action(username, "تسجيل دخول")
                self._refresh_dashboard()
                return True, role

            return False, None

    def logout_user(self):
        self.log_action(self.current_user, "تسجيل خروج")
        self.current_user = "system"
        self._refresh_dashboard()

    # ==========================================================
    # ✅ Prefix helpers (NEW)
    # ==========================================================
    def _prefix_exists(self, prefix: str) -> bool:
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT 1 FROM books WHERE prefix=? LIMIT 1", (prefix,))
            return c.fetchone() is not None

    def _make_unique_prefix(self, base_prefix: str) -> str:
        """
        اگر prefix تکراری بود، خودش با شمارنده یکتا می‌کند:
        ABC, ABC2, ABC3, ...
        """
        base = (base_prefix or "BK").upper()
        base = "".join(ch for ch in base if ch.isalnum()) or "BK"

        if not self._prefix_exists(base):
            return base

        i = 2
        while True:
            p = f"{base}{i}"
            if not self._prefix_exists(p):
                return p
            i += 1

    def get_book_prefix(self, book_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT prefix FROM books WHERE id=?", (book_id,))
            row = c.fetchone()
            return row[0] if row else None

    def backfill_missing_prefixes(self):
        """
        برای کتاب‌های قدیمی که prefix ندارند.
        (اختیاری) یکبار اجرا کن.
        """
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT id, title FROM books WHERE prefix IS NULL OR prefix=''")
            rows = c.fetchall()

            if not rows:
                return

            for book_id, title in rows:
                base = arabic_to_latin_prefix(title) or "BK"
                unique = self._make_unique_prefix(base)
                c.execute("UPDATE books SET prefix=? WHERE id=?", (unique, book_id))
                self.log_action(
                    self.current_user,
                    "Prefix Old Books",
                    f"{title} | prefix={unique}",
                )

            conn.commit()

    # ---------------- کتاب‌ها ----------------
    def add_book(self, title, author, category, copies, notes=""):
        """
        ✅ منطق جدید:
        - prefix فقط یکبار ساخته می‌شود و در books.prefix ذخیره می‌شود
        - serial نسخه‌ها فقط از prefix ساخته می‌شود: PREFIX-0001, PREFIX-0002, ...
        """
        copies = int(copies or 0)
        if copies < 0:
            copies = 0

        # prefix یکبار
        base_prefix = arabic_to_latin_prefix(title) or "BK"
        prefix = self._make_unique_prefix(base_prefix)

        with self.connect() as conn:
            c = conn.cursor()

            c.execute(
                "INSERT INTO books (title, author, category, copies, notes, prefix) VALUES (?, ?, ?, 0, ?, ?)",
                (title, author, category, notes, prefix),
            )
            book_id = c.lastrowid

            created = 0
            for i in range(1, copies + 1):
                serial = f"{prefix}-{i:04d}"
                c.execute(
                    "INSERT INTO copies (book_id, serial_code, qr_text, status, active) VALUES (?, ?, ?, 'متوفر', 1)",
                    (book_id, serial, serial),
                )
                created += 1

            # آپدیت تعداد نسخه‌های فعال
            c.execute(
                "SELECT COUNT(*) FROM copies WHERE book_id=? AND status='متوفر' AND active=1",
                (book_id,),
            )
            available = c.fetchone()[0] or 0
            c.execute("UPDATE books SET copies=? WHERE id=?", (available, book_id))

            conn.commit()

        self.log_action(
            self.current_user, "إضافة كتاب", f"{title} ({copies} نسخ) | prefix={prefix}"
        )
        self._refresh_dashboard()

    def get_books(self):
        with self.connect() as conn:
            c = conn.cursor()
            # ✅ prefix را هم برگردان
            c.execute(
                "SELECT id, title, author, category, copies, prefix, created_at FROM books ORDER BY id DESC"
            )
            return c.fetchall()

    def get_first_copy(self, book_id):
        """
        اولین نسخه فعال یک کتاب را برمی‌گرداند (serial_code)
        اگر نسخه‌ای وجود نداشت → None
        """
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT serial_code
                FROM copies
                WHERE book_id = ?
                AND active = 1
                ORDER BY id ASC
                LIMIT 1
            """,
                (book_id,),
            )
            row = c.fetchone()
            return row[0] if row else None

    def get_book_by_id(self, book_id):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                "SELECT title, author, category, copies, prefix, created_at FROM books WHERE id=?",
                (book_id,),
            )
            row = c.fetchone()
            if not row:
                return None
            return {
                "id": book_id,
                "title": row[0],
                "author": row[1],
                "category": row[2],
                "copies": row[3],
                "prefix": row[4],
                "created_at": row[5],
            }

    def get_book_info(self, book_id):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                "SELECT title, author, category, prefix FROM books WHERE id=?",
                (book_id,),
            )
            row = c.fetchone()
            if not row:
                return None
            return {
                "title": row[0],
                "author": row[1],
                "category": row[2],
                "prefix": row[3],
            }

    # ---------------- حذف کتاب / آرشیو ----------------
    def delete_book(self, book_id, user=None):
        if user is None:
            user = self.current_user
        return self.archive_deleted_book(book_id, user)

    def archive_deleted_book(self, book_id, user="system"):
        with self.connect() as conn:
            c = conn.cursor()

            c.execute(
                "SELECT title, author, category, copies, notes FROM books WHERE id=?",
                (book_id,),
            )
            row = c.fetchone()
            if not row:
                return False

            title, author, category, copies, notes = row

            c.execute("UPDATE copies SET active=0 WHERE book_id=?", (book_id,))
            c.execute(
                """
                INSERT INTO deleted_books
                    (book_id, title, author, category, copies, deleted_by, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (book_id, title, author, category, copies, user, notes),
            )
            c.execute("DELETE FROM books WHERE id=?", (book_id,))
            conn.commit()

        self.log_action(user, "أرشفة كتاب محذوف", f"{title} ({copies} نسخ)")
        self._refresh_dashboard()
        return True

    def list_deleted_books(self, limit=200):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT book_id, deleted_at, title, author, category, copies, deleted_by
                FROM deleted_books
                ORDER BY deleted_at DESC
                LIMIT ?
                """,
                (limit,),
            )
            return c.fetchall()

    def last_added_books(self, limit=5):
        with self.connect() as conn:
            c = conn.cursor()
            query = (
                "SELECT title, author, created_at "
                "FROM books ORDER BY id DESC LIMIT ?"
            )
            c.execute(query, (int(limit),))
            return c.fetchall()

    # ---------------- نسخه‌ها ----------------
    def get_copy_by_serial(self, serial_code):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT id, book_id, serial_code, status, qr_text, created_at, last_update
                FROM copies
                WHERE serial_code=? AND active=1
                """,
                (serial_code,),
            )
            return c.fetchone()

    def get_book_copies(self, book_id):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT id, serial_code, status
                FROM copies
                WHERE book_id=? AND active=1
                ORDER BY id
            """,
                (book_id,),
            )
            return c.fetchall()

    def get_copies_of_book(self, book_id):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                """
                SELECT id, book_id, serial_code, status, qr_text, created_at, last_update
                FROM copies
                WHERE book_id=? AND active=1
                ORDER BY id
            """,
                (book_id,),
            )
            return c.fetchall()

    def update_copy_status(self, copy_id, new_status, action, user=""):
        with self.connect() as conn:
            c = conn.cursor()

            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            c.execute(
                "UPDATE copies SET status=?, last_update=? WHERE id=? AND active=1",
                (new_status, now, copy_id),
            )

            c.execute(
                "INSERT INTO transactions (copy_id, action, timestamp, user) VALUES (?, ?, ?, ?)",
                (copy_id, action, now, user or self.current_user),
            )

            c.execute("SELECT book_id FROM copies WHERE id=?", (copy_id,))
            row = c.fetchone()
            if row:
                book_id = row[0]
                self._update_book_copy_count(book_id, conn=conn)

            conn.commit()

        self._refresh_dashboard()

    def _update_book_copy_count(self, book_id, conn=None):
        close = False
        if conn is None:
            conn = self.connect()
            close = True

        c = conn.cursor()
        c.execute(
            "SELECT COUNT(*) FROM copies WHERE book_id=? AND status='متوفر' AND active=1",
            (book_id,),
        )
        available = c.fetchone()[0] or 0
        c.execute("UPDATE books SET copies=? WHERE id=?", (available, book_id))

        if close:
            conn.commit()
            conn.close()

    # ---------------- آمار داشبورد ----------------
    def stats_overview(self):
        with self.connect() as conn:
            c = conn.cursor()

            c.execute("SELECT COUNT(*) FROM books")
            total_books = c.fetchone()[0] or 0

            c.execute("SELECT COUNT(*) FROM copies WHERE active=1")
            real_copies = c.fetchone()[0] or 0

            c.execute(
                """
                SELECT status, COUNT(*)
                FROM copies
                WHERE active=1
                GROUP BY status
            """
            )
            rows = c.fetchall()
            counts = {status: cnt for status, cnt in rows}

        return {
            "total_books": total_books,
            "real_copies": real_copies,
            "available": counts.get("متوفر", 0),
            "sold": counts.get("مباع", 0),
            "gifted": counts.get("مهدى", 0),
            "out": counts.get("خارج", 0),
            "lost": counts.get("مفقود", 0),
        }

    # ---------------- گزارش لاگ ----------------
    def get_logs(self, limit=200):
        path = os.path.join("logs", "actions.log")
        if not os.path.exists(path):
            return []

        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()[-limit:]

        logs = []
        for line in lines:
            try:
                ts = line.split("]")[0].replace("[", "")
                user = line.split("(")[1].split(")")[0]
                action = line.split(") - ")[1].strip()
                logs.append((ts, user, action))
            except:
                continue

        return list(reversed(logs))

    # ---------------- داشبورد ----------------
    def _refresh_dashboard(self):
        if callable(self.dashboard_refresh):
            self.dashboard_refresh()

    # ==========================================================
    # ✅ بررسی وجود بارکد / QR
    # منطق جدید: برای UI تیک‌ها بهتر است "فیزیکی" چک شود.
    # ==========================================================
    def _codes_folder(self, book_id):
        prefix = self.get_book_prefix(book_id)
        if not prefix:
            return None
        return os.path.join("codes", prefix)

    def book_has_barcode(self, book_id):
        folder = self._codes_folder(book_id)
        if not folder:
            return False
        return os.path.exists(os.path.join(folder, "barcode.png"))

    def book_has_qrcode(self, book_id):
        folder = self._codes_folder(book_id)
        if not folder:
            return False
        return os.path.exists(os.path.join(folder, "qr.png"))
