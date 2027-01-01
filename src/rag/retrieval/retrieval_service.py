import json
import os
import httpx

from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

from google.genai import errors
from postgrest.exceptions import APIError

from src.rag.embedding.embedding_service import EmbeddingService
from src.rag.embedding.vector_store import VectorStore

class RetrievalUnavailableError(RuntimeError):
    pass

class RetrievalService:
    def __init__(self, embedding_service, vector_store):
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def retrieve(self,query: str,top_k: int = 3,*,authorized_access_labels: list[str],
                 document_type: str | None = None,version: str | None = None,
                 access_label: str | None = None,) -> list[dict]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty")

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or top_k <= 0
        ):
            raise ValueError(
                "top_k must be a positive integer"
            )

        known_access_labels = {"Internal", "Restricted"}

        if not isinstance(authorized_access_labels, list):
            raise ValueError(
                "authorized_access_labels must be a list"
            )

        for label in authorized_access_labels:
            if label not in known_access_labels:
                raise ValueError(
                    f"Unknown authorized access label: {label}"
                )

        if (
            access_label is not None
            and access_label not in known_access_labels
        ):
            raise ValueError(
                f"Unknown access label: {access_label}"
            )

        if not authorized_access_labels:
            return []

        if (
            access_label is not None
            and access_label not in authorized_access_labels
        ):
            return []

        try:
            query_embedding = (
                self.embedding_service.embed_query(
                    query.strip()
                )
            )

            results = self.vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k,
                model_name=(
                    self.embedding_service.config["model"]
                ),
                authorized_access_labels=(
                    authorized_access_labels
                ),
                document_type=document_type,
                version=version,
                access_label=access_label,
            )

        except (errors.APIError,APIError,httpx.HTTPError,) as exc:
            raise RetrievalUnavailableError(
                "Retrieval service unavailable"
            ) from exc

        return results


def main():
    retrieval_directory = Path(__file__).resolve().parent
    rag_directory = retrieval_directory.parent
    project_directory = rag_directory.parent.parent

    load_dotenv(project_directory / ".env")

    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        raise ValueError("Supabase credentials are missing")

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

    retrieval_service = RetrievalService(
        embedding_service,
        vector_store,
    )

    try:
        query = input("Enter your policy question: ")

        results = retrieval_service.retrieve(
            query=query,
            top_k=7,
            authorized_access_labels=["Internal", "Restricted"],
            document_type="Policy",
            access_label= "Restricted"
        )

        print(
            json.dumps(
                results,
                indent=2,
                ensure_ascii=False,
            )
        )

    except (ValueError, RetrievalUnavailableError) as exc:
        print(
            json.dumps(
                {"error": str(exc)},
                indent=2,
            )
        )

    finally:
        embedding_service.close()


if __name__ == "__main__":
    main()