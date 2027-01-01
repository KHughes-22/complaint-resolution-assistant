import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.rag.answer.answer_service import (
    AnswerService,
    InvalidAnswerError,
)


@pytest.fixture
def dependencies(tmp_path):
    config_path = tmp_path / "answer_config.json"
    config_path.write_text(
        json.dumps({
            "model": "example-model",
            "top_k": 3,
            "min_similarity": 0.5,
        }),
        encoding="utf-8",
    )

    # Synthetic evidence for service checks.
    chunk = {
        "chunk_id": "example_chunk",
        "text": (
            "An acknowledgement must include "
            "the complaint reference and date."
        ),
        "score": 0.8,
        "metadata": {
            "title": "Example Policy",
            "section_name": "Acknowledgement",
            "version": "1",
            "source_id": "EXAMPLE-001",
        },
    }

    citation = {
        "document": "Example Policy",
        "section": "Acknowledgement",
        "version": "1",
        "source_id": "EXAMPLE-001",
    }

    retriever = Mock()
    retriever.retrieve.return_value = [chunk]

    client = Mock()

    service = AnswerService(
        retrieval_service=retriever,
        client=client,
        config_path=config_path,
        prompt_path=Path(
            "src/rag/answer/answer_prompt.txt"
        ),
    )

    return service, retriever, client, citation


def test_supported_answer(dependencies):
    service, retriever, client, citation = dependencies

    generated_answer = {
        "answer": (
            "Include the complaint reference and date."
        ),
        "supported": True,
        "citations": [citation],
        "limitations": [],
    }

    client.models.generate_content.return_value = (
        SimpleNamespace(
            text=json.dumps(generated_answer)
        )
    )

    result = service.answer(
        question=(
            "What must an acknowledgement include?"
        ),
        authorized_access_labels=["Internal"],
    )

    assert result == generated_answer

    retriever.retrieve.assert_called_once_with(
        query="What must an acknowledgement include?",
        top_k=3,
        authorized_access_labels=["Internal"],
        document_type=None,
        version=None,
        access_label=None,
    )


def test_partially_supported_answer(dependencies):
    service, retriever, client, citation = dependencies

    generated_answer = {
        "answer": (
            "Include the complaint reference and date."
        ),
        "supported": True,
        "citations": [citation],
        "limitations": [
            "The evidence does not state a deadline."
        ],
    }

    client.models.generate_content.return_value = (
        SimpleNamespace(
            text=json.dumps(generated_answer)
        )
    )

    result = service.answer(
        question=(
            "What must an acknowledgement include, "
            "and when must it be sent?"
        ),
        authorized_access_labels=["Internal"],
    )

    assert result == generated_answer


def test_low_score_evidence_stops_generation(dependencies):
    service, retriever, client, citation = dependencies

    retriever.retrieve.return_value[0]["score"] = 0.2

    result = service.answer(
        question="Can customers receive airline vouchers?",
        authorized_access_labels=["Internal"],
    )

    assert result["supported"] is False
    assert result["answer"] == (
        "I could not find sufficient evidence."
    )
    assert result["citations"] == []
    assert result["limitations"]

    client.models.generate_content.assert_not_called()


def test_model_can_abstain_above_threshold(dependencies):
    service, retriever, client, citation = dependencies

    generated_answer = {
        "answer": "I could not find sufficient evidence.",
        "supported": False,
        "citations": [],
        "limitations": [
            "The evidence does not state a deadline."
        ],
    }

    client.models.generate_content.return_value = (
        SimpleNamespace(
            text=json.dumps(generated_answer)
        )
    )

    result = service.answer(
        question="When must acknowledgement be sent?",
        authorized_access_labels=["Internal"],
    )

    assert result == generated_answer
    client.models.generate_content.assert_called_once()


def test_invented_citation_is_rejected(dependencies):
    service, retriever, client, citation = dependencies

    invalid_citation = citation.copy()
    invalid_citation["source_id"] = "UNKNOWN-999"

    generated_answer = {
        "answer": "Include the complaint reference.",
        "supported": True,
        "citations": [invalid_citation],
        "limitations": [],
    }

    client.models.generate_content.return_value = (
        SimpleNamespace(
            text=json.dumps(generated_answer)
        )
    )

    with pytest.raises(InvalidAnswerError):
        service.answer(
            question=(
                "What must an acknowledgement include?"
            ),
            authorized_access_labels=["Internal"],
        )