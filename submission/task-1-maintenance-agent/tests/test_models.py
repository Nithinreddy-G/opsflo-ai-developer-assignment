import json

import pytest
from pydantic import ValidationError

from models import ComplaintResult, IssueCategory, Priority


@pytest.mark.parametrize(
    "category",
    ["Electrical", "Mechanical", "Sensor", "Unknown"],
)
def test_all_supported_categories_are_accepted(category):
    result = ComplaintResult(
        complaint="Industrial equipment requires attention",
        category=category,
        priority="Low",
    )
    assert result.category.value == category


@pytest.mark.parametrize("priority", ["Low", "Medium", "High"])
def test_all_supported_priorities_are_accepted(priority):
    result = ComplaintResult(
        complaint="Industrial equipment requires attention",
        category="Unknown",
        priority=priority,
    )
    assert result.priority.value == priority


def test_complaint_result_is_valid():
    result = ComplaintResult(
        complaint="  Motor wiring is damaged  ",
        category=IssueCategory.ELECTRICAL,
        priority=Priority.HIGH,
    )

    assert result.complaint == "Motor wiring is damaged"
    assert result.category == IssueCategory.ELECTRICAL
    assert result.priority == Priority.HIGH


def test_complaint_result_rejects_unknown_category():
    with pytest.raises(ValidationError):
        ComplaintResult(
            complaint="Something is wrong",
            category="Hydraulic",
            priority="Medium",
        )


def test_complaint_result_rejects_unknown_priority():
    with pytest.raises(ValidationError):
        ComplaintResult(
            complaint="Something is wrong",
            category="Unknown",
            priority="Critical",
        )


def test_complaint_result_rejects_short_complaint_after_trimming():
    with pytest.raises(ValidationError, match="at least 3 characters"):
        ComplaintResult(
            complaint="  x  ",
            category="Unknown",
            priority="Low",
        )


def test_complaint_json_has_required_keys():
    result = ComplaintResult(
        complaint="Conveyor belt is making noise",
        category="Mechanical",
        priority="Medium",
    )

    payload = result.to_json_dict()
    encoded = json.dumps(payload)

    assert set(payload) == {"complaint", "category", "priority", "created_at"}
    assert json.loads(encoded)["category"] == "Mechanical"
