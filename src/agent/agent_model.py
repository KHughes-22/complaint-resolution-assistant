"""Use the existing Ollama configuration for the workflow's model calls."""
import json
from pathlib import Path

from langchain_ollama import ChatOllama


def make_model(component: str):
    config_path = None
    for directory in Path(__file__).resolve().parents:
        candidate = directory / "src" / "rag" / "answer" / "answer_config.json"
        if candidate.is_file():
            config_path = candidate
            break
    if config_path is None:
        raise FileNotFoundError("Could not locate answer_config.json")
    with config_path.open(encoding="utf-8") as file:
        config = json.load(file)
    if config["provider"] != "ollama":
        raise ValueError("This workflow requires Ollama")
    return ChatOllama(
        model=config.get(component + "_model", config["model"]),
        base_url=config["base_url"], temperature=0, reasoning=False,
        num_predict=512 if component == "orchestrator" else 768,
        client_kwargs={"timeout": config["timeout_seconds"]},
    )
