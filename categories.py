"""Rayons affichés sur la page, déduits du nom du produit.

`cat` dans data/ peut déjà être un rayon de CATEGORIES (c'est ce que la collecte écrit depuis le
31 déc. 2026): il est gardé tel quel. Les anciennes catégories larges (« Protéines », « Légumes et
fruits », etc.) sont réparties ici. Principe: le premier aliment nommé dans `p` décide.
Pour corriger un produit mal classé: écrire le bon rayon dans son `cat`, ou ajuster une règle.
Contrôle: python3 build_page.py --cats
"""
import re

FRUITS, LEGUMES = "Fruits", "Légumes"
VIANDES, POISSONS = "Viandes", "Poissons et fruits de mer"
LAITIERS, PATES = "Produits laitiers et œufs", "Pâtes alimentaires et riz"
SURGELES, PAIN = "Surgelés", "Pains et boulangerie"
EPICERIE, DESSERTS = "Épicerie sèche", "Collations et desserts"
BOISSONS, PRETS = "Boissons et café", "Mets préparés et tofu"
MAISON, AUTRES = "Articles de ménage et de la maison", "Autres"

# Les constantes ci-dessus sont les familles fines utilisées par les règles; la page affiche
# les rayons regroupés ci-dessous.
PROTEINES, FRUITS_LEG = "Viandes et tofu", "Fruits et légumes"
FECULENTS, GARDE_MANGER = "Pains, pâtes et riz", "Garde-manger"
PRET_A_MANGER, BOISSON, FOYER = "Surgelés et prêt-à-manger", "Boissons", "Maison et bébé"

# Ordre d'affichage
CATEGORIES = [FRUITS_LEG, PROTEINES, POISSONS, LAITIERS, FECULENTS, GARDE_MANGER,
              PRET_A_MANGER, DESSERTS, BOISSON, FOYER]
_FAMILLES = [FRUITS, LEGUMES, VIANDES, POISSONS, LAITIERS, PATES, SURGELES, PAIN,
             EPICERIE, DESSERTS, BOISSONS, PRETS, MAISON, AUTRES]
_REGROUPE = {FRUITS: FRUITS_LEG, LEGUMES: FRUITS_LEG, VIANDES: PROTEINES, PATES: FECULENTS, PAIN: FECULENTS,
             EPICERIE: GARDE_MANGER, SURGELES: PRET_A_MANGER, PRETS: PRET_A_MANGER, BOISSONS: BOISSON,
             MAISON: FOYER, AUTRES: GARDE_MANGER}


def _rx(words):
    return re.compile(r"(?<![a-z])(?:" + words + r")(?![a-z])")


_FRUIT = _rx(r"abricots?|ananas|arilles|avocats?|bananes?|bleuets?|canneberges?|cantaloups?|carambole|cerises?(?! de terre)"
             r"|chataignes|citrons?|clementines?|dattes|figues?|fraises?|framboises?|fruits?|grenades?|kakis?|kiwis?|limes?|litchis?|mandarines?"
             r"|mangues?|melons?|mures?|nectarines?|noix de coco|oranges?|pamplemousses?|papayes?|pasteques?|peches?|pitahaya|plaquemines?"
             r"|poires?|pomelos?|pommes?(?! de terre)|prunes?|raisins?|tangerines?|bleuet")
_LEGUME = _rx(r"ail|anis|artichauts?|asperges?|aubergines?|betteraves?|brocolis?|carottes?|celeris?(?:-raves?)?|champignons?|chou(?:x)?(?:-fleurs?)?"
              r"|concombres?|mini-concombres?|courges?|courgettes?|echalotes?|endives?|epinards?|fenouil|feves germees|fines herbes|basilic|persil|coriandre"
              r"|gingembre|haricots?|laitues?|legumes?|mais|navets?|oignons?|panais|patates?|poireaux?|pois|poivrons?|pommes de terre|radis|rapinis?"
              r"|romaine|roquette|rutabagas?|salades?|tomates?|verdures?|kale|crudites|jicama|bok choy")
_POISSON = _rx(r"poissons?|saumons?|thons?|truites?|tilapias?|morues?|aiglefins?|sole|pangasius|basa|fletan|turbot|goberge|sardines?|maquereaux?"
               r"|harengs?|dore|daurade|pompano|vivaneau|crevettes?|petoncles?|homards?|crabes?|surimi|simili-crabe|langoustines?|moules|palourdes?"
               r"|huitres?|calmars?|pieuvre|fruits de mer|anchois|crustaces|bar(?! d'olives)|mahi-mahi|espadon|escargots?|caviar|sushi a la maison")
_VIANDE = _rx(r"boeuf|porc|poulets?|dindes?|dindons?|dindonneau|veau|agneau|canards?|lapins?|bison|cerf|caille|viandes?|jambons?|bacon"
              r"|saucisses?|saucissons?|salamis?|salametti|charcuteries?|pepperoni|prosciutto|mortadelles?|mortadella|bologne|cretons|pastrami|smoked meat"
              r"|capicollo|chorizo|pancetta|bastourma|kafta|shawarma|bifteck|biftecks|steaks?|cotelettes?|roti|cotes?|filet mignon|contre-filet|surlonge"
              r"|boulettes|pate de foie|pate de campagne|foie gras|parfait de foie|tartinade au jambon|rillettes|lard|grillades|rosettes?|burgers?|brochettes?"
              r"|volaille|pilons|cuisses|ailes|hauts de cuisse|poitrines?|simili-poulet|porchetta|boudin|terrine|mousse de foie|gibier")
_LAITIER = _rx(r"laits?|cremes?|yogourts?|kefir|fromages?|beurre|margarine|oeufs?|mozzarella|mozzarellissima|cheddar|feta|brie|camembert|parmesan"
               r"|ricotta|bocconcini|burrata|labneh|ficello|babybel|boursin|raclette|cottage|gouda|havarti|halloumi|tzatziki|cheez whiz|mascarpone|kraft singles|yop|probiotique|belsoy|substitut d'oeufs?"
               r"|tartinade originale|blancs d'oeufs?")
_PATES = _rx(r"pates (?:alimentaires|fraiches|farcies|biologiques|seches|courtes|longues|protein\+?|barilla|catelli|sans gluten|sans nom|italissima|primo|rummo|garofalo|de cecco|villa ravioli|selection|compliments|olivieri|ou gnocchis?|irresistible|la molisana|unico)"
             r"|pates(?= \d| *$| pc)|riz(?! au lait)|spaghettis?|macaronis?|penne|fusilli|linguines?|lasagnes? (?:seches|catelli|barilla)|feuilles de lasagne"
             r"|gnocchis?|raviolis?|tortellinis?|cannellonis?|nouilles|vermicelles?|ramen|couscous|quinoa|orzo|soupe-repas ramen|bistro express")
_PAIN = _rx(r"pains?|petits pains|baguettes?|ciabattas?|bagels?|tortillas?|croissants?|muffins anglais|pitas?|naans?|brioches?|focaccia|markouk"
            r"|miche|chocolatines?|wraps?|crumpets|panini|viennoiseries")
_DESSERT = _rx(r"biscuits?|craquelins?|croustilles|chips|mais souffle|mais a eclater|noix|arachides|amandes|pistaches|barres?|chocolats?|friandises?|bonbons"
               r"|gateaux?|gateau-mousse|tartes?|tartelettes|desserts?|poudings?|carres|muffins|mini-muffins|beignes|beignets?|galettes de riz|bretzels|grignotines?|collations?|buches?"
               r"|guimauves|caramel|jell-o|jujubes|gomme|truffes|baklavas?|halva|panettone|pandoro|petits fours|osmalieh|knafeh|creme glacee|sorbet"
               r"|scones|chaussons|eclairs|profiteroles|millefeuille|cupcakes|brownies?|strudels?|fruitsations|amuse-gueule|melanges? (?:de noix|collation)|biscottes|pain d'epices|petits gateaux|mini gateaux?")
_BOISSON = _rx(r"jus|boissons?|bieres?|vins?|cidre|eau(?:x)?(?! de fleur)|cafes?|capsules|the(?:s)?|tisanes?|kombucha|soda|sodas|limonade|nectar|punch"
               r"|cocktails?|clamato|vitaminwater|ensure|latte|seltzer|mocktail|coffret cadeau bulles|coca-cola|pepsi|red bull|gatorade|powerade|soya|smoothies?|lait d'avoine|colorant a cafe|cremeur|rehausseur|sangria"
               r"|spiritueux|cooler|poppi|cristaux|chocolat chaud|gin|vodka|bubly|perrier|7up|canada dry|ice tea|cremant|mousseux|melange a boisson|lait de poule|orangeade")
_PRET = _rx(r"tofu|tempeh|vege|vegepate|beyond meat|yves|gusta|plante|vegetal|vegetale|vegetalien|vegetariens?|falafels?|hummus|houmous|trempettes?|guacamole|pizzas?|mini pizza|sandwichs?|sous-marins?|sushis?|lasagnes?"
            r"|plats?|mets|repas|poutine|kit|tourtieres?|pates? (?:au poulet|au saumon|a la viande|chinois|swanson|mexicain|imperiaux)|quiches?|sfihas|paella|spanakopita|egg rolls?"
            r"|rouleaux|dumplings?|cassoulet|ragout|salade de|salades? (?:olives|fattouche|cesar au|de pates|de chou|prepare)|coquille|taco|burritos?|taquitos|quesadillas?|samosas?|fajitas|chili|soupes? fraiche|bol|casse-croute|plateaux? (?:kazoku|de (?:celebration|roules|reception|sandwichs?|wraps))|pate plaisirs|prets?-a-manger|bouchees|hors-d'oeuvre")
_EPICERIE = _rx(r"sucre|cassonade|farine|bouillons?|soupes?|sauces?|conserves?|en conserve|legumineuses|lentilles|pois chiches|haricots secs|feves (?:heinz|a table|au lard|bush|clark)|feves"
                r"|huiles?|vinaigres?|vinaigrettes?|mayonnaise|ketchup|moutarde|relish|cornichons?|marinades?|marines|olives?|capres|epices?|assaisonnements?|sel|poivre"
                r"|cereales?|gruau|avoine|granola|melange a|confitures?|tartinades?|beurre d'arachides?|beurre aux|nutella|miel|sirop|compotes?|levure|chapelure|croutons"
                r"|pepites|tahini|shortening|saindoux|graisse|lait (?:evapore|condense|de coco)|tomates? (?:en conserve|unico|primo|aylmer|en des|broyees)|salsa|coulis"
                r"|diner|diners|kraft dinner|croutes? a tarte|pate a|pate feuilletee|garniture|gelatine|sidekicks|feuilles de vigne|antipasto|bruschetta|sumac|menthe seche|mais en creme|vol-au-vent|ail en|harissa|pesto|graines|noix de coco rapee|flocons")
_MAISON = _rx(r"essuie-tout|papier|mouchoirs|serviettes?|detergent|lessive|assouplissant|nettoyants?|savons?|sacs? (?:a|de|pour) (?:ordures|poubelle|congelation|sandwichs?)"
              r"|lave-vitres?|lave-vaisselle|eau de javel|lingettes|couches|shampo+ings?|dentifrice|brosses?|desodorisant|desodorisants|piles|ampoules|chandelles?|litiere"
              r"|nourriture pour|vaisselle|pellicule|aluminium|eponges?|balai|batterie de cuisine|casseroles?|poeles? antiadhesives?|serviettes")

# Rayon « Surgelés »: congelé ET transformé (ou fruits, légumes, desserts). Viandes et poissons nature,
# même congelés, restent avec les viandes et les poissons.
_GELE = _rx(r"surgelee?s?|congelee?s?|creme glacee|cremes glacees|friandises glacees|sorbets?|yogourt glace|sucettes glacees"
            r"|mccain|haagen-dazs|drumstick|popsicle|coolwhip|cool whip|garniture fouettee|desserts? glaces?|croustipoulet|dr\.? oetker|ristorante|delissio|mccain|pogo|toaster strudel"
            r"|swanson|stouffer's|michelina's|lean cuisine|janes|high liner|pinty's|below zero")
_GELE_DEBUT = _rx(r"frites|gaufres?")  # seulement si le nom commence par ce mot
_TRANSFORME = _rx(r"panee?s?|pane|croustillants?|croquettes|pepites de poulet|lanieres de poulet pane|buffalo|la cage|flamingo|pinty's|janes|high liner|prise du jour|tempura|farcis"
                  r"|burgers?|boulettes|pates? (?:au|imperiaux)|tourtieres?|coquilles?|bouchees|ailes de poulet|rondines|plats?|galettes|repas|falafels?|tourtes?|wellington|nids|quiches?|soupe|rouleaux|sandwichs?")
# Mots qui décident peu importe leur place et l'ancienne catégorie
_ABSOLUS = [
    (_rx(r"vege|a base de plantes?(?! silk)|protein(?:es)? a base de plantes"), PRETS, ("Protéines",)),
    (_rx(r"cordon bleu|chili chunky|bouchees de taco|salade de pates kraft|salade de thon rio mare"), EPICERIE, None),
    (_rx(r"pogo|corn dogs|bagel bites"), SURGELES, None),
    (_rx(r"(?:fruits?|legumes?|ananas|tomates?|pommes de terre|haricots|sauce)[a-z' ]* en conserve"), EPICERIE, None),
    (_rx(r"flocons de goberge|pepites de saumon|queues? de langouste|coquilles du pecheur"), POISSONS, None),
    (_rx(r"salade de fruits|cerises de terre|grenadilles?|kumquats?|longanes?"), FRUITS, ("Légumes et fruits",)),
    (_rx(r"mout|cocktail (?:de|aux) legumes|chocolat chaud"), BOISSONS, None),
    (_rx(r"trousses? de repas|plats? d'accompagnement"), EPICERIE, None),
    (_rx(r"diner kraft|pates au fromage"), PATES, None),
    (_rx(r"a salade attitude"), LEGUMES, None),
]
_EXCEPTIONS = [
    (_rx(r"plateaux? (?:de|d')? ?(?:desserts|gateaux)"), DESSERTS),
    (_rx(r"fondue au fromage|fromages fins|plateau (?:de trois fromages|raclette)|cheez whiz|tartinade (?:originale|lactantia)|fromage a la creme"), LAITIERS),
    (_rx(r"boisson(?:s)? (?:de|d'|au|aux) (?:soya|amande|avoine|noix)|cremeur|colorant a cafe|rehausseur|cafe|lait de poule"), BOISSONS),
    (_rx(r"beurre (?:d'|de |d’)?(?:arachides?|amandes?|noix)|beurre aux pois chiches|lait (?:de coco|evapore|condense)|eau de fleur|noix de coco rapee|flocons de noix"), EPICERIE),
    (_rx(r"sauces?(?: en conserve| tomate| a fondue)?|soupes?|bouillons?|vinaigrettes?|melange(?:s)? a (?!eclater)[a-z]+"), None),  # premier mot seulement
    (_rx(r"tartinade au (?:jambon|poulet)"), VIANDES),
]
_ORDRE = [(MAISON, _MAISON), (PRETS, _PRET), (PATES, _PATES), (EPICERIE, _EPICERIE), (PAIN, _PAIN), (DESSERTS, _DESSERT),
          (BOISSONS, _BOISSON), (POISSONS, _POISSON), (VIANDES, _VIANDE), (LAITIERS, _LAITIER), (LEGUMES, _LEGUME), (FRUITS, _FRUIT)]
# rayons possibles selon l'ancienne catégorie (None = tous) et rayon par défaut
_ANCIEN = {
    "Légumes et fruits": ([LEGUMES, FRUITS], LEGUMES),
    "Protéines": ([PRETS, POISSONS, VIANDES, LAITIERS, EPICERIE], VIANDES),
    "Produits laitiers et œufs": ([LAITIERS, BOISSONS], LAITIERS),
    "Épicerie sèche": ([PATES, PAIN, EPICERIE, BOISSONS, DESSERTS, LAITIERS, PRETS, POISSONS, VIANDES], EPICERIE),
    "Collations et desserts": ([DESSERTS, LAITIERS], DESSERTS),
}


def _premier(t, permis):
    best = None
    for rang, (cat, rx) in enumerate(_ORDRE):
        if permis and cat not in permis:
            continue
        m = rx.search(t)
        if m and (best is None or (m.start(), -(m.end() - m.start()), rang) < best[0]):
            best = ((m.start(), -(m.end() - m.start()), rang), cat)
    return best[1] if best else None


# Protéines végétales (avec les viandes) et produits pour bébé (avec la maison)
_VEGETAL = _rx(r"tofu|tempeh|vege|beyond meat|yves|gusta|a base de plantes?|simili-poulet")
_BEBE = _rx(r"bebes?|nourrissons?|couches|preparation pour")


def classify(p, cat, plain):
    """Rayon affiché d'un produit; `plain` = normalisation (minuscules, sans accents) de build_page."""
    if cat in CATEGORIES and cat not in (LAITIERS, DESSERTS):
        return cat
    fin = _famille(p, cat, plain)
    if fin == PRETS and _VEGETAL.search(plain(p)):
        return PROTEINES
    if fin == AUTRES and _BEBE.search(plain(p)):
        return FOYER
    return _REGROUPE.get(fin, fin)


def _famille(p, cat, plain):
    if cat in _FAMILLES and cat not in (LAITIERS, EPICERIE, DESSERTS, AUTRES):
        return cat
    t = plain(p)
    permis, defaut = _ANCIEN.get(cat, (None, AUTRES))
    if _GELE.search(t) or _GELE_DEBUT.match(t):
        nature = cat == "Protéines" and not _TRANSFORME.search(t)
        if not nature:
            return SURGELES
    for rx, c, seulement in _ABSOLUS:
        if rx.search(t) and (seulement is None or cat in seulement):
            return c
    for rx, c in _EXCEPTIONS:
        m = rx.search(t)
        if m and c is None and m.start() == 0:
            return EPICERIE
        if m and c is not None and m.start() < 12 and (cat != "Protéines" or c == VIANDES):
            return c
    return _premier(t, permis) or defaut
