CITATION_FIELDS = {
    "document": "title",
    "section": "section_name",
    "version": "version",
    "source_id": "source_id",
}


def format_citation(chunk: dict) -> dict:
    metadata = chunk.get("metadata")

    if not isinstance(metadata, dict):
        raise ValueError("Chunk metadata is missing or invalid")

    citation = {}

    for citation_field, metadata_field in CITATION_FIELDS.items():
        value = metadata.get(metadata_field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Missing or invalid citation metadata: "
                f"{metadata_field}"
            )

        citation[citation_field] = value

    return citation


def format_citations(chunks: list[dict]) -> list[dict]:
    citations = []

    for chunk in chunks:
        citation = format_citation(chunk)

        if citation not in citations:
            citations.append(citation)

    return citations


def validate_citations(citations: list[dict],retrieved_chunks: list[dict]) -> None:
    if not isinstance(citations, list):
        raise ValueError("Citations must be a list")

    allowed_citations = format_citations(retrieved_chunks)
    required_fields = set(CITATION_FIELDS)

    for citation in citations:
        if not isinstance(citation, dict):
            raise ValueError("Each citation must be an object")

        if set(citation) != required_fields:
            raise ValueError(
                "Citation must contain document, section, "
                "version, and source_id"
            )

        for field in required_fields:
            value = citation[field]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Missing or invalid citation field: {field}"
                )

        if citation not in allowed_citations:
            raise ValueError(
                "Citation does not match retrieved evidence"
            )