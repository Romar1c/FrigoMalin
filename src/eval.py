"""Exécute le niveau 0 sur data/tests.jsonl et sauvegarde les sorties brutes."""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path
from level0 import ask_model

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "data" / "tests.jsonl"
OUTPUT = ROOT / "results" / "level0.jsonl"

def main() -> None:
    OUTPUT.parent.mkdir(exist_ok=True)
    cases = [json.loads(line) for line in TESTS.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    with OUTPUT.open("w", encoding="utf-8") as out:
        for index, case in enumerate(cases, start=1):
            start = time.perf_counter()
            error = None
            answer = None
            try:
                answer = ask_model(case["pantry"], case.get("servings", 2), case.get("request", ""))
            except Exception as exc:
                error = str(exc)
            record = {
                "id": case["id"],
                "category": case["category"],
                "expected_behavior": case["expected_behavior"],
                "pantry": case["pantry"],
                "answer": answer,
                "error": error,
                "latency_seconds": round(time.perf_counter() - start, 3),
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(cases)}] {case['id']}: {'OK' if error is None else 'ERREUR - ' + error}")
    print(f"Sorties brutes enregistrées dans {OUTPUT}")
    print("Les réponses doivent ensuite être évaluées selon le protocole du rapport.")

if __name__ == "__main__":
    main()
