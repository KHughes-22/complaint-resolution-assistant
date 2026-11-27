import argparse
import csv
import json
import time
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default="tests/rag/answer/golden_set.csv",
    )
    parser.add_argument(
        "--output",
        default="tests/rag/answer/output/golden_results.csv",
    )
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:8000/policy/query",
    )
    parser.add_argument(
        "--actor-role",
        required=True,
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if input_path.resolve() == output_path.resolve():
        raise ValueError(
            "Input and output paths must be different"
        )

    with input_path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        reader = csv.DictReader(file)
        input_fields = list(reader.fieldnames or [])
        cases = list(reader)

    required_fields = {
        "case_id",
        "question",
        "expected_source",
        "supported",
        "allowed_access_labels",
    }

    if not required_fields.issubset(input_fields):
        raise ValueError(
            "The CSV is missing required columns"
        )

    # Check the cases before sending requests.
    for case in cases:
        if not case["question"].strip():
            raise ValueError(
                f"{case['case_id']}: question is empty"
            )

        if case["supported"].strip().lower() not in (
            "yes",
            "no",
        ):
            raise ValueError(
                f"{case['case_id']}: supported must be Yes or No"
            )

        labels = json.loads(case["allowed_access_labels"])

        if labels != ["Internal"]:
            raise ValueError(
                f"{case['case_id']}: this runner expects "
                "the current Internal-only access rule"
            )

    result_fields = [
        "http_status",
        "elapsed_seconds",
        "response_valid",
        "actual_supported",
        "support_matches",
        "actual_sources",
        "any_expected_source_found",
        "all_expected_sources_found",
        "actual_answer",
        "actual_citations",
        "actual_limitations",
        "error",
        "raw_response",
    ]

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    valid_responses = 0
    support_matches = 0

    headers = {
        "X-Actor-Id": "EMP001",
        "X-Actor-Role": args.actor_role,
        "X-Actor-Type": "human",
    }

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=input_fields + result_fields,
        )
        writer.writeheader()

        with httpx.Client(
            timeout=180,
            trust_env=False,
        ) as client:
            for case in cases:
                result = dict(case)

                for field in result_fields:
                    result[field] = ""

                result["response_valid"] = False
                started = time.perf_counter()

                try:
                    response = client.post(
                        args.url,
                        headers=headers,
                        json={
                            "question": case["question"],
                        },
                    )

                    result["http_status"] = response.status_code
                    result["raw_response"] = response.text

                    response.raise_for_status()
                    data = response.json()

                    if not isinstance(data, dict):
                        raise ValueError(
                            "Response must be a JSON object"
                        )

                    if not isinstance(data.get("answer"), str):
                        raise ValueError(
                            "Response answer must be a string"
                        )

                    if not isinstance(data.get("supported"), bool):
                        raise ValueError(
                            "Response supported must be a boolean"
                        )

                    citations = data.get("citations")
                    limitations = data.get("limitations")

                    if not isinstance(citations, list):
                        raise ValueError(
                            "Response citations must be a list"
                        )

                    if not isinstance(limitations, list):
                        raise ValueError(
                            "Response limitations must be a list"
                        )

                    actual_sources = set()

                    for citation in citations:
                        if (
                            not isinstance(citation, dict)
                            or not isinstance(
                                citation.get("source_id"),
                                str,
                            )
                        ):
                            raise ValueError(
                                "A citation has no valid source_id"
                            )

                        actual_sources.add(citation["source_id"])

                    expected_sources = set()

                    for source in case["expected_source"].split("|"):
                        source = source.strip()

                        if source:
                            expected_sources.add(source)

                    expected_supported = (
                        case["supported"].strip().lower() == "yes"
                    )

                    support_match = (
                        data["supported"] == expected_supported
                    )

                    result["response_valid"] = True
                    result["actual_supported"] = data["supported"]
                    result["support_matches"] = support_match
                    result["actual_sources"] = " | ".join(
                        sorted(actual_sources)
                    )
                    result["actual_answer"] = data["answer"]
                    result["actual_citations"] = json.dumps(
                        citations,
                        ensure_ascii=False,
                    )
                    result["actual_limitations"] = json.dumps(
                        limitations,
                        ensure_ascii=False,
                    )

                    if expected_sources:
                        result["any_expected_source_found"] = bool(
                            expected_sources.intersection(
                                actual_sources
                            )
                        )
                        result["all_expected_sources_found"] = (
                            expected_sources.issubset(
                                actual_sources
                            )
                        )

                    valid_responses += 1

                    if support_match:
                        support_matches += 1

                except (httpx.HTTPError, ValueError) as exc:
                    result["error"] = str(exc)

                result["elapsed_seconds"] = round(
                    time.perf_counter() - started,
                    2,
                )

                writer.writerow(result)
                file.flush()

                print(
                    f"{case['case_id']}: "
                    f"HTTP {result['http_status']} | "
                    f"supported={result['actual_supported']} | "
                    f"match={result['support_matches']} | "
                    f"{result['elapsed_seconds']} seconds"
                )

                if result["error"]:
                    print(f"  Error: {result['error']}")

    print(f"\nCases: {len(cases)}")
    print(f"Valid responses: {valid_responses}/{len(cases)}")
    print(f"Support matches: {support_matches}/{len(cases)}")
    print(f"Results saved to: {output_path}")


if __name__ == "__main__":
    main()