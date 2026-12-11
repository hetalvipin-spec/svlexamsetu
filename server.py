"""HTTP REST API and static PWA server for ExamSetu (MySQL-backed)."""

import argparse
import json
import mimetypes
import random
import re
from datetime import datetime
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from auth import (
    create_otp_code,
    create_session,
    delete_session,
    delete_user_sessions,
    dispatch_sms_otp,
    get_user_by_token,
    hash_password,
    normalize_mobile,
    utc_now_str,
    verify_and_consume_otp,
    verify_password,
)
from config import AppConfig, get_config
from db import DbConnection, get_connection, init_db, is_integrity_error
from validators import ValidationError, _clean_str, validate_mock_start_payload, validate_mobile_number, validate_question_payload

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_BODY_BYTES = 1024 * 1024


def _decode_json_col(val):
    if val is None:
        return None
    if isinstance(val, (dict, list)):
        return val
    return json.loads(val)


def _format_dt(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.isoformat()
    return str(val)


def _serialize_user(row: dict) -> dict:
    return {
        "id": row["id"],
        "username": row["username"],
        "display_name": row["display_name"],
        "mobile_number": row.get("mobile_number"),
        "role": row["role"],
        "is_active": bool(row.get("is_active", 1)),
        "preferred_medium": row["preferred_medium"],
        "created_at": _format_dt(row.get("created_at")),
    }


def _serialize_question(row: dict, include_answers: bool = True) -> dict:
    content_en = _decode_json_col(row.get("content_en"))
    content_hi = _decode_json_col(row.get("content_hi"))
    content_gu = _decode_json_col(row.get("content_gu"))

    if not include_answers:
        content_en = _strip_answer(row["qtype"], content_en) if content_en else None
        content_hi = _strip_answer(row["qtype"], content_hi) if content_hi else None
        content_gu = _strip_answer(row["qtype"], content_gu) if content_gu else None

    return {
        "id": row["id"],
        "author_id": row["author_id"],
        "author_name": row.get("author_name"),
        "author_username": row.get("author_username"),
        "qtype": row["qtype"],
        "exam_category": row["exam_category"],
        "exam_name": row["exam_name"],
        "state_name": row.get("state_name") or "All",
        "grade": row["grade"],
        "stream": row.get("stream") or "All",
        "subject": row["subject"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "marks": row.get("marks", 1),
        "available_mediums": row["available_mediums"],
        "image_data": row.get("image_data"),
        "content_en": content_en,
        "content_hi": content_hi,
        "content_gu": content_gu,
        "status": row["status"],
        "admin_note": row.get("admin_note") or "",
        "verified_by": row.get("verified_by"),
        "verified_by_name": row.get("verified_by_name"),
        "verified_at": _format_dt(row.get("verified_at")),
        "created_at": _format_dt(row.get("created_at")),
        "updated_at": _format_dt(row.get("updated_at")),
    }


def _strip_answer(qtype: str, content: dict) -> dict:
    """Return a copy of question content safe to send during an active mock test."""
    if qtype == "objective":
        return {"prompt": content["prompt"], "options": content["options"]}
    if qtype == "true_false":
        return {"prompt": content["prompt"]}
    if qtype in {"one_word", "fill_blank"}:
        return {"prompt": content["prompt"], "hint": content.get("hint", "")}
    if qtype == "matching":
        return {"prompt": content["prompt"], "pairs": content["pairs"]}
    return {"prompt": content.get("prompt", "")}


def _normalize_text(val: str) -> str:
    return " ".join(str(val or "").strip().lower().split())


def _pick_primary_content(row: dict, medium: str) -> tuple[dict | None, dict | None, dict | None, dict | None]:
    c_en = _decode_json_col(row.get("content_en"))
    c_hi = _decode_json_col(row.get("content_hi"))
    c_gu = _decode_json_col(row.get("content_gu"))
    if medium == "gu" and c_gu:
        primary = c_gu
    elif medium == "hi" and c_hi:
        primary = c_hi
    else:
        primary = c_en or c_hi or c_gu
    return primary, c_en, c_hi, c_gu


def _grade_question(row: dict, raw_answer, medium: str) -> tuple[bool, bool]:
    """Evaluate a user's answer for a single question. Returns (answered, is_correct)."""
    if raw_answer is None:
        return False, False
    qtype = row["qtype"]
    primary, c_en, c_hi, c_gu = _pick_primary_content(row, medium)
    if primary is None:
        return False, False

    if qtype == "objective":
        idx = raw_answer.get("selectedIndex") if isinstance(raw_answer, dict) else raw_answer
        if idx is None or isinstance(idx, bool) or not isinstance(idx, int):
            return False, False
        return True, idx == primary["correctIndex"]

    if qtype == "true_false":
        val = raw_answer.get("selectedBool") if isinstance(raw_answer, dict) else raw_answer
        if not isinstance(val, bool):
            return False, False
        return True, val == primary["correctBool"]

    if qtype in {"one_word", "fill_blank"}:
        text = raw_answer.get("text") if isinstance(raw_answer, dict) else raw_answer
        typed = _normalize_text(text)
        if not typed:
            return False, False
        acceptable = []
        for lang_obj in (c_en, c_hi, c_gu):
            if lang_obj and lang_obj.get("acceptableAnswers"):
                acceptable.extend(lang_obj["acceptableAnswers"])
            if lang_obj and lang_obj.get("answer"):
                acceptable.append(lang_obj["answer"])
        return True, any(_normalize_text(ans) == typed for ans in acceptable)

    if qtype == "matching":
        pairs_map = raw_answer.get("pairs") if isinstance(raw_answer, dict) else raw_answer
        if not isinstance(pairs_map, dict):
            return False, False
        expected_len = len(primary["pairs"])
        if len(pairs_map) < expected_len:
            return False, False
        for i in range(expected_len):
            val = pairs_map.get(str(i)) if str(i) in pairs_map else pairs_map.get(i)
            if val != i:
                return True, False
        return True, True

    return False, False


class ExamRequestHandler(SimpleHTTPRequestHandler):
    """Serves static PWA assets and JSON REST API endpoints."""

    server_version = "ExamSetuHTTP/2.0"

    def __init__(self, *args, cfg: AppConfig | None = None, **kwargs):
        self.cfg = cfg or get_config()
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def log_message(self, format: str, *args) -> None:
        pass

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")

    def _send_json(self, status: int, payload: dict | list) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValidationError("Invalid Content-Length header.") from exc
        if length <= 0:
            raise ValidationError("Request body is required.")
        if length > MAX_BODY_BYTES:
            raise ValidationError("Request body is too large.")
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError("Invalid JSON body.") from exc
        if not isinstance(data, dict):
            raise ValidationError("JSON body must be an object.")
        return data

    def _extract_bearer_token(self) -> str | None:
        header = self.headers.get("Authorization", "")
        if header.startswith("Bearer "):
            return header[7:].strip()
        return None

    def _current_user(self, conn: DbConnection) -> dict | None:
        token = self._extract_bearer_token()
        return get_user_by_token(conn, token) if token else None

    def _require_user(self, conn: DbConnection) -> dict | None:
        user = self._current_user(conn)
        if user is None:
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Authentication required."})
            return None
        return user

    def _require_admin(self, conn: DbConnection) -> dict | None:
        user = self._require_user(conn)
        if user is None:
            return None
        if user["role"] != "admin":
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Admin privileges required."})
            return None
        return user

    # ---- HTTP verb dispatchers ----

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_get(parsed)
            return
        if parsed.path == "/privacy-policy":
            self._serve_static("/privacy-policy.html")
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_post(parsed)
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_put(parsed)
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_patch(parsed)
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_delete(parsed)
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    def _serve_static(self, req_path: str) -> None:
        if req_path in {"", "/"}:
            req_path = "/index.html"
        safe_rel = req_path.lstrip("/")
        target = (STATIC_DIR / safe_rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            target = STATIC_DIR / "index.html"
        mime_type, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".json":
            mime_type = "application/manifest+json; charset=utf-8"
        elif target.suffix == ".js":
            mime_type = "application/javascript; charset=utf-8"
        elif target.suffix == ".css":
            mime_type = "text/css; charset=utf-8"
        elif target.suffix == ".svg":
            mime_type = "image/svg+xml"
        elif target.suffix == ".html":
            mime_type = "text/html; charset=utf-8"
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ---- GET handlers ----

    def _handle_api_get(self, parsed) -> None:
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"ok": True, "db_backend": self.cfg.db_backend})
            return

        conn = get_connection(self.cfg)
        try:
            if path == "/api/auth/me":
                user = self._require_user(conn)
                if user:
                    self._send_json(HTTPStatus.OK, {"user": user})
                return

            if path == "/api/catalog":
                self._get_catalog(conn)
                return

            if path == "/api/questions":
                self._get_questions(conn, qs)
                return

            if path == "/api/stats":
                self._get_stats(conn)
                return

            if path == "/api/mock-tests/history":
                self._get_mock_history(conn)
                return

            mock_detail_match = re.fullmatch(r"/api/mock-tests/(\d+)", path)
            if mock_detail_match:
                self._get_mock_test_detail(conn, int(mock_detail_match.group(1)))
                return

            if path == "/api/admin/users":
                self._admin_list_users(conn)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        finally:
            conn.close()

    def _get_catalog(self, conn: DbConnection) -> None:
        """Return verified question hierarchy for Mock Test selectors."""
        rows = conn.execute(
            """
            SELECT exam_category, exam_name, state_name, grade, stream, subject, topic,
                   (content_en IS NOT NULL) AS has_en,
                   (content_hi IS NOT NULL) AS has_hi,
                   (content_gu IS NOT NULL) AS has_gu,
                   COUNT(*) AS cnt
            FROM questions
            WHERE status = 'verified'
            GROUP BY exam_category, exam_name, state_name, grade, stream, subject, topic,
                     (content_en IS NOT NULL), (content_hi IS NOT NULL), (content_gu IS NOT NULL)
            ORDER BY exam_category, exam_name, state_name, grade, stream, subject, topic
            """
        ).fetchall()
        for r in rows:
            r["has_en"] = bool(r["has_en"])
            r["has_hi"] = bool(r["has_hi"])
            r["has_gu"] = bool(r["has_gu"])
        self._send_json(HTTPStatus.OK, {"items": rows})

    def _get_questions(self, conn: DbConnection, qs: dict) -> None:
        scope = (qs.get("scope", ["verified"])[0] or "verified").lower()
        where_clauses = []
        params: list = []

        if scope == "verified":
            where_clauses.append("q.status = 'verified'")
        elif scope == "mine":
            user = self._require_user(conn)
            if not user:
                return
            where_clauses.append("q.author_id = ?")
            params.append(user["id"])
            status_filter = qs.get("status", [None])[0]
            if status_filter in {"pending", "verified", "rejected"}:
                where_clauses.append("q.status = ?")
                params.append(status_filter)
        elif scope == "admin_queue":
            admin = self._require_admin(conn)
            if not admin:
                return
            status_filter = qs.get("status", ["pending"])[0]
            if status_filter in {"pending", "verified", "rejected"}:
                where_clauses.append("q.status = ?")
                params.append(status_filter)
        else:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid scope."})
            return

        for param_name, col_name in [
            ("qtype", "q.qtype"),
            ("exam_category", "q.exam_category"),
            ("exam_name", "q.exam_name"),
            ("state_name", "q.state_name"),
            ("grade", "q.grade"),
            ("stream", "q.stream"),
            ("subject", "q.subject"),
            ("topic", "q.topic"),
            ("difficulty", "q.difficulty"),
        ]:
            val = qs.get(param_name, [None])[0]
            if val and val.lower() != "all":
                if param_name == "stream":
                    where_clauses.append("(q.stream = ? OR LOWER(q.stream) = 'all')")
                else:
                    where_clauses.append(f"{col_name} = ?")
                params.append(val)

        medium = (qs.get("medium", [None])[0] or "").lower()
        if medium == "en":
            where_clauses.append("q.content_en IS NOT NULL")
        elif medium == "hi":
            where_clauses.append("q.content_hi IS NOT NULL")
        elif medium == "gu":
            where_clauses.append("q.content_gu IS NOT NULL")

        search = (qs.get("search", [""])[0] or "").strip().lower()
        if search:
            if conn.backend == "sqlite":
                where_clauses.append(
                    "(LOWER(COALESCE(q.content_en, '')) LIKE ? "
                    "OR LOWER(COALESCE(q.content_hi, '')) LIKE ? "
                    "OR LOWER(COALESCE(q.content_gu, '')) LIKE ? "
                    "OR LOWER(q.topic) LIKE ? OR LOWER(q.exam_name) LIKE ?)"
                )
            else:
                where_clauses.append(
                    "(LOWER(COALESCE(CAST(q.content_en AS CHAR), '')) LIKE ? "
                    "OR LOWER(COALESCE(CAST(q.content_hi AS CHAR), '')) LIKE ? "
                    "OR LOWER(COALESCE(CAST(q.content_gu AS CHAR), '')) LIKE ? "
                    "OR LOWER(q.topic) LIKE ? OR LOWER(q.exam_name) LIKE ?)"
                )
            like_term = f"%{search}%"
            params.extend([like_term, like_term, like_term, like_term, like_term])

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        rows = conn.execute(
            f"""
            SELECT
                q.*,
                u.display_name AS author_name,
                u.username AS author_username,
                v.display_name AS verified_by_name
            FROM questions q
            JOIN users u ON u.id = q.author_id
            LEFT JOIN users v ON v.id = q.verified_by
            {where_sql}
            ORDER BY q.created_at DESC, q.id DESC
            """,
            params,
        ).fetchall()

        self._send_json(HTTPStatus.OK, {"questions": [_serialize_question(r) for r in rows]})

    def _get_stats(self, conn: DbConnection) -> None:
        user = self._current_user(conn)

        verified_rows = conn.execute(
            "SELECT qtype, COUNT(*) AS cnt FROM questions WHERE status = 'verified' GROUP BY qtype"
        ).fetchall()
        by_type = {r["qtype"]: int(r["cnt"]) for r in verified_rows}
        total_verified = sum(by_type.values())

        by_exam_rows = conn.execute(
            "SELECT exam_name, COUNT(*) AS cnt FROM questions WHERE status = 'verified' GROUP BY exam_name ORDER BY cnt DESC"
        ).fetchall()
        by_exam = {r["exam_name"]: int(r["cnt"]) for r in by_exam_rows}

        photo_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM questions WHERE status = 'verified' AND image_data IS NOT NULL AND image_data != ''"
        ).fetchone()

        result: dict = {
            "total_verified": total_verified,
            "photo_questions": int(photo_row["cnt"]) if photo_row else 0,
            "by_type": {
                "objective": by_type.get("objective", 0),
                "true_false": by_type.get("true_false", 0),
                "one_word": by_type.get("one_word", 0),
                "matching": by_type.get("matching", 0),
                "fill_blank": by_type.get("fill_blank", 0),
            },
            "by_exam": by_exam,
        }

        if user:
            att = conn.execute(
                """
                SELECT
                    COUNT(*) AS attempted,
                    COALESCE(SUM(is_correct), 0) AS correct
                FROM attempts
                WHERE user_id = ?
                """,
                (user["id"],),
            ).fetchone()
            mock_agg = conn.execute(
                """
                SELECT
                    COUNT(*) AS cnt,
                    COALESCE(SUM(score), 0) AS sum_score,
                    COALESCE(SUM(total_marks), 0) AS sum_total_marks
                FROM mock_tests
                WHERE user_id = ? AND status = 'completed'
                """,
                (user["id"],),
            ).fetchone()
            mine = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM questions WHERE author_id = ? GROUP BY status",
                (user["id"],),
            ).fetchall()
            mine_map = {r["status"]: int(r["cnt"]) for r in mine}
            sum_score = int(mock_agg["sum_score"] or 0)
            sum_total_marks = int(mock_agg["sum_total_marks"] or 0)
            overall_pct = round((sum_score / sum_total_marks) * 100, 1) if sum_total_marks > 0 else 0.0
            result["user_stats"] = {
                "attempted": int(att["attempted"]),
                "correct": int(att["correct"]),
                "mock_tests_completed": int(mock_agg["cnt"]),
                "mock_total_score": sum_score,
                "mock_total_marks": sum_total_marks,
                "mock_overall_percentage": overall_pct,
                "submitted_pending": mine_map.get("pending", 0),
                "submitted_verified": mine_map.get("verified", 0),
                "submitted_rejected": mine_map.get("rejected", 0),
            }
            if user["role"] == "admin":
                pending_row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM questions WHERE status = 'pending'"
                ).fetchone()
                users_row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
                result["admin_pending_count"] = int(pending_row["cnt"])
                result["admin_users_count"] = int(users_row["cnt"])

        self._send_json(HTTPStatus.OK, result)

    def _get_mock_history(self, conn: DbConnection) -> None:
        user = self._require_user(conn)
        if not user:
            return
        rows = conn.execute(
            """
            SELECT id, exam_category, exam_name, state_name, grade, stream, medium, subject, topic,
                   total_questions, marks_per_question, negative_marks_per_wrong, total_marks, score,
                   correct_count, wrong_count, unanswered_count, time_taken_sec,
                   status, started_at, completed_at
            FROM mock_tests
            WHERE user_id = ? AND status = 'completed'
            ORDER BY completed_at DESC, id DESC
            LIMIT 100
            """,
            (user["id"],),
        ).fetchall()
        sum_score = 0
        sum_marks = 0
        pct_sum = 0.0
        for r in rows:
            r["started_at"] = _format_dt(r.get("started_at"))
            r["completed_at"] = _format_dt(r.get("completed_at"))
            tm = int(r.get("total_marks") or 0)
            sc = int(r.get("score") or 0)
            pct = round((sc / tm) * 100, 1) if tm > 0 else 0.0
            r["percentage"] = pct
            sum_score += sc
            sum_marks += tm
            pct_sum += pct
        total_exams = len(rows)
        summary = {
            "total_exams": total_exams,
            "total_score": sum_score,
            "total_marks": sum_marks,
            "overall_percentage": round((sum_score / sum_marks) * 100, 1) if sum_marks > 0 else 0.0,
            "average_percentage": round(pct_sum / total_exams, 1) if total_exams > 0 else 0.0,
        }
        self._send_json(HTTPStatus.OK, {"history": rows, "summary": summary})

    def _get_mock_test_detail(self, conn: DbConnection, mock_test_id: int) -> None:
        user = self._require_user(conn)
        if not user:
            return
        test_row = conn.execute("SELECT * FROM mock_tests WHERE id = ?", (mock_test_id,)).fetchone()
        if test_row is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Mock test not found."})
            return
        if test_row["user_id"] is not None and test_row["user_id"] != user["id"] and user["role"] != "admin":
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Access denied."})
            return
        if test_row["status"] != "completed":
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Mock test is not completed yet."})
            return

        q_ids = _decode_json_col(test_row["question_ids"]) or []
        ans_rows = conn.execute(
            "SELECT question_id, user_answer, is_correct, marks_awarded FROM mock_test_answers WHERE mock_test_id = ?",
            (mock_test_id,),
        ).fetchall()
        ans_by_qid = {int(r["question_id"]): r for r in ans_rows}

        q_by_id = {}
        if q_ids:
            placeholders = ",".join("?" for _ in q_ids)
            q_rows = conn.execute(
                f"""
                SELECT q.*, u.display_name AS author_name, u.username AS author_username, v.display_name AS verified_by_name
                FROM questions q
                JOIN users u ON u.id = q.author_id
                LEFT JOIN users v ON v.id = q.verified_by
                WHERE q.id IN ({placeholders})
                """,
                q_ids,
            ).fetchall()
            q_by_id = {int(r["id"]): r for r in q_rows}

        review_items = []
        for qid in q_ids:
            q_row = q_by_id.get(int(qid))
            if not q_row:
                continue
            ans_row = ans_by_qid.get(int(qid))
            user_ans = _decode_json_col(ans_row["user_answer"]) if ans_row else None
            review_items.append(
                {
                    "question": _serialize_question(q_row, include_answers=True),
                    "user_answer": user_ans,
                    "answered": user_ans is not None,
                    "is_correct": bool(ans_row["is_correct"]) if ans_row else False,
                    "marks_awarded": int(ans_row["marks_awarded"]) if ans_row else 0,
                }
            )

        tm = int(test_row["total_marks"] or 0)
        sc = int(test_row["score"] or 0)
        pct = round((sc / tm) * 100, 1) if tm > 0 else 0.0
        self._send_json(
            HTTPStatus.OK,
            {
                "result": {
                    "mock_test_id": mock_test_id,
                    "exam_category": test_row["exam_category"],
                    "exam_name": test_row["exam_name"],
                    "state_name": test_row.get("state_name") or "all",
                    "grade": test_row["grade"],
                    "stream": test_row.get("stream") or "all",
                    "medium": test_row["medium"],
                    "subject": test_row["subject"],
                    "topic": test_row["topic"],
                    "score": sc,
                    "total_marks": tm,
                    "marks_per_question": int(test_row.get("marks_per_question") or 1),
                    "negative_marks_per_wrong": int(test_row.get("negative_marks_per_wrong") or 0),
                    "correct_count": int(test_row.get("correct_count") or 0),
                    "wrong_count": int(test_row.get("wrong_count") or 0),
                    "unanswered_count": int(test_row.get("unanswered_count") or 0),
                    "accuracy_percent": pct,
                    "percentage": pct,
                    "time_taken_sec": int(test_row.get("time_taken_sec") or 0),
                    "completed_at": _format_dt(test_row.get("completed_at")),
                },
                "review": review_items,
            },
        )

    def _admin_list_users(self, conn: DbConnection) -> None:
        admin = self._require_admin(conn)
        if not admin:
            return
        rows = conn.execute(
            """
            SELECT id, username, display_name, mobile_number, role, is_active, preferred_medium, created_at
            FROM users
            ORDER BY id ASC
            """
        ).fetchall()
        self._send_json(HTTPStatus.OK, {"users": [_serialize_user(r) for r in rows]})

    # ---- POST handlers ----

    def _handle_api_post(self, parsed) -> None:
        path = parsed.path
        conn = get_connection(self.cfg)
        try:
            if path == "/api/auth/send-otp":
                self._send_otp(conn)
                return
            if path == "/api/auth/verify-otp-register":
                self._register_with_otp(conn)
                return
            if path == "/api/auth/reset-password-otp":
                self._reset_password_otp(conn)
                return
            if path == "/api/auth/register":
                self._register_with_otp(conn, require_otp=False)
                return
            if path == "/api/auth/login":
                self._login(conn)
                return
            if path == "/api/auth/logout":
                token = self._extract_bearer_token()
                if token:
                    delete_session(conn, token)
                self._send_json(HTTPStatus.OK, {"ok": True})
                return
            if path == "/api/questions":
                self._create_question(conn)
                return
            if path == "/api/attempts":
                self._record_attempt(conn)
                return
            if path == "/api/mock-tests/start":
                self._start_mock_test(conn)
                return
            if path == "/api/admin/users":
                self._admin_create_user(conn)
                return

            submit_match = re.fullmatch(r"/api/mock-tests/(\d+)/submit", path)
            if submit_match:
                self._submit_mock_test(conn, int(submit_match.group(1)))
                return

            verify_match = re.fullmatch(r"/api/admin/questions/(\d+)/verify", path)
            if verify_match:
                self._admin_verify_question(conn, int(verify_match.group(1)))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        except ValidationError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        finally:
            conn.close()

    def _send_otp(self, conn: DbConnection) -> None:
        body = self._read_json_body()
        mobile_number = validate_mobile_number(body.get("mobile_number"), required=True)
        purpose = (body.get("purpose") or "").strip().lower()
        if purpose not in {"register", "reset_password"}:
            raise ValidationError("purpose must be 'register' or 'reset_password'.")

        existing = conn.execute(
            "SELECT id, is_active FROM users WHERE mobile_number = ?",
            (mobile_number,),
        ).fetchone()

        if purpose == "register" and existing is not None:
            raise ValidationError("An account with this mobile number already exists.")
        if purpose == "reset_password":
            if existing is None:
                raise ValidationError("No account found with this mobile number.")
            if not bool(existing["is_active"]):
                raise ValidationError("Account is deactivated. Contact Admin.")

        otp_code = create_otp_code(conn, mobile_number, purpose)
        sms_sent = False
        try:
            sms_sent = dispatch_sms_otp(
                mobile_number,
                otp_code,
                purpose,
                self.cfg.sms_webhook_url,
                self.cfg.sms_api_key,
            )
        except Exception:
            sms_sent = False

        resp = {
            "ok": True,
            "mobile_number": mobile_number,
            "purpose": purpose,
            "sms_sent": sms_sent,
        }
        if not sms_sent:
            # Built-in demo/offline OTP delivery when no external SMS gateway is configured
            resp["demo_otp"] = otp_code
        self._send_json(HTTPStatus.OK, resp)

    def _register_with_otp(self, conn: DbConnection, require_otp: bool = True) -> None:
        body = self._read_json_body()
        username = (body.get("username") or "").strip().lower()
        display_name = (body.get("display_name") or "").strip()
        password = body.get("password") or ""
        preferred_medium = (body.get("preferred_medium") or "en").strip().lower()
        mobile_number = validate_mobile_number(body.get("mobile_number"), required=require_otp)

        if not re.fullmatch(r"[a-z0-9_]{3,24}", username):
            raise ValidationError("Username must be 3-24 characters (letters, numbers, underscore).")
        if not display_name or len(display_name) > 50:
            raise ValidationError("Display name is required (max 50 characters).")
        if len(password) < 6:
            raise ValidationError("Password must be at least 6 characters.")
        if preferred_medium not in {"en", "hi", "gu"}:
            raise ValidationError("preferred_medium must be 'en', 'hi', or 'gu'.")

        if require_otp:
            otp_code = (body.get("otp_code") or "").strip()
            if not otp_code:
                raise ValidationError("OTP verification code is required.")
            if not verify_and_consume_otp(conn, mobile_number, "register", otp_code):
                raise ValidationError("Invalid or expired OTP code.")

        pw_hash, salt = hash_password(password)
        now = utc_now_str()
        try:
            cur = conn.execute(
                """
                INSERT INTO users (username, display_name, mobile_number, role, is_active, preferred_medium, password_hash, salt, created_at)
                VALUES (?, ?, ?, 'student', 1, ?, ?, ?, ?)
                """,
                (username, display_name, mobile_number, preferred_medium, pw_hash, salt, now),
            )
            conn.commit()
        except Exception as exc:
            if is_integrity_error(exc):
                raise ValidationError("Username or mobile number is already registered.") from exc
            raise

        user_id = cur.lastrowid
        token = create_session(conn, user_id)
        user = {
            "id": user_id,
            "username": username,
            "display_name": display_name,
            "mobile_number": mobile_number,
            "role": "student",
            "is_active": True,
            "preferred_medium": preferred_medium,
        }
        self._send_json(HTTPStatus.CREATED, {"token": token, "user": user})

    def _reset_password_otp(self, conn: DbConnection) -> None:
        body = self._read_json_body()
        mobile_number = validate_mobile_number(body.get("mobile_number"), required=True)
        otp_code = (body.get("otp_code") or "").strip()
        new_password = body.get("new_password") or ""

        if not otp_code:
            raise ValidationError("OTP verification code is required.")
        if len(new_password) < 6:
            raise ValidationError("New password must be at least 6 characters.")

        row = conn.execute(
            "SELECT id, is_active FROM users WHERE mobile_number = ?",
            (mobile_number,),
        ).fetchone()
        if row is None:
            raise ValidationError("No account found with this mobile number.")
        if not bool(row["is_active"]):
            raise ValidationError("Account is deactivated. Contact Admin.")

        if not verify_and_consume_otp(conn, mobile_number, "reset_password", otp_code):
            raise ValidationError("Invalid or expired OTP code.")

        pw_hash, salt = hash_password(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
            (pw_hash, salt, row["id"]),
        )
        delete_user_sessions(conn, row["id"])
        conn.commit()
        self._send_json(HTTPStatus.OK, {"ok": True, "message": "Password changed successfully. Please sign in."})

    def _login(self, conn: DbConnection) -> None:
        body = self._read_json_body()
        identifier = (body.get("username") or body.get("identifier") or "").strip()
        password = body.get("password") or ""
        if not identifier or not password:
            raise ValidationError("Username (or mobile number) and password are required.")

        lower_id = identifier.lower()
        norm_mob = normalize_mobile(identifier)
        row = conn.execute(
            """
            SELECT id, username, display_name, mobile_number, role, is_active, preferred_medium, password_hash, salt
            FROM users
            WHERE username = ? OR mobile_number = ?
            """,
            (lower_id, norm_mob if norm_mob else lower_id),
        ).fetchone()
        if row is None or not verify_password(password, row["password_hash"], row["salt"]):
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Invalid username/mobile or password."})
            return
        if not bool(row["is_active"]):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Your account has been deactivated by Admin."})
            return

        token = create_session(conn, row["id"])
        user = {
            "id": row["id"],
            "username": row["username"],
            "display_name": row["display_name"],
            "mobile_number": row["mobile_number"],
            "role": row["role"],
            "is_active": True,
            "preferred_medium": row["preferred_medium"],
        }
        self._send_json(HTTPStatus.OK, {"token": token, "user": user})

    def _admin_create_user(self, conn: DbConnection) -> None:
        admin = self._require_admin(conn)
        if not admin:
            return
        body = self._read_json_body()
        username = (body.get("username") or "").strip().lower()
        display_name = _clean_str(body.get("display_name"), "display_name", required=True, max_len=50)
        mobile_number = validate_mobile_number(body.get("mobile_number"), required=False)
        role = (body.get("role") or "student").strip().lower()
        preferred_medium = (body.get("preferred_medium") or "en").strip().lower()
        password = body.get("password") or ""
        is_active = bool(body.get("is_active", True))

        if not re.fullmatch(r"[a-z0-9_]{3,24}", username):
            raise ValidationError("Username must be 3-24 characters (letters, numbers, underscore).")
        if role not in {"student", "admin"}:
            raise ValidationError("role must be 'student' or 'admin'.")
        if preferred_medium not in {"en", "hi", "gu"}:
            raise ValidationError("preferred_medium must be 'en', 'hi', or 'gu'.")
        if len(password) < 6:
            raise ValidationError("Password must be at least 6 characters.")

        pw_hash, salt = hash_password(password)
        now = utc_now_str()
        try:
            cur = conn.execute(
                """
                INSERT INTO users (username, display_name, mobile_number, role, is_active, preferred_medium, password_hash, salt, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (username, display_name, mobile_number, role, 1 if is_active else 0, preferred_medium, pw_hash, salt, now),
            )
            conn.commit()
        except Exception as exc:
            if is_integrity_error(exc):
                raise ValidationError("Username or mobile number is already registered.") from exc
            raise

        row = conn.execute(
            "SELECT id, username, display_name, mobile_number, role, is_active, preferred_medium, created_at FROM users WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
        self._send_json(HTTPStatus.CREATED, {"user": _serialize_user(row)})

    def _create_question(self, conn: DbConnection) -> None:
        user = self._require_user(conn)
        if not user:
            return
        body = self._read_json_body()
        normalized = validate_question_payload(body)

        publish_now = user["role"] == "admin" and bool(body.get("publish_immediately"))
        status = "verified" if publish_now else "pending"
        verified_by = user["id"] if publish_now else None
        now = utc_now_str()
        verified_at = now if publish_now else None

        cur = conn.execute(
            """
            INSERT INTO questions (
                author_id, qtype, exam_category, exam_name, state_name, grade, stream, subject, topic,
                difficulty, marks, available_mediums, image_data, content_en, content_hi, content_gu,
                status, admin_note, verified_by, verified_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?)
            """,
            (
                user["id"],
                normalized["qtype"],
                normalized["exam_category"],
                normalized["exam_name"],
                normalized["state_name"],
                normalized["grade"],
                normalized["stream"],
                normalized["subject"],
                normalized["topic"],
                normalized["difficulty"],
                normalized["available_mediums"],
                normalized["image_data"],
                json.dumps(normalized["content_en"], ensure_ascii=False) if normalized["content_en"] else None,
                json.dumps(normalized["content_hi"], ensure_ascii=False) if normalized["content_hi"] else None,
                json.dumps(normalized["content_gu"], ensure_ascii=False) if normalized["content_gu"] else None,
                status,
                verified_by,
                verified_at,
                now,
                now,
            ),
        )
        conn.commit()
        row = self._fetch_question_by_id(conn, cur.lastrowid)
        self._send_json(HTTPStatus.CREATED, {"question": _serialize_question(row)})

    def _admin_verify_question(self, conn: DbConnection, question_id: int) -> None:
        admin = self._require_admin(conn)
        if not admin:
            return
        existing = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        if existing is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Question not found."})
            return

        body = self._read_json_body()
        action = (body.get("action") or "").strip().lower()
        if action not in {"verify", "reject"}:
            raise ValidationError("action must be 'verify' or 'reject'.")
        admin_note = (body.get("admin_note") or "").strip()
        if len(admin_note) > 500:
            raise ValidationError("admin_note cannot exceed 500 characters.")
        if action == "reject" and not admin_note:
            raise ValidationError("Please provide a brief reason (admin_note) when rejecting a question.")

        now = utc_now_str()
        new_status = "verified" if action == "verify" else "rejected"

        updates = body.get("updates")
        if updates is not None:
            normalized = validate_question_payload(updates)
            conn.execute(
                """
                UPDATE questions
                SET qtype = ?, exam_category = ?, exam_name = ?, state_name = ?, grade = ?, stream = ?,
                    subject = ?, topic = ?, difficulty = ?, available_mediums = ?, image_data = ?,
                    content_en = ?, content_hi = ?, content_gu = ?,
                    status = ?, admin_note = ?, verified_by = ?, verified_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    normalized["qtype"],
                    normalized["exam_category"],
                    normalized["exam_name"],
                    normalized["state_name"],
                    normalized["grade"],
                    normalized["stream"],
                    normalized["subject"],
                    normalized["topic"],
                    normalized["difficulty"],
                    normalized["available_mediums"],
                    normalized["image_data"],
                    json.dumps(normalized["content_en"], ensure_ascii=False) if normalized["content_en"] else None,
                    json.dumps(normalized["content_hi"], ensure_ascii=False) if normalized["content_hi"] else None,
                    json.dumps(normalized["content_gu"], ensure_ascii=False) if normalized["content_gu"] else None,
                    new_status,
                    admin_note,
                    admin["id"],
                    now,
                    now,
                    question_id,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE questions
                SET status = ?, admin_note = ?, verified_by = ?, verified_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_status, admin_note, admin["id"], now, now, question_id),
            )
        conn.commit()
        row = self._fetch_question_by_id(conn, question_id)
        self._send_json(HTTPStatus.OK, {"question": _serialize_question(row)})

    def _record_attempt(self, conn: DbConnection) -> None:
        user = self._require_user(conn)
        if not user:
            return
        body = self._read_json_body()
        question_id = body.get("question_id")
        is_correct = body.get("is_correct")
        if not isinstance(question_id, int) or isinstance(question_id, bool):
            raise ValidationError("question_id must be an integer.")
        if not isinstance(is_correct, bool):
            raise ValidationError("is_correct must be a boolean.")

        q = conn.execute("SELECT id, status FROM questions WHERE id = ?", (question_id,)).fetchone()
        if q is None or q["status"] != "verified":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Verified question not found."})
            return

        conn.execute(
            "INSERT INTO attempts (user_id, question_id, is_correct, created_at) VALUES (?, ?, ?, ?)",
            (user["id"], question_id, 1 if is_correct else 0, utc_now_str()),
        )
        conn.commit()
        self._send_json(HTTPStatus.CREATED, {"ok": True})

    def _start_mock_test(self, conn: DbConnection) -> None:
        user = self._current_user(conn)
        body = self._read_json_body()
        params = validate_mock_start_payload(body)

        medium_col = {"en": "q.content_en", "hi": "q.content_hi", "gu": "q.content_gu"}[params["medium"]]
        where = ["q.status = 'verified'", f"{medium_col} IS NOT NULL"]
        sql_params: list = []

        for key, col in [
            ("exam_category", "q.exam_category"),
            ("exam_name", "q.exam_name"),
            ("state_name", "q.state_name"),
            ("grade", "q.grade"),
            ("stream", "q.stream"),
            ("subject", "q.subject"),
            ("topic", "q.topic"),
        ]:
            val = params[key]
            if val and val.lower() != "all":
                if key == "stream":
                    where.append("(q.stream = ? OR LOWER(q.stream) = 'all')")
                else:
                    where.append(f"{col} = ?")
                sql_params.append(val)

        rows = conn.execute(
            f"""
            SELECT q.*, u.display_name AS author_name, u.username AS author_username, v.display_name AS verified_by_name
            FROM questions q
            JOIN users u ON u.id = q.author_id
            LEFT JOIN users v ON v.id = q.verified_by
            WHERE {' AND '.join(where)}
            ORDER BY q.id ASC
            """,
            sql_params,
        ).fetchall()

        if not rows:
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": "No verified questions match the selected exam/board, state, class, stream, medium, subject, or topic."},
            )
            return

        random.shuffle(rows)
        selected = rows[: params["num_questions"]]
        question_ids = [r["id"] for r in selected]
        total_q = len(selected)
        total_marks = total_q
        neg_per_wrong = 1 if params["exam_category"] == "competitive" else 0
        now = utc_now_str()

        cur = conn.execute(
            """
            INSERT INTO mock_tests (
                user_id, exam_category, exam_name, state_name, grade, stream, medium, subject, topic,
                question_ids, total_questions, marks_per_question, negative_marks_per_wrong, total_marks,
                status, started_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, 'in_progress', ?)
            """,
            (
                user["id"] if user else None,
                params["exam_category"],
                params["exam_name"],
                params["state_name"],
                params["grade"],
                params["stream"],
                params["medium"],
                params["subject"],
                params["topic"],
                json.dumps(question_ids),
                total_q,
                neg_per_wrong,
                total_marks,
                now,
            ),
        )
        conn.commit()

        self._send_json(
            HTTPStatus.CREATED,
            {
                "mock_test": {
                    "id": cur.lastrowid,
                    "exam_category": params["exam_category"],
                    "exam_name": params["exam_name"],
                    "state_name": params["state_name"],
                    "grade": params["grade"],
                    "stream": params["stream"],
                    "medium": params["medium"],
                    "subject": params["subject"],
                    "topic": params["topic"],
                    "total_questions": total_q,
                    "marks_per_question": 1,
                    "negative_marks_per_wrong": neg_per_wrong,
                    "per_question_time_sec": 60,
                    "total_marks": total_marks,
                    "available_matching": len(rows),
                },
                "questions": [_serialize_question(r, include_answers=False) for r in selected],
            },
        )

    def _submit_mock_test(self, conn: DbConnection, mock_test_id: int) -> None:
        test_row = conn.execute("SELECT * FROM mock_tests WHERE id = ?", (mock_test_id,)).fetchone()
        if test_row is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Mock test not found."})
            return
        if test_row["status"] == "completed":
            raise ValidationError("This mock test has already been submitted.")

        user = self._current_user(conn)
        if test_row["user_id"] is not None and (user is None or user["id"] != test_row["user_id"]):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "You cannot submit another user's mock test."})
            return

        body = self._read_json_body()
        answers_map = body.get("answers") or {}
        if not isinstance(answers_map, dict):
            raise ValidationError("answers must be an object mapping question_id to answer.")
        time_taken_sec = body.get("time_taken_sec", 0)
        if not isinstance(time_taken_sec, int) or isinstance(time_taken_sec, bool) or time_taken_sec < 0:
            time_taken_sec = 0

        q_ids = _decode_json_col(test_row["question_ids"])
        placeholders = ",".join("?" for _ in q_ids)
        q_rows = conn.execute(
            f"""
            SELECT q.*, u.display_name AS author_name, u.username AS author_username, v.display_name AS verified_by_name
            FROM questions q
            JOIN users u ON u.id = q.author_id
            LEFT JOIN users v ON v.id = q.verified_by
            WHERE q.id IN ({placeholders})
            """,
            q_ids,
        ).fetchall()
        by_id = {r["id"]: r for r in q_rows}

        neg_per_wrong = int(test_row.get("negative_marks_per_wrong") or 0)
        score = 0
        correct_count = 0
        wrong_count = 0
        unanswered_count = 0
        review_items = []
        now = utc_now_str()

        for qid in q_ids:
            q_row = by_id.get(qid)
            if not q_row:
                continue
            raw_ans = answers_map.get(str(qid))
            if raw_ans is None and qid in answers_map:
                raw_ans = answers_map.get(qid)
            answered, is_correct = _grade_question(q_row, raw_ans, test_row["medium"])

            if not answered:
                marks_awarded = 0
                unanswered_count += 1
            elif is_correct:
                marks_awarded = 1
                correct_count += 1
                score += 1
            else:
                marks_awarded = -neg_per_wrong
                wrong_count += 1
                score -= neg_per_wrong

            conn.execute(
                """
                INSERT INTO mock_test_answers (mock_test_id, question_id, user_answer, is_correct, marks_awarded)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    mock_test_id,
                    qid,
                    json.dumps(raw_ans, ensure_ascii=False) if raw_ans is not None else None,
                    1 if is_correct else 0,
                    marks_awarded,
                ),
            )
            if user and answered:
                conn.execute(
                    "INSERT INTO attempts (user_id, question_id, is_correct, created_at) VALUES (?, ?, ?, ?)",
                    (user["id"], qid, 1 if is_correct else 0, now),
                )

            review_items.append(
                {
                    "question": _serialize_question(q_row, include_answers=True),
                    "user_answer": raw_ans,
                    "answered": answered,
                    "is_correct": is_correct,
                    "marks_awarded": marks_awarded,
                }
            )

        conn.execute(
            """
            UPDATE mock_tests
            SET score = ?, correct_count = ?, wrong_count = ?, unanswered_count = ?,
                time_taken_sec = ?, status = 'completed', completed_at = ?
            WHERE id = ?
            """,
            (score, correct_count, wrong_count, unanswered_count, time_taken_sec, now, mock_test_id),
        )
        conn.commit()

        total_marks = int(test_row["total_marks"])
        pct = round((score / total_marks) * 100, 1) if total_marks > 0 else 0.0
        self._send_json(
            HTTPStatus.OK,
            {
                "result": {
                    "mock_test_id": mock_test_id,
                    "exam_category": test_row["exam_category"],
                    "exam_name": test_row["exam_name"],
                    "state_name": test_row.get("state_name") or "all",
                    "grade": test_row["grade"],
                    "stream": test_row.get("stream") or "all",
                    "medium": test_row["medium"],
                    "subject": test_row["subject"],
                    "topic": test_row["topic"],
                    "score": score,
                    "total_marks": total_marks,
                    "marks_per_question": 1,
                    "negative_marks_per_wrong": neg_per_wrong,
                    "correct_count": correct_count,
                    "wrong_count": wrong_count,
                    "unanswered_count": unanswered_count,
                    "accuracy_percent": pct,
                    "percentage": pct,
                    "time_taken_sec": time_taken_sec,
                    "completed_at": now,
                },
                "review": review_items,
            },
        )

    # ---- PUT / PATCH / DELETE handlers ----

    def _fetch_question_by_id(self, conn: DbConnection, question_id: int) -> dict | None:
        return conn.execute(
            """
            SELECT q.*, u.display_name AS author_name, u.username AS author_username, v.display_name AS verified_by_name
            FROM questions q
            JOIN users u ON u.id = q.author_id
            LEFT JOIN users v ON v.id = q.verified_by
            WHERE q.id = ?
            """,
            (question_id,),
        ).fetchone()

    def _handle_api_put(self, parsed) -> None:
        conn = get_connection(self.cfg)
        try:
            match = re.fullmatch(r"/api/questions/(\d+)", parsed.path)
            if not match:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
                return
            user = self._require_user(conn)
            if not user:
                return
            question_id = int(match.group(1))
            existing = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
            if existing is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Question not found."})
                return

            is_admin = user["role"] == "admin"
            is_author = existing["author_id"] == user["id"]
            if not is_admin:
                if not is_author:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "You can only edit your own questions."})
                    return
                if existing["status"] == "verified":
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Verified questions can only be edited by an Admin."})
                    return

            body = self._read_json_body()
            normalized = validate_question_payload(body)
            now = utc_now_str()
            new_status = existing["status"] if is_admin else "pending"
            new_note = existing["admin_note"] if is_admin else ""

            conn.execute(
                """
                UPDATE questions
                SET qtype = ?, exam_category = ?, exam_name = ?, state_name = ?, grade = ?, stream = ?,
                    subject = ?, topic = ?, difficulty = ?, available_mediums = ?, image_data = ?,
                    content_en = ?, content_hi = ?, content_gu = ?,
                    status = ?, admin_note = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    normalized["qtype"],
                    normalized["exam_category"],
                    normalized["exam_name"],
                    normalized["state_name"],
                    normalized["grade"],
                    normalized["stream"],
                    normalized["subject"],
                    normalized["topic"],
                    normalized["difficulty"],
                    normalized["available_mediums"],
                    normalized["image_data"],
                    json.dumps(normalized["content_en"], ensure_ascii=False) if normalized["content_en"] else None,
                    json.dumps(normalized["content_hi"], ensure_ascii=False) if normalized["content_hi"] else None,
                    json.dumps(normalized["content_gu"], ensure_ascii=False) if normalized["content_gu"] else None,
                    new_status,
                    new_note,
                    now,
                    question_id,
                ),
            )
            conn.commit()
            row = self._fetch_question_by_id(conn, question_id)
            self._send_json(HTTPStatus.OK, {"question": _serialize_question(row)})
        except ValidationError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        finally:
            conn.close()

    def _handle_api_patch(self, parsed) -> None:
        conn = get_connection(self.cfg)
        try:
            if parsed.path == "/api/auth/me":
                user = self._require_user(conn)
                if not user:
                    return
                body = self._read_json_body()
                preferred_medium = body.get("preferred_medium", user["preferred_medium"])
                display_name = body.get("display_name", user["display_name"])
                if preferred_medium not in {"en", "hi", "gu"}:
                    raise ValidationError("preferred_medium must be 'en', 'hi', or 'gu'.")
                if not isinstance(display_name, str) or not display_name.strip() or len(display_name.strip()) > 50:
                    raise ValidationError("display_name must be 1-50 characters.")

                conn.execute(
                    "UPDATE users SET preferred_medium = ?, display_name = ? WHERE id = ?",
                    (preferred_medium, display_name.strip(), user["id"]),
                )
                conn.commit()
                updated = {**user, "preferred_medium": preferred_medium, "display_name": display_name.strip()}
                self._send_json(HTTPStatus.OK, {"user": updated})
                return

            user_match = re.fullmatch(r"/api/admin/users/(\d+)", parsed.path)
            if user_match:
                self._admin_update_user(conn, int(user_match.group(1)))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        except ValidationError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        finally:
            conn.close()

    def _admin_update_user(self, conn: DbConnection, target_user_id: int) -> None:
        admin = self._require_admin(conn)
        if not admin:
            return
        existing = conn.execute("SELECT * FROM users WHERE id = ?", (target_user_id,)).fetchone()
        if existing is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "User not found."})
            return

        body = self._read_json_body()
        display_name = existing["display_name"]
        if "display_name" in body:
            display_name = _clean_str(body.get("display_name"), "display_name", required=True, max_len=50)

        mobile_number = existing["mobile_number"]
        if "mobile_number" in body:
            mobile_number = validate_mobile_number(body.get("mobile_number"), required=False)

        role = existing["role"]
        if "role" in body:
            role = (body.get("role") or "").strip().lower()
            if role not in {"student", "admin"}:
                raise ValidationError("role must be 'student' or 'admin'.")
            if target_user_id == admin["id"] and role != "admin":
                raise ValidationError("You cannot remove your own Admin role.")

        is_active = bool(existing["is_active"])
        if "is_active" in body:
            is_active = bool(body.get("is_active"))
            if target_user_id == admin["id"] and not is_active:
                raise ValidationError("You cannot deactivate your own active Admin account.")

        preferred_medium = existing["preferred_medium"]
        if "preferred_medium" in body:
            preferred_medium = (body.get("preferred_medium") or "").strip().lower()
            if preferred_medium not in {"en", "hi", "gu"}:
                raise ValidationError("preferred_medium must be 'en', 'hi', or 'gu'.")

        pw_hash = existing["password_hash"]
        salt = existing["salt"]
        if body.get("password"):
            new_pw = str(body.get("password"))
            if len(new_pw) < 6:
                raise ValidationError("Password must be at least 6 characters.")
            pw_hash, salt = hash_password(new_pw)

        try:
            conn.execute(
                """
                UPDATE users
                SET display_name = ?, mobile_number = ?, role = ?, is_active = ?,
                    preferred_medium = ?, password_hash = ?, salt = ?
                WHERE id = ?
                """,
                (display_name, mobile_number, role, 1 if is_active else 0, preferred_medium, pw_hash, salt, target_user_id),
            )
            if not is_active:
                delete_user_sessions(conn, target_user_id)
            conn.commit()
        except Exception as exc:
            if is_integrity_error(exc):
                raise ValidationError("Mobile number is already assigned to another user.") from exc
            raise

        row = conn.execute(
            "SELECT id, username, display_name, mobile_number, role, is_active, preferred_medium, created_at FROM users WHERE id = ?",
            (target_user_id,),
        ).fetchone()
        self._send_json(HTTPStatus.OK, {"user": _serialize_user(row)})

    def _handle_api_delete(self, parsed) -> None:
        conn = get_connection(self.cfg)
        try:
            q_match = re.fullmatch(r"/api/questions/(\d+)", parsed.path)
            if q_match:
                user = self._require_user(conn)
                if not user:
                    return
                question_id = int(q_match.group(1))
                existing = conn.execute("SELECT id, author_id, status FROM questions WHERE id = ?", (question_id,)).fetchone()
                if existing is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Question not found."})
                    return
                if user["role"] != "admin":
                    if existing["author_id"] != user["id"] or existing["status"] == "verified":
                        self._send_json(HTTPStatus.FORBIDDEN, {"error": "Cannot delete this question."})
                        return
                conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))
                conn.commit()
                self._send_json(HTTPStatus.OK, {"ok": True})
                return

            u_match = re.fullmatch(r"/api/admin/users/(\d+)", parsed.path)
            if u_match:
                admin = self._require_admin(conn)
                if not admin:
                    return
                target_id = int(u_match.group(1))
                if target_id == admin["id"]:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "You cannot delete your own Admin account."})
                    return
                existing = conn.execute("SELECT id FROM users WHERE id = ?", (target_id,)).fetchone()
                if existing is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "User not found."})
                    return
                conn.execute("DELETE FROM users WHERE id = ?", (target_id,))
                conn.commit()
                self._send_json(HTTPStatus.OK, {"ok": True})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        finally:
            conn.close()


def create_server(cfg: AppConfig | None = None) -> ThreadingHTTPServer:
    """Initialize database and return a configured ThreadingHTTPServer."""
    cfg = cfg or get_config()
    init_db(cfg)
    handler_cls = partial(ExamRequestHandler, cfg=cfg)
    return ThreadingHTTPServer((cfg.host, cfg.port), handler_cls)


def main() -> None:
    cfg = get_config()
    parser = argparse.ArgumentParser(description="ExamSetu MySQL REST API & PWA Server")
    parser.add_argument("--host", default=cfg.host)
    parser.add_argument("--port", type=int, default=cfg.port)
    parser.add_argument("--backend", choices=["mysql", "sqlite"], default=cfg.db_backend)
    args = parser.parse_args()

    effective_cfg = AppConfig(
        db_backend=args.backend,
        mysql_host=cfg.mysql_host,
        mysql_port=cfg.mysql_port,
        mysql_user=cfg.mysql_user,
        mysql_password=cfg.mysql_password,
        mysql_database=cfg.mysql_database,
        sqlite_path=cfg.sqlite_path,
        host=args.host,
        port=args.port,
        sms_webhook_url=cfg.sms_webhook_url,
        sms_api_key=cfg.sms_api_key,
    )
    srv = create_server(effective_cfg)
    print(f"ExamSetu ({effective_cfg.db_backend.upper()}) running at http://localhost:{effective_cfg.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
