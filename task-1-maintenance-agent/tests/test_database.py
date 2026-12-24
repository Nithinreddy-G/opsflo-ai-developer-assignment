from datetime import datetime, timezone
import sqlite3

from database import MaintenanceDatabase
from database import DatabaseError
from models import ComplaintResult


def test_database_insert_and_retrieve(tmp_path):
    database = MaintenanceDatabase(tmp_path / "maintenance.db")
    timestamp = datetime(2026, 12, 24, 9, 30, tzinfo=timezone.utc)
    result = ComplaintResult(
        complaint="Temperature sensor is not responding",
        category="Sensor",
        priority="Medium",
        created_at=timestamp,
    )

    inserted = database.insert(result)
    records = database.retrieve_all()
    retrieved = database.retrieve_by_id(inserted.id)

    assert inserted.id == 1
    assert inserted.created_at == timestamp
    assert len(records) == 1
    assert retrieved is not None
    assert retrieved.complaint == "Temperature sensor is not responding"
    assert retrieved.category.value == "Sensor"
    assert retrieved.priority.value == "Medium"
    assert retrieved.created_at == timestamp


def test_database_starts_empty(tmp_path):
    database = MaintenanceDatabase(tmp_path / "maintenance.db")

    assert database.retrieve_all() == []
    assert database.retrieve_by_id(999) is None


def test_database_creates_required_table_and_columns(tmp_path):
    database_path = tmp_path / "maintenance.db"
    MaintenanceDatabase(database_path)

    with sqlite3.connect(database_path) as connection:
        columns = {
            row[1]: row[2]
            for row in connection.execute(
                "PRAGMA table_info(maintenance_complaints)"
            ).fetchall()
        }

    assert set(columns) == {"id", "complaint", "category", "priority", "created_at"}


def test_multiple_complaints_are_inserted_and_retrieved(tmp_path):
    database = MaintenanceDatabase(tmp_path / "maintenance.db")

    records = [
        ComplaintResult(
            complaint="Industrial motor is overheating",
            category="Electrical",
            priority="High",
        ),
        ComplaintResult(
            complaint="Conveyor belt is making unusual noise",
            category="Mechanical",
            priority="Medium",
        ),
        ComplaintResult(
            complaint="Temperature sensor is not responding",
            category="Sensor",
            priority="Medium",
        ),
    ]

    for record in records:
        database.insert(record)

    retrieved = database.retrieve_all()

    assert len(retrieved) == 3
    assert {record.category.value for record in retrieved} == {
        "Electrical",
        "Mechanical",
        "Sensor",
    }


def test_database_reports_initialization_error(tmp_path):
    blocked_parent = tmp_path / "not-a-directory"
    blocked_parent.write_text("occupied", encoding="utf-8")

    try:
        MaintenanceDatabase(blocked_parent / "maintenance.db")
    except DatabaseError as exc:
        assert "database directory" in str(exc)
    else:
        raise AssertionError("Expected DatabaseError")
