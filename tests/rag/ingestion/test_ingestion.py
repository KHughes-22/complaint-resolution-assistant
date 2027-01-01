import csv

import pytest

from src.rag.ingestion.ingestion_service import IngestionService


@pytest.fixture
def service(tmp_path):
    manifest_path = tmp_path / "manifest.csv"
    policy_directory = tmp_path / "policies"
    policy_directory.mkdir()

    with manifest_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source_id",
                "title",
                "version",
                "effective_date",
                "document_type",
                "access_label",
                "filename",
            ],
        )
        writer.writeheader()
        writer.writerow({
            "source_id": "POL001",
            "title": "Complaint Handling",
            "version": "1.0",
            "effective_date": "2026-01-01",
            "document_type": "Procedure",
            "access_label": "Internal",
            "filename": "complaint_handling.docx",
        })

    return IngestionService(manifest_path, policy_directory)


def test_load_manifest(service):
    manifest = service._load_manifest()

    assert len(manifest) == 1
    assert manifest[0]["source_id"] == "POL001"
    assert manifest[0]["filename"] == "complaint_handling.docx"


def test_load_manifest_rejects_missing_headers(service):
    service.manifest_path.write_text(
        "source_id,title\nPOL001,Complaint Handling\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        service._load_manifest()


def test_find_duplicate_source_ids(service):
    manifest = [
        {"source_id": "POL001"},
        {"source_id": "POL002"},
        {"source_id": "POL001"},
    ]

    result = service._find_duplicate_source_ids(manifest)

    assert result == {"POL001"}


def test_missing_required_fields(service):
    row = service._load_manifest()[0]
    row["title"] = ""
    row["version"] = "   "

    result = service._missing_required_fields(row)

    assert set(result) == {"title", "version"}


def test_no_missing_required_fields(service):
    row = service._load_manifest()[0]

    assert service._missing_required_fields(row) == []

def test_normalize_whitespace(service):
    text = "  Complaint   handling\tprocedure  \n\n Follow   these steps. "

    result = service._normalize_whitespace(text)

    assert result == "Complaint handling procedure\nFollow these steps."