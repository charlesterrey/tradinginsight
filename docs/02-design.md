# Design : ce qu'on construit, dans quel ordre

*v2 du 12/12/2026, après red team. Le design suit les étapes de l'[audit](01-audit-faisabilite.md) (§5) : on ne construit une brique que si l'étape précédente a passé sa porte. L'interface de pilotage et le rapport du matin sont décrits dans [05-tour-de-controle.md](05-tour-de-controle.md).*

## 1. Principes

1. **Mesurer avant d'alerter.** Le backtest est le premier produit.
2. **Le programme alerte, Charles décide.** Aucun ordre n'est passé automatiquement.
3. **Pré-enregistrement.** Chaque configuration de scoring est un fichier versionné (`config/score_vN.yaml`), figé par un tag git avant d'être testé. On ne réécrit jamais une version déjà testée. La période 2017-2026 n'est lue qu'une fois.
4. **Une table commune aux deux pays.** Le scoring, le backtest, les alertes et la tour de contrôle ne savent pas d'où vient une déclaration.
5. **Construire ce qu'on ne peut pas acheter**, acheter le reste tant que le test n'est pas passé.
6. **Respect des sources.**
   - SEC : User-Agent avec contact, moins de 10 requêtes par seconde.
   - AMF : une requête toutes les 2 à 3 secondes, reprises automatiques.
   - Tout est mis en cache.
7. **Budget temps** : 15 h pour l'étape 1, 25 h pour l'étape 2. Dépassement = arrêt.

## 2. Ce qu'on construit à chaque étape

| Étape | On construit | On ne construit pas encore |
|---|---|---|
| **1. Test éliminatoire** (15 h) | Lecture des TSV SEC 2017-2026 → événements → prix Yahoo → **un notebook ou script unique** et une page de résultat | base de données, France, alertes, interface |
| **2. Test rigoureux** (25 h) | Ingestion SEC propre (SQLite), heure d'acceptation, résolution des entités, prix payants, appariement, placebos, rapport HTML de backtest (premier écran de la tour de contrôle) | France, temps réel |
| **3. Paper trading** (3 mois) | Rapport du matin Telegram, **à partir des données SEC du jour**. Suivi des positions fictives. Tour de contrôle v1. | ingestion AMF (Insider Screener en dépannage si on veut la France) |
| **4. Argent réel** | Tour de contrôle complète, journal des dérogations, supervision | — |
| **5. (option) France** | Ingestion AMF, normalisation des fonctions et des holdings, test descriptif | — |

## 3. Vue d'ensemble (cible, étape 4)

```text
 SEC (TSV + Atom/XML + en-têtes EDGAR)      AMF BDIF (JSON + PDF)  ← étape 5
                 │                                   │
           ingest/sec.py                       ingest/amf.py
                 └────────────┬──────────────────────┘
                              ▼
          normalize.py → filings, transactions (une ligne par opération)
                              ▼
          resolve.py → émetteurs datés, groupes d'entités, rôles normalisés
                              ▼
          events.py → événements (clusters) avec date d'entrée sans anticipation
                              ▼
          prices.py (Yahoo → Norgate / EODHD) + features.py + score.py
              ┌───────────────┼──────────────────────┐
              ▼               ▼                      ▼
         backtest/       digest/ (rapport       web/ (tour de contrôle)
         (rapports)      du matin Telegram)     lit la même base SQLite
```

## 4. Modèle de données (SQLite)

| Table | Contenu | Clé |
|---|---|---|
| `issuers` | société, pays, CIK / ISIN / LEI, statut négociable (exclut `NONE`, fonds non cotés) | `issuer_id` |
| `issuer_symbols` | ticker avec dates de validité (les tickers changent et sont recyclés) | `(issuer_id, symbol, valid_from)` |
| `insiders` | personne ou entité, nom normalisé, `groupe_id` (fonds d'un même groupe ; holding française rattachée à son dirigeant) | `insider_id` |
| `filings` | source, n° (accession SEC, n° AMF), **horodatage d'acceptation ou de mise en ligne (UTC + heure locale)**, version (original ou amendement), lien, hash du document brut, `parser_version` | `filing_id` |
| `filing_versions` | amendements 4/A et « modifications » AMF, qui remplacent l'original | `(filing_id, version)` |
| `transactions` | une ligne par opération : date, nature normalisée, quantité, prix, devise, détention après, 10b5-1, lien options / actions gratuites, `natural_key` (hash stable) | `natural_key` |
| `roles` | rôle normalisé par déclarant et dépôt : `CEO`, `CFO`, `CHAIR`, `OTHER_OFFICER`, `DIRECTOR`, `OWNER_10PCT`, `RELATED` | `(filing_id, insider_id)` |
| `events` | événement d'achat sur une société, ancré sur le premier achat, fenêtre de 30 jours | `event_id` |
| `event_members` | dépôts qui composent l'événement | `(event_id, filing_id)` |
| `prices` | cours quotidiens (ouverture, plus haut, plus bas, clôture, volume), source | `(symbol, date, source)` |
| `fundamentals` | titres en circulation à la date (XBRL de la SEC) → capitalisation à la date du signal | `(issuer_id, date)` |
| `signals` | événement × version de config : caractéristiques, score, décision | `(event_id, config_version)` |
| `digests` / `alerts` | rapports et alertes envoyés | — |
| `positions` | positions fictives ou réelles, prix d'entrée obtenu, échéance, sortie | `position_id` |
| `deviations` | journal des dérogations aux règles | — |
| `runs` | journal d'exécution des collecteurs (compteurs, erreurs) | — |

**Règle anti-anticipation** : la date d'entrée d'un événement est celle de la **mise en ligne du dépôt qui rend le signal vrai**. Par exemple, la publication du 3e dirigeant pour un cluster de 3, jamais celle du premier.

## 5. Normalisation : pièges confirmés par la red team

| Piège | Traitement |
|---|---|
| Amendements 4/A (2 % des achats du trimestre testé) | remplacent l'original, jamais comptés deux fois |
| Lignes P de type D (cession) | exclues |
| « Vice president » lu comme « president » | retrait des formes VP / SVP / EVP avant de chercher le CEO ; CFO testé en premier |
| Fonds d'un même groupe comptés comme acheteurs distincts | regroupement par co-déclaration, signataire et nom normalisé ; revue manuelle des gros groupes ; actionnaires > 10 % exclus du score |
| Émetteurs sans ticker négociable (7,5 % des dépôts d'achat) | statut « non négociable », exclus |
| Prix absent ou en note (montant 0) | exclus du montant, signalés |
| Flag 10b5-1 absent avant avril 2023 | recherche dans les notes de bas de page |
| Déclaration AMF à plusieurs opérations (6,5 %) | **une ligne par bloc** |
| Opérations AMF hors marché, prix 0, actions de performance | exclues (lieu « Hors plateforme », prix nul, nature exacte « Acquisition ») |
| Holdings personnelles françaises (2/3 des acquisitions) | rattachées au dirigeant, rôle hérité |
| Dates de transaction aberrantes | rejetées hors de [réception − 120 jours, réception] et comptées |
| Jours fériés | calendriers US et Euronext |
| Devises | montants convertis en euros au cours du jour pour le score |

## 6. Protocole de backtest (étape 2)

1. **Univers** : événements qui passent les exclusions ; capitalisation et volume **calculés à la date du signal**.
2. **Entrée primaire** : ouverture de la première séance qui suit l'acceptation du dépôt. Sans heure connue : ouverture de J+2.
3. **Robustesse** : entrée un jour plus tard. On publie l'écart entre les deux (la décroissance de l'avantage), avec son erreur-type.
4. **Sortie primaire** : 3 mois. Les autres horizons sont montrés sous forme de **courbe d'excès cumulé de J+1 à J+250**, pas comme un optimum.
5. **Comparaison** : portefeuille de sociétés appariées (décile de taille × momentum 12-1 × rendement du mois précédent), même date. Régression complémentaire sur des facteurs standards (Fama-French 5 + momentum + retournement court terme).
6. **Placebos** :
   - 1 000 tirages de sociétés au même profil ;
   - dates aléatoires pour la même société ;
   - achats routiniers et sous le seuil de score.
7. **Frais** : écart estimé titre par titre (méthode de Corwin-Schultz à partir des plus hauts et plus bas), plus un impact en racine carrée de la participation au volume. Résultats à frais × 1, × 2 et × 3.
8. **Sorties de cote** : dernier cours connu, puis -100 % si faillite, -30 % si la cause est inconnue. On compte les trades sans prix de sortie.
9. **Portefeuille réaliste** : capital fixe, 25 lignes au maximum, signaux refusés quand le portefeuille est plein (tri par score, puis tirage reproductible), trésorerie au taux sans risque. Taille ≤ 1 % du volume quotidien en dollars.
10. **Variante « humain »** : entrée retardée d'un jour, 30 % des signaux non exécutés.
11. **Variante H4 (filtre lent)** : détention de 12 à 36 mois, entrée seulement sur clusters forts.
12. **Statistique** : bootstrap par blocs mensuels ; simulation de puissance avant la lecture ; erreurs groupées par date et par émetteur dans l'étude d'événements.
13. **Livrable** : un rapport HTML (`reports/backtest_<date>_<config>.html`) qui se termine par le verdict de la porte. C'est aussi le premier écran de la tour de contrôle.

## 7. Scoring v1 (à figer à l'étape 2, avec tous les poids)

| Caractéristique | Règle | Statut de la justification |
|---|---|---|
| Fonction | CEO / CFO > autre dirigeant > administrateur ; actionnaires > 10 % exclus | consensus partiel (non confirmé en Allemagne) |
| Cluster | ≥ 3 personnes, ou ≥ 2 dont le CEO ou le CFO, sur 30 jours | 2 personnes = 39 % des sociétés, peu discriminant (mesuré) |
| Opportuniste | pas d'achat le même mois calendaire les 3 années précédentes | Cohen et al. (2012), confirmé |
| Montant | log du montant ; part de la détention existante | intuition |
| Contexte de cours | baisse sur 6 mois, distance au plus haut sur 52 semaines | **inspiré de Zhao (2026), dont la période recoupe la période de test** : testé aussi sans |
| Déjà monté | pénalité si le cours à l'alerte dépasse de plus de 10 % le prix payé | — |
| Exclusions | 10b5-1, options et actions gratuites, non négociable, capitalisation < 50 M$, volume < 100 000 $/jour | — |

**Garde-fou** : le score complet doit battre un score simple (opportuniste + cluster seulement). Sinon, c'est du sur-ajustement et on garde le simple.

## 8. Exécution

| Option | Pour | Contre | Choix |
|---|---|---|---|
| Petit serveur (environ 5 €/mois) | cron fiable, SQLite persistante, IP française (utile pour l'AMF), héberge la tour de contrôle | 5 €/mois, à maintenir | **étapes 3 et 4** |
| Mac de Charles | gratuit | s'arrête quand le Mac dort | **étapes 1 et 2** |
| GitHub Actions | gratuit | disque non persistant, pas d'interface | non retenu |

## 9. Structure du dépôt (cible)

```text
tradinginsight/
├── README.md, CLAUDE.md
├── docs/            audit, design, décisions, red team, tour de contrôle, maquette
├── audit/           mesures, sondes, rapports de recherche
├── config/          score_vN.yaml, roles.yaml, frais.yaml, regles_comportement.yaml
├── src/tradinginsight/
│   ├── ingest/      sec.py (puis amf.py)
│   ├── normalize.py, resolve.py, events.py, prices.py, features.py, score.py
│   ├── backtest/    events_study.py, portfolio.py, placebo.py, report.py
│   ├── digest/      morning.py, telegram.py
│   └── web/         application de la tour de contrôle
├── tests/           fixtures réelles : 4/A, multi-blocs AMF, dates aberrantes, prix 0, hors plateforme
├── data/            cache, ignoré par git
└── reports/         rapports de backtest
```

## 10. Supervision (étapes 3 et 4)
- Aucun Form 4 nouveau pendant 4 heures ouvrées US : alerte.
- Nombre de déclarations du jour à plus de 3 écarts-types de la normale : alerte.
- Plus de 2 % de documents avec un champ clé non extrait : alerte.
- Rapprochement trimestriel entre le flux du jour et les TSV de la SEC.
- Toutes ces alertes s'affichent dans l'écran « Santé » de la tour de contrôle et en bas du rapport du matin.
