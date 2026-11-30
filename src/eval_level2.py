"""Évaluation du niveau 2; --pass3 exécute 10 tâches trois fois."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from level2_agent import run_agent
ROOT=Path(__file__).resolve().parents[1]
TESTS=ROOT/"data"/"tests.jsonl"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,default=10,help="nombre de cas à lancer (défaut : 10)")
    parser.add_argument("--full",action="store_true",help="lancer les 200 cas")
    parser.add_argument("--pass3",action="store_true",help="répéter 10 cas trois fois")
    args=parser.parse_args()
    cases=[json.loads(x) for x in TESTS.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    cases=cases[:10] if args.pass3 else (cases if args.full else cases[:max(1,args.limit)])
    repetitions=3 if args.pass3 else 1
    outdir=ROOT/"results"; outdir.mkdir(exist_ok=True)
    outfile=outdir/("level2_multi_pass3.jsonl" if args.pass3 else ("level2_agent_multi.jsonl" if args.full else f"level2_agent_multi_limit{len(cases)}.jsonl"))
    successes=[]; retrieval_scores=[]
    with outfile.open("w",encoding="utf-8") as out:
        for case in cases:
            valid=set(case.get("expected_recipe_ids",[])) or ({case["expected_recipe_id"]} if case.get("expected_recipe_id") else set())
            exp_missing=sorted((i["name"],i["quantity"]) for i in case.get("expected_missing",[]))
            for attempt in range(1,repetitions+1):
                error=None; answer=None
                try: answer=run_agent(case["pantry"],case.get("servings",2),case.get("request",""),confirm_actions=False)
                except Exception as exc: error=str(exc)
                search_candidates=[candidate for step in (answer or {}).get("tool_trace",[])
                                   if step.get("tool")=="search_recipes"
                                   for candidate in step.get("result",{}).get("candidates",[])]
                top3_ids=[candidate.get("id") for candidate in search_candidates[:3]]
                retrieval_hit_at_3=(bool(valid.intersection(top3_ids)) if valid else None)
                recommendations=(answer or {}).get("recommendations",[])
                def missing_key(recipe):
                    return sorted((i["name"],i["quantity"]) for i in recipe.get("missing",[]))
                expected_options=[recipe for recipe in recommendations if recipe.get("recipe_id") in valid]
                matching_options=[recipe for recipe in recommendations if missing_key(recipe)==exp_missing]
                exact_expected_options=[recipe for recipe in expected_options if missing_key(recipe)==exp_missing]
                expected_in_options=bool(expected_options)
                if exact_expected_options:
                    # La recette de référence est affichée et sa liste d'achats est exacte.
                    acceptable_option=True
                    shopping_ok=True
                    checked_recipe=exact_expected_options[0]
                elif case.get("allow_alternative_recipes") and matching_options:
                    # Une alternative est acceptable si elle est proposée et satisfait les contraintes d'achats.
                    acceptable_option=True
                    shopping_ok=True
                    checked_recipe=matching_options[0]
                else:
                    acceptable_option=bool(not valid and recommendations)
                    shopping_ok=bool(acceptable_option and matching_options)
                    checked_recipe=next((recipe for recipe in recommendations if missing_key(recipe)==exp_missing),
                                        recommendations[0] if recommendations else {})
                success=acceptable_option and shopping_ok and error is None
                successes.append((case["id"],attempt,success))
                if retrieval_hit_at_3 is not None:
                    retrieval_scores.append(retrieval_hit_at_3)
                row={"id":case["id"],"attempt":attempt,"category":case["category"],"expected_recipe_ids":sorted(valid),"allow_alternative_recipes":case.get("allow_alternative_recipes",False),"retrieved_top3_ids":top3_ids,"retrieval_hit_at_3":retrieval_hit_at_3,"recommended_recipe_ids":[recipe.get("recipe_id") for recipe in recommendations],"expected_in_options":expected_in_options,"acceptable_option_present":acceptable_option,"expected_missing":case.get("expected_missing",[]),"missing":checked_recipe.get("missing",[]),"shopping_exact":shopping_ok,"success":success,"answer":answer,"error":error}
                out.write(json.dumps(row,ensure_ascii=False)+"\n")
                recall_label=("n/a" if retrieval_hit_at_3 is None else ("oui" if retrieval_hit_at_3 else "non"))
                option_label="oui" if expected_in_options else ("alternative" if acceptable_option else "non")
                print(f"{case['id']} essai {attempt}/{repetitions}: {'OK' if success else 'ÉCHEC'}; référence dans top 3={recall_label}; option acceptable={option_label}; outils={(answer or {}).get('tool_calls',0)}; {((answer or {}).get('latency_seconds',0)):.1f}s")
    total=len(successes); print(f"Résultats : {outfile}"); print(f"Succès tâche : {sum(x[2] for x in successes)}/{total} ({sum(x[2] for x in successes)/total:.1%})")
    if retrieval_scores:
        hits=sum(retrieval_scores); count=len(retrieval_scores)
        print(f"Recall@3 : {hits}/{count} ({hits/count:.1%})")
    if args.pass3:
        groups={case['id']:[x[2] for x in successes if x[0]==case['id']] for case in cases}
        pass3=sum(bool(attempts) and all(attempts) for attempts in groups.values())
        print(f"pass^3 : {pass3}/{len(groups)} tâches réussies aux trois essais")

if __name__=="__main__": main()
