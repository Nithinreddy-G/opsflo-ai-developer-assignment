from models import RetrievedChunk
from relevance import answer_is_grounded, is_relevant_chunk, rank_relevant_chunks


def test_relevant_mechanical_question_keeps_maintenance_evidence():
    chunk = RetrievedChunk(
        source="maintenance_manual.txt",
        text="Inspect conveyor belt tension and roller alignment for unusual noise.",
        distance=0.3,
    )

    assert is_relevant_chunk(
        "The conveyor belt is making unusual noise; what should be inspected?",
        chunk,
    )


def test_relevant_sensor_question_keeps_sensor_evidence():
    chunk = RetrievedChunk(
        source="troubleshooting_guide.txt",
        text=(
            "If a temperature sensor is not responding, record the equipment "
            "identifier and observed alarm."
        ),
        distance=0.4,
    )

    assert is_relevant_chunk(
        "The temperature sensor is not responding; what should be checked?",
        chunk,
    )


def test_relevant_electrical_question_keeps_electrical_evidence():
    chunk = RetrievedChunk(
        source="troubleshooting_guide.txt",
        text=(
            "If a conveyor motor is not receiving power or the electrical panel "
            "displays a fault, keep the equipment stopped."
        ),
        distance=0.45,
    )

    assert is_relevant_chunk(
        "The conveyor motor is not receiving power and the electrical panel "
        "shows a fault.",
        chunk,
    )


def test_unrelated_chunks_are_not_returned_for_electrical_question():
    mechanical_chunk = RetrievedChunk(
        source="maintenance_manual.txt",
        text="Inspect belt tension and roller alignment.",
        distance=0.3,
    )
    sensor_chunk = RetrievedChunk(
        source="troubleshooting_guide.txt",
        text="A qualified technician should inspect the temperature sensor.",
        distance=0.35,
    )

    assert rank_relevant_chunks(
        "The conveyor motor is not receiving power and the electrical panel "
        "shows a fault.",
        [mechanical_chunk, sensor_chunk],
        top_k=3,
    ) == []


def test_unsupported_question_returns_no_relevant_chunks():
    chunk = RetrievedChunk(
        source="maintenance_manual.txt",
        text="Inspect conveyor belt tension and roller alignment.",
        distance=0.2,
    )

    assert not is_relevant_chunk("Who invented the telephone?", chunk)


def test_answer_must_use_only_terms_present_in_retrieved_evidence():
    chunk = RetrievedChunk(
        source="troubleshooting_guide.txt",
        text=(
            "Record the equipment identifier and the fault shown on the panel. "
            "Keep the equipment stopped and notify a qualified technician."
        ),
        distance=0.2,
    )

    assert answer_is_grounded(
        "Record the equipment identifier and panel fault. Keep the equipment "
        "stopped and notify a qualified technician.",
        [chunk],
    )
    assert not answer_is_grounded(
        "Inspect the motor terminals and reset the circuit breaker.",
        [chunk],
    )
