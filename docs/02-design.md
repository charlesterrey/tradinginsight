# Design : ce qu'on construit, dans quel ordre

*12/12/2026. Ce design découle de l'[audit](01-audit-faisabilite.md). Il est organisé autour des portes G1 à G4 : on ne construit une brique que si la précédente a passé sa porte.*

## 1. Principes

1. **Mesurer avant d'alerter.** Le backtest est le premier produit, pas un à-côté.
2. **Le programme alerte, Charles décide.** Aucun ordre de bourse n'est passé automatiquement.
3. **Pas de sur-ajustement.** Les règles de scoring sont versionnées dans `config/` et commitées avant chaque backtest. Toute modification crée une nouvelle version (`score_v2.yaml`) ; on ne réécrit jamais une version déjà testée.
4. **Une seule table de déclarations pour les deux pays.** Le scoring, le backtest et les alertes ne savent pas d'où vient une déclaration.
5. **Respect des sources.**
   - SEC : User-Agent avec contact, moins de 10 requêtes par seconde.
   - AMF : 1 requête toutes les 2 à 3 secondes, reprises automatiques.
   - On met en cache tout ce qui est déjà téléchargé.
6. **Coût nul en V1.** Python, SQLite, bibliothèques open source.

## 2. Vue d'ensemble

```text
            ┌───────────────────┐      ┌────────────────────┐
            │ SEC                │      │ AMF (BDIF)          │
            │ - TSV trimestriels │      │ - liste JSON        │
            │ - flux Atom + XML  │      │ - PDF par décl.     │
            └─────────┬─────────┘      └──────────┬─────────┘
                      ▼                            ▼
              ingest/sec.py                 ingest/amf.py
                      └──────────┬─────────────────┘
                                 ▼
                        normalize.py  → table `transactions` (format commun)
                                 ▼
                  resolve.py  (émetteur → ticker ; entités liées ; fonctions)
                                 ▼
          prices.py (Yahoo en V1, Norgate / EODHD en V2) → table `prices`
                                 ▼
                  features.py + score.py (config/score_vN.yaml)
                       ┌─────────┴──────────┐
                       ▼                    ▼
                 backtest/              alerts/telegram.py
            (étude d'événements,      + positions.py (suivi des
             portefeuille, rapport)      positions « copiées »)
```

## 3. Modèle de données (SQLite)

| Table | Contenu | Clé |
|---|---|---|
| `issuers` | société : pays, CIK ou ISIN, ticker(s) avec dates de validité, capitalisation | `issuer_id` |
| `insiders` | personne ou entité : nom normalisé, groupe d'entités liées | `insider_id` |
| `filings` | une déclaration : source, n° (accession SEC ou n° AMF), dates de dépôt et de mise en ligne (avec l'heure), langue, lien source | `filing_id` |
| `transactions` | une ligne d'opération : date, nature normalisée (`BUY_OPEN_MARKET`, `SELL`, `GRANT`, `OPTION_EXERCISE`…), quantité, prix, devise, montant, détention après, plan 10b5-1, lien options ou actions gratuites | `(filing_id, seq)` |
| `roles` | fonction normalisée par déclaration : `CEO`, `CFO`, `CHAIR`, `OTHER_OFFICER`, `DIRECTOR`, `OWNER_10PCT`, `RELATED_PERSON` | `(filing_id, insider_id)` |
| `prices` | cours quotidiens ajustés (ouverture, clôture, volume) | `(ticker, date)` |
| `signals` | une ligne par événement d'achat retenu, avec ses caractéristiques, son score et la version de config | `signal_id` |
| `alerts` | alertes envoyées (pas de doublon) | `signal_id` |
| `positions` | positions déclarées prises par Charles (saisies à la main ou par commande Telegram), échéance de sortie | `position_id` |

**Point clé : un « événement » n'est pas un dépôt.** Plusieurs dépôts d'une même société sur quelques jours forment un seul événement (fenêtre de 30 jours). L'événement agrège les acheteurs distincts, après regroupement des entités liées, et le montant total. C'est ce qui évite de compter dix fois le même fonds.

## 4. Normalisation et pièges connus

| Piège | Traitement |
|---|---|
| Amendements SEC (4/A) | remplacent le dépôt d'origine, on ne les compte pas deux fois |
| Fonds ou holdings qui déposent à plusieurs (actionnaires > 10 %) | regroupement par adresse, signataire et dépôt commun ; catégorie à part, exclue du score par défaut |
| Flag 10b5-1 absent avant avril 2023 | recherche « 10b5-1 » dans les notes de bas de page (`FOOTNOTES.tsv`) |
| Déclarations AMF en double (version française et anglaise) | dédoublonnage par numéro de déclaration et `langue = FR` |
| Fonctions AMF en texte libre (« président directeur général de l'emetteur », « director on the board »…) | table de correspondance `config/roles_fr.yaml`, avec revue des libellés inconnus |
| Personnes étroitement liées (conjoint, holding du dirigeant) | rattachées au dirigeant, rôle `RELATED_PERSON` |
| Opérations AMF hors marché (souscription, donation, échange, actions gratuites) | exclues : on ne garde que `Acquisition` d'`Action`, sur un marché, sans lien avec des options |
| Tickers qui changent, sociétés radiées | ticker daté dans `issuers` ; en V1, signalement des trous de prix et du biais du survivant |
| Dépôts tardifs (> 10 jours) | conservés, mais marqués ; testés à part dans le backtest |

## 5. Scoring v1 (à figer avant le backtest)

Le score est une somme pondérée de caractéristiques simples. Les poids initiaux viennent de la littérature, pas des données : on évite ainsi de les régler sur le passé.

| Caractéristique | Règle | Justification |
|---|---|---|
| Fonction | CEO/CFO > président/autre dirigeant > administrateur ; actionnaire > 10 % exclu | consensus de la littérature (pas confirmé en Allemagne) |
| Cluster | nombre d'acheteurs distincts en 30 jours (1, 2, ≥ 3) | Alldredge et Blank (2019) |
| Opportuniste | pas d'achat le même mois calendaire les 3 années précédentes | Cohen, Malloy et Pomorski (2012) |
| Montant | log du montant ; bonus si ≥ 100 000 $ / € ; part de la détention existante | intuition « mettre sa peau en jeu » |
| Contexte de cours | baisse sur 6 mois ; distance au plus haut sur 52 semaines | Zhao (2026), Lakonishok et Lee (2001) |
| Taille | petites et moyennes capitalisations favorisées, mais plancher de liquidité | effet concentré sur les petites valeurs |
| Déjà monté | pénalité si le cours à l'alerte dépasse le prix payé par le dirigeant de plus de 10 % | le signal est consommé |
| Exclusions | plan 10b5-1, options et actions gratuites, capitalisation < 50 M$, volume quotidien < 100 000 $ | inachetable ou non informatif |

## 6. Protocole de backtest

1. **Univers** : tous les événements d'achat qui passent les exclusions.
2. **Entrée** : trois variantes, toujours postérieures à la **mise en ligne** :
   - (a) ouverture de la séance suivante ;
   - (b) clôture de cette séance ;
   - (c) ouverture de la séance d'après.
   Les dépôts SEC après 16 h ET et les mises en ligne AMF après 17 h 30 sont décalés d'un jour.
3. **Sortie** : durées fixes de 5 jours, 1, 3, 6 et 12 mois. Variante « sortie si deux dirigeants ou plus vendent ».
4. **Frais** :
   - courtage ;
   - demi-écart achat-vente estimé selon la capitalisation (par exemple 0,5 % sous 300 M$, 0,15 % entre 300 M$ et 2 Md$, 0,05 % au-delà) ;
   - taxe sur les transactions financières de 0,4 % sur les achats français éligibles.
5. **Mesures** :
   - **étude d'événements** : rendement en excès de l'indice de même taille, moyenne, médiane, distribution ;
   - **portefeuille en temps calendaire** : positions de taille égale, maximum 25 lignes ; rendement annualisé, volatilité, pire perte, alpha contre un modèle à facteurs (marché, taille, valeur, momentum) ;
   - **ventilations** : par tranche de score, rôle, cluster, taille, année ; avant et après 2017 ; part du gain venant des 10 meilleurs trades.
6. **Garde-fous** :
   - 2006-2016 pour régler, 2017-2026 pour juger ;
   - nombre de configurations testées noté dans le rapport (plus on en teste, plus le seuil doit être exigeant) ;
   - biais du survivant annoncé tant qu'on est sur Yahoo.
7. **Livrable** : un rapport HTML (`reports/backtest_<date>_<config>.html`) qui se termine par le verdict de la porte G1.

## 7. Alertes Telegram (après G1)

Une alerte par événement au-dessus du seuil validé :

```text
🇺🇸 ACME Corp (ACME) · score 82/100
CEO + CFO ont acheté 1,2 M$ en 6 jours (cluster de 2)
Prix payé : 14,20 $ · cours actuel : 14,65 $ (+3,2 %)
Capitalisation 640 M$ · volume moyen 3,1 M$/jour
Transaction 09/12 · publiée 10/12 21:40
Durée de détention cible : 6 mois → sortie vers le 10/06
Source : <lien SEC>
```

- Pas de doublon. Un résumé quotidien est optionnel.
- Commandes simples : `/pris ACME 14.70` enregistre une position, `/positions` les liste.
- Alertes de suivi : un dirigeant de la société revend ; échéance de détention atteinte ; la collecte d'une source est cassée.

## 8. Exécution

| Option | Pour | Contre | Choix |
|---|---|---|---|
| Petit serveur (environ 5 €/mois) | cron fiable, SQLite persistante, IP française (utile pour l'AMF) | 5 €/mois, un serveur à tenir | **recommandé** |
| GitHub Actions | gratuit, rien à administrer | disque non persistant, cron parfois en retard, IP hors de France | dépannage |
| Mac de Charles | gratuit | s'arrête quand le Mac dort | pour le développement seulement |

Fréquence : toutes les 15 à 60 minutes pour les US (le flux Atom est léger), toutes les heures pour l'AMF.

## 9. Structure du dépôt

```text
tradinginsight/
├── README.md                 synthèse et navigation
├── CLAUDE.md                 contexte et règles pour les sessions Claude
├── docs/                     audit, design, décisions
├── audit/                    mesures, sondes, rapports de recherche
├── config/                   score_vN.yaml, roles_fr.yaml, frais.yaml
├── src/tradinginsight/
│   ├── ingest/  (sec.py, amf.py)
│   ├── normalize.py, resolve.py, prices.py
│   ├── features.py, score.py
│   ├── backtest/  (events.py, portfolio.py, report.py)
│   └── alerts/  (telegram.py, positions.py)
├── tests/                    parseurs (fixtures SEC et PDF AMF réels), score, frais
├── data/                     cache local, ignoré par git
└── reports/                  rapports de backtest
```

## 10. Feuille de route

| Phase | Contenu | Livrable | Porte | Effort estimé |
|---|---|---|---|---|
| P0 | Audit et design | ce dossier | ✅ fait | — |
| P1 | Ingestion SEC historique, prix Yahoo, scoring v1 figé, backtest US | rapport de backtest US | **G1** | 1 à 2 semaines |
| P2 | Ingestion AMF (historique et courant), normalisation des fonctions, backtest France | rapport de backtest France | **G2** | 1 semaine |
| P3 | Flux temps réel US et France, alertes Telegram, serveur, paper trading 3 mois | journal du paper trading | **G3** | 3 à 4 jours, puis 3 mois d'attente |
| P4 | Argent réel, enveloppe plafonnée, revue à 12 mois | bilan contre l'ETF de référence | **G4** | suivi |
| P5 (option) | Prix sans biais du survivant (Norgate ou EODHD), autres pays (Allemagne, Royaume-Uni) | — | si G1 est prometteur mais incertain | — |
