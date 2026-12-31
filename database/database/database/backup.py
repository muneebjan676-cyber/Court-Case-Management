
"""
د محکمې د دوسیو مدیریت
Database Backup and Restore
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from database.connection import get_database_path


def get_backup_directory() -> Path:
    """د بیک‌اپ فولډر جوړول."""

    backup_dir = get_database_path().parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    return backup_dir


def check_database_integrity(database_path: Path) -> bool:
    """د SQLite ډیټابیس د بشپړتیا ارزونه."""

    if not database_path.is_file():
        return False

    try:
        with sqlite3.connect(str(database_path)) as connection:
            result = connection.execute(
                "PRAGMA integrity_check;"
            ).fetchone()

            return result is not None and result[0] == "ok"

    except sqlite3.Error:
        return False


def backup_database() -> Path:
    """د اوسني ډیټابیس خوندي بیک‌اپ جوړول."""

    source_path = get_database_path()

    if not source_path.is_file():
        raise FileNotFoundError(
            "اصلي ډیټابیس لا نه دی جوړ شوی."
        )

    if not check_database_integrity(source_path):
        raise sqlite3.DatabaseError(
            "اصلي ډیټابیس د بشپړتیا ستونزه لري."
        )

    backup_dir = get_backup_directory()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_path = backup_dir / (
        f"court_cases_backup_{timestamp}.db"
    )

    with sqlite3.connect(str(source_path)) as source:
        with sqlite3.connect(str(backup_path)) as destination:
            source.backup(destination)

    if not check_database_integrity(backup_path):
        backup_path.unlink(missing_ok=True)

        raise sqlite3.DatabaseError(
            "د بیک‌اپ فایل د بشپړتیا ارزونه ناکامه شوه."
        )

    return backup_path


def restore_database(backup_path: str | Path) -> Path:
    """
    له بیک‌اپ څخه ډیټابیس بېرته راګرځول.

    د بېرته راګرځولو مخکې د اوسني ډیټابیس
    یو اضافي بیک‌اپ هم جوړوي.
    """

    backup_path = Path(backup_path).expanduser().resolve()
    database_path = get_database_path().resolve()

    if not backup_path.is_file():
        raise FileNotFoundError(
            "د بیک‌اپ فایل ونه موندل شو."
        )

    if backup_path == database_path:
        raise ValueError(
            "د بیک‌اپ فایل او اصلي ډیټابیس یو شان دي."
        )

    if not check_database_integrity(backup_path):
        raise sqlite3.DatabaseError(
            "د بیک‌اپ فایل خراب دی یا بشپړ نه دی."
        )

    database_path.parent.mkdir(parents=True, exist_ok=True)

    # د اوسني ډیټابیس اضافي خوندي بیک‌اپ
    if database_path.is_file():
        backup_database()

    temporary_path = database_path.with_name(
        database_path.stem + "_restore_temp.db"
    )

    try:
        with sqlite3.connect(str(backup_path)) as source:
            with sqlite3.connect(str(temporary_path)) as destination:
                source.backup(destination)

        if not check_database_integrity(temporary_path):
            raise sqlite3.DatabaseError(
                "د بېرته راګرځولو موقتي فایل خراب دی."
            )

        # د SQLite زاړه موقتي فایلونه پاکول
        for suffix in ("-wal", "-shm"):
            sidecar = Path(str(database_path) + suffix)

            if sidecar.exists():
                sidecar.unlink()

        os.replace(temporary_path, database_path)

        return database_path

    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def list_backups() -> list[dict]:
    """د موجودو بیک‌اپونو لېست."""

    backup_dir = get_backup_directory()
    backups = []

    for file_path in backup_dir.glob("court_cases_backup_*.db"):
        backups.append({
            "name": file_path.name,
            "path": str(file_path),
            "size_bytes": file_path.stat().st_size,
            "created": datetime.fromtimestamp(
                file_path.stat().st_mtime
            ).isoformat(timespec="seconds"),
            "valid": check_database_integrity(file_path),
        })

    return sorted(
        backups,
        key=lambda item: item["created"],
        reverse=True,
    )
    
