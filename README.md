# Frigo Malin

**Un coach cuisine qui transforme les ingrédients du frigo en idées de repas et en liste de courses.**

Frigo Malin est un projet de cours en IA générative. L’objectif est de construire progressivement un assistant qui recommande des recettes à partir des ingrédients disponibles, indique ce qui manque et prépare un panier de courses modifiable.

> **État du projet :** niveaux 0, 1 et 2 disponibles ; interface locale en cours de validation.

| Métadonnée | Valeur |
|---|---|
| **Version** | `0.5.0` — recommandations multiples et interface locale |
| **Statut** | Prototype local en développement |
| **Auteur** | Romaric Barbaud |
| **Parcours** | Texte — LLM, RAG et agent |
| **Modèles** | Ollama : `qwen2.5:14b` pour la génération et `bge-m3` pour les embeddings du RAG |
| **Licence** | À définir |

## Thème proposé

Frigo Malin aide à trouver une recette à partir des ingrédients disponibles chez soi.  
L’utilisateur indique ses ingrédients et le nombre de portions souhaité.  
L’assistant propose des recettes d’un corpus limité et précise les ingrédients manquants.  
Il prépare une liste de courses modifiable sans confondre ingrédients disponibles et ingrédients à acheter.  
Le projet compare un LLM seul, un RAG sur les recettes et un agent utilisant des outils de calcul et de panier.
### Vision à terme

À terme, le projet pourra évoluer vers un site web plus abouti et agréable à utiliser. Une évolution ultérieure pourrait connecter des API de supermarchés proposant un service Drive afin d’estimer le prix des ingrédients manquants et de présenter une liste de courses chiffrée. Ces éléments sont des pistes futures : le projet actuel se concentre d’abord sur le coach de recettes et la comparaison des niveaux d’IA.

## Niveau 0 — LLM seul

Le programme reçoit une liste d’ingrédients, un nombre de portions et une demande facultative. Il appelle directement Ollama, sans consulter les recettes du dépôt ni utiliser d’outils. La réponse structurée comprend une idée de recette, les ingrédients utilisés, les éléments manquants, les étapes et une liste de courses proposée.

### Prérequis

- Python 3.10 ou plus récent
- Ollama installé et lancé
- Un modèle téléchargé dans Ollama (par défaut `qwen2.5:14b`)

### Installer le projet

Depuis la racine du dépôt, crée et active l’environnement Python, puis installe les dépendances :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Le fichier `.env` contient uniquement les réglages locaux d’Ollama. Il est ignoré par Git ; aucune clé API n’est utilisée.

### Lancer le coach en mode texte

Depuis la racine du projet :

```powershell
python src/level0.py
```

Saisis les ingrédients séparés par des virgules, le nombre de portions, puis éventuellement une envie ou une contrainte.

Pour utiliser un autre modèle Ollama ou une autre adresse locale :

```powershell
$env:OLLAMA_MODEL="qwen2.5:14b"
$env:OLLAMA_URL="http://localhost:11434/api/chat"
python src/level0.py
```

### Évaluer le niveau 0

```powershell
python src/eval.py
```

Le script traite les cas de `data/tests.jsonl` et écrit les réponses brutes et latences dans `results/level0.jsonl`. Les sorties doivent ensuite être notées selon les critères d’évaluation du rapport. Les résultats sont ignorés par Git.

## Niveau 1 — RAG sur les recettes

Le niveau 1 transforme chaque fiche recette en texte, calcule ses embeddings avec `bge-m3`, puis retrouve les cinq recettes les plus proches de la demande par similarité cosinus. Qwen 2.5 14B choisit une recette parmi les résultats. Le programme recalcule ensuite les quantités selon le nombre de portions et compare les ingrédients de la recette avec le garde-manger ; la liste de courses et la source citée viennent ainsi de la fiche retenue.

### Préparer et lancer

Télécharge le modèle d’embeddings une seule fois :

```powershell
ollama pull bge-m3
```

Qwen 2.5 14B doit aussi être installé et Ollama doit être lancé. Depuis la racine du projet :

```powershell
python src/level1_rag.py
```

Les embeddings du catalogue sont mis en cache dans `results/` et recalculés si le catalogue ou le modèle d’embeddings change.

### Évaluer le niveau 1

```powershell
python src/eval_level1.py
```

Les réponses et latences sont enregistrées dans `results/level1_rag.jsonl` pour être notées avec le même jeu de scénarios.

## Parcours utilisateur visé

1. L’utilisateur indique ce qu’il a dans sa cuisine et le nombre de portions souhaité.
2. L’assistant propose une ou plusieurs recettes issues du catalogue.
3. Il sépare les ingrédients disponibles des ingrédients manquants.
4. Les ingrédients manquants peuvent être ajoutés au panier, puis retirés ou modifiés.

L’interface locale permet de sélectionner les ingrédients, demander trois recettes et choisir une option avant d’ajouter ses ingrédients manquants au panier. Le panier est conservé dans le dossier de données local de l’utilisateur (`%LOCALAPPDATA%\FrigoMalin\shopping_cart.json` sous Windows), afin de ne pas dépendre des droits d’écriture du dossier du projet.

## Niveau 2 — Assistant avec recettes au choix

L’assistant utilise la recherche du catalogue et l’outil de comparaison pour afficher les trois recettes les plus proches de la demande. Qwen rédige une courte phrase de présentation pour chaque option ; les ingrédients, quantités, manquants, étapes et sources proviennent du catalogue et des outils. L’utilisateur choisit ensuite une recette dans l’interface ou le terminal. S’il demande un ajout au panier, il choisit d’abord une recette, puis confirme l’ajout ; le panier est conservé dans le dossier de données local de l’utilisateur. Les outils d’affichage et de modification du panier restent disponibles dans le module.

Lance l’interface web locale avec l’environnement virtuel du projet :

```powershell
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

Lance aussi la version terminal si besoin :

```powershell
python src/level2_agent.py
```

L’évaluateur lance dix cas par défaut :

```powershell
python src/eval_level2.py
```

Pour répéter dix tâches trois fois et mesurer `pass^3`, ou pour lancer tout le jeu de 200 cas :

```powershell
python src/eval_level2.py --pass3
python src/eval_level2.py --full
```

Les évaluations ne confirment jamais d’écriture panier. Elles enregistrent les traces, les tokens et les latences dans `results/level2_agent_multi.jsonl` lors du test complet. Le **Recall@3** vérifie si la recette de référence figure parmi les trois options proposées. La réussite vérifie aussi que la liste d’achats calculée pour la recette de référence est exacte. Certains cas de recommandation autorisent une option alternative si elle est réalisable et respecte la liste d’achats attendue ; les cas qui demandent une recette précise gardent une vérification stricte de l’identifiant.

## Niveaux du projet

- **Niveau 0 - LLM seul :** réponse directe, sans corpus ni outils.
- **Niveau 1 - RAG :** recherche des recettes par embeddings, sélection d’une fiche et citation de sa source. Les quantités et ingrédients manquants sont calculés à partir de cette fiche.
- **Niveau 2 - Assistant avec outils :** propose trois recettes sourcées, calcule pour chacune les ingrédients manquants et laisse l’utilisateur choisir avant toute action sur le panier.
- **Niveau 3 - Extension :** technique choisie après mesure des résultats du niveau 2.

Les niveaux seront comparés sur les mêmes scénarios. Les critères visés incluent la pertinence des recettes, l’exactitude des ingrédients manquants, la justesse des quantités, la réussite des actions sur le panier, le coût et la latence.

## Données

- [`data/recipes.jsonl`](data/recipes.jsonl) : 100 fiches de recettes avec portions, ingrédients, quantités et étapes ; elles alimentent le niveau RAG.
- [`data/tests.jsonl`](data/tests.jsonl) : 200 scénarios synthétiques distincts, avec recommandations à partir du garde-manger et recherches de recettes précises avec calcul des ingrédients manquants. Le jeu devra être relu et validé avant la comparaison finale.
- Le niveau 0 ne consulte pas le catalogue.

## Structure du dépôt

```text
.
├── data/
│   ├── recipes.jsonl
│   └── tests.jsonl
├── results/              # Résultats générés, ignorés par Git
├── src/
│   ├── app.py
│   ├── eval.py
│   ├── eval_level1.py
│   ├── eval_level2.py
│   ├── level0.py
│   ├── level1_rag.py
│   └── level2_agent.py
├── .gitignore
├── .env.example
├── requirements.txt
└── README.md
```

## Principes

- Ne jamais présenter un ingrédient manquant comme disponible.
- Ne pas prétendre qu’une recette provient du catalogue au niveau 0.
- Afficher clairement les quantités et le nombre de portions.
- Garder le futur panier modifiable par l’utilisateur.
- Ne pas ajouter de clé API ou de données personnelles au dépôt.

