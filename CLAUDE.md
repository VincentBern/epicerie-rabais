# epicerie-rabais

Page publique (GitHub Pages) qui compare chaque semaine les rabais des circulaires d'épicerie de la région de Québec: Maxi, IGA, Metro, Provigo, Super C, Adonis. Projet personnel de Vincent (cuisinier, trois enfants à la maison). Page: https://vincentbern.github.io/epicerie-rabais/

Répondre en français (Québec, tutoiement).

## Architecture

- `data/AAAA-MM-JJ.json`: une semaine (nom = jeudi de début). C'est la seule source de vérité et l'historique.
- `canon.json`: marques à ignorer + alias pour regrouper un même aliment malgré marques et formats.
- `categories.py`: rayons (catégories repliables de la page) et règles de classement selon le nom du produit. Contrôle: `python3 build_page.py --cats`.
- `build_page.py`: lit `data/` et `canon.json`, génère `index.html` (tout est intégré, la page est statique) et `archive/`. **Ne jamais modifier `index.html` ni `archive/` à la main**: relancer `python3 build_page.py`.
- `README.md`: format des données. `PROCEDURE.md`: procédure de la tâche du jeudi (session nuage non supervisée). Les lire avant de toucher à la collecte.

## Règles de données

- Chaque produit a un `id` canonique, déduit du nom par `build_page.py` s'il est absent (format et marques retirés). L'historique est global: meilleur prix de la semaine toutes épiceries confondues, plus une courbe par épicerie choisie.
- Les prix sont ramenés au `$/100 g`, `$/100 ml` ou `$/unité`: `$/lb` et `$/kg` sont convertis; pour un prix à l'emballage (`$`), le format est lu dans `p` ou dans `size` de l'offre (prioritaire). Fourchette de format (« 650-750 g »): milieu, marqué ≈. Sans format, pas de prix normalisé donc pas d'historique: toujours mettre le format.
- Ne jamais mélanger deux aliments différents sous un même `id` (maigre / extra-maigre, surgelé / frais restent séparés). Pour fusionner ou séparer: ajuster `aliases` dans `canon.json` ou fixer `id` dans le JSON.
- `rec: true` seulement sur un vrai bon deal (voir `PROCEDURE.md`). Les données ne contiennent que les produits en rabais: une absence veut dire « pas en spécial », pas « nouveau ».
- Ne jamais inventer un prix. Une seule source: le dire dans `note` et pas de 🔥.

## Contrôles avant de publier

1. `python3 build_page.py`: doit afficher le nombre de semaines et la plus récente.
2. `python3 build_page.py --ids`: liste les regroupements de noms et les offres sans prix normalisé. Corriger `canon.json` si deux aliments différents sont fusionnés.
3. Tester la page dans un navigateur sans interface (Playwright) en mobile (390 px) et bureau (1366 px): ouvrir la fiche d'un produit (historique, courbe), aucune erreur JS.

## Déploiement

- Branche par défaut `main`, servie par GitHub Pages. Commits en français, courts.
- Avant de pousser, `git fetch origin main`: la tâche du jeudi pousse une nouvelle semaine sur `main`. Rebaser sur `origin/main` et **régénérer `index.html`** (conflit habituel, fichier généré), jamais l'écraser. Pousser en fast-forward (`git push origin HEAD:main`), sans `--force`.
- Ne pas pousser sans que Vincent l'ait demandé.

## Page (mobile d'abord)

Lecture surtout sur téléphone: tableau étroit, 4 épiceries à la fois (6 sur bureau ≥ 1000 px, avec colonne latérale collante et fiche produit en panneau à droite). Filtre « ★ Recommandés » par défaut. Catégories repliables (dépliées dans « Recommandés », repliées dans « Tous les spéciaux »; choix mémorisé). Garder la page sans dépendances externes.

## Source et réseau (sessions nuage)

Source unique de la collecte: circulaires.com (pages-images complètes des circulaires; lues une à une): www.circulaires.com/maxi/, /superc/, /metro/, /supermarche-iga/, /provigo/. Adonis est sous circulaires.com/d/ (marche à suivre dans `PROCEDURE.md`). Elle est autorisée dans l'environnement « epicerie » (Vincent l'a ajoutée le 12 déc. 2026). Les autres sources (circulaires.club, circulairecanada.com, etc.) sont abandonnées: ne pas les ajouter sans que Vincent le demande. Ne pas contourner un blocage (curl, miroirs, faux User-Agent): le dire.

## Préférences de Vincent

- Pas de menus ni de plans de repas: il construit ses menus autour des rabais.
- Priorités: protéines, légumes, grains, biscuits et desserts; produits faciles à transformer.
- Résultats courts et lisibles sur mobile: tableau de 3 colonnes, verdict de la meilleure épicerie et avis si un détour vaut la peine.
