# Frigo Malin

**Un coach cuisine qui transforme les ingrédients du frigo en idées de repas et en liste de courses.**

Frigo Malin est un projet de cours en IA générative. L’objectif est de construire progressivement un assistant qui recommande des recettes à partir des ingrédients disponibles, indique ce qui manque et prépare un panier de courses modifiable.

> **État du projet :** cadrage du sujet et préparation des premières données. L’interface et les niveaux RAG/agent restent à développer.


| Métadonnée | Valeur |
|---|---|
| **Version** | `0.1.0` - conception initiale |
| **Statut** | En développement |
| **Auteur** | Romaric Barbaud |
| **Parcours** | Texte - LLM, RAG et agent |
| **Exécution visée** | Locale sur ordinateur |
| **Licence** | À définir |
## Thème proposé

Frigo Malin aide à trouver une recette à partir des ingrédients disponibles chez soi.  
L’utilisateur indique ses ingrédients et le nombre de portions souhaité.  
L’assistant propose des recettes d’un corpus limité et précise les ingrédients manquants.  
Il prépare une liste de courses modifiable sans confondre ingrédients disponibles et ingrédients à acheter.  
Le projet compare un LLM seul, un RAG sur les recettes et un agent utilisant des outils de calcul et de panier.

## Comment le projet fonctionnera

1. L’utilisateur indique ce qu’il a dans sa cuisine et le nombre de portions souhaité.
2. L’assistant propose une ou plusieurs recettes issues du catalogue.
3. Il sépare les ingrédients disponibles des ingrédients manquants.
4. Les ingrédients manquants peuvent être ajoutés au panier, puis retirés ou modifiés.

La première version est centrée sur la logique et les données, sans interface graphique. Une interface locale avec des cartes d’ingrédients et un panier sera ajoutée ensuite.

## Comparaison des niveaux

- **Niveau 0 — LLM seul :** répondre à partir de la demande et des ingrédients fournis, sans consulter le corpus ni utiliser d’outils. Ce niveau sert de référence.
- **Niveau 1 — RAG :** rechercher dans les recettes du corpus et indiquer la recette source.
- **Niveau 2 — Agent :** utiliser des outils pour adapter les quantités, calculer les ingrédients manquants et gérer un panier modifiable.
- **Niveau 3 — Extension :** choisir une technique après avoir mesuré les résultats du niveau 2.

Chaque niveau sera comparé sur les mêmes scénarios. Les critères visés incluent la pertinence des recettes, l’exactitude des ingrédients manquants, la justesse des quantités, la réussite des actions sur le panier, le coût et la latence.

## Données

- [`data/recipes.jsonl`](data/recipes.jsonl) contient les premières recettes, avec portions, ingrédients, quantités et étapes.
- [`data/tests.jsonl`](data/tests.jsonl) contient 40 cas synthétiques pour amorcer le protocole d’évaluation. Le jeu sera enrichi et vérifié avant la comparaison finale.
- `data/corpus.jsonl` provient du sujet précédent et n’est pas utilisé par Frigo Malin.

Le niveau 0 ne doit pas consulter le catalogue. Le catalogue sera utilisé à partir du niveau RAG. Les données de test sont fictives et ne contiennent pas de données personnelles.


## Technologies envisagées

- **Python** pour le traitement des recettes et la logique d’évaluation.
- **Ollama** pour exécuter un modèle de langage en local, sans API distante.
- **Streamlit** pour l’interface locale prévue dans un jalon ultérieur.

Cette pile est prévue, mais n’est pas encore intégrée au prototype Frigo Malin.
## Organisation du dépôt

```text
.
├── data/
│   ├── recipes.jsonl     # Catalogue initial de recettes
│   ├── tests.jsonl       # Scénarios d’évaluation
│   └── corpus.jsonl      # Anciennes données, hors périmètre actuel
├── src/                  # Code de l’application et des niveaux (à remettre au propre)
├── README.md
└── requirements.txt
```

## Installation et lancement

Le prototype Frigo Malin n’a pas encore de commande de lancement. Les fichiers d’application présents dans `src/` viennent du prototype précédent et ne représentent pas encore le coach cuisine. Les instructions d’installation et de lancement seront ajoutées lorsque le premier niveau Frigo Malin sera implémenté.

## Principes du projet

- Ne jamais présenter un ingrédient manquant comme disponible.
- Ne pas inventer une recette comme si elle provenait du catalogue.
- Afficher clairement les quantités et le nombre de portions.
- Garder le panier modifiable par l’utilisateur.
- Ne pas ajouter de clé API, de CV ou d’autre donnée personnelle au dépôt.
