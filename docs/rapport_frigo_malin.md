# Frigo Malin

## Assistant local de recettes avec LLM, RAG et agent outillé

**Rapport de projet - Parcours texte**  
Romaric Barbaud · Mineure IA générative 

> **Résultat final disponible.** Le test du parcours à trois recettes est terminé : 200 cas sur 200 réussis. Les incidents issus des versions précédentes restent distingués des résultats de cette évaluation.

## 0. Lien du repos GitHub

https://github.com/Romar1c/FrigoMalin

## 1. Sujet et architecture

Frigo Malin aide à choisir une recette à partir des ingrédients disponibles. L’utilisateur indique son garde-manger, le nombre de portions et, éventuellement, une préférence. L’application propose des recettes du catalogue, calcule les ingrédients manquants et permet de les ajouter à un panier modifiable. Le prototype fonctionne localement avec Ollama et une interface Streamlit.

Le projet compare trois niveaux successifs :

| Niveau | Fonctionnement |
|---|---|
| 0 - LLM seul | Qwen 2.5 14B répond directement, sans catalogue ni outils. Référence expérimentale à compléter. |
| 1 - RAG | BGE-M3 recherche les recettes proches ; Qwen rédige la réponse à partir des fiches retrouvées. Les quantités et les manquants sont recalculés depuis le catalogue. |
| 2 - Agent | Des outils recherchent les recettes, lisent les fiches, comparent les ingrédients et gèrent le panier. L’interface présente trois options ; l’utilisateur choisit avant l’ajout. |
| 3 - Extension | Non implémentée. Elle devra répondre à une limite mesurée du niveau 2 et être évaluée sur le même protocole. |

Le code de recherche, de comparaison et de panier est local. L’ajout au panier est une action explicite de l’utilisateur. Le fichier du panier est conservé dans les données locales du compte Windows.

## 2. Corpus et protocole

Le corpus contient **100 recettes** avec portions, ingrédients, quantités et étapes. Le jeu `data/tests.jsonl` contient **200 cas synthétiques** : 100 recommandations à partir d’un garde-manger et 100 demandes de recette précise avec liste d’achats. Les niveaux RAG et agent ont été exécutés sur ces cas. Les traces JSONL conservent les réponses, les recettes retrouvées, les listes d’achats, les latences et, pour l’agent, les outils appelés.

Les mesures rapportées sont Recall@5 pour la recherche RAG, MRR pour le rang de la recette attendue, Recall@3 pour les options de l’agent, réussite de tâche pour la sélection et les achats, ainsi que tokens et latence quand ces champs existent. Les modèles utilisés sont Qwen 2.5 14B et BGE-M3 via Ollama.

### Résultats déjà disponibles

| Système et protocole | Cas | Résultat | Coût et latence |
|---|---:|---|---|
| Niveau 0 - LLM seul | - | Pas de lot comparable consolidé | À mesurer |
| Niveau 1 - RAG | 200 | Recall@5 : 200/200 ; MRR : 1,00 ; recette attendue sélectionnée : 200/200 | 1 003 tokens moyens ; médiane 83,7 s. Un cas extrême (t196 : 5 608,9 s) gonfle la moyenne. |
| Niveau 2 - Agent, ancien protocole à une réponse | 200 | Réussite : 199/200 (99,5 %) ; Recall@3 : 200/200 | 271 tokens moyens ; médiane 16,5 s. |
| Niveau 2 - Interface à trois propositions | **200/200** | **200/200 réussites ; Recall@3 : 200/200 ; achats exacts : 200/200** | 380 tokens moyens ; médiane 44,4 s. |
| Niveau 3 - Extension | - | Non implémentée | - |

Les deux protocoles de niveau 2 ne sont pas directement interchangeables : l’ancien test vérifie une réponse unique, tandis que le nouveau vérifie que la recette de référence apparaît parmi trois propositions. Le nouveau lot complet contient 100 cas de chaque catégorie et ne comporte aucun échec selon les critères codés.

## 3. Analyse des incidents et erreurs

Le test final à trois propositions ne contient aucun échec de tâche. Les cinq constats ci-dessous proviennent des versions et essais de développement antérieurs ; ils distinguent l’erreur fonctionnelle, un défaut de référence de test et des incidents d’environnement. Ils ne représentent pas cinq erreurs du modèle dans le test final.

1. **t101 - sélection hors des candidats retrouvés dans l’ancien protocole.** Le RAG classe la recette attendue r051 parmi les trois premières, mais l’agent à réponse unique renvoie r059, absente de cette liste. La recette et les achats ne répondent donc pas au cas. La sortie doit être contrainte aux candidats renvoyés par l’outil de recherche.
2. **t118 - référence de test initialement incohérente.** Une première vérification attendait de la salade dans les achats alors que cet ingrédient était disponible. La règle de comparaison a été corrigée ; le cas passe dans le jeu réévalué. Cet incident relève de l’oracle de test, pas de la génération.
3. **t01 - échec du smoke test LLM.** L’appel échoue avant de produire une réponse, avec une permission refusée sur `aswMonFltProxy`.
4. **t02 - même incident d’environnement.** L’erreur TLS liée à la variable `SSLKEYLOGFILE` empêche également l’appel HTTP local à Ollama.
5. **t39 - incident répété.** Le même réglage Windows provoque une troisième erreur de démarrage. Le code retire maintenant cette variable du processus ; l’appel d’embeddings à Ollama a ensuite fonctionné.

Les trois derniers incidents ont une cause commune et ont été exclus des mesures de qualité du modèle. Aucun cas du test final à trois propositions n’a échoué ; t101 reste un échec historique de l’ancien protocole, et non une erreur du lot final.

## 4. Limites et conclusion

Les résultats montrent que la recherche retrouve les recettes attendues sur le jeu construit et que l’agent à trois options réussit les 200 cas enregistrés. Cette réussite concerne un jeu synthétique équilibré entre deux catégories ; elle ne suffit pas à conclure sur des demandes libres. Le niveau 0 n’a pas de lot complet comparable, le niveau 3 n’est pas développé et les latences locales varient fortement, notamment lors d’un cas atypique.

Le jeu actuel ne couvre pas les quatre familles demandées dans la consigne : réponses présentes dans le corpus, réponses absentes avec abstention, tâches en plusieurs étapes et demandes ambiguës ou hors sujet. Il comporte les deux premières catégories sous forme de recommandations ou de recettes précises, mais pas de cas dédiés à l’abstention, à l’ambiguïté ou à l’exécution multi-étapes. Ces limites doivent accompagner l’interprétation des scores.

### Résultat final du niveau 2 à trois propositions

| Indicateur | Résultat final |
|---|---|
| Cas terminés | 200 / 200 |
| Tâches réussies | 200 / 200 (100 %) |
| Recette attendue présente dans le top 3 | 200 / 200 (100 %) |
| Liste d’achats exacte | 200 / 200 (100 %) |
| Latence médiane / tokens moyens | 44,4 s / 380 tokens |
| Échecs dans le test final | 0 ; incidents historiques analysés en section 3 |

**Conclusion.** Frigo Malin démontre un parcours complet allant de la recherche dans un petit corpus à la comparaison des ingrédients et à la préparation d’un panier confirmé. Sur le protocole à trois options, les 200 tâches synthétiques sont réussies et les achats attendus sont exacts. La comparaison reste limitée par l’absence de mesures finales au niveau 0 et d’une extension au niveau 3, ainsi que par les catégories absentes du jeu de test.

**Sources internes :** consigne *Projet IA Générative 2026*, sections 2.2-2.4 et 4 ; `data/recipes.jsonl` ; `data/tests.jsonl` ; `results/level1_rag.jsonl` ; `results/level2_agent_corrected.jsonl` ; `results/level2_agent_multi.jsonl` ; `results/qwen2.5-14b-smoke.jsonl`.
