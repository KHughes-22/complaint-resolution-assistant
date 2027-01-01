import time
import httpx


class VectorStore:
    def __init__(self, client):
        self.client = client

    def upsert_batch(self, records: list[dict]) -> int:
        if not records:
            return 0

        max_attempts = 3

        for attempt in range(1, max_attempts + 1):
            try:
                (
                    self.client.table("rag_chunks")
                    .upsert(
                        records,
                        on_conflict="chunk_id",
                        returning="minimal",
                    )
                    .execute()
                )

                return len(records)

            except httpx.TransportError:
                if attempt == max_attempts:
                    raise

                delay = 2 ** attempt

                print(
                    f"Database connection failed. "
                    f"Retrying in {delay} seconds."
                )

                time.sleep(delay)


    def upload_records(self,records: list[dict],batch_size: int) -> int:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

        uploaded_count = 0
        batch_number = 1

        for start in range(0, len(records), batch_size):
            batch = records[start:start + batch_size]

            saved_count = self.upsert_batch(batch)
            uploaded_count += saved_count

            print(
                f"Upload batch {batch_number} completed: "
                f"{saved_count} records"
            )

            batch_number += 1

        return uploaded_count

    def search(self,query_embedding: list[float],top_k: int,model_name: str,
               authorized_access_labels: list[str],document_type: str | None = None,
               version: str | None = None,access_label: str | None = None,) -> list[dict]:
        response = (
            self.client.rpc(
                "match_rag_chunks",
                {
                    "query_embedding": query_embedding,
                    "match_count": top_k,
                    "model_name": model_name,
                    "authorized_access_labels": (
                        authorized_access_labels
                    ),
                    "filter_document_type": document_type,
                    "filter_version": version,
                    "filter_access_label": access_label,
                },
            )
            .execute()
        )

        return response.data or []