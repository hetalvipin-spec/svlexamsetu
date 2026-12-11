"""Configuration loader for ExamSetu (MySQL + SMS OTP + server settings)."""

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent


def load_dotenv(env_path: Path | None = None) -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing vars."""
    path = env_path or (BASE_DIR / ".env")
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class AppConfig:
    db_backend: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    mysql_database: str
    sqlite_path: Path
    host: str
    port: int
    sms_webhook_url: str = ""
    sms_api_key: str = ""


def _env_first(*keys: str, default: str = "") -> str:
    """Return the first non-empty stripped environment variable from keys."""
    for key in keys:
        val = os.environ.get(key)
        if val is not None and val.strip() != "":
            return val.strip()
    return default


def _parse_mysql_url() -> dict[str, str]:
    """Extract MySQL connection fields from MYSQL_URL / DATABASE_URL if configured."""
    raw = _env_first("MYSQL_URL", "MYSQL_PUBLIC_URL", "DATABASE_URL")
    if not raw:
        return {}
    parsed = urlparse(raw)
    if not parsed.scheme.lower().startswith("mysql"):
        return {}
    return {
        "host": parsed.hostname or "",
        "port": str(parsed.port) if parsed.port else "",
        "user": unquote(parsed.username) if parsed.username else "",
        "password": unquote(parsed.password) if parsed.password else "",
        "database": parsed.path.lstrip("/") if parsed.path else "",
    }


def get_config() -> AppConfig:
    """Return current application configuration from environment variables and .env."""
    load_dotenv()
    url_cfg = _parse_mysql_url()
    return AppConfig(
        db_backend=_env_first("EXAMSETU_DB_BACKEND", default="mysql").lower(),
        mysql_host=_env_first("MYSQL_HOST", "MYSQLHOST", default=url_cfg.get("host") or "127.0.0.1"),
        mysql_port=int(_env_first("MYSQL_PORT", "MYSQLPORT", default=url_cfg.get("port") or "3306")),
        mysql_user=_env_first("MYSQL_USER", "MYSQLUSER", default=url_cfg.get("user") or "root"),
        mysql_password=_env_first("MYSQL_PASSWORD", "MYSQLPASSWORD", default=url_cfg.get("password") or ""),
        mysql_database=_env_first("MYSQL_DATABASE", "MYSQLDATABASE", default=url_cfg.get("database") or "examsetu"),
        sqlite_path=Path(_env_first("EXAMSETU_SQLITE_PATH", default=str(BASE_DIR / "examsetu_dev.db"))),
        host=_env_first("EXAMSETU_HOST", default="0.0.0.0"),
        port=int(_env_first("EXAMSETU_PORT", "PORT", default="8080")),
        sms_webhook_url=_env_first("SMS_WEBHOOK_URL", default=""),
        sms_api_key=_env_first("SMS_API_KEY", default=""),
    )
