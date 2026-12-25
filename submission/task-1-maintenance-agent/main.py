import json
from pathlib import Path

from dotenv import load_dotenv

from classifier import (
    LLMClassificationError,
    MaintenanceClassifier,
)
from database import DatabaseError, MaintenanceDatabase


TASK_DIRECTORY = Path(__file__).resolve().parent
REPOSITORY_ROOT = TASK_DIRECTORY.parent
DATABASE_PATH = TASK_DIRECTORY / "database" / "maintenance.db"


def load_configuration() -> None:
    task_env = TASK_DIRECTORY / ".env"
    load_dotenv(task_env)
    load_dotenv(REPOSITORY_ROOT / ".env", override=False)


def print_result(result) -> None:
    print("\nStructured result:")
    print(json.dumps(result.to_json_dict(), indent=2))


def submit_complaint(classifier: MaintenanceClassifier, database: MaintenanceDatabase) -> None:
    complaint = input("\nEnter maintenance complaint (or press Enter to cancel): ").strip()
    if not complaint:
        print("Complaint cancelled.")
        return
    if len(complaint) > 2000:
        print("Error: complaint must not exceed 2000 characters.")
        return

    try:
        result = classifier.classify(complaint)
        stored = database.insert(result)
        print_result(stored)
        print(f"Saved to SQLite with record ID {stored.id}.")
    except ValueError as exc:
        print(f"Validation error: {exc}")
    except LLMClassificationError as exc:
        print(f"Classification error: {exc}")
    except DatabaseError as exc:
        print(f"Database error: {exc}")
    except Exception as exc:
        print(f"Unexpected error: {exc}")


def view_records(database: MaintenanceDatabase) -> None:
    try:
        records = database.retrieve_all()
    except DatabaseError as exc:
        print(f"Database error: {exc}")
        return

    if not records:
        print("\nNo maintenance complaints are stored.")
        return

    print("\nStored maintenance complaints:")
    for record in records:
        print(json.dumps(record.model_dump(mode="json"), indent=2, default=str))


def run() -> int:
    load_configuration()
    try:
        database = MaintenanceDatabase(DATABASE_PATH)
    except DatabaseError as exc:
        print(f"Database error: {exc}")
        return 1

    classifier = MaintenanceClassifier()

    print("OpsFlo Intelligent Maintenance Agent")
    while True:
        print("\n1. Submit complaint")
        print("2. View previous records")
        print("3. Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            submit_complaint(classifier, database)
        elif choice == "2":
            view_records(database)
        elif choice == "3":
            print("Goodbye.")
            return 0
        else:
            print("Invalid option. Enter 1, 2, or 3.")


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except KeyboardInterrupt:
        print("\nInterrupted. Goodbye.")
        raise SystemExit(130)
