"""Niveau 2 : assistant local qui propose trois recettes vérifiées et un panier confirmé."""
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
USER_DATA_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home() / ".local" / "share")))
CART_PATH = USER_DATA_DIR / "FrigoMalin" / "shopping_cart.json"

TOOLS = [
    {"type":"function","function":{"name":"search_recipes","description":"Retrouve les recettes du catalogue qui correspondent à une demande et à un garde-manger.","parameters":{"type":"object","properties":{"query":{"type":"string"},"pantry":{"type":"array","items":{"type":"string"}}},"required":["query","pantry"]}}},
    {"type":"function","function":{"name":"get_recipe","description":"Lit une fiche recette du catalogue et adapte ses quantités au nombre de portions.","parameters":{"type":"object","properties":{"recipe_id":{"type":"string"},"servings":{"type":"integer","minimum":1}},"required":["recipe_id","servings"]}}},
    {"type":"function","function":{"name":"compare_pantry","description":"Compare une recette du catalogue au garde-manger et calcule précisément les ingrédients et quantités manquants.","parameters":{"type":"object","properties":{"recipe_id":{"type":"string"},"pantry":{"type":"array","items":{"type":"string"}},"servings":{"type":"integer","minimum":1}},"required":["recipe_id","pantry","servings"]}}},
    {"type":"function","function":{"name":"cart_add","description":"Ajoute les ingrédients manquants au panier local. L’application demandera confirmation avant l’écriture.","parameters":{"type":"object","properties":{"items":{"type":"array","items":{"type":"object","properties":{"name":{"type":"string"},"quantity":{"type":"string"}},"required":["name","quantity"]}}},"required":["items"]}}},
    {"type":"function","function":{"name":"cart_remove","description":"Retire un ou plusieurs ingrédients du panier local.","parameters":{"type":"object","properties":{"names":{"type":"array","items":{"type":"string"}}},"required":["names"]}}},
    {"type":"function","function":{"name":"cart_show","description":"Affiche le panier de courses local.","parameters":{"type":"object","properties":{}}}},
]

SYSTEM = """Tu es l'assistant Frigo Malin. Pour une recommandation, recherche les recettes puis compare les trois meilleures au garde-manger. Présente les options sans choisir à la place de la personne. N'invente jamais de recette, quantité ou source : le catalogue et les outils font foi. Pour ajouter des achats au panier, attends que la personne ait choisi une recette et demande confirmation avant toute écriture."""

def post_json(endpoint: str, body: dict, timeout: int = 300) -> dict:
    req = Request(f"{OLLAMA_BASE}{endpoint}", data=json.dumps(body,ensure_ascii=False).encode("utf-8"), headers={"Content-Type":"application/json"}, method="POST")
    with urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def load_cart() -> list[dict]:
    if not CART_PATH.exists(): return []
    try: return json.loads(CART_PATH.read_text(encoding="utf-8")).get("items", [])
    except (OSError,json.JSONDecodeError): return []

def save_cart(items: list[dict]) -> None:
    CART_PATH.parent.mkdir(parents=True, exist_ok=True)
    CART_PATH.write_text(json.dumps({"items":items},ensure_ascii=False,indent=2),encoding="utf-8")

def add_to_cart(items: list[dict]) -> dict:
    """Ajoute ou met à jour les ingrédients après confirmation de l’interface."""
    current=load_cart()
    for item in items:
        key=normalize_name(item["name"])
        found=next((x for x in current if normalize_name(x["name"])==key),None)
        if found: found["quantity"]=item["quantity"]
        else: current.append({"name":item["name"],"quantity":item["quantity"]})
    save_cart(current)
    return {"added":len(items),"items":current}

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
        return add_to_cart(items)
    return {"error":f"Outil inconnu : {name}"}

def parse_args(value):
    if isinstance(value,dict): return value
    if isinstance(value,str): return json.loads(value)
    return {}

def run_agent(pantry: list[str], servings: int, request: str, confirm_actions: bool=True) -> dict:
    """Retourne trois options du catalogue et vérifie leurs manquants avec les outils."""
    if servings < 1:
        raise ValueError("Le nombre de portions doit être positif.")
    started=time.perf_counter(); trace=[]; total_prompt=0; total_completion=0

    def call_tool(name: str, args: dict) -> dict:
        tool_started=time.perf_counter()
        result=execute_tool(name,args,confirm_actions)
        trace.append({"step":len(trace)+1,"tool":name,"arguments":args,"result":result,
                      "duration_seconds":round(time.perf_counter()-tool_started,3)})
        return result

    candidates=call_tool("search_recipes",{"query":request,"pantry":pantry}).get("candidates",[])[:3]
    recommendations=[]
    for candidate in candidates:
        verified=call_tool("compare_pantry",{"recipe_id":candidate["id"],"pantry":pantry,"servings":servings})
        verified["score"]=candidate.get("score")
        recommendations.append(verified)

    # Qwen rédige uniquement de courtes raisons de choix; les informations
    # factuelles des cartes proviennent exclusivement du catalogue et des outils.
    if recommendations:
        context=[{"id":r["recipe_id"],"name":r["recipe_name"],
                  "ingredients":[item["name"] for item in r["ingredients"]]} for r in recommendations]
        prompt=("Pour chaque recette fournie, rédige une seule phrase courte expliquant pourquoi elle pourrait plaire "
            "selon la demande. N'ajoute aucun fait absent des données (notamment durée ou difficulté). "
            "Réponds uniquement en JSON, avec une clé descriptions contenant une liste d'objets id et text.\n"
            f"Demande: {request}\nRecettes: {json.dumps(context,ensure_ascii=False)}")
        try:
            payload=post_json("/api/chat",{"model":CHAT_MODEL,"stream":False,"format":"json",
                "messages":[{"role":"system","content":"Tu rédiges des phrases d'accompagnement à partir des seules données fournies."},
                            {"role":"user","content":prompt}],"options":{"temperature":0}})
            total_prompt+=payload.get("prompt_eval_count") or 0
            total_completion+=payload.get("eval_count") or 0
            generated=json.loads(payload.get("message",{}).get("content", "{}"))
            descriptions={item.get("id"):item.get("text", "") for item in generated.get("descriptions", [])
                          if item.get("id") in {r["recipe_id"] for r in recommendations}}
            for recipe in recommendations:
                recipe["description"]=descriptions.get(recipe["recipe_id"], "Une recette du catalogue qui correspond à ta demande.")
        except Exception:
            for recipe in recommendations:
                recipe["description"]="Une recette du catalogue qui correspond à ta demande."

    cards=[]
    for index,recipe in enumerate(recommendations,1):
        missing_text=("aucun" if not recipe["missing"] else ", ".join(
            f"{item['name']} ({item['quantity']})" for item in recipe["missing"]))
        available_text=", ".join(recipe["available_used"]) or "aucun"
        cards.append(f"### {index}. {recipe['recipe_name']} — {servings} portion(s)\n"
            f"{recipe['description']}\n"
            f"Ingrédients disponibles utilisés : {available_text}.\n"
            f"À acheter : {missing_text}.\n"
            f"Étapes : {' '.join(recipe['steps'])}\n"
            f"Source : catalogue local ({recipe['recipe_id']}).")
    final_text=("Voici les recettes les plus proches de ta demande. Choisis celle qui te tente :\n\n"
        + "\n\n".join(cards) if cards else "Je n’ai pas trouvé de recette dans le catalogue.")
    wants_cart=("panier" in request.casefold() and any(word in request.casefold() for
        word in ("ajoute", "ajouter", "mets", "mettre", "ajout", "dans le panier")))
    if wants_cart and recommendations:
        final_text+="\n\nChoisis d’abord une recette pour que je sache quels ingrédients ajouter au panier."
    return {"answer_text":final_text,"recipe_id":None,"recipe_name":None,"servings":servings,
        "available_used":[],"missing":[],"shopping_list":[],"steps":[],"sources":[],
        "recommendations":recommendations,"tool_trace":trace,"tool_calls":sum("tool" in x for x in trace),
        "loop_limit":MAX_TOOL_CALLS,"_models":{"generation":CHAT_MODEL,"embedding":EMBED_MODEL},
        "_usage":{"prompt_tokens":total_prompt,"completion_tokens":total_completion,
                   "total_tokens":total_prompt+total_completion},
        "latency_seconds":round(time.perf_counter()-started,3)}

def main() -> None:
    pantry=[x.strip() for x in input("Ingrédients disponibles (séparés par des virgules) : ").split(",") if x.strip()]
    if not pantry: print("Indique au moins un ingrédient."); return
    raw=input("Nombre de portions [2] : ").strip(); servings=int(raw) if raw else 2
    request=input("Que souhaites-tu cuisiner ? (ex. une recette rapide, ajoute les achats au panier) : ").strip()
    try:
        result=run_agent(pantry,servings,request,confirm_actions=True)
        print("\nRéponse de l’agent :\n"+result["answer_text"])
        if result["recommendations"]:
            raw_choice=input("Ton choix (1-3, ou Entrée pour terminer) : ").strip()
            if raw_choice in {str(i) for i in range(1,len(result["recommendations"])+1)}:
                chosen=result["recommendations"][int(raw_choice)-1]
                result["chosen_recipe_id"]=chosen["recipe_id"]
                print(f"\nTu as choisi : {chosen['recipe_name']}.")
                wants_cart=("panier" in request.casefold() and any(word in request.casefold() for
                    word in ("ajoute", "ajouter", "mets", "mettre", "ajout", "dans le panier")))
                if wants_cart and chosen["missing"]:
                    tool_started=time.perf_counter()
                    cart_result=execute_tool("cart_add",{"items":chosen["missing"]},confirm_actions=True)
                    result["tool_trace"].append({"step":len(result["tool_trace"])+1,"tool":"cart_add",
                        "arguments":{"items":chosen["missing"]},"result":cart_result,
                        "duration_seconds":round(time.perf_counter()-tool_started,3)})
                    result["tool_calls"]+=1
                elif wants_cart:
                    print("Aucun ingrédient manquant pour cette recette.")
        print("\nDonnées vérifiées par les outils :")
        print(json.dumps({k:result[k] for k in ["recommendations","chosen_recipe_id","tool_trace"] if k in result},ensure_ascii=False,indent=2))
        out=ROOT/"results"/"agent_traces.jsonl"; out.parent.mkdir(exist_ok=True)
        with out.open("a",encoding="utf-8") as f: f.write(json.dumps(result,ensure_ascii=False)+"\n")
        print(f"Trace ajoutée à {out}")
    except Exception as exc: print(f"Erreur agent : {exc}")

if __name__=="__main__": main()
