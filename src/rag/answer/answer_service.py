import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from supabase import create_client

from src.rag.answer.citations import (
    format_citations,
    validate_citations,
)
from src.rag.embedding.embedding_service import EmbeddingService
from src.rag.embedding.vector_store import VectorStore
from src.rag.retrieval.retrieval_service import (
    RetrievalService,
    RetrievalUnavailableError,
)
from src.rag.answer.answer_errors import *
from src.rag.answer.answer_models import CitationResponse,AnswerResponse
from src.domain.models import ROLE_ACCESS_LABELS, Role



class AnswerService:
    def __init__(
        self,
        retrieval_service,
        client,
        config_path,
        prompt_path,
    ):
        self.retrieval_service = retrieval_service
        self.client = client

        with Path(config_path).open(
            "r",
            encoding="utf-8",
        ) as file:
            self.config = json.load(file)

        if self.config["provider"] != "ollama":
            raise ValueError(
                "The answer provider must be ollama"
            )
        
        self.prompt = Path(prompt_path).read_text(
            encoding="utf-8"
        )

        threshold = self.config["min_similarity"]

        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or not -1 <= threshold <= 1
        ):
            raise ValueError(
                "min_similarity must be between -1 and 1"
            )

    def _unsupported(self, limitations: list[str]) -> dict:
        return {
            "answer": "I could not find sufficient evidence.",
            "supported": False,
            "citations": [],
            "limitations": limitations,
        }

    def _validate_response(
        self,
        response_text: str,
        evidence: list[dict],
    ) -> dict:
        response = AnswerResponse.model_validate_json(
            response_text
        ).model_dump()

        if not response["answer"].strip():
            raise ValueError("The answer is empty")

        for limitation in response["limitations"]:
            if not limitation.strip():
                raise ValueError("A limitation is empty")

        validate_citations(
            response["citations"],
            evidence,
        )

        if response["supported"]:
            if not response["citations"]:
                raise ValueError(
                    "A supported answer must include citations"
                )
        else:
            if response["citations"]:
                raise ValueError(
                    "An unsupported answer must not cite sources"
                )

            if not response["limitations"]:
                raise ValueError(
                    "An unsupported answer must explain "
                    "the evidence gap"
                )

            return self._unsupported(
                response["limitations"]
            )

        return response

    def answer(
        self,
        question: str,
        *,
        authorized_access_labels: list[str],
        document_type: str | None = None,
        version: str | None = None,
        access_label: str | None = None,
    ) -> dict:
        retrieved_chunks = self.retrieval_service.retrieve(
            query=question,
            top_k=self.config["top_k"],
            authorized_access_labels=authorized_access_labels,
            document_type=document_type,
            version=version,
            access_label=access_label,
        )

        evidence = []

        for chunk in retrieved_chunks:
            if chunk["score"] >= self.config["min_similarity"]:
                evidence.append(chunk)

        if not evidence:
            return self._unsupported(
                [
                    "No retrieved evidence met the "
                    "minimum similarity score."
                ]
            )

        try:
            allowed_citations = format_citations(evidence)
        except ValueError as exc:
            raise InvalidAnswerError(
                "Retrieved evidence has invalid citation metadata"
            ) from exc

        payload = {
            "question": question,
            "evidence": evidence,
            "allowed_citations": allowed_citations,
        }

        url = (
            self.config["base_url"].rstrip("/")
            + "/api/chat"
        )

        try:
            generated = self.client.post(
                url,
                json={
                    "model": self.config["model"],
                    "messages": [
                        {
                            "role": "system",
                            "content": self.prompt,
                        },
                        {
                            "role": "user",
                            "content": json.dumps(
                                payload,
                                ensure_ascii=False,
                            ),
                        },
                    ],
                    "format": AnswerResponse.model_json_schema(),
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0,
                    },
                },
                timeout=self.config["timeout_seconds"],
            )

            generated.raise_for_status()

        except httpx.HTTPError as exc:
            raise AnswerUnavailableError(
                "Local answer service unavailable"
            ) from exc

        try:
            response_body = generated.json()
        except ValueError as exc:
            raise InvalidAnswerError(
                "Ollama returned an invalid JSON response"
            ) from exc

        if not isinstance(response_body, dict):
            raise InvalidAnswerError(
                "Ollama returned an invalid response object"
            )

        if (
            response_body.get("done") is not True
            or response_body.get("done_reason") != "stop"
        ):
            raise InvalidAnswerError(
                "Ollama did not complete the answer normally"
            )

        message = response_body.get("message")

        if not isinstance(message, dict):
            raise InvalidAnswerError(
                "Ollama returned no answer message"
            )

        response_text = message.get("content")

        if (
            not isinstance(response_text, str)
            or not response_text.strip()
        ):
            raise InvalidAnswerError(
                "Ollama returned no answer text"
            )

        try:
            return self._validate_response(
                response_text,
                evidence,
            )
        except ValueError as exc:
            raise InvalidAnswerError(
                "The model returned an invalid answer "
                "or citation"
            ) from exc

def main():
    answer_directory = Path(__file__).resolve().parent
    rag_directory = answer_directory.parent
    project_directory = rag_directory.parent.parent

    load_dotenv(project_directory / ".env")

    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    if not supabase_url or not supabase_key:
        raise ValueError("Supabase credentials are missing")

    if not gemini_key:
        raise ValueError("GEMINI_API_KEY is missing")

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

    try:
        retrieval_service = RetrievalService(
            embedding_service,
            vector_store,
        )

        with httpx.Client(trust_env=False) as client:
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

            question = input("Enter your policy question: ")

            role = Role.ANALYST
            permitted_labels = ROLE_ACCESS_LABELS.get(role, frozenset())

            if not permitted_labels:
                raise ValueError("This role cannot query policy documents")

            access_labels = []

            for label in permitted_labels:
                access_labels.append(label.value)

            response = answer_service.answer(
                question=question,
                authorized_access_labels=access_labels,
            )

            print(
                json.dumps(
                    response,
                    indent=2,
                    ensure_ascii=False,
                )
            )

    except (
        ValueError,
        RetrievalUnavailableError,
        AnswerUnavailableError,
        InvalidAnswerError,
    ) as exc:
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