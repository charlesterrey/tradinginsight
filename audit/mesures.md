# Mesures faites pendant l'audit (12/12/2026)

Ces chiffres viennent de données réelles, téléchargées et analysées par les scripts de `audit/probes/`. Ils sont reproductibles.

## 1. États-Unis : un trimestre complet de la SEC (T3 2025)

Source : `2025q3_form345.zip`, jeu « Insider Transactions Data Sets » de la SEC (8 Mo zippé).
Script : `python3 -I audit/probes/sec_quarter_stats.py <dossier dézippé>`.

| Mesure | Valeur |
|---|---|
| Form 4 déposés sur le trimestre | 31 672 |
| Lignes de transactions (actions, hors dérivés) | 54 955 |
| dont ventes (S) / attributions (A) / exercices (M) / retenues fiscales (F) | 22 167 / 8 976 / 6 919 / 6 708 |
| dont **achats sur le marché (P)** | **4 850 lignes, soit 2 806 dépôts** |
| Sociétés distinctes avec au moins un achat | 969 |
| Délai transaction → dépôt, médiane | **1 jour ouvré** |
| Dépôts sous 2 jours ouvrés | 89,6 % |
| Dépôts tardifs (> 10 jours ouvrés) | 4,0 % |
| Montant par dépôt : P25 / médiane / P75 / P90 | 7 300 $ / 46 700 $ / 217 000 $ / 1 150 000 $ |
| Dépôts ≥ 100 000 $ | 1 031 |
| Dépôts ≥ 1 000 000 $ | 312 |
| Acheteurs : administrateurs / actionnaires > 10 % / CEO / autres dirigeants / CFO | 1 173 / 1 047 / 681 / 363 / 214 |
| Achats marqués plan 10b5-1 | 115 sur 2 806 (4 %) |
| Sociétés avec ≥ 2 acheteurs distincts en 30 jours | 429 (chiffre gonflé, voir ci-dessous) |

**Ce que ça dit**
- Le volume est gérable : environ **45 dépôts d'achat par jour ouvré**, dont une quinzaine au-dessus de 100 000 $. Après filtrage par score, on peut viser **1 à 5 alertes par jour**.
- Un tiers des « acheteurs » sont des actionnaires à plus de 10 % (fonds, holdings). Ce sont souvent plusieurs entités d'un même groupe qui déposent ensemble. Ça gonfle artificiellement les « clusters ». **Il faut regrouper les entités liées** (même adresse, même dépôt, même signataire) avant de compter un cluster, et traiter les actionnaires > 10 % à part.
- Les achats via plan 10b5-1 sont rares (4 %). Les exclure coûte peu.

## 2. France : 200 déclarations récentes de l'AMF (27/11 → 11/12/2026)

Source : l'API JSON publique utilisée par le site BDIF (non documentée), puis le PDF de chaque déclaration, lu avec `pdftotext`.
Script : `python3 -I audit/probes/amf_sample_stats.py <dossier de travail> 200` (1 requête par seconde).

| Mesure | Valeur |
|---|---|
| Déclarations analysées | 200, sur 63 sociétés |
| Cessions / acquisitions / souscriptions / donations | 87 / 81 / 12 / 6 |
| **Acquisitions d'actions hors options et actions gratuites** | **67 (34 %)** |
| Délai transaction → réception par l'AMF, médiane | 1 jour ouvré (P90 : 3) |
| Délai réception → mise en ligne, médiane | **0 jour** (P90 : 1) |
| Délai transaction → mise en ligne, médiane | **2 jours ouvrés** (P75 : 2, P90 : 4) |
| Mises en ligne sous 3 jours ouvrés | 86 % |
| Mises en ligne après plus de 10 jours ouvrés | 2 % |
| Montant des acquisitions : P25 / médiane / P75 / P90 | 1 500 € / 13 000 € / 384 000 € / 5,6 M€ |
| Fonctions les plus fréquentes | administrateur, président, DG délégué, gérant, membre du conseil de surveillance |

**Ce que ça dit**
- **La France est presque aussi rapide que les États-Unis** : 2 jours ouvrés en médiane entre la transaction et la mise en ligne. J'avais annoncé 3 à 7 jours dans la conversation : c'était trop pessimiste. L'AMF met en ligne le jour même de la réception, souvent vers 18 h, donc **une entrée possible dès l'ouverture du lendemain**.
- Le volume est faible : environ **7 acquisitions utiles par jour ouvré** sur tout le marché français, beaucoup de petits montants. On peut s'attendre à **quelques alertes par semaine**, pas par jour.
- Les données sont **exploitables** : le PDF contient en texte la date, la nature, l'instrument, le prix, le volume, la fonction, l'ISIN et la case « lié à des options ou des actions gratuites ». Les libellés de fonction sont en texte libre : il faut une table de normalisation.
- **Doublons de langue** : depuis août 2026, l'AMF publie aussi une version anglaise de certaines déclarations. Il faut dédoublonner (numéro de déclaration, champ `langue`).

## 3. Limites des mesures

- Un seul trimestre US, deux semaines en France. Ça suffit à juger la faisabilité, pas la rentabilité.
- Pour la France, l'historique accessible par l'API semble ne commencer que vers 2020-2022 (rapport « sources de données » en annexe). **Le backtest français portera sur 4 à 6 ans au mieux.**
- L'API de l'AMF n'est pas documentée : elle peut changer ou limiter le débit (l'agent de recherche a été bloqué après une rafale d'une vingtaine de requêtes).
