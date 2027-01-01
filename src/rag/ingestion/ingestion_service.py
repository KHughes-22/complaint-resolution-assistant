import argparse
import csv
import re
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


REQUIRED_FIELDS = {
    "source_id",
    "title",
    "version",
    "effective_date",
    "document_type",
    "access_label",
    "filename",
    "status",
}


class IngestionService:
    def __init__(self, manifest_path, policy_directory):
        self.manifest_path = Path(manifest_path)
        self.policy_directory = Path(policy_directory)
        self.warnings = []

    def _load_manifest(self) -> list[dict]:
        with self.manifest_path.open(
            mode="r",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            reader = csv.DictReader(file)

            headers = set(reader.fieldnames or [])
            missing_fields = REQUIRED_FIELDS - headers

            if missing_fields:
                raise ValueError(
                    f"Missing manifest headers: "
                    f"{', '.join(sorted(missing_fields))}"
                )

            return list(reader)

    def _find_duplicate_source_ids(self, manifest: list[dict]):
        seen = set()
        duplicates = set()

        for row in manifest:
            source_id = (row.get("source_id") or "").strip()

            if not source_id:
                continue

            if source_id in seen:
                duplicates.add(source_id)
            else:
                seen.add(source_id)

        return duplicates

    def _validate_all_policies(self, manifest: list[dict]):
        expected_files = set()

        for row in manifest:
            filename = (row.get("filename") or "").strip()

            if filename:
                expected_files.add(filename)

        actual_files = set()

        for item in self.policy_directory.iterdir():
            if item.is_file():
                actual_files.add(item.name)

        return actual_files - expected_files

    def _missing_required_fields(self, row: dict):
        missing = []

        for field in REQUIRED_FIELDS:
            value = (row.get(field) or "").strip()

            if not value:
                missing.append(field)

        return missing

    def _reject_unlisted_files(self, manifest):
        rejected = []

        for filename in sorted(self._validate_all_policies(manifest)):
            rejected.append({
                "filename": filename,
                "reason": "File not listed in manifest",
            })

        return rejected

    def _validate_document(self, row, duplicate_ids):
        source_id = (row.get("source_id") or "").strip()

        if source_id in duplicate_ids:
            return "Duplicate source_id"

        missing = self._missing_required_fields(row)

        if missing:
            return f"Missing fields: {', '.join(sorted(missing))}"

        filename = row["filename"].strip()

        # Each filename must refer to a file directly in the directory.
        if filename in {".", ".."} or "/" in filename or "\\" in filename:
            return "Filename must not contain directory components"

        file_path = self.policy_directory / filename

        if file_path.resolve().parent != self.policy_directory.resolve():
            return "Source file resolves outside the policy directory"

        if not file_path.is_file():
            return "Source file not found"

        if file_path.suffix.lower() != ".docx":
            return "Unsupported file type"

        return None

    def _normalize_whitespace(self, text: str) -> str:
        paragraphs = []

        for line in text.splitlines():
            cleaned = " ".join(line.split())

            if cleaned:
                paragraphs.append(cleaned)

        return "\n".join(paragraphs)

    def _is_heading(self, paragraph) -> bool:
        if paragraph.style is None:
            return False

        return (paragraph.style.name or "").startswith("Heading")

    def _slugify(self, text: str) -> str:
        text = text.lower().strip()
        slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")

        return slug or "section"

    def _iter_document_blocks(self, document):
        """Read paragraphs and tables in their original document order."""
        for element in document.element.body.iterchildren():
            if element.tag.endswith("}p"):
                yield Paragraph(element, document)

            elif element.tag.endswith("}tbl"):
                yield Table(element, document)

    def _extract_table_text(self, table) -> str:
        rows = []

        for row in table.rows:
            cell_texts = []
            seen_cells = set()

            for cell in row.cells:
                # Avoid repeating horizontally merged cells.
                if cell._tc in seen_cells:
                    continue

                seen_cells.add(cell._tc)
                parts = []

                for element in cell._tc.iterchildren():
                    if element.tag.endswith("}p"):
                        paragraph = Paragraph(element, cell)
                        text = self._normalize_whitespace(paragraph.text)

                    elif element.tag.endswith("}tbl"):
                        nested_table = Table(element, cell)
                        text = self._extract_table_text(nested_table)

                    else:
                        continue

                    if text:
                        parts.append(text.replace("\n", " ; "))

                cell_texts.append(" ; ".join(parts))

            if any(cell_texts):
                rows.append(" | ".join(cell_texts))

        return "\n".join(rows)

    def _extract_docx_text(self, file_path: Path) -> str:
        document = Document(file_path)
        paragraphs = []

        for block in self._iter_document_blocks(document):
            if isinstance(block, Paragraph):
                text = block.text
            else:
                text = self._extract_table_text(block)

            if text.strip():
                paragraphs.append(text)

        return "\n".join(paragraphs)

    def _extract_sections(self, file_path: Path) -> list[dict]:
        document = Document(file_path)
        sections = []

        section_name = "Overview"
        paragraphs = []

        for block in self._iter_document_blocks(document):
            if isinstance(block, Paragraph):
                text = self._normalize_whitespace(block.text)
                is_heading = self._is_heading(block)
            else:
                text = self._extract_table_text(block)
                is_heading = False

            if not text:
                continue

            if is_heading:
                if paragraphs:
                    sections.append({
                        "section_name": section_name,
                        "section_slug": self._slugify(section_name),
                        "sequence_number": len(sections) + 1,
                        "text": "\n".join(paragraphs),
                    })

                section_name = text
                paragraphs = []

            else:
                paragraphs.append(text)

        # Save the final section.
        if paragraphs:
            sections.append({
                "section_name": section_name,
                "section_slug": self._slugify(section_name),
                "sequence_number": len(sections) + 1,
                "text": "\n".join(paragraphs),
            })

        return sections

    def _sha256(self, file_path: Path) -> str:
        return hashlib.sha256(file_path.read_bytes()).hexdigest()

    def _process_document(self, row: dict, duplicate_ids: set):
        # Reject malformed CSV rows containing extra values.
        if None in row:
            return None, {
                "source_id": row.get("source_id"),
                "filename": row.get("filename"),
                "reason": "Manifest row contains extra columns",
            }

        reason = self._validate_document(row, duplicate_ids)

        if reason is not None:
            return None, {
                "source_id": row.get("source_id"),
                "filename": row.get("filename"),
                "reason": reason,
            }

        # Store trimmed metadata in accepted records.
        row = {
            field: (value or "").strip()
            for field, value in row.items()
        }

        file_path = self.policy_directory / row["filename"]

        try:
            text = self._extract_docx_text(file_path)
            text = self._normalize_whitespace(text)
            sections = self._extract_sections(file_path)
            checksum = self._sha256(file_path)

        except Exception as exc:
            # Record the failure and allow other documents to continue.
            return None, {
                "source_id": row["source_id"],
                "filename": row["filename"],
                "reason": (
                    f"Document processing failed "
                    f"({type(exc).__name__}): {exc}"
                ),
            }

        if not text:
            return None, {
                "source_id": row["source_id"],
                "filename": row["filename"],
                "reason": "Document contains no paragraph or table text",
            }

        if not sections:
            return None, {
                "source_id": row["source_id"],
                "filename": row["filename"],
                "reason": "Document contains headings but no section content",
            }

        # Flag a document where no usable section heading was identified.
        if (
            len(sections) == 1
            and sections[0]["section_name"] == "Overview"
            and sections[0]["text"] == text
        ):
            self.warnings.append({
                "source_id": row["source_id"],
                "filename": row["filename"],
                "reason": "No usable headings found; used Overview section",
            })

        return {
            **row,
            "text": text,
            "sections": sections,
            "checksum": checksum,
        }, None

    def run(self):
        self.warnings = []

        if not self.policy_directory.is_dir():
            raise ValueError(
                f"Policy directory not found: {self.policy_directory}"
            )

        manifest = self._load_manifest()
        duplicate_ids = self._find_duplicate_source_ids(manifest)

        accepted = []
        rejected = self._reject_unlisted_files(manifest)

        for row in manifest:
            record, rejection = self._process_document(row, duplicate_ids)

            if rejection is not None:
                rejected.append(rejection)
            else:
                accepted.append(record)

        return accepted, rejected


def update_inventory_checksums(accepted, inventory_path):
    inventory_path = Path(inventory_path)

    # Load the existing inventory.
    with inventory_path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        reader = csv.DictReader(file)
        fieldnames = list(reader.fieldnames or [])

        if "source_id" not in fieldnames:
            raise ValueError("Inventory is missing the source_id header")

        inventory = list(reader)

    if any(None in row for row in inventory):
        raise ValueError("Inventory contains a row with extra columns")

    if "checksum" not in fieldnames:
        fieldnames.append("checksum")

    # Collect checksums from accepted documents.
    checksums = {}

    for document in accepted:
        checksums[document["source_id"].strip()] = document["checksum"]

    # Update matching inventory rows.
    for row in inventory:
        source_id = (row.get("source_id") or "").strip()

        if source_id in checksums:
            row["checksum"] = checksums[source_id]

    # Save the updated inventory.
    with inventory_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(inventory)


def write_outputs(
    accepted,
    rejected,
    warnings,
    output_directory,
    started_at,
    finished_at,
):
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)

    documents_path = output_directory / "documents.jsonl"
    log_path = output_directory / "ingestion_run_log.json"

    # Replace previous output instead of appending duplicate records.
    with documents_path.open("w", encoding="utf-8") as file:
        for record in accepted:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    accepted_summary = []

    for record in accepted:
        accepted_summary.append({
            "source_id": record["source_id"],
            "filename": record["filename"],
            "checksum": record["checksum"],
            "section_count": len(record["sections"]),
        })

    summary = {
        "accepted_records": accepted_summary,
        "rejected_records": rejected,
        "warnings": warnings,
        "counts": {
            "accepted": len(accepted),
            # Includes rejected manifest rows and unlisted files.
            "rejected": len(rejected),
            "warnings": len(warnings),
            "sections": sum(
                len(record["sections"]) for record in accepted
            ),
        },
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "duration_seconds": (
            finished_at - started_at
        ).total_seconds(),
    }

    with log_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, ensure_ascii=False)
        file.write("\n")

    return documents_path, log_path


def build_argument_parser():
    parser = argparse.ArgumentParser(
        description="Ingest knowledge-base DOCX documents."
    )

    parser.add_argument(
        "--manifest",
        required=True,
        help="Path to the manifest CSV",
    )

    parser.add_argument(
        "--policy-directory",
        required=True,
        help="Directory containing the policy documents",
    )

    parser.add_argument(
        "--output-directory",
        default="data/rag",
        help="Directory for generated records and logs",
    )

    parser.add_argument(
        "--inventory",
        help="Optional inventory CSV to update with checksums",
    )

    return parser


def main():
    parser = build_argument_parser()
    args = parser.parse_args()

    started_at = datetime.now(timezone.utc)

    service = IngestionService(
        manifest_path=args.manifest,
        policy_directory=args.policy_directory,
    )

    try:
        accepted, rejected = service.run()

        if args.inventory:
            update_inventory_checksums(accepted, args.inventory)

        finished_at = datetime.now(timezone.utc)

        documents_path, log_path = write_outputs(
            accepted=accepted,
            rejected=rejected,
            warnings=service.warnings,
            output_directory=args.output_directory,
            started_at=started_at,
            finished_at=finished_at,
        )

    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Ingestion failed: {exc}\n")

    print(
        f"Ingestion completed: "
        f"{len(accepted)} accepted, "
        f"{len(rejected)} rejected, "
        f"{len(service.warnings)} warnings."
    )
    print(f"Documents saved to: {documents_path}")
    print(f"Run log saved to: {log_path}")


if __name__ == "__main__":
    main()