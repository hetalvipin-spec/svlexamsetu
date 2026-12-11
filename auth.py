"""Authentication helpers using PBKDF2-HMAC-SHA256, DB-backed sessions, and mobile OTP verification."""

import hashlib
import hmac
import json
import re
import secrets
import urllib.request
from datetime import datetime, timedelta, timezone

PBKDF2_ITERATIONS = 120_000
SESSION_TTL_DAYS = 14
OTP_TTL_MINUTES = 10


def utc_now_str() -> str:
    """Return current UTC timestamp formatted for MySQL DATETIME (YYYY-MM-DD HH:MM:SS)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _parse_utc_dt(value) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_mobile(raw: str) -> str:
    """Normalize an Indian/international mobile number to 10 digits (if +91/0 prefix) or digits."""
    digits = re.sub(r"\D", "", str(raw or ""))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Hash a password with a random or supplied hex salt using PBKDF2-HMAC-SHA256."""
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return dk.hex(), salt


def verify_password(password: str, expected_hash: str, salt: str) -> bool:
    """Verify a password in constant time."""
    actual_hash, _ = hash_password(password, salt)
    return hmac.compare_digest(actual_hash, expected_hash)


def create_session(conn, user_id: int) -> str:
    """Create and persist a new bearer session token for the given user."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=SESSION_TTL_DAYS)
    conn.execute(
        "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (token, user_id, now.strftime("%Y-%m-%d %H:%M:%S"), expires.strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    return token


def delete_user_sessions(conn, user_id: int) -> None:
    """Invalidate all sessions belonging to a user (used on deactivation or password reset)."""
    conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
    conn.commit()


def get_user_by_token(conn, token: str) -> dict | None:
    """Look up an active session token and return the active user dict or None."""
    if not token:
        return None
    row = conn.execute(
        """
        SELECT u.id, u.username, u.display_name, u.mobile_number, u.role, u.is_active, u.preferred_medium, s.expires_at
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    if row is None:
        return None
    expires_at = _parse_utc_dt(row["expires_at"])
    if expires_at <= datetime.now(timezone.utc) or not bool(row["is_active"]):
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "display_name": row["display_name"],
        "mobile_number": row["mobile_number"],
        "role": row["role"],
        "is_active": bool(row["is_active"]),
        "preferred_medium": row["preferred_medium"],
    }


def delete_session(conn, token: str) -> None:
    """Invalidate a session token."""
    if token:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()


def create_otp_code(conn, mobile_number: str, purpose: str) -> str:
    """Generate and store a 6-digit OTP valid for OTP_TTL_MINUTES."""
    code = f"{secrets.randbelow(900000) + 100000}"
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=OTP_TTL_MINUTES)
    # Mark previous unverified OTPs for this mobile+purpose as consumed
    conn.execute(
        "UPDATE otp_codes SET verified = 1 WHERE mobile_number = ? AND purpose = ? AND verified = 0",
        (mobile_number, purpose),
    )
    conn.execute(
        """
        INSERT INTO otp_codes (mobile_number, purpose, otp_code, verified, expires_at, created_at)
        VALUES (?, ?, ?, 0, ?, ?)
        """,
        (
            mobile_number,
            purpose,
            code,
            expires.strftime("%Y-%m-%d %H:%M:%S"),
            now.strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )
    conn.commit()
    return code


def dispatch_sms_otp(mobile_number: str, otp_code: str, purpose: str, sms_webhook_url: str = "", sms_api_key: str = "") -> bool:
    """Send OTP via configured SMS webhook if present; return True if external SMS sent, False for demo mode."""
    if not sms_webhook_url:
        return False
    payload = json.dumps(
        {
            "mobile_number": mobile_number,
            "otp_code": otp_code,
            "purpose": purpose,
            "message": f"Your svlexamsetu OTP is {otp_code}. Valid for {OTP_TTL_MINUTES} minutes.",
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if sms_api_key:
        headers["Authorization"] = f"Bearer {sms_api_key}"
    req = urllib.request.Request(sms_webhook_url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=8):
        return True


def verify_and_consume_otp(conn, mobile_number: str, purpose: str, otp_code: str) -> bool:
    """Check the latest unused OTP for (mobile_number, purpose) and mark it verified if valid."""
    row = conn.execute(
        """
        SELECT id, otp_code, expires_at
        FROM otp_codes
        WHERE mobile_number = ? AND purpose = ? AND verified = 0
        ORDER BY id DESC
        LIMIT 1
        """,
        (mobile_number, purpose),
    ).fetchone()
    if row is None:
        return False
    if _parse_utc_dt(row["expires_at"]) <= datetime.now(timezone.utc):
        return False
    if not hmac.compare_digest(str(row["otp_code"]), str(otp_code).strip()):
        return False
    conn.execute("UPDATE otp_codes SET verified = 1 WHERE id = ?", (row["id"],))
    conn.commit()
    return True
