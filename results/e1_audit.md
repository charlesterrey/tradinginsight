# E1, audit du paramétrage et pistes restantes (12/12/2026)

Le verdict E1 (échec, +3,73 %/an contre IWM, seuil 4 %) **ne change pas**. Ce document vérifie qu'il ne vient pas d'une erreur de réglage.
Chiffres détaillés : `results/e1_diagnostic.md` (script `src/e1_diagnostic.py`), `results/e1_indices.md`.

## Le paramétrage tient

| Doute | Vérification | Conclusion |
|---|---|---|
| Achats faisant partie de la rémunération (attributions, options, actions gratuites) | Seul le code P (achat, acquisition) est retenu ; les attributions (A), exercices d'options (M) et dons (G) sont exclus par construction | Pas de contamination |
| Code P qui n'est pas un achat en bourse (souscription à une IPO, à un placement privé) | Notes de bas de page : 232 événements (1,8 %) citent une offre ; 580 un plan salarié ; 241 une conversion | Sans eux : +3,56 %/an. Le problème ne vient pas de là |
| Achats programmés 10b5-1 | Case du formulaire depuis 2023, mention dans les notes avant : 3 à 6 % des dépôts exclus chaque trimestre, sur toute la période | Filtre actif sur 2017-2026 |
| Mauvaise référence | S&P 500 : +1,96 %/an ; Nasdaq-100 : −4,26 %/an | IWM est déjà la référence la plus favorable |
| Entrée trop tardive | Entrée au 2e jour après le dépôt, ce qu'un particulier peut réellement faire. La littérature (Zhao 2026) situe l'essentiel de la réaction au jour 1 | Choix réaliste ; l'alpha du jour 1 n'est pas captable |

## Ce qui reste plausible (littérature, non testé proprement)

- **Achats « opportunistes »** (Cohen, Malloy et Pomorski, JF 2012, 1986-2007) : un dirigeant est routinier s'il achète le même mois calendaire plusieurs années de suite. Opportunistes : +82 pb/mois pondéré par la capitalisation ; routiniers : environ 0. C'est le seul filtre bien documenté qu'E1 n'applique pas.
- Clusters, CEO/CFO, achats après forte baisse : chiffres non vérifiés ou fragiles.
- Les sous-groupes de `e1_diagnostic.md` (CEO/CFO +6 %/an, déclarations tardives +9 %/an) ont été regardés **après** les données : ce sont des pistes, pas des résultats.

## Si l'on veut une dernière chance, sans tricher

1. Écrire et taguer une **seule** variante, choisie dans la littérature et non dans nos chiffres : achats opportunistes au sens de Cohen et al., le reste d'E1 inchangé.
2. La tester **une fois** sur 2009-2016, période jamais lue (fichiers SEC disponibles depuis 2006 T1 ; 2006-2008 sert d'historique pour classer les dirigeants), avec un seuil plus dur pour tenir compte des essais déjà faits (t ≥ 3, Harvey, Liu et Zhu 2016).
3. Si elle passe : paper trading 12 mois avant tout argent réel. Si elle échoue : arrêt définitif.

Coût estimé : 3 à 5 h. Probabilité de succès faible : 2009-2016 contient la reprise post-crise, favorable, et les coûts restent à payer.
