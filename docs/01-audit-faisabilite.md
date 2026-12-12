# Audit de faisabilité : copier les achats des dirigeants (US + France)

*v2 du 12/12/2026, révisée après une red team à quatre angles ([04-red-team.md](04-red-team.md)). Point de vue adopté : celui du CEO d'une petite société de stratégies quantitatives qui décide s'il investit du temps et de l'argent dans cette stratégie.*

*Information générale, pas un conseil en investissement personnalisé.*

---

## 1. Verdict

**On ne construit pas un système. On lance une expérience courte, plafonnée en temps, dont le premier test ne peut que tuer le projet.**

1. **Techniquement, c'est faisable et peu cher.** Les données US sont gratuites et rapides : 95 % des dépôts arrivent sous 2 jours ouvrés. Les données françaises sont exploitables, publiées en un seul lot vers 18 h, au prix d'un parseur de PDF. Les mesures sont dans [`audit/mesures.md`](../audit/mesures.md).
2. **La rentabilité n'est pas démontrée.**
   - Les rendements historiques (+6 %/an pour Jeng et al. ; 82 pb/mois pondérés par la capitalisation pour les achats « opportunistes » de Cohen et al.) sont mesurés avant 2007, avant frais, souvent depuis la date de transaction.
   - Aucune étude publiée dans une revue à comité de lecture ne mesure, après 2015, ce que gagne un particulier qui copie à la publication, après frais.
   - L'étude la plus récente (Zhao, 2026, v2, micro-capitalisations 2018-2024) trouve une forte réaction le jour de la publication, puis **aucun alpha significatif** pour qui entre après ce premier jour.
3. **Le gain maximal est petit au regard du temps.** Avec 20 000 € investis et 2 % d'avantage net, on gagne 400 €/an. Le projet n'a de sens comme **investissement** que si l'enveloppe est grande (au moins 50 000 €). Sinon, il faut le classer comme **apprentissage**, et le dire.
4. **D'où la nouvelle structure** (détail au §5) :
   - **Étape 1, test éliminatoire** : 15 h au maximum, données gratuites, uniquement les US. Les biais des données gratuites jouent tous **en faveur** de la stratégie. Si elle échoue même ainsi, on arrête, et la conclusion est solide.
   - **Étape 2, test rigoureux** : seulement si l'étape 1 passe. Prix payants sans biais du survivant, contrôles appariés, une seule configuration pré-enregistrée.
   - **Étape 3** : paper trading avec un outil **acheté** avant de construire le temps réel.
   - **La France sort de la feuille de route** tant que les US n'ont pas passé l'étape 2.

> Le vrai concurrent du projet est un ETF monde à 0,2 %/an, détenu sans rien faire et sans impôt avant la vente. La stratégie doit faire mieux que lui **après frais, impôts et temps passé**.

---

## 2. La thèse à tester

| # | Hypothèse | Ce qui la soutient | Ce qui la tuerait |
|---|---|---|---|
| H1 | Un sous-ensemble étroit d'achats bat encore son groupe de comparaison (sociétés de même taille, même tendance récente), **après frais, en entrant après la publication**. Sous-ensemble visé : achats opportunistes, ≥ 3 dirigeants ou CEO/CFO, montant élevé, hors plan 10b5-1. | Cohen, Malloy et Pomorski (2012) : opportunistes 82 pb/mois, routiniers environ 0. Jeng et al. (2003) : achats > 6 %/an. | Étape 1 sous le seuil ; à l'étape 2, une borne basse de l'intervalle de confiance ≤ 0. |
| H3 | L'essentiel de l'effet se joue au premier jour de bourse après la publication. **La vitesse d'entrée compte plus que le scoring.** | Zhao (2026) : réaction concentrée sur 2 à 3 séances, rien de significatif ensuite. Brochet (2010) : réaction à la publication renforcée depuis 2002. | Si le gain se fait dans l'écart à l'ouverture, un particulier ne peut pas le capter. |
| H4 *(nouvelle, issue de la red team)* | Les achats des dirigeants sont plus utiles comme **filtre lent** sur un portefeuille long terme (n'acheter une valeur qu'après un achat significatif de ses dirigeants ; éviter celles où ils vendent massivement) que comme signal de trading à 3-6 mois. | Moins sensible au délai, aux frais et à l'impôt ; tolère un humain lent. | À tester comme variante à l'étape 2, horizon 12 à 36 mois. |
| H2 | La France est moins exploitée que les US. | Peu d'outils grand public couvrent l'AMF. | **Mise en attente** : moins de 150 événements attendus, donc test probablement non concluant. |

**Corrections apportées par la vérification des faits**
- **Clusters** : le chiffre « plus de 2 % le mois suivant » attribué à Alldredge et Blank (2019) est **retiré**. Leur article décrit le comportement des dirigeants qui achètent ensemble, pas un rendement.
- **Zhao (2026)** : il ne prouve pas que « l'avantage a disparu ». Il montre que la réaction se concentre sur le premier jour. Le gradient selon la distance au plus haut sur 52 semaines s'explique surtout par la volatilité.

---

## 3. Faisabilité technique

| Brique | Statut | Preuve |
|---|---|---|
| Historique US 2006-2026 | ✅ Gratuit, structuré (TSV trimestriels SEC) | T3 2025 analysé : 2 749 dépôts d'achat, 897 sociétés négociables |
| **Heure exacte du dépôt US** | ⚠️ **Absente des TSV** (date seulement). Il faut l'en-tête EDGAR de chaque dépôt, ou supposer le pire (entrée à J+2) | Constat de la red team « données » |
| Flux US quasi temps réel | ✅ Flux Atom SEC + XML | Testé |
| Délai de publication US | ✅ Médiane 1 jour ouvré, 95 % sous 2 jours | Mesuré |
| Flag 10b5-1 | ⚠️ Structuré depuis avril 2023 ; avant, dans les notes de bas de page | Vérifié ; 5 % des achats concernés |
| Données France | ⚠️ API BDIF non documentée + un PDF par déclaration, parfois à plusieurs opérations ; historique probablement depuis 2020-2022 | 200 PDF parsés, 222 opérations |
| Délai et heure de publication France | ✅ Médiane 2 jours ouvrés ; **mise en ligne vers 18 h** | Mesuré sur 200 déclarations |
| Prix | ❌ pour décider, ✅ pour éliminer. Yahoo est gratuit mais biaisé (sociétés radiées absentes, capitalisation actuelle seulement). Norgate (630 $/an) ou EODHD (environ 20 $/mois) pour l'étape 2 | Fournisseurs vérifiés |
| Alertes et rapport du matin Telegram | ✅ Trivial | — |

---

## 4. Économie du projet

### Espérance, temps compris

| Scénario | Avantage net / an | Probabilité (jugement) | Gain annuel sur 20 k€ | sur 100 k€ |
|---|---|---|---|---|
| Rien de mieux que l'indice | ≤ 0 % | 50 % | 0 € | 0 € |
| Petit avantage | +1 à +3 % | 35 % | 200 à 600 € | 1 000 à 3 000 € |
| Avantage clair | > +3 % | 15 % | > 600 € | > 3 000 € |

**L'espérance tourne autour de 150 € par an pour 20 000 € investis, et 800 € pour 100 000 €.** En face, il faut compter les heures de travail. D'où deux règles, à valider par Charles :
- **budget temps de l'étude (étapes 1 et 2) : 40 h au maximum**, dont 15 h pour l'étape 1. Dépassement = arrêt, quel que soit l'état d'avancement ;
- **l'enveloppe se fixe avant de commencer.** Sous 50 000 €, le projet est un apprentissage, et on l'assume comme tel.

### Frottements (particulier résident en France)

| Frottement | Ordre de grandeur | Statut |
|---|---|---|
| Écart achat-vente et impact sur les petites capitalisations | **0,5 à 3 %** aller-retour, plus large le jour du signal | à estimer titre par titre |
| Courtage | ~1 $ par ordre (IBKR), 1 à 2 € ailleurs | à vérifier sur les grilles |
| Taxe sur les transactions financières (France, capitalisation > 1 Md€) | 0,4 % à l'achat | loi de finances 2025 ; hausse 2026 non confirmée |
| PFU sur les plus-values | **31,4 %** (CSG relevée par la LFSS 2026) | confirmé |
| ETF de référence | impôt différé jusqu'à la vente | avantage structurel de l'ETF |

---

## 5. Les étapes et leurs portes (fixées avant de voir les résultats)

### Étape 1, test éliminatoire (15 h maximum)
- **Données** : TSV SEC 2017-2026, prix Yahoo, entrée à l'**ouverture du 2e jour de bourse** après la date de dépôt. Sans heure de dépôt, on suppose le pire, ce qui est prudent.
- **Une seule configuration**, écrite avant : achats de dirigeants ou d'administrateurs personnes physiques, hors 10b5-1, ≥ 100 000 $, capitalisation ≥ 50 M$ ; sortie à 3 mois ; comparaison avec l'ETF IWM (Russell 2000).
- **Porte E1** : excès brut moyen par événement, annualisé, **≥ 4 %**, sinon **arrêt**.
- **Pourquoi c'est un test sûr pour éliminer** : les données gratuites gonflent le résultat (biais du survivant, frais ignorés). Un échec est donc concluant. Une réussite, elle, ne prouve rien : elle autorise seulement l'étape 2.

### Étape 2, test rigoureux (25 h maximum, environ 50 € de données)
- **Données** : prix sans biais du survivant (Norgate ou EODHD, un mois d'abonnement) ; heure exacte d'acceptation de chaque dépôt ; capitalisation à la date du signal.
- **Pré-enregistrement** : une configuration primaire unique (`config/score_v1.yaml`, avec ses poids et seuils), figée par un tag git **avant** la première lecture de 2017-2026. Tout le reste est exploratoire et ne peut pas ouvrir la porte.
- **Comparaison** : chaque événement est comparé à des sociétés de même taille, même momentum et même retournement récent, à la même date. Ce n'est plus un indice.
- **Placebos** :
  - sociétés tirées au hasard avec le même profil ;
  - même société à une date sans achat ;
  - achats routiniers, qui doivent donner environ 0.
- **Contrôles** : publication de résultats proche, exclusion de mars-avril 2020 et de 2009, résultats par sous-période (2017-19, 2020-22, 2023-26).
- **Frais** : estimés par titre (écart déduit des plus hauts et plus bas, impact selon la part du volume), puis **doublés** pour le test de robustesse.
- **Statistique** : erreurs-types robustes au chevauchement des positions (bootstrap par blocs mensuels) ; simulation de puissance **avant** la lecture, pour vérifier que la porte est atteignable.
- **Porte E2** : on passe à la suite si les trois conditions sont remplies :
  - la **borne basse de l'intervalle de confiance à 90 % de l'excès net (frais × 2) est positive** ;
  - l'excès central est **≥ 3 %/an après impôt** contre l'ETF ;
  - il est positif sur au moins 2 des 3 sous-périodes.
  Sinon, arrêt. La période 2017-2026 n'est lue qu'une fois : si E2 échoue, on n'ajuste pas et on ne relance pas.

### Étape 3, paper trading opérationnel (3 mois, outil acheté)
- Alertes d'un service existant (Insider Screener, environ 20 $/mois, ou OpenInsider) **ou** du rapport du matin s'il est déjà écrit. On ne construit pas le temps réel avant.
- **Porte E3** : ce n'est **pas un test de performance** (20 à 30 trades ne prouvent rien). C'est un contrôle d'exécution :
  - le prix réellement obtenu à l'ouverture reste à moins de 1 % du prix supposé par le backtest, sur au moins 20 signaux ;
  - les règles de comportement (§6) ont été tenues.

### Étape 4, argent réel, petit
- Enveloppe plafonnée fixée par Charles, positions de taille égale, 10 à 25 lignes.
- **Stop du projet à -25 % de l'enveloppe.** Revue datée à 18 mois contre l'ETF de référence.

---

## 6. Risques comportementaux

Le backtest suppose un robot discipliné. En réalité, c'est un entrepreneur occupé qui passe les ordres.

| Risque | Règle |
|---|---|
| Ordre passé trop tard, sur un cours qui a déjà monté | Une seule fenêtre de décision : **le rapport du matin**. Ordre à cours limité à l'ouverture, limite à +2 % du dernier cours. Non exécuté = ignoré. |
| Sauter un signal ou en surpondérer un « beau » | Taille fixe, pas de dérogation. Toute dérogation est notée dans un journal, visible dans la tour de contrôle. |
| Tenir une baisse de 30 à 50 % sur des petites valeurs | Le backtest montre à l'avance les pires pertes. On n'entre que si on les accepte. |
| Abandon silencieux, fatigue d'alertes | Pas d'alerte instantanée par défaut. Un rapport par jour. Une revue mensuelle de 15 minutes dans la tour de contrôle. |
| Lire le paper trading avec un biais de confirmation | La porte E3 ne juge pas la performance. |

La backtest de l'étape 2 inclut une variante « humain » : entrée retardée d'un jour et 30 % des signaux non exécutés.

---

## 7. Concurrence : construire ou acheter

- **US** : données gratuites, lues par tout le monde au même moment. Aucun avantage d'information ni de vitesse possible.
- **France** : Insider Screener (environ 19 à 39 $/mois) couvre l'AMF ; MarketScreener et FinancialReports.eu agrègent aussi.
- **ETF** : NFO (Guggenheim / Invesco) a probablement été liquidé début 2020. Direxion KNOW a changé d'indice. Aucune performance contre l'indice n'a été trouvée. Ce n'est pas une preuve.
- **Décision** :
  - **construire ce qu'on ne peut pas acheter**, c'est-à-dire la mesure honnête de la stratégie (étapes 1 et 2), et la tour de contrôle qui suit **notre** performance ;
  - **acheter le reste tant que le test n'est pas passé** : les alertes d'un service existant pour l'étape 3 ;
  - le pipeline temps réel maison ne se justifie qu'après E3.

---

## 8. Cadre légal
- **Usage personnel** : aucun problème. Les déclarations sont publiques.
- **Ne rien diffuser à des tiers** sans avis d'un avocat en droit financier : recommandations d'investissement (article 20 de MAR), statut de conseiller (CIF). L'AMF a sanctionné en 2022 et en janvier 2026.
- **Données** : la SEC est du domaine public. La réutilisation de la BDIF n'a pas de licence explicite. Yahoo est réservé à un usage personnel.
- **Le programme ne passe jamais d'ordre.**

## 9. Ce qui reste incertain
1. La performance post-2017 à la publication : c'est l'objet des étapes 1 et 2.
2. Le taux 2026 de la taxe sur les transactions financières (Légifrance).
3. La profondeur de l'historique AMF et la pérennité de son API.
4. Les chiffres de Jeng et al. sur la vitesse de l'effet (« 1/4 en 5 jours ») et l'étude française HAL : non vérifiés dans le texte.
