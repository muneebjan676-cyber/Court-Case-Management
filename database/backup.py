
"""
د محکمې د دوسیو مدیریت
SQLite Database Backup Manager

Features:
- Automatic backup directory creation
- Safe SQLite online backup
- SHA256 file hash
- Backup integrity verification
- Backup history registration
- Failed backup cleanup
"""

import hashlib
import sqlite3

from pathlib import Path
from datetime import datetime
from typing import Optional

try:
    from .connection import (
        get_connection,
        get_database_path
    )
except ImportError:
    from connection import (
        get_connection,
        get_database_path
    )


# ============================================================
# 1. BACKUP CONFIGURATION
# ============================================================

APP_BACKUP_FOLDER = (
    Path.home()
    / "Documents"
    / "Court_Case_Management"
    / "Backups"
)


def get_backup_directory() -> Path:
    """
    Create and return the automatic backup directory.
    """

    APP_BACKUP_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    return APP_BACKUP_FOLDER


# ============================================================
# 2. FILE HASH
# ============================================================

def calculate_file_hash(
    file_path: Path
) -> str:
    """
    Calculate SHA256 hash of a backup file.
    """

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


# ============================================================
# 3. DATABASE INTEGRITY CHECK
# ============================================================

def verify_backup(
    backup_path: Path
) -> bool:
    """
    Verify backup integrity and foreign key relationships.
    """

    connection = sqlite3.connect(
        str(backup_path)
    )

    try:

        integrity = connection.execute(
            "PRAGMA integrity_check;"
        ).fetchone()

        if integrity is None or integrity[0] != "ok":
            return False

        foreign_keys = connection.execute(
            "PRAGMA foreign_key_check;"
        ).fetchall()

        if foreign_keys:
            return False

        return True

    finally:
        connection.close()


# ============================================================
# 4. REGISTER BACKUP HISTORY
# ============================================================

def register_backup(
    backup_name: str,
    backup_path: Path,
    backup_type: str,
    file_size: int,
    file_hash: str,
    created_by: Optional[int] = None,
    notes: Optional[str] = None
) -> int:
    """
    Save backup information into backup_history.
    """

    with get_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO backup_history (
                backup_name,
                backup_path,
                backup_type,
                file_size,
                file_hash,
                created_by,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                backup_name,
                str(backup_path),
                backup_type,
                file_size,
                file_hash,
                created_by,
                notes
            )
        )

        return cursor.lastrowid


# ============================================================
# 5. CREATE DATABASE BACKUP
# ============================================================

def create_backup(
    database_path: Optional[Path] = None,
    backup_type: str = "full",
    created_by: Optional[int] = None,
    notes: Optional[str] = None
) -> dict:
    """
    Create a safe SQLite online backup.

    The source database remains unchanged.
    """

    source_path = (
        Path(database_path)
        if database_path is not None
        else get_database_path()
    )

    if not source_path.is_file():

        raise FileNotFoundError(
            f"Database not found: {source_path}"
        )

    backup_directory = get_backup_directory()

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup_name = (
        f"court_cases_backup_{timestamp}.db"
    )

    backup_path = (
        backup_directory / backup_name
    )

    source_connection = None
    destination_connection = None

    try:

        source_connection = sqlite3.connect(
            str(source_path),
            timeout=30
        )

        destination_connection = sqlite3.connect(
            str(backup_path)
        )

        # SQLite online backup API.
        source_connection.backup(
            destination_connection
        )

        destination_connection.close()
        destination_connection = None

        # Verify backup.
        if not verify_backup(backup_path):

            raise sqlite3.DatabaseError(
                "Backup integrity verification failed."
            )

        # Calculate file information.
        file_size = backup_path.stat().st_size

        file_hash = calculate_file_hash(
            backup_path
        )

        # Register backup history.
        backup_id = register_backup(
            backup_name=backup_name,
            backup_path=backup_path,
            backup_type=backup_type,
            file_size=file_size,
            file_hash=file_hash,
            created_by=created_by,
            notes=notes
        )

        return {
            "success": True,
            "backup_id": backup_id,
            "backup_name": backup_name,
            "backup_path": str(backup_path),
            "file_size": file_size,
            "file_hash": file_hash,
            "backup_type": backup_type,
            "verified": True
        }

    except Exception:

        if backup_path.exists():
            backup_path.unlink()

        raise

    finally:

        if source_connection is not None:
            source_connection.close()

        if destination_connection is not None:
            destination_connection.close()


# ============================================================
# 6. LIST BACKUPS
# ============================================================

def get_backup_history(
    limit: int = 100
) -> list:
    """
    Return recent backup history.
    """

    if limit < 1:
        raise ValueError(
            "Limit must be greater than zero."
        )

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                id,
                backup_name,
                backup_path,
                backup_type,
                file_size,
                file_hash,
                backup_date,
                created_by,
                notes
            FROM backup_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

        return [
            dict(row) for row in rows
        ]


# ============================================================
# 7. END
# ============================================================
