"""Niveau 2 : agent local avec outils JSON, boucle bornée et panier confirmé."""
from __future__ import annotations
import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen
from level1_rag import (
    ROOT, OLLAMA_BASE, CHAT_MODEL, EMBED_MODEL, load_recipes, recipe_document,
    recipe_vectors, embed, cosine, normalize_name, quantity_text,
)

MAX_TOOL_CALLS = 4
CART_PATH = ROOT / "data" / "shopping_cart.json"

TOOLS = [
    {"type":"function","function":{"name":"search_recipes","description":"Retrouve les recettes du catalogue qui correspondent à une demande et à un garde-manger.","parameters":{"type":"object","properties":{"query":{"type":"string"},"pantry":{"type":"array","items":{"type":"string"}}},"required":["query","pantry"]}}},
    {"type":"function","function":{"name":"get_recipe","description":"Lit une fiche recette du catalogue et adapte ses quantités au nombre de portions.","parameters":{"type":"object","properties":{"recipe_id":{"type":"string"},"servings":{"type":"integer","minimum":1}},"required":["recipe_id","servings"]}}},
    {"type":"function","function":{"name":"compare_pantry","description":"Compare une recette du catalogue au garde-manger et calcule précisément les ingrédients et quantités manquants.","parameters":{"type":"object","properties":{"recipe_id":{"type":"string"},"pantry":{"type":"array","items":{"type":"string"}},"servings":{"type":"integer","minimum":1}},"required":["recipe_id","pantry","servings"]}}},
    {"type":"function","function":{"name":"cart_add","description":"Ajoute les ingrédients manquants au panier local. L’application demandera confirmation avant l’écriture.","parameters":{"type":"object","properties":{"items":{"type":"array","items":{"type":"object","properties":{"name":{"type":"string"},"quantity":{"type":"string"}},"required":["name","quantity"]}}},"required":["items"]}}},
    {"type":"function","function":{"name":"cart_remove","description":"Retire un ou plusieurs ingrédients du panier local.","parameters":{"type":"object","properties":{"names":{"type":"array","items":{"type":"string"}}},"required":["names"]}}},
    {"type":"function","function":{"name":"cart_show","description":"Affiche le panier de courses local.","parameters":{"type":"object","properties":{}}}},
]

SYSTEM = """Tu es l'agent Frigo Malin. Tu as un maximum de quatre appels d'outils par demande. Pour recommander une recette, commence par search_recipes, puis utilise get_recipe et compare_pantry pour vérifier la fiche et les manquants. N'invente jamais de recette, quantité ou source : le catalogue et les outils font foi. Utilise cart_add uniquement si la personne demande explicitement d'ajouter les achats au panier. L'outil demandera lui-même une confirmation avant l'écriture. Réponds en français, indique la recette, les portions, les ingrédients disponibles et manquants, les étapes, la source, et résume les actions tentées."""

def post_json(endpoint: str, body: dict, timeout: int = 300) -> dict:
    req = Request(f"{OLLAMA_BASE}{endpoint}", data=json.dumps(body,ensure_ascii=False).encode("utf-8"), headers={"Content-Type":"application/json"}, method="POST")
    with urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def load_cart() -> list[dict]:
    if not CART_PATH.exists(): return []
    try: return json.loads(CART_PATH.read_text(encoding="utf-8")).get("items", [])
    except (OSError,json.JSONDecodeError): return []

def save_cart(items: list[dict]) -> None:
    CART_PATH.write_text(json.dumps({"items":items},ensure_ascii=False,indent=2),encoding="utf-8")

def scaled_recipe(recipe_id: str, servings: int) -> dict:
    if servings < 1: raise ValueError("Le nombre de portions doit être positif.")
    recipe=next((r for r in load_recipes() if r["id"]==recipe_id),None)
    if recipe is None: raise ValueError(f"Recette inconnue : {recipe_id}")
    ratio=servings/recipe["servings"]
    ingredients=[{"name":i["name"],"quantity":quantity_text(i["quantity"]*ratio,i["unit"]),"available":None} for i in recipe["ingredients"]]
    return {"id":recipe["id"],"name":recipe["name"],"servings":servings,"ingredients":ingredients,"steps":recipe["steps"]}

def search_recipes(query: str, pantry: list[str]) -> dict:
    recipes=load_recipes(); docs=[recipe_document(r) for r in recipes]; vectors=recipe_vectors(recipes)
    text=f"Demande : {query}. Ingrédients disponibles : {', '.join(pantry)}"
    qvec=embed([text])[0]
    ranked=sorted(((cosine(qvec,v),i) for i,v in enumerate(vectors)),reverse=True)[:5]
    return {"candidates":[{"id":recipes[i]["id"],"name":recipes[i]["name"],"score":round(score,4)} for score,i in ranked]}

def compare_pantry(recipe_id: str, pantry: list[str], servings: int) -> dict:
    recipe=scaled_recipe(recipe_id,servings); known={normalize_name(x) for x in pantry}; missing=[]; available=[]
    for item in recipe["ingredients"]:
        item["available"]=normalize_name(item["name"]) in known
        if item["available"]: available.append(item["name"])
        else: missing.append({"name":item["name"],"quantity":item["quantity"]})
    return {"recipe_id":recipe_id,"recipe_name":recipe["name"],"servings":servings,"ingredients":recipe["ingredients"],"available_used":available,"missing":missing,"shopping_list":missing,"steps":recipe["steps"],"source":{"id":recipe_id,"name":recipe["name"]}}

def execute_tool(name: str, args: dict, confirm_actions: bool, confirm_fn=input) -> dict:
    if name=="search_recipes": return search_recipes(args["query"],args["pantry"])
    if name=="get_recipe": return scaled_recipe(args["recipe_id"],int(args["servings"]))
    if name=="compare_pantry": return compare_pantry(args["recipe_id"],args["pantry"],int(args["servings"]))
    if name=="cart_show": return {"items":load_cart()}
    if name=="cart_remove":
        names={normalize_name(x) for x in args["names"]}; current=load_cart(); kept=[x for x in current if normalize_name(x["name"]) not in names]
        save_cart(kept); return {"removed":len(current)-len(kept),"items":kept}
    if name=="cart_add":
        items=args.get("items",[])
        if not items: return {"added":0,"items":load_cart()}
        print("\nL’agent souhaite ajouter au panier :")
        for item in items: print(f"- {item['name']} — {item['quantity']}")
        confirmed=confirm_actions and confirm_fn("Confirmer l’ajout au panier ? (o/N) ").strip().casefold() in {"o","oui","y","yes"}
        if not confirmed: return {"added":0,"cancelled":True,"message":"Ajout non confirmé; panier inchangé.","items":load_cart()}
        current=load_cart()
        for item in items:
            key=normalize_name(item["name"]); found=next((x for x in current if normalize_name(x["name"])==key),None)
            if found: found["quantity"]=item["quantity"]
            else: current.append({"name":item["name"],"quantity":item["quantity"]})
        save_cart(current); return {"added":len(items),"items":current}
    return {"error":f"Outil inconnu : {name}"}

def parse_args(value):
    if isinstance(value,dict): return value
    if isinstance(value,str): return json.loads(value)
    return {}

def run_agent(pantry: list[str], servings: int, request: str, confirm_actions: bool=True) -> dict:
    """Agent à boucle bornée : Qwen choisit parmi des IDs réels, Python vérifie tout résultat."""
    started=time.perf_counter(); trace=[]; total_prompt=0; total_completion=0

    def call_tool(name: str, args: dict) -> dict:
        nonlocal trace
        tool_started=time.perf_counter()
        result=execute_tool(name,args,confirm_actions)
        trace.append({"step":len(trace)+1,"tool":name,"arguments":args,"result":result,
                      "duration_seconds":round(time.perf_counter()-tool_started,3)})
        return result

    # La recherche et la comparaison sont des outils déterministes. L'ancien
    # dialogue multi-tours laissait Qwen inventer recipe_123 et consommer ses
    # quatre appels avant d'avoir comparé le garde-manger.
    candidates=call_tool("search_recipes",{"query":request,"pantry":pantry}).get("candidates",[])
    if not candidates:
        return {"answer_text":"Je n’ai pas trouvé de recette dans le catalogue.","recipe_id":None,
                "recipe_name":None,"available_used":[],"missing":[],"shopping_list":[],"steps":[],
                "sources":[],"tool_trace":trace,"tool_calls":len(trace),"loop_limit":MAX_TOOL_CALLS,
                "_models":{"generation":CHAT_MODEL,"embedding":EMBED_MODEL},"_usage":{"prompt_tokens":0,"completion_tokens":0,"total_tokens":0},
                "latency_seconds":round(time.perf_counter()-started,3)}

    # Donner au modèle uniquement les IDs renvoyés par la recherche. Sa sortie
    # est validée contre cette liste; toute valeur inventée retombe sur le top 1.
    choices=[{"id":c["id"],"name":c["name"]} for c in candidates]
    selection_prompt=("Choisis la recette la plus adaptée à la demande parmi ces candidates. "
        "Réponds uniquement avec son identifiant exact, sans texte. Si aucune préférence ne se dégage, choisis la première.\n"
        f"Demande: {request}\nIngrédients disponibles: {', '.join(pantry)}\nCandidates: {json.dumps(choices,ensure_ascii=False)}")
    payload=post_json("/api/chat",{"model":CHAT_MODEL,"stream":False,
        "messages":[{"role":"system","content":"Tu sélectionnes une recette uniquement parmi les choix fournis."},
                    {"role":"user","content":selection_prompt}],"options":{"temperature":0}})
    total_prompt+=payload.get("prompt_eval_count") or 0; total_completion+=payload.get("eval_count") or 0
    proposed=(payload.get("message",{}).get("content") or "").strip().strip('`" .\n')
    candidate_ids={c["id"] for c in candidates}
    selected_id=proposed if proposed in candidate_ids else candidates[0]["id"]
    if selected_id!=proposed:
        trace.append({"step":len(trace)+1,"event":"selection_guardrail","proposed":proposed,
                      "used":selected_id,"reason":"ID absent des résultats de recherche"})

    details=call_tool("get_recipe",{"recipe_id":selected_id,"servings":servings})
    verified=call_tool("compare_pantry",{"recipe_id":selected_id,"pantry":pantry,"servings":servings})
    request_folded=request.casefold()
    wants_cart=("panier" in request_folded and any(word in request_folded for word in
        ("ajoute", "ajouter", "mets", "mettre", "ajout", "dans le panier")))
    if wants_cart and verified["missing"]:
        cart_result=call_tool("cart_add",{"items":verified["missing"]})
        cart_status=("Ajout effectué dans le panier." if cart_result.get("added") else
                     "Ajout au panier non confirmé; le panier n’a pas été modifié.")
    elif wants_cart:
        cart_status="Rien à ajouter au panier : aucun ingrédient ne manque."
    else:
        cart_status=""
    # Ne jamais reprendre les affirmations libres du modèle pour les quantités,
    # les ingrédients ou la recette: ces champs viennent des outils vérifiés.
    missing_text=("Aucun ingrédient manquant." if not verified["missing"] else
        "\n".join(f"- {x['name']} : {x['quantity']}" for x in verified["missing"]))
    available_text=", ".join(verified["available_used"]) or "aucun"
    steps_text="\n".join(f"{i}. {step}" for i,step in enumerate(verified["steps"],1))
    final_text=(f"## {verified['recipe_name']} — {servings} portion(s)\n\n"
        f"Ingrédients disponibles utilisés : {available_text}.\n\n"
        f"À acheter :\n{missing_text}\n\nÉtapes :\n{steps_text}\n\n"
        f"Source : catalogue local ({verified['source']['id']}).")
    if cart_status:
        final_text+=f"\n\n{cart_status}"
    return {"answer_text":final_text,"recipe_id":verified["recipe_id"],"recipe_name":verified["recipe_name"],
        "servings":servings,"available_used":verified["available_used"],"missing":verified["missing"],
        "shopping_list":verified["shopping_list"],"steps":verified["steps"],"sources":[verified["source"]],
        "tool_trace":trace,"tool_calls":sum("tool" in x for x in trace),"loop_limit":MAX_TOOL_CALLS,
        "_models":{"generation":CHAT_MODEL,"embedding":EMBED_MODEL},
        "_usage":{"prompt_tokens":total_prompt,"completion_tokens":total_completion,"total_tokens":total_prompt+total_completion},
        "latency_seconds":round(time.perf_counter()-started,3)}

def main() -> None:
    pantry=[x.strip() for x in input("Ingrédients disponibles (séparés par des virgules) : ").split(",") if x.strip()]
    if not pantry: print("Indique au moins un ingrédient."); return
    raw=input("Nombre de portions [2] : ").strip(); servings=int(raw) if raw else 2
    request=input("Que souhaites-tu cuisiner ? (ex. une recette rapide, ajoute les achats au panier) : ").strip()
    try:
        result=run_agent(pantry,servings,request,confirm_actions=True)
        print("\nRéponse de l’agent :\n"+result["answer_text"])
        print("\nDonnées vérifiées par les outils :")
        print(json.dumps({k:result[k] for k in ["recipe_id","recipe_name","servings","available_used","missing","shopping_list","sources","tool_trace"]},ensure_ascii=False,indent=2))
        out=ROOT/"results"/"agent_traces.jsonl"; out.parent.mkdir(exist_ok=True)
        with out.open("a",encoding="utf-8") as f: f.write(json.dumps(result,ensure_ascii=False)+"\n")
        print(f"Trace ajoutée à {out}")
    except Exception as exc: print(f"Erreur agent : {exc}")

if __name__=="__main__": main()
