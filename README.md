# CandiMatch — assistant local de préparation de candidatures

## Thème proposé (5 lignes)
CandiMatch aide les étudiants à préparer une candidature à un stage ou à un premier emploi.
L’utilisateur fournit le lien ou le texte d’une offre et le texte de son CV.
L’outil résume les critères de l’offre et relie chaque critère aux éléments réellement présents dans le CV.
Il suggère des reformulations fidèles, signale les informations manquantes et ne fabrique jamais d’expérience.
Le projet compare un LLM seul, un RAG sur des conseils de candidature, puis un agent outillé.

## Périmètre de départ
- Parcours : TEXTE.
- Domaine : candidatures de stage et premier emploi, avec priorité aux métiers du numérique.
- Niveau 0 : LLM seul, sans corpus ni outils. Entrées : offre et CV fournis en texte. Sortie structurée : résumé, exigences, preuves dans le CV, éléments à clarifier, suggestions fidèles.
- Le niveau 0 sert de référence ; les niveaux RAG et agent seront ajoutés ensuite.
- À terme, le lien d’offre sera traité par un module séparé. Pour ce premier jalon, l’utilisateur colle le texte de l’offre.

## Corpus initial
`data/corpus.jsonl` contient des fiches de conseils destinées au futur niveau RAG. Le niveau 0 ne doit pas les consulter.

## Jeu de test
`data/tests.jsonl` contient 40 cas synthétiques et anonymes. Les cas n’utilisent aucun CV réel. Le protocole est commun aux niveaux et les résultats devront être comparés sur les mêmes cas.

## Lancer
Le prototype d’interface et l’évaluation seront ajoutés aux prochains jalons. Ne mettez jamais de clé API ni de CV réel dans le dépôt.
