import os
from contextlib import ExitStack
from pathlib import Path
import httpx

from dotenv import load_dotenv
from fastapi import Depends
from supabase import create_client

from src.api.deps import Actor, get_actor
from src.api.errors import ApiError

from src.domain.models import Role
from src.domain.models import ROLE_ACCESS_LABELS
from src.rag.answer.answer_service import AnswerService
from src.rag.embedding.embedding_service import EmbeddingService
from src.rag.embedding.vector_store import VectorStore
from src.rag.retrieval.retrieval_service import RetrievalService


def get_policy_access_labels(
    actor: Actor = Depends(get_actor),
) -> list[str]:
    permitted_labels = ROLE_ACCESS_LABELS.get(
        actor.role,
        frozenset(),
    )

    if not permitted_labels:
        raise ApiError(
            403,
            "FORBIDDEN",
            "This role cannot query policy documents.",
        )

    access_labels = []

    for label in permitted_labels:
        access_labels.append(label.value)

    return sorted(access_labels)

def get_retrieval_service():
    project_directory = Path(__file__).resolve().parents[2]
    rag_directory = project_directory / "src" / "rag"

    load_dotenv(project_directory / ".env")

    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    if not supabase_url or not supabase_key or not gemini_key:
        raise ApiError(
            503,
            "SERVICE_UNAVAILABLE",
            "Policy service credentials are missing.",
        )

    with ExitStack() as stack:
        try:
            supabase_client = create_client(
                supabase_url,
                supabase_key,
            )

            vector_store = VectorStore(supabase_client)

            embedding_service = EmbeddingService(
                rag_directory
                / "embedding"
                / "embedding_config.json"
            )
            stack.callback(embedding_service.close)

            retrieval_service = RetrievalService(
                embedding_service,
                vector_store,
            )

        except (OSError, ValueError) as exc:
            raise ApiError(
                503,
                "SERVICE_UNAVAILABLE",
                "Policy retrieval configuration is unavailable.",
            ) from exc

        yield retrieval_service

def get_answer_service(
    retrieval_service: RetrievalService = Depends(
        get_retrieval_service
    ),
):
    project_directory = Path(__file__).resolve().parents[2]
    answer_directory = (
        project_directory / "src" / "rag" / "answer"
    )

    with ExitStack() as stack:
        try:
            client = stack.enter_context(
                httpx.Client(trust_env=False)
            )

            answer_service = AnswerService(
                retrieval_service=retrieval_service,
                client=client,
                config_path=(
                    answer_directory / "answer_config.json"
                ),
                prompt_path=(
                    answer_directory / "answer_prompt.txt"
                ),
            )

        except (OSError, ValueError) as exc:
            raise ApiError(
                503,
                "SERVICE_UNAVAILABLE",
                "Policy answer configuration is unavailable.",
            ) from exc

        yield answer_service