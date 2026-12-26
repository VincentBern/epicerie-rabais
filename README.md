# Rabais d'épicerie – région de Québec

Comparaison hebdomadaire des circulaires (Maxi, IGA, Metro, Provigo, Super C, Adonis), publiée avec GitHub Pages. Pensée pour le téléphone.

Dans la page: filtre « ★ Recommandés / Tous les spéciaux », choix des épiceries (mémorisé sur l'appareil, 4 à la fois), recherche d'un aliment, navigation par semaine, et fiche par produit avec l'historique global de son prix (meilleur prix toutes épiceries confondues, plus une courbe par épicerie choisie), en $/100 g, $/100 ml ou $/unité.

## Fichiers

- `data/AAAA-MM-JJ.json`: données d'une semaine (une ligne par produit)
- `canon.json`: catalogue pour regrouper un même aliment malgré les marques et les formats (liste de marques à ignorer + alias)
- `categories.py`: rayons affichés; répartit les anciennes catégories larges (`python3 build_page.py --cats` pour contrôler)
- `build_page.py`: génère `index.html` (toutes les semaines intégrées) et `archive/` (redirections vers `index.html#AAAA-MM-JJ`)

## Format d'une semaine

```json
{"start": "2026-11-05", "end": "2026-11-11", "comment": "…",
 "items": [{"cat": "Viandes", "p": "Poulet", "rec": true,
            "maxi":  {"price": 2.49, "unit": "$/lb", "note": "poulet entier frais"},
            "metro": {"price": 2.69, "unit": "$/lb"}}]}
```

- Clés d'épicerie: `maxi`, `iga`, `metro`, `provigo`, `superc`, `adonis`.
- `cat`: un des rayons de `CATEGORIES` dans `categories.py`. Les anciennes valeurs (« Protéines », « Légumes et fruits »…) sont réparties automatiquement d'après le nom du produit. « Autres », « Épicerie sèche », « Collations et desserts » et « Produits laitiers et œufs » passent aussi par ces règles, parce qu'elles existaient avant.
- Offre: `price` (obligatoire), `unit` (`$` par défaut, `$/lb`, `$/kg`), `regular` (prix régulier), `note`.
- L'historique relie les semaines par l'`id` canonique du produit. Si `id` est absent, `build_page.py` le déduit du nom `p` en retirant le format (« 375 g », « 3 lb », « 6 × 591 ml ») et les marques de `canon.json`: « Carottes 3 lb » et « Carottes 10 lb » donnent `carottes`; « Ailes de poulet La Cage 400-550 g » donne `ailes-de-poulet`. Pour forcer ou séparer un regroupement, mettre un `id` dans le JSON ou ajuster `aliases` dans `canon.json`.
- Prix comparable: `$/lb` et `$/kg` sont convertis en $/100 g; pour un prix à l'emballage (`$`), le format est lu dans `p` (ou dans `size` de l'offre, ex. `"size": "375 g"`, prioritaire). Fourchette (« 650-750 g »): milieu, marqué approximatif (≈). Sans format lisible, l'offre n'entre pas dans l'historique.
- `rec`: `true` sur un produit recommandé (vrai bon deal). La page n'affiche que ces produits par défaut; le bouton « Tous les spéciaux » montre aussi les autres. Une semaine sans aucun `rec` s'affiche au complet.
- Le champ `best` des anciennes données est ignoré: le meilleur prix est recalculé selon les épiceries choisies.

Prix tirés des circulaires et des sites des épiceries, à valider en magasin. Projet personnel, non affilié aux épiceries.
