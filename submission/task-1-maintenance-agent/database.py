from contextlib import contextmanager
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterator

from models import ComplaintResult, StoredComplaint


class DatabaseError(RuntimeError):
    pass


class MaintenanceDatabase:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise DatabaseError(
                f"Could not create the database directory: {exc}"
            ) from exc
        self.initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS maintenance_complaints (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        complaint TEXT NOT NULL,
                        category TEXT NOT NULL,
                        priority TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_maintenance_category "
                    "ON maintenance_complaints(category)"
                )
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Could not initialize SQLite database: {exc}"
            ) from exc

    def insert(self, result: ComplaintResult) -> StoredComplaint:
        created_at = result.created_at.isoformat()
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO maintenance_complaints
                        (complaint, category, priority, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        result.complaint,
                        result.category.value,
                        result.priority.value,
                        created_at,
                    ),
                )
                record_id = cursor.lastrowid
                if record_id is None:
                    raise DatabaseError(
                        "SQLite did not return the inserted record ID"
                    )
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Could not insert maintenance complaint: {exc}"
            ) from exc

        return StoredComplaint(
            id=record_id,
            complaint=result.complaint,
            category=result.category,
            priority=result.priority,
            created_at=result.created_at,
        )

    def retrieve_all(self) -> list[StoredComplaint]:
        try:
            with self._connect() as connection:
                rows = connection.execute(
                    """
                    SELECT id, complaint, category, priority, created_at
                    FROM maintenance_complaints
                    ORDER BY id DESC
                    """
                ).fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Could not retrieve maintenance complaints: {exc}"
            ) from exc
        return [self._row_to_record(row) for row in rows]

    def retrieve_by_id(self, record_id: int) -> StoredComplaint | None:
        try:
            with self._connect() as connection:
                row = connection.execute(
                    """
                    SELECT id, complaint, category, priority, created_at
                    FROM maintenance_complaints
                    WHERE id = ?
                    """,
                    (record_id,),
                ).fetchone()
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Could not retrieve maintenance complaint {record_id}: {exc}"
            ) from exc
        return self._row_to_record(row) if row is not None else None

    def _row_to_record(self, row: sqlite3.Row) -> StoredComplaint:
        try:
            created_at = datetime.fromisoformat(row["created_at"])
        except (TypeError, ValueError) as exc:
            raise DatabaseError(
                f"Stored timestamp is invalid: {row['created_at']}"
            ) from exc

        return StoredComplaint(
            id=row["id"],
            complaint=row["complaint"],
            category=row["category"],
            priority=row["priority"],
            created_at=created_at,
        )
