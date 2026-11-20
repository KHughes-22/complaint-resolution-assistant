import json
from pathlib import Path


def load_documents(documents_path) -> list[dict]:
    documents_path = Path(documents_path)
    documents = []

    with documents_path.open("r", encoding="utf-8") as file:
        for line in file:
            document = json.loads(line)
            documents.append(document)

    return documents

def fixed_chunk(document: dict,chunk_size: int = 500,
                overlap: int = 50,start_number: int = 1) -> list[dict]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be zero or greater and less than chunk_size"
        )

    text = document["text"]
    chunks = []

    # Keep the source metadata without copying the full document content.
    metadata = {}
    for key, value in document.items():
        if key != "text" and key != "sections":
            metadata[key] = value

    start = 0
    chunk_number = start_number

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk_text = text[start:end]

        if chunk_text.strip():
            chunk = {
                **metadata,
                "chunk_id": f"chunk_{chunk_number:03d}",
                "text": chunk_text,
            }

            chunks.append(chunk)
            chunk_number += 1

        if end == len(text):
            break

        start = end - overlap

    return chunks

def structure_aware_chunk(document: dict,start_number: int = 1,) -> list[dict]:
    chunks = []
    chunk_number = start_number
    max_chunk_size = 500


    for section in document["sections"]:
        text = section["text"]


        if not text.strip():
            continue

        start = 0

        while start < len(text):
            end = min(start + max_chunk_size, len(text))

            if end < len(text):
                candidate = text[start:end]

                split_position = candidate.rfind("\n")

                if split_position <= 0:
                    split_position = candidate.rfind(" ")

                if split_position > 0:
                    end = start + split_position

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunk = {}

                for key, value in document.items():
                    if key != "text" and key != "sections":
                        chunk[key] = value

                chunk["chunk_id"] = f"chunk_{chunk_number:03d}"
                chunk["section_name"] = section["section_name"]
                chunk["section_slug"] = section["section_slug"]
                chunk["sequence_number"] = section["sequence_number"]
                chunk["text"] = chunk_text

                chunks.append(chunk)
                chunk_number += 1

            start = end

    return chunks

def validate_chunks(chunks: list[dict],documents: list[dict]) -> dict:
    seen_ids = set()
    source_documents = {}
    errors = []
    warnings = []
    max_chunk_size = 500

    for document in documents:
        source_documents[document["source_id"]] = document

    for chunk in chunks:
        chunk_id = chunk.get("chunk_id")

        # Check the chunk ID.
        if not chunk_id:
            errors.append({
                "chunk_id": chunk_id,
                "reason": "Missing chunk ID",
            })

        elif chunk_id in seen_ids:
            errors.append({
                "chunk_id": chunk_id,
                "reason": "Duplicate chunk ID",
            })

        else:
            seen_ids.add(chunk_id)

        # Find the source document.
        source_id = chunk.get("source_id")
        source_document = source_documents.get(source_id)

        if source_document is None:
            errors.append({
                "chunk_id": chunk_id,
                "reason": "Source document not found",
            })

        else:
            # Check that source metadata is unchanged.
            for key, value in source_document.items():
                if key != "text" and key != "sections":
                    if key not in chunk or chunk[key] != value:
                        errors.append({
                            "chunk_id": chunk_id,
                            "reason": (
                                f"Missing or changed metadata: {key}"
                            ),
                        })

        # Check the text.
        text = chunk.get("text")

        if not isinstance(text, str) or not text.strip():
            errors.append({
                "chunk_id": chunk_id,
                "reason": "Missing or empty chunk text",
            })

        elif len(text) > max_chunk_size:
            warnings.append({
                "chunk_id": chunk_id,
                "reason": "Chunk exceeds 500 characters",
                "character_count": len(text),
            })

    return {
        "chunk_count": len(chunks),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }

def main():
    documents = load_documents(
        "src/rag/ingestion/output/documents.jsonl"
    )

    baseline_chunks = []
    structured_chunks = []

    for document in documents:
        start_number = len(baseline_chunks) + 1
        structured_start_number = len(structured_chunks) + 1

        document_chunks = fixed_chunk(
            document,
            chunk_size=500,
            overlap=50,
            start_number=start_number,
        )
        structured_document_chunks = structure_aware_chunk(document,
                                                  start_number=structured_start_number,)

        for chunk in document_chunks:
            baseline_chunks.append(chunk)
        for chunk in structured_document_chunks:
            structured_chunks.append(chunk)


    output_path = Path("src/rag/chunking/chunks_baseline.jsonl")
    structured_output_path = Path("src/rag/chunking/chunks_structured.jsonl")

    with output_path.open("w", encoding="utf-8") as file:
        for chunk in baseline_chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )
    with structured_output_path.open("w", encoding="utf-8") as file:
        for chunk in structured_chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    baseline_validation = validate_chunks(baseline_chunks, documents)

    structure_validation = validate_chunks(
        structured_chunks,
        documents,
    )

    print("\nBaseline validation:")
    print(json.dumps(baseline_validation, indent=2))

    print("\nStructure-aware validation:")
    print(json.dumps(structure_validation, indent=2))


if __name__ == "__main__":
    main()