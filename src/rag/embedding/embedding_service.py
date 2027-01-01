import json
import math
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from supabase import create_client
from src.rag.embedding.vector_store import VectorStore

class EmbeddingService:
    def __init__(self, config_path):
        config_path = Path(config_path)

        with config_path.open("r", encoding="utf-8") as file:
            self.config = json.load(file)

        if self.config["provider"] != "gemini":
            raise ValueError("The embedding provider must be gemini")

        if self.config["batch_size"] <= 0:
            raise ValueError("batch_size must be greater than zero")

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing")

        self.client = genai.Client(api_key=api_key)

    def _embed_batch(self, texts: list[str]):
        max_attempts = 3

        for attempt in range(1, max_attempts + 1):
            try:
                response = self.client.models.embed_content(
                    model=self.config["model"],
                    contents=texts,
                    config=types.EmbedContentConfig(
                        output_dimensionality=(
                            self.config["output_dimensionality"]
                        ),
                        task_type=self.config["task_type"],
                    ),
                )

                return response.embeddings

            except errors.APIError as exc:
                retryable_codes = {429, 500, 502, 503, 504}

                if (
                    exc.code not in retryable_codes
                    or attempt == max_attempts
                ):
                    raise

                if exc.code == 429:
                    delay = 60
                else:
                    delay = 2 ** attempt

                print(
                    f"API error {exc.code}. "
                    f"Retrying in {delay} seconds."
                )

                time.sleep(delay)

    def _normalize_embedding(self, values) -> list[float]:
        if values is None:
            raise ValueError("The provider returned no vector values")

        expected_dimensions = self.config["output_dimensionality"]

        if len(values) != expected_dimensions:
            raise ValueError(
                f"Expected {expected_dimensions} dimensions, "
                f"received {len(values)}"
            )

        sum_of_squares = 0

        for value in values:
            if not math.isfinite(value):
                raise ValueError("Embedding contains a non-finite value")

            sum_of_squares += value * value

        magnitude = math.sqrt(sum_of_squares)

        if magnitude == 0:
            raise ValueError("Embedding has zero magnitude")

        normalized = []

        for value in values:
            normalized.append(value / magnitude)

        return normalized

    def embed_chunks(self, chunks: list[dict]) -> list[dict]:
        records = []
        seen_ids = set()
        batch_size = self.config["batch_size"]

        # Check all input chunks before making API requests.
        for chunk in chunks:
            chunk_id = chunk["chunk_id"]

            if not chunk_id:
                raise ValueError("A chunk ID is empty")

            if chunk_id in seen_ids:
                raise ValueError(f"Duplicate chunk ID: {chunk_id}")

            if not chunk["text"].strip():
                raise ValueError(f"Empty chunk text: {chunk_id}")

            seen_ids.add(chunk_id)

        batch_number = 1

        for start in range(0, len(chunks), batch_size):
            batch = chunks[start:start + batch_size]
            texts = []

            for chunk in batch:
                texts.append(chunk["text"])

            embeddings = self._embed_batch(texts)

            if embeddings is None or len(embeddings) != len(batch):
                raise ValueError(
                    "Embedding count does not match batch size"
                )

            batch_records = []

            for index in range(len(batch)):
                chunk = batch[index]
                embedding = self._normalize_embedding(
                    embeddings[index].values
                )

                metadata = {}

                for key, value in chunk.items():
                    if key != "chunk_id" and key != "text":
                        metadata[key] = value

                record = {
                    "chunk_id": chunk["chunk_id"],
                    "text": chunk["text"],
                    "metadata": metadata,
                    "embedding_model": self.config["model"],
                    "embedding": embedding,
                }

                batch_records.append(record)

            # Add records only after the whole batch is valid.
            for record in batch_records:
                records.append(record)

            print(
                f"Batch {batch_number} completed: "
                f"{len(batch_records)} embeddings"
            )

            batch_number += 1
            if start + batch_size < len(chunks):
                time.sleep(10)

        return records

    def embed_query(self, query: str) -> list[float]:
        response = self.client.models.embed_content(
            model=self.config["model"],
            contents=query,
            config=types.EmbedContentConfig(
                output_dimensionality=(
                    self.config["output_dimensionality"]
                ),
                task_type="RETRIEVAL_QUERY",
            ),
        )

        if (
            response.embeddings is None
            or len(response.embeddings) != 1
        ):
            raise ValueError(
                "Expected one embedding for the query"
            )

        return self._normalize_embedding(
            response.embeddings[0].values
        )

    def close(self):
        self.client.close()


def load_chunks(chunks_path) -> list[dict]:
    chunks_path = Path(chunks_path)
    chunks = []

    with chunks_path.open("r", encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)
            chunks.append(chunk)

    return chunks




def main():
    embedding_directory = Path(__file__).resolve().parent
    rag_directory = embedding_directory.parent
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

    chunks = load_chunks(
        rag_directory / "chunking" / "chunks_structured.jsonl"
    )

    service = EmbeddingService(
        embedding_directory / "embedding_config.json"
    )

    try:
        print(f"Loaded {len(chunks)} chunks")

        if not chunks:
            raise ValueError("No chunks available for embedding")

        # Generate and validate every batch before uploading.
        records = service.embed_chunks(chunks)

        if len(records) != len(chunks):
            raise ValueError(
                "Embedding record count does not match chunk count"
            )

        print("All embedding batches passed validation.")
        print(f"Starting upload of {len(records)} records.")

        uploaded_count = vector_store.upload_records(
            records,
            batch_size=service.config["batch_size"],
        )

        print(f"Completed: {uploaded_count} records saved")

    finally:
        service.close()


if __name__ == "__main__":
    main()