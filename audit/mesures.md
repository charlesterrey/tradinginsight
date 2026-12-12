# Mesures faites pendant l'audit (12/12/2026, v2 après red team)

Les chiffres ci-dessous viennent de données réelles, analysées par les scripts de `audit/probes/`, et sont reproductibles. La v1 contenait des erreurs relevées par la red team « données » ([04-red-team.md](../docs/04-red-team.md)) :
- amendements comptés deux fois ;
- « vice president » compté comme CEO ;
- faux clusters ;
- opérations françaises à plusieurs blocs mal lues.

Les scripts sont corrigés et les chiffres recalculés.

## 1. États-Unis : un trimestre complet de la SEC (T3 2025)

Script : `python3 -I audit/probes/sec_quarter_stats.py <dossier dézippé>`.

| Mesure | v2 (corrigée) | v1 |
|---|---|---|
| Form 4 déposés (hors amendements) | 31 672 | idem |
| Lignes d'achat sur le marché (code P, acquisition) | **4 746** | 4 850 |
| Dépôts contenant un achat | **2 749** | 2 806 |
| dont émetteurs **sans ticker négociable** (fonds non cotés, symbole NONE) | 206 | non vu |
| Sociétés négociables avec au moins un achat | **897** | 969 |
| Délai dernière transaction → dépôt, médiane | 1 jour ouvré | idem |
| Dépôts sous 2 jours ouvrés (jours fériés US exclus) | **95,2 %** | 89,6 % |
| Dépôts tardifs (> 10 jours ouvrés) | 1,7 % | 4,0 % |
| Montant par dépôt, tous déclarants : P25 / médiane / P75 / P90 | 8 750 $ / 47 500 $ / 200 000 $ / 983 000 $ | — |
| **Montant par dépôt, dirigeants et administrateurs (personnes physiques)** : P25 / médiane / P75 / P90 | **10 000 $ / 42 000 $ / 143 000 $ / 469 000 $** | — |
| Dépôts ≥ 100 000 $ par des dirigeants ou administrateurs | **576**, soit environ 9 par jour de bourse | « une quinzaine par jour » |
| Acheteurs distincts (société × déclarant) : administrateurs / CEO / > 10 % / autres dirigeants / CFO | 900 / 326 / 321 / 246 / 151 | comptés par ligne |
| Achats sous plan 10b5-1 (drapeau ou note de bas de page) | 126 sur 2 543, soit **5,0 %** | 4 % |
| Sociétés avec un cluster sur 30 jours, tous déclarants confondus | 390 sur 897 | 429 |
| **Clusters de ≥ 2 personnes physiques** (dirigeants ou administrateurs) | **284 sur 730 sociétés (39 %)** | — |
| **Clusters de ≥ 3 personnes physiques** | **137 sur 730 (19 %)** | — |

**Ce que ça dit**
- **Le volume est gérable** : environ 9 achats par jour de plus de 100 000 $ faits par des personnes physiques dirigeantes. Après score, on peut viser **1 à 5 signaux par jour**.
- **Un cluster de 2 personnes est banal** (39 % des sociétés acheteuses). Il discrimine peu. Le design retient **≥ 3 personnes, ou ≥ 2 dont le CEO ou le CFO**.
- **L'heure exacte de dépôt n'est pas dans ces fichiers**, seulement la date. Pour le backtest, il faut aller la chercher dans l'en-tête EDGAR de chaque dépôt (`acceptance-datetime`). À défaut, on entre au pire moment possible (voir le design, §6).

## 2. France : 200 déclarations de l'AMF (publiées du 27/11 au 11/12/2026)

Script : `python3 -I audit/probes/amf_sample_stats.py <dossier de travail> 200`. La liste et les PDF sont mis en cache : on peut rejouer le script sans nouvelle requête.

| Mesure | v2 (corrigée) | v1 |
|---|---|---|
| Déclarations / opérations | 200 / **222** (13 déclarations contiennent 2 à 6 opérations) | 200 / 200 |
| Sociétés distinctes | 63 | idem |
| Opérations : cessions / acquisitions / souscriptions / donations | 99 / 94 / 12 / 6 | 87 / 81 / 12 / 6 |
| **Acquisitions utiles** (action, sur un marché, prix > 0, hors options et actions gratuites) | **62 déclarations (31 %), 74 opérations** | 67 |
| Acquisitions utiles par jour de publication | **5,6** | « environ 7 » |
| dont par des personnes physiques | **21** (les autres passent par une **holding personnelle** du dirigeant) | non vu |
| Délai transaction → mise en ligne, acquisitions utiles : médiane | **2 jours ouvrés** (82 % sous 3 jours, 3 % au-delà de 10) | 86 % (toutes déclarations) |
| Délai réception → mise en ligne | 0 jour en médiane, 1 jour au plus | idem |
| **Heure de mise en ligne** | **18 h, heure de Paris, pour les 200 déclarations** | non vu |
| Montant par déclaration utile : P25 / médiane / P75 / P90 | 1 300 € / 11 300 € / 368 000 € / 6,5 M€ | 1 500 € / 13 000 € / 384 000 € / 5,6 M€ |
| Déclarations utiles ≥ 100 000 € | **20 sur 11 jours**, soit environ 2 par jour | — |
| Dates de transaction aberrantes (par exemple 2000 ou 2027) | 4, écartées par un contrôle de vraisemblance | non contrôlé |

**Ce que ça dit**
- **La France publie en un seul lot, vers 18 h.** C'est idéal pour un rapport du matin : tout ce qui a été publié la veille est connu avant l'ouverture de 9 h.
- **Le volume utile est faible** : environ 2 achats par jour au-dessus de 100 000 €, beaucoup de petits montants. Sur 4 à 6 ans d'historique, après score, **on aura sans doute moins de 150 événements**. Le test français sera probablement non concluant (voir l'audit).
- **Un spécificité française** : deux tiers des acquisitions passent par une **holding personnelle** du dirigeant (« personne morale liée à X »). Contrairement aux fonds américains à plus de 10 %, il faut **les rattacher au dirigeant**, pas les exclure.

## 3. Limites

- Un trimestre US, deux semaines en France, en décembre : de quoi juger la faisabilité, pas la rentabilité ni la saisonnalité.
- Historique AMF accessible : probablement depuis 2020-2022 seulement (annexe « sources de données »).
- L'API de l'AMF n'est pas documentée et limite le débit. Le script attend 2 secondes entre deux requêtes.
