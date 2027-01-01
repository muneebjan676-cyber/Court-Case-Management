
"""
د محکمې د دوسیو مدیریت
SQLite Database Backup Manager

Features:
- Automatic backup directory creation
- Safe SQLite online backup
- Atomic backup file creation
- SHA256 file hash
- Backup integrity verification
- Foreign key verification
- Backup history registration
- Backup hash verification
- Safe database restoration
- Pre-restore safety copy
- Failed backup cleanup
"""

import hashlib
import os
import sqlite3
import tempfile
from contextlib import closing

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

BACKUP_TIMEOUT = 30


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
    Calculate SHA256 hash of a file.
    """

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:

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
    Verify SQLite database integrity
    and foreign key relationships.
    """

    backup_path = Path(backup_path)

    if not backup_path.is_file():
        return False

    connection = None

    try:

        connection = sqlite3.connect(
            str(backup_path),
            timeout=BACKUP_TIMEOUT
        )

        integrity_results = connection.execute(
            "PRAGMA integrity_check;"
        ).fetchall()

        if (
            not integrity_results
            or len(integrity_results) != 1
            or integrity_results[0][0] != "ok"
        ):
            return False

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check;"
        ).fetchall()

        if foreign_key_errors:
            return False

        return True

    except sqlite3.Error:
        return False

    finally:

        if connection is not None:
            connection.close()


# ============================================================
# 4. BACKUP HASH VERIFICATION
# ============================================================

def verify_backup_hash(
    backup_path: Path,
    expected_hash: str
) -> bool:
    """
    Compare the actual file hash with
    the previously registered SHA256 hash.
    """

    if not expected_hash:
        return False

    try:

        actual_hash = calculate_file_hash(
            Path(backup_path)
        )

        return actual_hash.lower() == expected_hash.lower()

    except (OSError, ValueError):
        return False


# ============================================================
# 5. REGISTER BACKUP HISTORY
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

    Schema compatibility:
    - backup_name
    - backup_path
    - backup_type
    - file_size
    - file_hash
    - created_by
    - notes
    """

    if not backup_name:
        raise ValueError(
            "Backup name is required."
        )

    if not backup_type or not backup_type.strip():
        raise ValueError(
            "Backup type is required."
        )

    if file_size < 0:
        raise ValueError(
            "File size cannot be negative."
        )

    if not file_hash:
        raise ValueError(
            "File hash is required."
        )

    with closing(get_connection()) as connection:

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

        connection.commit()
        return cursor.lastrowid


# ============================================================
# 6. CREATE DATABASE BACKUP
# ============================================================

def create_backup(
    database_path: Optional[Path] = None,
    backup_type: str = "full",
    created_by: Optional[int] = None,
    notes: Optional[str] = None
) -> dict:
    """
    Create a safe SQLite online backup.

    The original database remains unchanged.

    A temporary file is created first.
    The backup is verified before being
    moved to its final destination.
    """

    source_path = (
        Path(database_path)
        if database_path is not None
        else Path(get_database_path())
    )

    source_path = source_path.resolve()

    if not source_path.is_file():
        raise FileNotFoundError(
            f"Database not found: {source_path}"
        )

    if not backup_type or not backup_type.strip():
        raise ValueError(
            "Backup type is required."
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

    temporary_path = None

    source_connection = None
    destination_connection = None

    try:

        # Create a temporary file in the
        # same directory for atomic replacement.

        file_descriptor, temporary_name = (
            tempfile.mkstemp(
                prefix=".backup_",
                suffix=".tmp",
                dir=str(backup_directory)
            )
        )

        os.close(file_descriptor)

        temporary_path = Path(temporary_name)

        # Connect to source database.

        source_connection = sqlite3.connect(
            str(source_path),
            timeout=BACKUP_TIMEOUT
        )

        source_connection.execute(
            f"PRAGMA busy_timeout = {BACKUP_TIMEOUT * 1000};"
        )

        # Connect to temporary destination.

        destination_connection = sqlite3.connect(
            str(temporary_path),
            timeout=BACKUP_TIMEOUT
        )

        # SQLite online backup API.

        source_connection.backup(
            destination_connection,
            pages=256,
            sleep=0.1
        )

        destination_connection.close()
        destination_connection = None

        source_connection.close()
        source_connection = None

        # Verify temporary backup.

        if not verify_backup(temporary_path):
            raise sqlite3.DatabaseError(
                "Backup integrity verification failed."
            )

        # Calculate file information.

        file_size = temporary_path.stat().st_size

        file_hash = calculate_file_hash(
            temporary_path
        )

        # Move verified backup to final path.

        os.replace(
            temporary_path,
            backup_path
        )

        temporary_path = None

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
            "verified": True,
            "history_registered": True
        }

    except Exception:

        if destination_connection is not None:
            destination_connection.close()

        if source_connection is not None:
            source_connection.close()

        # Remove temporary file.

        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()

        # Remove final file if history
        # registration or another operation failed.

        if backup_path.exists():
            backup_path.unlink()

        raise


# ============================================================
# 7. LIST BACKUPS
# ============================================================

def get_backup_history(
    limit: int = 100
) -> list:
    """
    Return recent backup history.
    """

    if not isinstance(limit, int) or limit < 1:
        raise ValueError(
            "Limit must be a positive integer."
        )

    with closing(get_connection()) as connection:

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
# 8. RESTORE DATABASE
# ============================================================

def restore_database(
    backup_path: Path,
    target_path: Optional[Path] = None,
    create_safety_copy: bool = True
) -> dict:
    """
    Restore a database from a verified backup.

    IMPORTANT:
    Close the application and all database
    connections before restoring.

    A safety copy of the existing target
    database is created before replacement.
    """

    backup_path = Path(backup_path).resolve()

    target_path = (
        Path(target_path)
        if target_path is not None
        else Path(get_database_path())
    )

    target_path = target_path.resolve()

    if not backup_path.is_file():
        raise FileNotFoundError(
            f"Backup not found: {backup_path}"
        )

    if backup_path == target_path:
        raise ValueError(
            "Backup and target paths must be different."
        )

    if not verify_backup(backup_path):
        raise sqlite3.DatabaseError(
            "The selected backup is not valid."
        )

    target_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    temporary_path = None
    safety_copy_path = None

    source_connection = None
    destination_connection = None

    try:

        # Prepare temporary restored database.

        file_descriptor, temporary_name = (
            tempfile.mkstemp(
                prefix=".restore_",
                suffix=".tmp",
                dir=str(target_path.parent)
            )
        )

        os.close(file_descriptor)

        temporary_path = Path(temporary_name)

        # Copy backup into temporary database.

        source_connection = sqlite3.connect(
            str(backup_path),
            timeout=BACKUP_TIMEOUT
        )

        destination_connection = sqlite3.connect(
            str(temporary_path),
            timeout=BACKUP_TIMEOUT
        )

        source_connection.backup(
            destination_connection,
            pages=256,
            sleep=0.1
        )

        destination_connection.close()
        destination_connection = None

        source_connection.close()
        source_connection = None

        # Verify restored temporary database.

        if not verify_backup(temporary_path):
            raise sqlite3.DatabaseError(
                "Restored database verification failed."
            )

        # Create safety copy of existing database.

        if target_path.exists() and create_safety_copy:

            safety_copy_path = (
                target_path.parent
                / (
                    f"{target_path.stem}_pre_restore_"
                    f"{timestamp}{target_path.suffix}"
                )
            )

            safety_connection = sqlite3.connect(
                str(target_path),
                timeout=BACKUP_TIMEOUT
            )

            safety_destination = sqlite3.connect(
                str(safety_copy_path),
                timeout=BACKUP_TIMEOUT
            )

            try:

                safety_connection.backup(
                    safety_destination
                )

            finally:

                safety_destination.close()
                safety_connection.close()

            if not verify_backup(safety_copy_path):
                raise sqlite3.DatabaseError(
                    "Safety copy verification failed."
                )

        # Remove old SQLite sidecar files.
        # All application connections must be closed.

        for suffix in ("-wal", "-shm"):

            sidecar = Path(
                str(target_path) + suffix
            )

            if sidecar.exists():
                sidecar.unlink()

        # Atomically replace target database.

        os.replace(
            temporary_path,
            target_path
        )

        temporary_path = None

        return {
            "success": True,
            "backup_path": str(backup_path),
            "restored_database": str(target_path),
            "safety_copy": (
                str(safety_copy_path)
                if safety_copy_path is not None
                else None
            ),
            "verified": True
        }

    except Exception:

        if destination_connection is not None:
            destination_connection.close()

        if source_connection is not None:
            source_connection.close()

        if (
            temporary_path is not None
            and temporary_path.exists()
        ):
            temporary_path.unlink()

        raise


# ============================================================
# 9. END
# ============================================================
