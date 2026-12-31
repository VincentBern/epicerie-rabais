# Procédure hebdomadaire (tâche du jeudi, session non supervisée)

Remplace les parties du skill `maxi-flyer-deals` qui dépendent de `db_get`/`db_write` (absents des sessions nuage) et de `SendUserMessage`. Le reste du skill (règles, critères de vrai deal, format du tableau 3 colonnes) s'applique. En cas de contradiction, ce fichier a priorité sur le skill, notamment: Adonis se lit (images lisibles, marche à suivre ci-dessous) et les articles de ménage sont relevés.

## Historique
- L'historique est le dossier `data/*.json` de ce dépôt (un fichier par semaine, nom = jeudi de début). Ne pas utiliser l'artefact ni `db_*`.
- Avant de juger les deals: lire tous les `data/*.json`, comparer à la médiane et au plus bas par produit et par épicerie. Moins de 4 semaines: le dire.
- Réutiliser les noms de produit `p` des semaines précédentes quand c'est le même produit. Toujours inclure le format dans `p` (« Bacon 375 g ») ou, mieux, dans `size` de l'offre quand il diffère selon l'épicerie: sans format, pas de prix au 100 g, donc pas d'historique. Les marques et formats sont ignorés pour regrouper (voir `canon.json`).
- Si `data/<jeudi de début>.json` existe déjà avec plusieurs épiceries, le compléter plutôt que le refaire.

## Source unique: circulaires.com
- Seule source de la collecte (décision de Vincent, 12 déc. 2026): les circulaires complètes de circulaires.com, qui donnent tous les rabais. Ne plus consulter circulaires.club, circulairecanada.com, circulaire-en-ligne.ca, kimbino.ca, maxi.ca, flyers.iga.net ni les sites officiels.
- Pages: www.circulaires.com/maxi/, /superc/, /metro/, /supermarche-iga/, /provigo/ (version image: /<enseigne>/circulaire/).
- Adonis est à une AUTRE adresse (www.circulaires.com/marche-adonis/circulaire/ renvoie à l'accueil; c'est ce qui laissait Adonis vide jusqu'au 24 déc. 2026):
  1. `curl -sL 'https://circulaires.com/d/flyers.do?ref=circulaires.com&n=q&sname=marche-adonis&region='`: lire les dates (« Du … au … ») et le numéro `dpage=NN` du lien. Si le lien `dpage` n'apparaît pas, suivre d'abord le lien de la page qui contient `&str=XXXX`; garder ce `str` à l'étape 2 (sans lui, aucune image). Vérifier que les dates sont celles de la semaine.
  2. `curl -sL 'https://circulaires.com/d/?ref=circulaires.com&sname=marche-adonis&dpage=NN&region=&str=XXXX'`: liste les images `./marche-adonis/NN/ado-XX.jpg`.
  3. Télécharger `https://circulaires.com/d/marche-adonis/NN/ado-XX.jpg` (1600 px de large, environ 3500 de haut: couper en deux avant de lire).
- Les pages sont des images de circulaire, sans prix en texte: télécharger les pages d'image avec `curl -sL` (User-Agent par défaut) dans le scratchpad, les lire une à une (vision) et n'enregistrer que les prix et formats clairement lisibles. Ne jamais deviner un prix illisible.
- Réseau: l'environnement « epicerie » autorise circulaires.com et www.circulaires.com (domaine des images compris). Ne pas contourner un blocage (403 du proxy, faux User-Agent, miroir): le dire dans le message final et dans le commentaire du JSON, et ne rien inventer.
- Corroboration: une seule source, donc pas de note « une seule source », pas de « ? » et pas d'interdiction de 🔥 pour cette raison. Le commentaire du JSON dit seulement ce qui a été lu (enseignes, dates, pages manquantes ou illisibles). Les encadrés « peut-être prix courant » ou semblables sont notés tels quels.
- Provigo n'a pas de circulaire dans la Capitale-Nationale: le dire et marquer les offres à valider.

## Collecte complète + drapeau « recommandé »
- Relever TOUS les aliments en rabais de chaque circulaire consultée, pas seulement les bons deals (depuis le 31 déc. 2026, relever aussi les articles de ménage et de la maison: papier, mouchoirs, essuie-tout, lessive, nettoyants, sacs, etc.; exclure seulement soins personnels, pharmacie et animaux).
- `cat` = un des rayons suivants, écrit exactement ainsi: Fruits et légumes; Viandes et tofu; Poissons et fruits de mer; Produits laitiers et œufs; Pains, pâtes et riz; Garde-manger; Surgelés et prêt-à-manger; Collations et desserts; Boissons; Maison et bébé. Il n'y a pas de rayon « Autres ». Viandes et poissons nature surgelés restent dans leur rayon; « Viandes et tofu » inclut charcuteries et protéines végétales; « Garde-manger » = conserves, sauces, huiles, farine, céréales, légumineuses, tartinades; « Surgelés et prêt-à-manger » = fruits, légumes et desserts glacés surgelés, produits panés, pizzas, repas, hummus, sushis; « Maison et bébé » = ménage, papier, préparations et purées pour bébés.
- Même nom `p` d'une semaine à l'autre pour un même produit.
- Ensuite, marquer `"rec": true` (au niveau du produit, pas de l'épicerie) sur ceux qui valent vraiment la peine: rabais d'environ 25 % ou plus par rapport au prix régulier, ou prix à l'unité exceptionnellement bas / plus bas de l'historique pour un aliment de base. Sans prix régulier (Metro, Provigo, Super C): `rec` pour les aliments de base à prix bas. Pas de `rec` pour articles de ménage, plats préparés, boissons, collations sans vrai rabais.
- La page affiche par défaut seulement les `rec` (bouton « ★ Recommandés »); « Tous les spéciaux » montre le reste. Une semaine sans aucun `rec` s'affiche au complet.
- Le message final (tableau 3 colonnes) ne contient que les `rec`; la ligne de couverture donne le total relevé par épicerie et le nombre de recommandés.

## Publication (obligatoire, avant la notification)
1. Écrire/mettre à jour `data/<AAAA-MM-JJ>.json` (format dans README.md; clés maxi, iga, metro, provigo, superc, adonis; commentaire = sources réellement consultées).
2. `python3 build_page.py`; vérifier que index.html contient metro, provigo, superc. Contrôle des regroupements: `python3 build_page.py --ids` liste les `id` regroupant plusieurs noms et les offres sans prix normalisé; corriger `canon.json` si deux aliments différents sont fusionnés.
3. Commit « Semaine du <date> », puis `git push origin HEAD:main` ET `git push -u origin <branche de la session>`. Si un push échoue, copier l'erreur exacte.

## Message final
- Pas de `SendUserMessage`: utiliser PushNotification avec `<routine_summary>`: tableau compact 3 colonnes, verdict, détour, dates, couverture, hash du commit et lien https://vincentbern.github.io/epicerie-rabais/.
- En cas d'échec (source bloquée, push refusé), notifier aussi, avec l'erreur exacte.
