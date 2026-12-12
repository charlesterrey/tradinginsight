# Red team du 12/12/2026 et arbitrage

Quatre red teams indépendantes ont relu l'audit et le design v1. Chacune a reçu les documents, pas mes conclusions :

| Red team | Angle | Critiques |
|---|---|---|
| Méthode quantitative | pièges du backtest, calibrage des portes | 18 (4 bloquantes) |
| Données et code | bugs des sondes, modèle de données ; chiffres recalculés | 22 (6 bloquantes) |
| Avocat du diable | logique business, coût d'opportunité, comportement | 10 (3 bloquantes) |
| Vérification des faits | sources primaires en ligne | 14 affirmations vérifiées |

Verdicts d'arbitrage :
- **Retenue** : le dossier est modifié ;
- **Adaptée** : retenue sous une autre forme ;
- **Rejetée** : avec la raison.

## Le conflit principal, et comment il est tranché

Deux red teams tirent dans des directions opposées :
- **la red team quantitative** veut plus de rigueur avant toute décision : prix payants sans biais, appariement, placebos, heure exacte des dépôts. Plus de travail.
- **l'avocat du diable** veut moins de travail. Le gain maximal (environ 400 €/an sur 20 000 €) ne justifie pas 3 semaines. Il propose un test rapide de 48 h.

**Arbitrage : un test en deux temps, construit sur une asymétrie.**

Les données gratuites (Yahoo, sans les sociétés radiées, sans frais réalistes, sans heure de dépôt) **gonflent** le résultat.
- Un test rapide sur ces données **ne peut pas prouver** que la stratégie marche.
- Il **peut prouver** qu'elle ne marche pas : si elle échoue même avantagée, c'est concluant.

D'où :
- **Étape 1, éliminatoire** : 15 h, gratuit, une seule configuration. Elle peut seulement arrêter le projet.
- **Étape 2, rigoureuse** : 25 h, environ 50 € de données. Tout l'arsenal de la red team quantitative, seulement si l'étape 1 passe.

L'avocat du diable obtient le plafond de temps et l'arrêt rapide ; la red team quantitative obtient la rigueur là où elle décide.

## Arbitrage, critique par critique

### Méthode quantitative

| # | Critique | Verdict | Ce qui change |
|---|---|---|---|
| Q1 | La porte G1 (3 %/an, t ≥ 2, 150 trades) est incohérente : avec 25 % de volatilité d'écart, t ≈ 0,4 pour un vrai alpha de 3 % sur 10 ans | **Retenue** | Porte E2 exprimée en intervalle de confiance (borne basse > 0 avec frais × 2) + seuil économique ; simulation de puissance avant la lecture |
| Q2 | Tests multiples : « la meilleure configuration fixée à l'avance » est une contradiction | **Retenue** | Une configuration primaire unique, figée par un tag git ; le reste est exploratoire |
| Q3 | Pas d'heure de dépôt dans les TSV de la SEC : anticipation | **Retenue** | Étape 1 : entrée à J+2 (pire cas). Étape 2 : heure d'acceptation depuis l'en-tête EDGAR |
| Q4 | Yahoo : biais du survivant, capitalisation actuelle seulement | **Retenue** | Yahoo sert seulement à éliminer ; prix payants et capitalisation datée à l'étape 2 ; règle de sortie de cote |
| Q5 | Russell 2000 inadapté aux micro-capitalisations | **Retenue** | Sociétés appariées (taille × momentum × retournement) ; facteurs en complément |
| Q6 | Pas de placebo | **Retenue** | Trois placebos pré-enregistrés |
| Q7 | Achats concentrés après les publications de résultats | **Retenue** | Variable « jours depuis les résultats » et variante d'exclusion |
| Q8 | Frais trop optimistes, ouverture non exécutable | **Retenue** | Écart estimé par titre, impact, frais × 2 et × 3, ordre limité, taille ≤ 1 % du volume |
| Q9 | Score inspiré de Zhao, dont la période recoupe celle du test | **Retenue** | Testé avec et sans ces règles ; le score complet doit battre un score simple |
| Q10 | Découpage temporel fragile (2008, COVID) | **Retenue** | Trois sous-périodes ; avec et sans 2009 et mars-avril 2020 ; une seule lecture |
| Q11 | Positions qui se chevauchent, choix quand le portefeuille est plein | **Retenue** | Règle déterministe, bootstrap par blocs |
| Q12 | Horizon optimisé a posteriori | **Retenue** | Horizon primaire 3 mois ; courbe d'excès de J+1 à J+250 |
| Q13 | Entrée « clôture du jour 1 » irréaliste pour un particulier | **Retenue** | Supprimée ; on garde l'ouverture et l'ouverture + 1 jour |
| Q14 | Probabilités subjectives sans espérance | **Retenue** | Espérance chiffrée dans l'audit, §4 |
| Q15 | G2 France probablement indécidable | **Retenue** | France mise en attente (étape 5, optionnelle) |
| Q16 | Mesures sur un seul trimestre | **Adaptée** | Limite affichée ; l'étape 1 utilise 2017-2026 |
| Q17 | Le seuil de 3 % n'a pas de source | **Retenue** | Présenté comme une exigence économique, pas comme un résultat attendu |
| Q18 | G1 avant impôt alors que l'ETF diffère l'impôt | **Retenue** | Seuil de E2 exprimé après impôt contre l'ETF |

### Données et code

| # | Critique | Verdict | Ce qui change |
|---|---|---|---|
| D-A1 | Amendements 4/A comptés dans les achats | **Retenue** | Corrigé dans la sonde ; chiffres recalculés |
| D-A2 | « vice president » compté CEO | **Retenue** | Expression régulière, CFO testé en premier |
| D-A3 | Acheteurs comptés par ligne | **Retenue** | Comptage par couple (société, déclarant) |
| D-A4 | Faux clusters (fonds d'un même groupe) | **Retenue** | Clusters stricts : 284 sociétés à 2 personnes, 137 à 3 ; le score retient ≥ 3, ou ≥ 2 avec le CEO ou le CFO |
| D-A5 | Délais : première transaction, sans jours fériés | **Retenue** | Dernière transaction, jours fériés US ; 95,2 % sous 2 jours |
| D-A6 | Montants à 0 | **Retenue** | Exclus et comptés |
| D-A7 | 10b5-1 : notes de bas de page ignorées | **Retenue** | Ajoutées : 5,0 % |
| D-A8 | Émetteurs sans ticker | **Retenue** | 206 dépôts exclus, statut « non négociable » |
| D-A9 | AMF : déclarations à plusieurs opérations mal lues | **Retenue** | Une ligne par opération (222 pour 200 déclarations) |
| D-A10 | AMF : hors marché et prix 0 dans les acquisitions | **Retenue** | Filtre strict : 62 déclarations utiles, 74 opérations |
| D-A11 | Délai mesuré sur toutes les déclarations | **Retenue** | Mesuré sur les acquisitions : 82 % sous 3 jours |
| D-A12 | Fonction mal extraite ; holdings | **Retenue** | Constat nouveau : 2/3 des acquisitions françaises passent par une holding personnelle, à rattacher au dirigeant |
| D-A13 | Doublons de langue non vérifiés | **Adaptée** | Pas de doublon dans l'échantillon (PDF bilingues) ; contrôle maintenu dans le design |
| D-A14 | Devises, jours fériés français | **Retenue** | Conversion en euros, calendrier Euronext |
| D-B1 | Pas d'horodatage dans les TSV | **Retenue** | = Q3 ; nouveau constat : l'AMF publie tout vers 18 h |
| D-B2 | Clé d'événement non définie, anticipation possible | **Retenue** | Tables `events` et `event_members` ; entrée à la publication du dépôt qui rend le signal vrai |
| D-B3 | Résolution d'entités non implémentable telle quelle | **Retenue** | Règles concrètes + revue manuelle des gros groupes |
| D-B4 | Tickers historiques | **Retenue** | Table `issuer_symbols` datée |
| D-B5 | Idempotence, amendements | **Retenue** | `natural_key`, `filing_versions` |
| D-B6 | Cache et reproductibilité | **Retenue** | Document brut + hash + `parser_version` ; la sonde AMF met déjà sa liste en cache |
| D-B7 | Supervision | **Retenue** | Écran « Santé » et dernière ligne du rapport du matin |
| D-B8 | Seuils « $ / € » ambigus | **Retenue** | Conversion en euros |

### Avocat du diable

| # | Critique | Verdict | Ce qui change |
|---|---|---|---|
| A1 | Le coût en temps n'est jamais comparé au gain | **Retenue** | Espérance chiffrée ; « apprentissage » assumé sous 50 000 € d'enveloppe |
| A2 | Pas de budget temps ni de plan de sortie | **Retenue** | 15 h + 25 h, dépassement = arrêt |
| A3 | Il existe un test bien moins cher (OpenInsider + notebook en 48 h) | **Adaptée** | Étape 1 éliminatoire en 15 h. Elle part des TSV de la SEC plutôt que d'OpenInsider : la sonde les lit déjà, ils couvrent 2006-2026 avec les rôles, et l'export historique d'OpenInsider n'est pas garanti |
| A4 | Construire plutôt qu'acheter : justification faible | **Retenue** | Étape 3 avec un outil acheté ; pipeline temps réel seulement après E3 |
| A5 | La France est un coût sans rendement | **Retenue** | France en étape 5, optionnelle |
| A6 | Risques comportementaux absents | **Retenue** | Section dédiée de l'audit ; rapport du matin comme seule fenêtre de décision ; variante « humain » dans le backtest |
| A7 | Portes G3 et G4 inapplicables | **Retenue** | E3 devient un contrôle d'exécution ; E4 reçoit un stop à -25 % et une revue datée |
| A8 | Pas de règles de taille de position | **Retenue** | Taille fixe, 25 lignes au plus, ≤ 1 % du volume |
| A9 | Fiscalité non hiérarchisée | **Retenue** | Seuil après impôt contre l'ETF |
| A10 | Probabilités sans calcul d'espérance | **Retenue** | = Q14 |
| Alternative | Achats des dirigeants comme filtre lent sur un portefeuille long terme | **Retenue comme H4** | Variante testée à l'étape 2 |

### Vérification des faits

| Affirmation | Verdict | Correction |
|---|---|---|
| Zhao (2026) | Existe ; v2 du 24/09/2026 ; « pas d'alpha après le jour 1 » confirmé ; gradient expliqué par la volatilité | « soutient H3 », pas « l'avantage a disparu » |
| Cohen et al., 82 pb/mois | Confirmé, pondéré par la capitalisation | Précisé |
| Jeng et al., > 6 %/an | Confirmé ; « 1/4 en 5 jours » non retrouvé en source primaire | Marqué non vérifié |
| **Alldredge et Blank, clusters à +2 %** | **Faux ou non étayé** | **Retiré** |
| Études récentes sur la copie après frais | Aucune étude publiée dans une revue à comité de lecture | Écrit tel quel |
| PFU 31,4 % | Confirmé (LFSS 2026), plus-values mobilières comprises | Source corrigée |
| Taxe sur les transactions 0,4 % | Nuancé : hausse 2026 non confirmée | Inchangé, à vérifier sur Légifrance |
| AMF : 20 000 €, 3 jours ouvrés | Confirmé ; version anglaise publiée sous 2 jours | Ajouté |
| SEC : 2 jours, 10b5-1 | Confirmé | — |
| ETF NFO, INSD, KNOW | Contradictoire | Reformulé, sans conclusion |

## Ce qui n'a pas été retenu

- **Payer les données dès l'étape 1** (red team quantitative) : inutile pour éliminer, puisque l'erreur va dans le sens favorable. Retenu pour l'étape 2.
- **Abandonner tout de suite au vu de Zhao** (piste implicite de l'avocat du diable) : Zhao porte sur des micro-capitalisations, ne mesure pas les achats opportunistes ni les clusters, et la vérification des faits montre qu'il ne prouve pas la disparition de l'avantage. Un test à 15 h vaut le coût.

## Ajout demandé par Charles pendant la revue

L'interface de pilotage façon TradingView et le rapport du matin sont décrits dans [05-tour-de-controle.md](05-tour-de-controle.md). Ils intègrent deux critiques :
- **A6** : une seule fenêtre de décision par jour, aucun signal d'achat en instantané ;
- **D-B7** : un écran de santé du système.
