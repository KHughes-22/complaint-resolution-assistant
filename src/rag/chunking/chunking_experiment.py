import json
import re
from pathlib import Path

def load_experiment_cases(cases_path) -> list[dict]:
    cases_path = Path(cases_path)

    with cases_path.open("r", encoding="utf-8") as file:
        return json.load(file)

def retrieve_chunks(
    query: str,
    chunks: list[dict],
    top_k: int = 3,
) -> list[dict]:
    query_words = set(re.findall(r"\b\w+\b", query.lower()))
    results = []

    for chunk in chunks:
        chunk_words = set(
            re.findall(r"\b\w+\b", chunk["text"].lower())
        )

        score = len(query_words.intersection(chunk_words))

        if score > 0:
            results.append({
                "score": score,
                "chunk": chunk,
            })

    results.sort(
        key=lambda result: result["score"],
        reverse=True,
    )

    return results[:top_k]

def show_retrieval_results(cases, chunks, strategy_name):
    print(f"\nStrategy: {strategy_name}")

    for case in cases:
        print(f"\nCase: {case['case_id']}")
        print(f"Query: {case['query']}")
        print(f"Expected source: {case['expected_source']}")
        print(f"Expected section: {case['expected_section']}")

        results = retrieve_chunks(case["query"], chunks)

        if not results:
            print("No matching chunks found.")

        for result in results:
            chunk = result["chunk"]

            print(f"\nChunk: {chunk['chunk_id']}")
            print(f"Score: {result['score']}")
            print(f"Source: {chunk['source_id']}")
            print(
                f"Section: "
                f"{chunk.get('section_name', 'Not recorded')}"
            )
            print(chunk["text"])




def load_chunks(chunks_path: Path) -> list[dict]:
    chunks = []

    with chunks_path.open("r", encoding="utf-8") as file:
        for line in file:
            chunk = json.loads(line)
            chunks.append(chunk)

    return chunks

def compare_retrieval_scores(cases, baseline_chunks, structure_chunks):
    baseline_total = 0
    structure_total = 0

    for case in cases:
        baseline_results = retrieve_chunks(
            case["query"],
            baseline_chunks,
        )

        structure_results = retrieve_chunks(
            case["query"],
            structure_chunks,
        )

        baseline_score = 0
        structure_score = 0

        for result in baseline_results:
            if result["chunk"]["source_id"] == case["expected_source"]:
                baseline_score = 1
                break

        for result in structure_results:
            if result["chunk"]["source_id"] == case["expected_source"]:
                structure_score = 1
                break

        baseline_total += baseline_score
        structure_total += structure_score

        print(f"\nCase: {case['case_id']}")
        print(f"Expected document: {case['expected_source']}")
        print(f"Baseline: {baseline_score}")
        print(f"Structured: {structure_score}")

    print("\nDocument retrieval comparison")
    print(f"Baseline: {baseline_total}/{len(cases)}")
    print(f"Structured: {structure_total}/{len(cases)}")
    print(
        f"Difference (structured - baseline): "
        f"{structure_total - baseline_total:+d}"
    )

def main():
    experiment_directory = Path(__file__).resolve().parent
    rag_directory = experiment_directory.parent

    cases = load_experiment_cases(
        experiment_directory / "chunking_experiment_cases.json"
    )

    baseline_chunks = load_chunks(
        experiment_directory / "chunks_baseline.jsonl"
    )

    structure_chunks = load_chunks(
        experiment_directory / "chunks_structured.jsonl"
    )

    show_retrieval_results(
        cases,
        baseline_chunks,
        "Baseline",
    )

    show_retrieval_results(
        cases,
        structure_chunks,
        "Structure-aware",
    )

    compare_retrieval_scores(
    cases,
    baseline_chunks,
    structure_chunks,
    )


if __name__ == "__main__":
    main()