"""Database abstraction for ExamSetu supporting MySQL (primary) and SQLite (isolated tests)."""

import json
import sqlite3
from pathlib import Path

from auth import hash_password, utc_now_str
from config import AppConfig, get_config
from seed_data import get_seed_questions, get_seed_users, load_cbse_it_pyq_rows

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
except ImportError:  # pragma: no cover
    mysql = None
    MySQLError = Exception


class DbCursor:
    """Thin cursor wrapper exposing consistent fetchone/fetchall/lastrowid across MySQL and SQLite."""

    def __init__(self, raw_cursor, backend: str):
        self._cur = raw_cursor
        self._backend = backend

    @property
    def lastrowid(self) -> int:
        return int(self._cur.lastrowid or 0)

    def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return dict(row) if self._backend == "sqlite" else row

    def fetchall(self) -> list[dict]:
        rows = self._cur.fetchall()
        if self._backend == "sqlite":
            return [dict(r) for r in rows]
        return list(rows)


class DbConnection:
    """Unified connection wrapper translating '?' placeholders to '%s' when running on MySQL."""

    def __init__(self, raw_conn, backend: str):
        self.raw = raw_conn
        self.backend = backend

    def execute(self, sql: str, params: tuple | list = ()) -> DbCursor:
        if self.backend == "mysql":
            cur = self.raw.cursor(dictionary=True, buffered=True)
            sql_mysql = sql.replace("?", "%s")
            cur.execute(sql_mysql, tuple(params))
            return DbCursor(cur, "mysql")
        cur = self.raw.execute(sql, tuple(params))
        return DbCursor(cur, "sqlite")

    def commit(self) -> None:
        self.raw.commit()

    def close(self) -> None:
        self.raw.close()


def is_integrity_error(exc: Exception) -> bool:
    """Return True if the exception represents a unique/foreign-key constraint violation."""
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    if mysql is not None and isinstance(exc, mysql.connector.IntegrityError):
        return True
    return False


def get_connection(cfg: AppConfig | None = None) -> DbConnection:
    """Open a configured DbConnection to MySQL (default) or SQLite."""
    cfg = cfg or get_config()
    if cfg.db_backend == "sqlite":
        cfg.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(cfg.sqlite_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return DbConnection(conn, "sqlite")

    if mysql is None:
        raise RuntimeError("mysql-connector-python is not installed. Run: pip install mysql-connector-python")

    conn = mysql.connector.connect(
        host=cfg.mysql_host,
        port=cfg.mysql_port,
        user=cfg.mysql_user,
        password=cfg.mysql_password,
        database=cfg.mysql_database,
        charset="utf8mb4",
        use_unicode=True,
    )
    return DbConnection(conn, "mysql")


def _init_mysql_schema(cfg: AppConfig) -> None:
    if mysql is None:
        raise RuntimeError("mysql-connector-python is not installed.")
    try:
        bootstrap = mysql.connector.connect(
            host=cfg.mysql_host,
            port=cfg.mysql_port,
            user=cfg.mysql_user,
            password=cfg.mysql_password,
            database=cfg.mysql_database,
            charset="utf8mb4",
            use_unicode=True,
        )
        needs_create_db = False
    except MySQLError as exc:
        if getattr(exc, "errno", None) != 1049:
            raise
        bootstrap = mysql.connector.connect(
            host=cfg.mysql_host,
            port=cfg.mysql_port,
            user=cfg.mysql_user,
            password=cfg.mysql_password,
            charset="utf8mb4",
            use_unicode=True,
        )
        needs_create_db = True

    try:
        cur = bootstrap.cursor()
        if needs_create_db:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{cfg.mysql_database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cur.execute(f"USE `{cfg.mysql_database}`")
        statements = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                username VARCHAR(32) NOT NULL,
                display_name VARCHAR(80) NOT NULL,
                mobile_number VARCHAR(20) NULL,
                role ENUM('student', 'admin') NOT NULL DEFAULT 'student',
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                preferred_medium ENUM('en', 'hi', 'gu') NOT NULL DEFAULT 'en',
                password_hash VARCHAR(128) NOT NULL,
                salt VARCHAR(64) NOT NULL,
                created_at DATETIME NOT NULL,
                PRIMARY KEY (id),
                UNIQUE KEY uq_users_username (username),
                UNIQUE KEY uq_users_mobile (mobile_number)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS otp_codes (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                mobile_number VARCHAR(20) NOT NULL,
                purpose ENUM('register', 'reset_password') NOT NULL,
                otp_code VARCHAR(10) NOT NULL,
                verified TINYINT(1) NOT NULL DEFAULT 0,
                expires_at DATETIME NOT NULL,
                created_at DATETIME NOT NULL,
                PRIMARY KEY (id),
                KEY idx_otp_lookup (mobile_number, purpose, created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS sessions (
                token VARCHAR(128) NOT NULL,
                user_id BIGINT UNSIGNED NOT NULL,
                created_at DATETIME NOT NULL,
                expires_at DATETIME NOT NULL,
                PRIMARY KEY (token),
                KEY idx_sessions_user (user_id),
                CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS questions (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                author_id BIGINT UNSIGNED NOT NULL,
                qtype ENUM('objective', 'true_false', 'one_word', 'matching', 'fill_blank') NOT NULL DEFAULT 'objective',
                exam_category ENUM('competitive', 'school_exam') NOT NULL DEFAULT 'competitive',
                exam_name VARCHAR(80) NOT NULL,
                state_name VARCHAR(64) NOT NULL DEFAULT 'All',
                grade VARCHAR(40) NOT NULL DEFAULT 'All',
                stream VARCHAR(32) NOT NULL DEFAULT 'All',
                subject VARCHAR(64) NOT NULL,
                topic VARCHAR(120) NOT NULL,
                difficulty ENUM('easy', 'medium', 'hard') NOT NULL DEFAULT 'medium',
                marks INT UNSIGNED NOT NULL DEFAULT 1,
                available_mediums VARCHAR(24) NOT NULL DEFAULT 'en,hi,gu',
                image_data MEDIUMTEXT NULL,
                content_en JSON NULL,
                content_hi JSON NULL,
                content_gu JSON NULL,
                status ENUM('pending', 'verified', 'rejected') NOT NULL DEFAULT 'pending',
                admin_note VARCHAR(500) NOT NULL DEFAULT '',
                verified_by BIGINT UNSIGNED NULL,
                verified_at DATETIME NULL,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL,
                PRIMARY KEY (id),
                KEY idx_questions_status (status),
                KEY idx_questions_author (author_id),
                KEY idx_questions_mock_filter (status, exam_category, exam_name, state_name, grade, stream, subject),
                CONSTRAINT fk_questions_author FOREIGN KEY (author_id) REFERENCES users (id) ON DELETE CASCADE,
                CONSTRAINT fk_questions_verifier FOREIGN KEY (verified_by) REFERENCES users (id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS attempts (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                user_id BIGINT UNSIGNED NOT NULL,
                question_id BIGINT UNSIGNED NOT NULL,
                is_correct TINYINT(1) NOT NULL,
                created_at DATETIME NOT NULL,
                PRIMARY KEY (id),
                KEY idx_attempts_user (user_id),
                CONSTRAINT fk_attempts_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                CONSTRAINT fk_attempts_question FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS mock_tests (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                user_id BIGINT UNSIGNED NULL,
                exam_category VARCHAR(32) NOT NULL DEFAULT 'all',
                exam_name VARCHAR(80) NOT NULL DEFAULT 'All',
                state_name VARCHAR(64) NOT NULL DEFAULT 'all',
                grade VARCHAR(40) NOT NULL DEFAULT 'All',
                stream VARCHAR(32) NOT NULL DEFAULT 'all',
                medium VARCHAR(16) NOT NULL DEFAULT 'en',
                subject VARCHAR(64) NOT NULL DEFAULT 'all',
                topic VARCHAR(120) NOT NULL DEFAULT 'All',
                question_ids JSON NOT NULL,
                total_questions INT UNSIGNED NOT NULL,
                marks_per_question INT UNSIGNED NOT NULL DEFAULT 1,
                negative_marks_per_wrong INT UNSIGNED NOT NULL DEFAULT 0,
                total_marks INT UNSIGNED NOT NULL,
                score INT NULL,
                correct_count INT UNSIGNED NULL,
                wrong_count INT UNSIGNED NULL,
                unanswered_count INT UNSIGNED NULL,
                time_taken_sec INT UNSIGNED NULL,
                status ENUM('in_progress', 'completed') NOT NULL DEFAULT 'in_progress',
                started_at DATETIME NOT NULL,
                completed_at DATETIME NULL,
                PRIMARY KEY (id),
                KEY idx_mock_tests_user (user_id),
                CONSTRAINT fk_mock_tests_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS mock_test_answers (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
                mock_test_id BIGINT UNSIGNED NOT NULL,
                question_id BIGINT UNSIGNED NOT NULL,
                user_answer JSON NULL,
                is_correct TINYINT(1) NOT NULL DEFAULT 0,
                marks_awarded INT NOT NULL DEFAULT 0,
                PRIMARY KEY (id),
                UNIQUE KEY uq_mock_answer (mock_test_id, question_id),
                CONSTRAINT fk_mta_test FOREIGN KEY (mock_test_id) REFERENCES mock_tests (id) ON DELETE CASCADE,
                CONSTRAINT fk_mta_question FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
        ]
        for stmt in statements:
            cur.execute(stmt)
        _migrate_mysql_schema(cur, cfg.mysql_database)
        bootstrap.commit()
    finally:
        bootstrap.close()


def _mysql_table_cols(cur, db_name: str, table: str) -> dict[str, str]:
    cur.execute(
        """
        SELECT COLUMN_NAME, COLUMN_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """,
        (db_name, table),
    )
    return {row[0]: str(row[1]) for row in cur.fetchall()}


def _migrate_mysql_schema(cur, db_name: str) -> None:
    """Safely upgrade older examsetu MySQL tables with newer columns, enums, and signed score support."""
    user_cols = _mysql_table_cols(cur, db_name, "users")
    if "mobile_number" not in user_cols:
        cur.execute(
            "ALTER TABLE users ADD COLUMN mobile_number VARCHAR(20) NULL AFTER display_name, "
            "ADD UNIQUE KEY uq_users_mobile (mobile_number)"
        )
    if "is_active" not in user_cols:
        cur.execute("ALTER TABLE users ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1 AFTER role")
    if "gu" not in user_cols.get("preferred_medium", ""):
        cur.execute("ALTER TABLE users MODIFY COLUMN preferred_medium ENUM('en', 'hi', 'gu') NOT NULL DEFAULT 'en'")

    demo_mobiles = [("admin", "9000000001"), ("student1", "9000000002"), ("student2", "9000000003")]
    for uname, mob in demo_mobiles:
        cur.execute(
            "UPDATE users SET mobile_number = %s WHERE username = %s AND mobile_number IS NULL",
            (mob, uname),
        )

    q_cols = _mysql_table_cols(cur, db_name, "questions")
    if "school_board" in q_cols.get("exam_category", "") and "school_exam" not in q_cols.get("exam_category", ""):
        cur.execute(
            "ALTER TABLE questions MODIFY COLUMN exam_category "
            "ENUM('competitive', 'school_board', 'school_exam') NOT NULL DEFAULT 'competitive'"
        )
        cur.execute("UPDATE questions SET exam_category = 'school_exam' WHERE exam_category = 'school_board'")
        cur.execute(
            "ALTER TABLE questions MODIFY COLUMN exam_category "
            "ENUM('competitive', 'school_exam') NOT NULL DEFAULT 'competitive'"
        )
    if "fill_blank" not in q_cols.get("qtype", ""):
        cur.execute(
            "ALTER TABLE questions MODIFY COLUMN qtype "
            "ENUM('objective', 'true_false', 'one_word', 'matching', 'fill_blank') NOT NULL DEFAULT 'objective'"
        )
    if "state_name" not in q_cols:
        cur.execute("ALTER TABLE questions ADD COLUMN state_name VARCHAR(64) NOT NULL DEFAULT 'All' AFTER exam_name")
    if "stream" not in q_cols:
        cur.execute("ALTER TABLE questions ADD COLUMN stream VARCHAR(32) NOT NULL DEFAULT 'All' AFTER grade")
    if "enum" in q_cols.get("available_mediums", "").lower():
        cur.execute("ALTER TABLE questions MODIFY COLUMN available_mediums VARCHAR(24) NOT NULL DEFAULT 'en,hi,gu'")
    if "image_data" not in q_cols:
        cur.execute("ALTER TABLE questions ADD COLUMN image_data MEDIUMTEXT NULL AFTER available_mediums")
    if "content_gu" not in q_cols:
        cur.execute("ALTER TABLE questions ADD COLUMN content_gu JSON NULL AFTER content_hi")

    mt_cols = _mysql_table_cols(cur, db_name, "mock_tests")
    if "state_name" not in mt_cols:
        cur.execute("ALTER TABLE mock_tests ADD COLUMN state_name VARCHAR(64) NOT NULL DEFAULT 'all' AFTER exam_name")
    if "stream" not in mt_cols:
        cur.execute("ALTER TABLE mock_tests ADD COLUMN stream VARCHAR(32) NOT NULL DEFAULT 'all' AFTER grade")
    if "enum" in mt_cols.get("medium", "").lower():
        cur.execute("ALTER TABLE mock_tests MODIFY COLUMN medium VARCHAR(16) NOT NULL DEFAULT 'en'")
    if "negative_marks_per_wrong" not in mt_cols:
        cur.execute("ALTER TABLE mock_tests ADD COLUMN negative_marks_per_wrong INT UNSIGNED NOT NULL DEFAULT 0 AFTER marks_per_question")
    if "unsigned" in mt_cols.get("score", "").lower():
        cur.execute("ALTER TABLE mock_tests MODIFY COLUMN score INT NULL")

    mta_cols = _mysql_table_cols(cur, db_name, "mock_test_answers")
    if "unsigned" in mta_cols.get("marks_awarded", "").lower():
        cur.execute("ALTER TABLE mock_test_answers MODIFY COLUMN marks_awarded INT NOT NULL DEFAULT 0")


def _sqlite_table_cols(conn: DbConnection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r["name"] for r in rows}


def _init_sqlite_schema(conn: DbConnection) -> None:
    conn.raw.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            mobile_number TEXT UNIQUE,
            role TEXT NOT NULL CHECK (role IN ('student', 'admin')),
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            preferred_medium TEXT NOT NULL DEFAULT 'en' CHECK (preferred_medium IN ('en', 'hi', 'gu')),
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS otp_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mobile_number TEXT NOT NULL,
            purpose TEXT NOT NULL CHECK (purpose IN ('register', 'reset_password')),
            otp_code TEXT NOT NULL,
            verified INTEGER NOT NULL DEFAULT 0,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            qtype TEXT NOT NULL CHECK (qtype IN ('objective', 'true_false', 'one_word', 'matching', 'fill_blank')),
            exam_category TEXT NOT NULL CHECK (exam_category IN ('competitive', 'school_exam')),
            exam_name TEXT NOT NULL,
            state_name TEXT NOT NULL DEFAULT 'All',
            grade TEXT NOT NULL DEFAULT 'All',
            stream TEXT NOT NULL DEFAULT 'All',
            subject TEXT NOT NULL,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
            marks INTEGER NOT NULL DEFAULT 1,
            available_mediums TEXT NOT NULL DEFAULT 'en,hi,gu',
            image_data TEXT,
            content_en TEXT,
            content_hi TEXT,
            content_gu TEXT,
            status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'rejected')),
            admin_note TEXT NOT NULL DEFAULT '',
            verified_by INTEGER REFERENCES users(id),
            verified_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
            is_correct INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS mock_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            exam_category TEXT NOT NULL DEFAULT 'all',
            exam_name TEXT NOT NULL DEFAULT 'All',
            state_name TEXT NOT NULL DEFAULT 'all',
            grade TEXT NOT NULL DEFAULT 'All',
            stream TEXT NOT NULL DEFAULT 'all',
            medium TEXT NOT NULL DEFAULT 'en',
            subject TEXT NOT NULL DEFAULT 'all',
            topic TEXT NOT NULL DEFAULT 'All',
            question_ids TEXT NOT NULL,
            total_questions INTEGER NOT NULL,
            marks_per_question INTEGER NOT NULL DEFAULT 1,
            negative_marks_per_wrong INTEGER NOT NULL DEFAULT 0,
            total_marks INTEGER NOT NULL,
            score INTEGER,
            correct_count INTEGER,
            wrong_count INTEGER,
            unanswered_count INTEGER,
            time_taken_sec INTEGER,
            status TEXT NOT NULL DEFAULT 'in_progress',
            started_at TEXT NOT NULL,
            completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS mock_test_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mock_test_id INTEGER NOT NULL REFERENCES mock_tests(id) ON DELETE CASCADE,
            question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
            user_answer TEXT,
            is_correct INTEGER NOT NULL DEFAULT 0,
            marks_awarded INTEGER NOT NULL DEFAULT 0,
            UNIQUE(mock_test_id, question_id)
        );

        CREATE INDEX IF NOT EXISTS idx_questions_status ON questions(status);
        CREATE INDEX IF NOT EXISTS idx_questions_author ON questions(author_id);
        CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts(user_id);
        CREATE INDEX IF NOT EXISTS idx_mock_tests_user ON mock_tests(user_id);
        CREATE INDEX IF NOT EXISTS idx_otp_lookup ON otp_codes(mobile_number, purpose, created_at);
        """
    )

    q_cols = _sqlite_table_cols(conn, "questions")
    for col, ddl in [
        ("state_name", "TEXT NOT NULL DEFAULT 'All'"),
        ("stream", "TEXT NOT NULL DEFAULT 'All'"),
        ("image_data", "TEXT"),
        ("content_gu", "TEXT"),
    ]:
        if col not in q_cols:
            conn.execute(f"ALTER TABLE questions ADD COLUMN {col} {ddl}")

    mt_cols = _sqlite_table_cols(conn, "mock_tests")
    for col, ddl in [
        ("state_name", "TEXT NOT NULL DEFAULT 'all'"),
        ("stream", "TEXT NOT NULL DEFAULT 'all'"),
        ("negative_marks_per_wrong", "INTEGER NOT NULL DEFAULT 0"),
    ]:
        if col not in mt_cols:
            conn.execute(f"ALTER TABLE mock_tests ADD COLUMN {col} {ddl}")

    conn.commit()


def init_db(cfg: AppConfig | None = None) -> None:
    """Create database/tables if missing and seed initial users and multilingual questions."""
    cfg = cfg or get_config()
    if cfg.db_backend == "mysql":
        _init_mysql_schema(cfg)
        conn = get_connection(cfg)
    else:
        conn = get_connection(cfg)
        _init_sqlite_schema(conn)

    try:
        _seed_if_empty(conn)
        _sync_cbse_it_pyq_table(conn)
    finally:
        conn.close()


def _sync_cbse_it_pyq_table(conn: DbConnection) -> None:
    """Create and populate the cbse_it_class10_20yr_pyq reference table if empty."""
    rows = load_cbse_it_pyq_rows()
    if not rows:
        return
    if conn.backend == "mysql":
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cbse_it_class10_20yr_pyq (
                question_no INT PRIMARY KEY AUTO_INCREMENT,
                subject VARCHAR(60) DEFAULT 'Information Technology (402)',
                class_level VARCHAR(15) DEFAULT 'Class 10',
                chapter_name VARCHAR(120) NOT NULL,
                question_with_year TEXT NOT NULL,
                option_a VARCHAR(255) NOT NULL,
                option_b VARCHAR(255) NOT NULL,
                option_c VARCHAR(255) NOT NULL,
                option_d VARCHAR(255) NOT NULL,
                correct_answer CHAR(1) NOT NULL,
                explanation TEXT NOT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
    else:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cbse_it_class10_20yr_pyq (
                question_no INTEGER PRIMARY KEY AUTOINCREMENT,
                subject VARCHAR(60) DEFAULT 'Information Technology (402)',
                class_level VARCHAR(15) DEFAULT 'Class 10',
                chapter_name VARCHAR(120) NOT NULL,
                question_with_year TEXT NOT NULL,
                option_a VARCHAR(255) NOT NULL,
                option_b VARCHAR(255) NOT NULL,
                option_c VARCHAR(255) NOT NULL,
                option_d VARCHAR(255) NOT NULL,
                correct_answer CHAR(1) NOT NULL,
                explanation TEXT NOT NULL
            )
            """
        )
    cnt_row = conn.execute("SELECT COUNT(*) AS cnt FROM cbse_it_class10_20yr_pyq").fetchone()
    if cnt_row and int(cnt_row["cnt"]) > 0:
        return
    for row in rows:
        conn.execute(
            """
            INSERT INTO cbse_it_class10_20yr_pyq (
                chapter_name, question_with_year, option_a, option_b, option_c, option_d, correct_answer, explanation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            row,
        )
    conn.commit()


def _seed_if_empty(conn: DbConnection) -> None:
    now = utc_now_str()
    row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
    user_ids: dict[str, int] = {}

    if not row or row["cnt"] == 0:
        for username, display_name, mobile_number, role, medium, password in get_seed_users():
            pw_hash, salt = hash_password(password)
            cur = conn.execute(
                """
                INSERT INTO users (username, display_name, mobile_number, role, is_active, preferred_medium, password_hash, salt, created_at)
                VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (username, display_name, mobile_number, role, medium, pw_hash, salt, now),
            )
            user_ids[username] = cur.lastrowid
    else:
        for uname in ("admin", "student1", "student2"):
            u_row = conn.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
            if u_row:
                user_ids[uname] = int(u_row["id"])
        if "admin" not in user_ids:
            any_admin = conn.execute("SELECT id FROM users WHERE role = 'admin' ORDER BY id ASC LIMIT 1").fetchone()
            any_user = conn.execute("SELECT id FROM users ORDER BY id ASC LIMIT 1").fetchone()
            fallback_id = int((any_admin or any_user)["id"])
            user_ids["admin"] = fallback_id
        user_ids.setdefault("student1", user_ids["admin"])
        user_ids.setdefault("student2", user_ids["admin"])

    existing_prompts = set()
    for erow in conn.execute("SELECT content_en FROM questions WHERE content_en IS NOT NULL").fetchall():
        try:
            c = json.loads(erow["content_en"]) if isinstance(erow["content_en"], str) else erow["content_en"]
            if c and c.get("prompt"):
                existing_prompts.add(c["prompt"].strip())
        except Exception:
            pass

    questions_seed = get_seed_questions(user_ids["admin"], user_ids["student1"], user_ids["student2"])
    for q in questions_seed:
        prompt_en = (q.get("content_en") or {}).get("prompt", "").strip()
        if prompt_en and prompt_en in existing_prompts:
            continue
        verified_at = now if q["status"] == "verified" else None
        conn.execute(
            """
            INSERT INTO questions (
                author_id, qtype, exam_category, exam_name, state_name, grade, stream, subject, topic,
                difficulty, marks, available_mediums, image_data, content_en, content_hi, content_gu,
                status, admin_note, verified_by, verified_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?)
            """,
            (
                q["author_id"],
                q["qtype"],
                q["exam_category"],
                q["exam_name"],
                q.get("state_name", "All"),
                q.get("grade", "All"),
                q.get("stream", "All"),
                q["subject"],
                q["topic"],
                q["difficulty"],
                q["available_mediums"],
                q.get("image_data"),
                json.dumps(q["content_en"], ensure_ascii=False) if q.get("content_en") else None,
                json.dumps(q["content_hi"], ensure_ascii=False) if q.get("content_hi") else None,
                json.dumps(q["content_gu"], ensure_ascii=False) if q.get("content_gu") else None,
                q["status"],
                q["verified_by"],
                verified_at,
                now,
                now,
            ),
        )
    conn.commit()


def _sql_quote(val) -> str:
    if val is None:
        return "NULL"
    s = str(val).replace("\\", "\\\\").replace("'", "''")
    return f"'{s}'"


def export_seed_sql(output_path: Path) -> None:
    """Generate sql/seed_questions.sql from seed_data.py for direct MySQL Workbench import."""
    now = utc_now_str()
    lines = [
        "-- ExamSetu Multilingual Seed Data (English + Hindi + Gujarati, Photo Recognition + All Types)",
        "-- Demo credentials:",
        "--   Admin:     admin / admin123 (mobile: 9000000001)",
        "--   Student 1: student1 / student123 (mobile: 9000000002)",
        "--   Student 2: student2 / student123 (mobile: 9000000003)",
        "USE examsetu;",
        "",
    ]

    for idx, (username, display_name, mobile_number, role, medium, password) in enumerate(get_seed_users(), start=1):
        pw_hash, salt = hash_password(password)
        lines.append(
            "INSERT INTO users (id, username, display_name, mobile_number, role, is_active, preferred_medium, password_hash, salt, created_at) "
            f"VALUES ({idx}, {_sql_quote(username)}, {_sql_quote(display_name)}, {_sql_quote(mobile_number)}, {_sql_quote(role)}, 1, "
            f"{_sql_quote(medium)}, {_sql_quote(pw_hash)}, {_sql_quote(salt)}, {_sql_quote(now)}) "
            "ON DUPLICATE KEY UPDATE username=username;"
        )

    lines.append("")
    for q in get_seed_questions(1, 2, 3):
        verified_at = now if q["status"] == "verified" else None
        c_en = json.dumps(q["content_en"], ensure_ascii=False) if q.get("content_en") else None
        c_hi = json.dumps(q["content_hi"], ensure_ascii=False) if q.get("content_hi") else None
        c_gu = json.dumps(q["content_gu"], ensure_ascii=False) if q.get("content_gu") else None
        lines.append(
            "INSERT INTO questions (author_id, qtype, exam_category, exam_name, state_name, grade, stream, subject, topic, "
            "difficulty, marks, available_mediums, image_data, content_en, content_hi, content_gu, status, admin_note, "
            "verified_by, verified_at, created_at, updated_at) VALUES ("
            f"{q['author_id']}, {_sql_quote(q['qtype'])}, {_sql_quote(q['exam_category'])}, "
            f"{_sql_quote(q['exam_name'])}, {_sql_quote(q.get('state_name', 'All'))}, {_sql_quote(q.get('grade', 'All'))}, "
            f"{_sql_quote(q.get('stream', 'All'))}, {_sql_quote(q['subject'])}, {_sql_quote(q['topic'])}, "
            f"{_sql_quote(q['difficulty'])}, 1, {_sql_quote(q['available_mediums'])}, {_sql_quote(q.get('image_data'))}, "
            f"{_sql_quote(c_en)}, {_sql_quote(c_hi)}, {_sql_quote(c_gu)}, {_sql_quote(q['status'])}, '', "
            f"{q['verified_by'] if q['verified_by'] is not None else 'NULL'}, "
            f"{_sql_quote(verified_at)}, {_sql_quote(now)}, {_sql_quote(now)});"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
