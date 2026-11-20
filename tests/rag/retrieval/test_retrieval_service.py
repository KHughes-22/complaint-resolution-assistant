from unittest.mock import Mock

import httpx
import pytest

from src.rag.retrieval.retrieval_service import (
    RetrievalService,
    RetrievalUnavailableError,
)


@pytest.fixture
def dependencies():
    embedding_service = Mock()
    embedding_service.config = {
        "model": "gemini-embedding-001",
    }
    embedding_service.embed_query.return_value = [
        0.1,
        0.2,
        0.3,
    ]

    vector_store = Mock()

    service = RetrievalService(
        embedding_service,
        vector_store,
    )

    return service, embedding_service, vector_store


def test_empty_query_is_rejected(dependencies):
    service, embedding_service, vector_store = dependencies

    with pytest.raises(
        ValueError,
        match="Query cannot be empty",
    ):
        service.retrieve(
            query="   ",
            authorized_access_labels=["Internal"],
        )

    embedding_service.embed_query.assert_not_called()
    vector_store.search.assert_not_called()


def test_no_matches_returns_empty_list(dependencies):
    service, embedding_service, vector_store = dependencies

    vector_store.search.return_value = []

    results = service.retrieve(
        query="How do I fly to Mars?",
        authorized_access_labels=["Internal"],
    )

    assert results == []

    vector_store.search.assert_called_once_with(
        query_embedding=[0.1, 0.2, 0.3],
        top_k=3,
        model_name="gemini-embedding-001",
        authorized_access_labels=["Internal"],
        document_type=None,
        version=None,
        access_label=None,
    )


def test_vector_store_failure_is_handled(dependencies):
    service, embedding_service, vector_store = dependencies

    vector_store.search.side_effect = httpx.ConnectError(
        "Vector store unavailable"
    )

    with pytest.raises(
        RetrievalUnavailableError,
        match="Retrieval service unavailable",
    ):
        service.retrieve(
            query=(
                "How quickly must customer complaints "
                "be acknowledged?"
            ),
            authorized_access_labels=["Internal"],
        )