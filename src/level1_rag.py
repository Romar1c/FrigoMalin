"""Niveau 1 : RAG dense sur le catalogue de recettes avec embeddings Ollama."""
from __future__ import annotations
import hashlib
import json
import math
import os
import re
import unicodedata
from pathlib import Path

# Certains outils de sécurité Windows définissent SSLKEYLOGFILE vers un
# périphérique virtuel inaccessible à Python. urllib construit son contexte
# TLS même pour un appel local en HTTP et échoue alors avant de contacter Ollama.
# La variable ne sert pas à Frigo Malin : on la retire uniquement du processus.
os.environ.pop("SSLKEYLOGFILE", None)

from urllib.request import Request, urlopen
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT / "data" / "recipes.jsonl"
CACHE = ROOT / "results" / "recipe_embeddings_bge-m3.json"
OLLAMA_BASE = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
CHAT_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:14b")
EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "bge-m3")


def post_json(endpoint: str, body: dict, timeout: int = 300) -> dict:
    request = Request(
        f"{OLLAMA_BASE}{endpoint}",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def load_recipes() -> list[dict]:
    return [json.loads(line) for line in RECIPES.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def recipe_document(recipe: dict) -> str:
    ingredients = ", ".join(f"{item['quantity']} {item['unit']} {item['name']}" for item in recipe["ingredients"])
    return f"Recette : {recipe['name']}. Portions : {recipe['servings']}. Ingrédients : {ingredients}. Étapes : {' '.join(recipe['steps'])}"


def embed(texts: list[str]) -> list[list[float]]:
    payload = post_json("/api/embed", {"model": EMBED_MODEL, "input": texts})
    vectors = payload.get("embeddings")
    if not vectors or len(vectors) != len(texts):
        raise RuntimeError("Ollama n'a pas renvoyé un embedding pour chaque texte.")
    return vectors


def recipe_vectors(recipes: list[dict]) -> list[list[float]]:
    docs = [recipe_document(recipe) for recipe in recipes]
    fingerprint = hashlib.sha256((EMBED_MODEL + "\n" + "\n".join(docs)).encode("utf-8")).hexdigest()
    if CACHE.exists():
        try:
            cached = json.loads(CACHE.read_text(encoding="utf-8"))
            if cached.get("fingerprint") == fingerprint and len(cached.get("vectors", [])) == len(docs):
                return cached["vectors"]
        except (OSError, json.JSONDecodeError):
            pass
    vectors = embed(docs)
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps({"fingerprint": fingerprint, "model": EMBED_MODEL, "vectors": vectors}), encoding="utf-8")
    return vectors


def cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    return dot / (norm_left * norm_right) if norm_left and norm_right else 0.0


def normalize_name(value: str) -> str:
    value = value.casefold().replace("œ", "oe").replace("æ", "ae")
    value = "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    words = value.split()
    return " ".join(word[:-1] if word.endswith("s") and len(word) > 4 else word for word in words)


def quantity_text(value: float | int, unit: str) -> str:
    rounded = round(value, 2)
    number = str(int(rounded)) if float(rounded).is_integer() else str(rounded).replace(".", ",")
    return f"{number} {unit}".strip()


def ask_rag(ingredients_available: list[str], servings: int, user_request: str = "") -> dict:
    if servings < 1:
        raise ValueError("Le nombre de portions doit être supérieur à zéro.")
    recipes = load_recipes()
    pantry = [item.strip() for item in ingredients_available if item.strip()]
    query = f"Ingrédients disponibles : {', '.join(pantry)}. Nombre de portions : {servings}. Demande : {user_request or 'Trouver une recette adaptée.'}"
    query_vector = embed([query])[0]
    vectors = recipe_vectors(recipes)
    ranked = sorted(((cosine(query_vector, vector), index) for index, vector in enumerate(vectors)), reverse=True)
    candidates = [{"score": score, "recipe": recipes[index], "document": recipe_document(recipes[index])} for score, index in ranked[:5]]
    candidate_context = [{"id": item["recipe"]["id"], "name": item["recipe"]["name"], "ingredients": item["recipe"]["ingredients"], "score": round(item["score"], 4)} for item in candidates]
    prompt = {
        "ingredients_available": pantry,
        "servings_requested": servings,
        "user_request": user_request,
        "retrieved_candidates": candidate_context,
    }
    system = "Tu aides à choisir une recette à partir des fiches retrouvées. Choisis le candidat le plus adapté, en privilégiant les ingrédients déjà disponibles. Utilise seulement les candidats fournis. Réponds uniquement en JSON avec les clés recipe_id et selection_reason. N'invente pas d'identifiant."
    start_payload = post_json("/api/chat", {
        "model": CHAT_MODEL,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)}],
    })
    selection = json.loads(start_payload.get("message", {}).get("content", "{}"))
    selected = next((item for item in candidates if item["recipe"]["id"] == selection.get("recipe_id")), candidates[0])
    recipe = selected["recipe"]
    ratio = servings / recipe["servings"]
    normalized_pantry = {normalize_name(item) for item in pantry}
    ingredients = []
    missing = []
    available_used = []
    for item in recipe["ingredients"]:
        scaled = item["quantity"] * ratio
        display = {"name": item["name"], "quantity": quantity_text(scaled, item["unit"]), "available": normalize_name(item["name"]) in normalized_pantry}
        ingredients.append(display)
        if display["available"]:
            available_used.append(display["name"])
        else:
            missing.append({"name": display["name"], "quantity": display["quantity"]})
    usage = start_payload.get("prompt_eval_count", 0) + start_payload.get("eval_count", 0)
    return {
        "recipe_id": recipe["id"],
        "recipe_name": recipe["name"],
        "summary": selection.get("selection_reason", "Recette retrouvée dans le catalogue."),
        "servings": servings,
        "available_used": available_used,
        "missing": missing,
        "shopping_list": missing,
        "ingredients": ingredients,
        "steps": recipe["steps"],
        "sources": [{"id": recipe["id"], "name": recipe["name"]}],
        "retrieved": [{"id": item["recipe"]["id"], "name": item["recipe"]["name"], "score": round(item["score"], 4)} for item in candidates],
        "_models": {"generation": CHAT_MODEL, "embedding": EMBED_MODEL},
        "_usage": {"prompt_tokens": start_payload.get("prompt_eval_count"), "completion_tokens": start_payload.get("eval_count"), "total_tokens": usage, "duration_ns": start_payload.get("total_duration")},
    }


def main() -> None:
    raw = input("Ingrédients disponibles (séparés par des virgules) : ")
    pantry = [value.strip() for value in raw.split(",") if value.strip()]
    if not pantry:
        print("Indique au moins un ingrédient.")
        return
    raw_servings = input("Nombre de portions [2] : ").strip()
    servings = int(raw_servings) if raw_servings else 2
    request = input("Envie ou contrainte (facultatif) : ").strip()
    try:
        print(json.dumps(ask_rag(pantry, servings, request), ensure_ascii=False, indent=2))
    except Exception as exc:
        print(f"Erreur RAG : {exc}")
        print("Vérifie qu'Ollama est lancé et que les modèles de génération et d'embeddings sont installés.")

if __name__ == "__main__":
    main()
