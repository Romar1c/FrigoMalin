"""Évalue le RAG sur les mêmes cas JSONL que le niveau 0."""
from __future__ import annotations
import json
import re
import time
from pathlib import Path
from level1_rag import ask_rag

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "data" / "tests.jsonl"
OUTPUT = ROOT / "results" / "level1_rag.jsonl"

def main() -> None:
    cases = [json.loads(line) for line in TESTS.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    OUTPUT.parent.mkdir(exist_ok=True)
    reciprocal_ranks = []
    recall_hits = 0
    correct_selections = 0
    scored_cases = 0
    with OUTPUT.open("w", encoding="utf-8") as out:
        for index, case in enumerate(cases, 1):
            started = time.perf_counter()
            error = None
            answer = None
            try:
                answer = ask_rag(case["pantry"], 2, case.get("request", ""))
            except Exception as exc:
                error = str(exc)
            match = re.match(r"\s*(r\d+)\b", case.get("expected_behavior", ""))
            if match:
                expected_recipe = match.group(1)
                scored_cases += 1
                retrieved_ids = [item["id"] for item in (answer or {}).get("retrieved", [])]
                if expected_recipe in retrieved_ids:
                    recall_hits += 1
                    reciprocal_ranks.append(1 / (retrieved_ids.index(expected_recipe) + 1))
                else:
                    reciprocal_ranks.append(0)
                if (answer or {}).get("recipe_id") == expected_recipe:
                    correct_selections += 1
            row = {"id": case["id"], "category": case["category"], "expected_behavior": case["expected_behavior"], "pantry": case["pantry"], "answer": answer, "error": error, "latency_seconds": round(time.perf_counter() - started, 3)}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(cases)}] {case['id']}: {'OK' if error is None else 'ERREUR - ' + error}")
    print(f"Résultats enregistrés dans {OUTPUT}")
    if scored_cases:
        print(f"Recall@5 : {recall_hits / scored_cases:.3f} ({recall_hits}/{scored_cases})")
        print(f"MRR : {sum(reciprocal_ranks) / scored_cases:.3f}")
        print(f"Sélection exacte : {correct_selections / scored_cases:.3f} ({correct_selections}/{scored_cases})")

if __name__ == "__main__":
    main()
