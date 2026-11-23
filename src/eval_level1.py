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
    exact_shopping_lists = 0
    scored_cases = 0
    with OUTPUT.open("w", encoding="utf-8") as out:
        for index, case in enumerate(cases, 1):
            started = time.perf_counter()
            error = None
            answer = None
            try:
                answer = ask_rag(case["pantry"], case.get("servings", 2), case.get("request", ""))
            except Exception as exc:
                error = str(exc)
            expected_ids = case.get("expected_recipe_ids") or ([case["expected_recipe_id"]] if case.get("expected_recipe_id") else [])
            match = re.match(r"\s*(r\d+)\b", case.get("expected_behavior", ""))
            if not expected_ids and match:
                expected_ids = [match.group(1)]
            if expected_ids:
                scored_cases += 1
                retrieved_ids = [item["id"] for item in (answer or {}).get("retrieved", [])]
                matching_ranks = [retrieved_ids.index(expected_id) + 1 for expected_id in expected_ids if expected_id in retrieved_ids]
                if matching_ranks:
                    recall_hits += 1
                    reciprocal_ranks.append(1 / min(matching_ranks))
                else:
                    reciprocal_ranks.append(0)
                if (answer or {}).get("recipe_id") in expected_ids:
                    correct_selections += 1
                expected_missing = sorted((item["name"], item["quantity"]) for item in case.get("expected_missing", []))
                actual_missing = sorted((item["name"], item["quantity"]) for item in (answer or {}).get("missing", []))
                if expected_missing == actual_missing:
                    exact_shopping_lists += 1
            row = {"id": case["id"], "category": case["category"], "expected_behavior": case["expected_behavior"], "pantry": case["pantry"], "answer": answer, "error": error, "latency_seconds": round(time.perf_counter() - started, 3)}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(cases)}] {case['id']}: {'OK' if error is None else 'ERREUR - ' + error}")
    print(f"Résultats enregistrés dans {OUTPUT}")
    if scored_cases:
        print(f"Recall@5 : {recall_hits / scored_cases:.3f} ({recall_hits}/{scored_cases})")
        print(f"MRR : {sum(reciprocal_ranks) / scored_cases:.3f}")
        print(f"Sélection exacte : {correct_selections / scored_cases:.3f} ({correct_selections}/{scored_cases})")
        print(f"Liste de courses exacte : {exact_shopping_lists / scored_cases:.3f} ({exact_shopping_lists}/{scored_cases})")

if __name__ == "__main__":
    main()
