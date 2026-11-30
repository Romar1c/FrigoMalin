# Plan de rendu — Frigo Malin

Échéance indiquée dans la consigne : 30 novembre 2026 à 23 h 59.
Parcours retenu : texte.

## État des livrables

- [x] Dépôt avec README, environnement configurable et dépendances listées.
- [x] Corpus de 100 recettes et jeu de 200 cas.
- [x] Niveaux 0, 1 et 2 implémentés.
- [x] Évaluation du niveau 2 avec Recall@3.
- [x] Interface locale avec sélection d’une recette et panier.
- [ ] Lancer l’interface et corriger les problèmes constatés.
- [ ] Vérifier que le jeu couvre les quatre familles demandées dans la consigne : réponses présentes dans le corpus, abstentions, tâches en plusieurs étapes et demandes ambiguës.
- [ ] Implémenter et mesurer une extension de niveau 3 par rapport au niveau 2.
- [ ] Faire produire par une seule commande le tableau comparatif des niveaux.
- [ ] Compléter le rapport PDF (4 pages maximum).
- [ ] Enregistrer la vidéo de démonstration (3 à 5 minutes).
- [ ] Vérifier le dépôt final et les instructions d’installation.

## Rapport PDF — plan de quatre pages

1. **Sujet et architecture** : besoin, parcours texte, schéma des niveaux 0 à 3 et outils.
2. **Corpus et protocole** : 100 recettes, composition du jeu de tests, cas réservés au test, paramètres identiques et métriques.
3. **Résultats** : tableau comparatif des niveaux, coût/latence et analyse de cinq échecs représentatifs.
4. **Limites et conclusion** : qualité des recettes, limites de l’évaluation, choix du niveau 3 et pistes futures (interface, Drive).

Ne pas remplir le tableau avec des résultats provisoires. Ajouter les chiffres après l’évaluation complète et vérifier que les trois niveaux utilisent le même protocole.

## Vidéo — déroulé indicatif (3 à 5 minutes)

- 0:00–0:30 : besoin et objectif de Frigo Malin.
- 0:30–1:30 : saisir les ingrédients et le nombre de portions, lancer la recherche.
- 1:30–2:30 : comparer les trois recettes, leurs ingrédients manquants, puis en choisir une.
- 2:30–3:00 : confirmer l’ajout au panier et montrer le panier modifiable.
- 3:00–4:30 : expliquer rapidement les niveaux comparés et montrer un résultat d’évaluation ou une limite.

## Critères à commenter dans le rapport

- Recherche : Recall@k et MRR.
- Réponse : recette de référence dans les options et exactitude des ingrédients manquants.
- Agent : résultat final, actions confirmées, erreurs d’outils.
- Coût : tokens et latence par requête.
- Analyse : cinq échecs, en distinguant retrieval, sélection, données de référence et calcul des courses.

