"""Niveau 0 de Frigo Malin : appel direct à un LLM local via Ollama."""
from __future__ import annotations
import json
import os
from urllib.request import Request, urlopen
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:14b")

SYSTEM_PROMPT = """Tu es Frigo Malin, un coach cuisine prudent et pratique. L'utilisateur indique les ingrédients qu'il possède et le nombre de portions souhaité. Propose une recette simple et indique séparément les ingrédients disponibles et ceux à acheter. N'affirme jamais qu'un ingrédient est disponible s'il n'est pas dans la liste. Ne prétends pas consulter un catalogue. Si la demande est vague, pose une question. N'invente pas de quantités présentées comme certaines : donne des estimations culinaires raisonnables et indique qu'elles sont approximatives. Réponds uniquement en JSON valide avec les clés : recipe_name (texte ou null), summary (texte), servings (nombre ou null), available_used (liste de textes), missing (liste d'objets {name, quantity}), steps (liste de textes), shopping_list (liste de textes), clarification (texte ou null). Au niveau 0, tu n'as accès à aucun catalogue ni outil."""

def ask_model(ingredients: list[str], servings: int, request: str = "") -> dict:
    user_prompt = {
        "ingredients_available": ingredients,
        "servings": servings,
        "user_request": request or "Propose une recette réalisable.",
    }
    body = json.dumps({
        "model": OLLAMA_MODEL,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(user_prompt, ensure_ascii=False)},
        ],
    }, ensure_ascii=False).encode("utf-8")
    req = Request(OLLAMA_URL, data=body, headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=300) as response:
        payload = json.loads(response.read().decode("utf-8"))
    content = payload.get("message", {}).get("content", "")
    result = json.loads(content)
    result["_model"] = OLLAMA_MODEL
    result["_usage"] = {
        "prompt_tokens": payload.get("prompt_eval_count"),
        "completion_tokens": payload.get("eval_count"),
        "duration_ns": payload.get("total_duration"),
    }
    return result

def main() -> None:
    raw = input("Ingrédients disponibles (séparés par des virgules) : ")
    ingredients = [item.strip() for item in raw.split(",") if item.strip()]
    if not ingredients:
        print("Indique au moins un ingrédient.")
        return
    raw_servings = input("Nombre de portions [2] : ").strip()
    servings = int(raw_servings) if raw_servings else 2
    request = input("Envie ou contrainte (facultatif) : ").strip()
    try:
        result = ask_model(ingredients, servings, request)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"Erreur Ollama : {exc}")
        print("Vérifie qu'Ollama est lancé et que le modèle demandé est installé.")

if __name__ == "__main__":
    main()
