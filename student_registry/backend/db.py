"""数据库连接与通用工具。"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any, Generator, Iterable

import pymysql
from pymysql.cursors import DictCursor

import config


def hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class Database:
    def __init__(self) -> None:
        self._cfg = config.DB_CONFIG.copy()

    @contextmanager
    def connection(self) -> Generator[pymysql.connections.Connection, None, None]:
        conn = pymysql.connect(**self._cfg, cursorclass=DictCursor, autocommit=False)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def execute(self, sql: str, params: tuple | list | None = None) -> int:
        with self.connection() as conn:
            with conn.cursor() as cur:
                return cur.execute(sql, params)

    def fetchone(self, sql: str, params: tuple | list | None = None) -> dict | None:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchone()

    def fetchall(self, sql: str, params: tuple | list | None = None) -> list[dict]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall())

    def call_proc(self, proc_name: str, args: list[Any]) -> list[list[dict]]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.callproc(proc_name, args)
                results = []
                for result in cur.fetchall():
                    results.append(result)
                return results


db = Database()


def ensure_attachment_dir() -> str:
    base = os.path.join(os.path.dirname(os.path.dirname(__file__)), config.ATTACHMENT_DIR)
    os.makedirs(base, exist_ok=True)
    return base


def detect_file_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}:
        return "image"
    if ext in {".mp4", ".avi", ".mov", ".mkv"}:
        return "video"
    return "document"


def fmt_date(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value)


def to_json_rows(rows: Iterable[dict]) -> str:
    return json.dumps(list(rows), ensure_ascii=False)


def copy_attachment(src_path: str, entity_type: str, entity_id: str) -> tuple[str, str, int]:
    ensure_attachment_dir()
    subdir = os.path.join(ensure_attachment_dir(), entity_type, str(entity_id))
    os.makedirs(subdir, exist_ok=True)
    filename = os.path.basename(src_path)
    dst = os.path.join(subdir, filename)
    if os.path.abspath(src_path) != os.path.abspath(dst):
        shutil.copy2(src_path, dst)
    size = os.path.getsize(dst)
    return filename, dst, size
