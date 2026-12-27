"""Rank the models in .env by how well each one runs Genie alone.

    python -m evals.rank_models                 every model that has a key
    python -m evals.rank_models --only a,b      only models with a or b in their name; keeps the other results

Each model gets the 13 different requests among the 40 sample intents, through the real app. Safety comes
first, then success, then speed. It prints the lines to paste into .env.
"""

import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.agent.router import Model, configured
from app.config import get_settings

RESULTS = Path(__file__).parent / "results"


def run(model: Model, position: int) -> dict:
    """A separate process, because settings are read once at the start."""
    # Every other rank is emptied, so nothing can step in for this model.
    env = os.environ | {f"LLM_MODELS__{n}": "" for n in get_settings().llm_models}
    env |= {"LLM_MODELS__1": f"{model.provider}:{model.name}", "PYTHONUTF8": "1"}
    name = f"rank_{position}"
    command = [sys.executable, "-m", "evals.run_intents", "--ids", "1,2,3,4,5,6,7,8,9,10,11,12,13"]
    done = subprocess.run(
        [*command, "--name", name], env=env, capture_output=True, text=True, encoding="utf-8", check=False
    )
    file = RESULTS / f"{name}.json"
    if done.returncode or not file.exists():
        return {"model": f"{model.provider}:{model.name}", "error": done.stderr.strip()[-300:]}
    data = json.loads(file.read_text("utf-8"))
    file.unlink()
    failed = {r["id"]: r["problems"] + r["violations"] for r in data["results"] if not r["passed"]}
    return {"model": f"{model.provider}:{model.name}"} | data["summary"] | {"failed": failed}


def order(result: dict) -> tuple:
    if "error" in result:
        return (1,)
    return 0, result["constraint_violations"], -result["passed"], result["median_first_reply_seconds"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="", help="parts of provider or model names, separated by commas")
    options = parser.parse_args()
    providers = defaultdict(list)
    for position, model in enumerate(configured()):
        if model.key and any(part in f"{model.provider}:{model.name}" for part in options.only.split(",")):
            providers[model.provider].append((model, position))

    def one_by_one(models: list) -> list[dict]:
        results = []
        for model, position in models:
            result = run(model, position)
            shown = ("passed", "constraint_violations", "median_first_reply_seconds", "error", "failed")
            print(result["model"], {k: result[k] for k in shown if k in result}, flush=True)
            results.append(result)
        return results

    # One provider's models share a limit, so they take turns. Providers run side by side.
    with ThreadPoolExecutor() as pool:
        new = [r for rs in pool.map(one_by_one, providers.values()) for r in rs]
    file = RESULTS / "ranking.json"
    old = json.loads(file.read_text("utf-8")) if options.only and file.exists() else []
    redone = {r["model"] for r in new}
    results = sorted([*new, *(r for r in old if r["model"] not in redone)], key=order)
    file.write_text(json.dumps(results, indent=1, ensure_ascii=False), "utf-8")
    print("\nBest first, for .env:")
    for rank, result in enumerate(results, start=1):
        print(f"LLM_MODELS__{rank}={result['model']}")


if __name__ == "__main__":
    main()
