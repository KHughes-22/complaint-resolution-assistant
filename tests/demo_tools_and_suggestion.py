import json
from pathlib import Path

import httpx


project_directory = Path(__file__).resolve().parents[1]
answer_directory = project_directory / "src" / "rag" / "answer"

with (answer_directory / "answer_config.json").open() as file:
    config = json.load(file)

prompt = (answer_directory / "answer_prompt.txt").read_text()

complaint_id = "CMP003"

headers = {
    "X-Actor-Id": "EMP001",
    "X-Actor-Role": "Analyst",
    "X-Actor-Type": "human",
}

with httpx.Client(timeout=180, trust_env=False) as client:
    # Get the complaint.
    response = client.get(
        f"http://127.0.0.1:8000/complaints/{complaint_id}",
        headers=headers,
    )
    response.raise_for_status()
    complaint = response.json()

    print("\nComplaint:")
    print(json.dumps(complaint, indent=2))

    # Search for policy evidence using the complaint narrative.
    response = client.post(
        "http://127.0.0.1:8000/policy/search",
        headers=headers,
        json={
            "query": complaint["customer_narrative"],
            "top_k": config["top_k"],
        },
    )
    response.raise_for_status()
    chunks = response.json()

    evidence = []

    for chunk in chunks:
        if chunk["score"] >= config["min_similarity"]:
            evidence.append(chunk)

    print("\nPolicy evidence:")
    print(json.dumps(evidence, indent=2))

    # Send the complaint and evidence to Ollama.
    response = client.post(
        config["base_url"].rstrip("/") + "/api/chat",
        json={
            "model": config["model"],
            "stream": False,
            "think": False,
            "format": "json",
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": json.dumps({
                        "question": (
                            "What next step can an analyst consider for this "
                        ),
                        "complaint": complaint,
                        "evidence": evidence,
                    }),
                },
            ],
        },
        timeout=config["timeout_seconds"],
    )
    response.raise_for_status()
    result = response.json()
    suggestion = json.loads(result["message"]["content"])

    print("\nOllama suggestion:")
    print(json.dumps(suggestion, indent=2))
