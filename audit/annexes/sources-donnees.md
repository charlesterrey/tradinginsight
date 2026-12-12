# Annexe : sources de données

*Rapport de recherche produit le 12/12/2026 par un agent de recherche (appels réels et recherches web). Légende : [V] vérifié par un appel ou une page lue ; [M] mémoire ou source secondaire, à confirmer.*

## 1. SEC EDGAR

### Historique : « Insider Transactions Data Sets » [V]
- Page : https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets
- Fichiers : `https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/AAAAqN_form345.zip`. Certains trimestres récents sont sous `/files/datastandardsinnovation/data/...` : récupérer les liens depuis la page.
- Couverture : 2006q1 à 2026q3 (83 fichiers), trimestriels.
- Tables : SUBMISSION, REPORTINGOWNER, NONDERIV_TRANS, NONDERIV_HOLDING, DERIV_TRANS, DERIV_HOLDING, FOOTNOTES, OWNER_SIGNATURE.
- Champs utiles : `FILING_DATE`, `ISSUERCIK`, `ISSUERTRADINGSYMBOL`, `DOCUMENT_TYPE`, `AFF10B5ONE` ; `TRANS_DATE`, `TRANS_CODE`, `TRANS_SHARES`, `TRANS_PRICEPERSHARE`, `TRANS_ACQUIRED_DISP_CD`, `SHRS_OWND_FOLWNG_TRANS`, `TRANS_TIMELINESS` ; `RPTOWNER_RELATIONSHIP`, `RPTOWNER_TITLE`.
- `AFF10B5ONE` n'existe que dans les jeux 2023-2025 ; avant, chercher « 10b5-1 » dans `FOOTNOTES.tsv`.
- Données « telles que déposées », sans garantie d'exactitude de la SEC.

### Quasi temps réel [V]
- Flux Atom : `https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=4&owner=include&count=40&output=atom`. Chaque Form 4 y apparaît deux fois (émetteur et déclarant) : dédoublonner par numéro d'accession.
- `https://data.sec.gov/submissions/CIK##########.json` : par émetteur, avec `acceptanceDateTime`.
- Index quotidiens : `https://www.sec.gov/Archives/edgar/daily-index/`.
- Recommandation : flux Atom toutes les 15 à 60 minutes, puis le XML de chaque dépôt.

### Règles d'accès [V]
- 10 requêtes par seconde au maximum, User-Agent déclaré avec un nom et un e-mail.

### Flag 10b5-1 [V]
- Case obligatoire sur les Form 4 et 5 depuis le 1er avril 2023 ; la date d'adoption du plan est en texte libre.

### Ticker ↔ CIK [V]
- `https://www.sec.gov/files/company_tickers.json` : sociétés actuelles seulement. Pour les radiées, utiliser `ISSUERCIK` et le symbole d'époque.

## 2. France : AMF (article 19 de MAR)

### API JSON non documentée [V]
- `GET https://bdif.amf-france.org/back/api/v1/informations?typesInformation=DD&size=N&from=K` : `total` (28 612 déclarations au 12/12/2026) et `result[]` avec `numero`, `datePublication`, `dateMiseEnLigne`, `langue`, `societes[].raisonSociale`, `documents[].path`.
- Filtre de dates `DateDebut=AAAA-MM-JJ&DateFin=AAAA-MM-JJ` : fonctionne (155 résultats du 01 au 11/12/2026, 355 en janvier 2022).
- PDF : `https://bdif.amf-france.org/back/api/v1/documents/<path>`, texte extractible avec `pdftotext`. Contenu : déclarant et fonction, émetteur, ISIN, date, lieu, nature, instrument, prix, volume, lien avec des options ou actions gratuites, date de réception.
- Depuis août 2026, certaines déclarations sont aussi publiées en anglais : dédoublonner.
- Profondeur de l'historique : 2022 observé, 0 résultat avant 2020 dans les tests. Non concluant, car des requêtes ont échoué.

### Limites et risques [V]
1. Endpoint ni documenté ni officiel : il peut changer sans préavis.
2. Échecs après une rafale d'une vingtaine de requêtes : il faut un débit très bas et des reprises automatiques.
3. Un acteur tiers (Apify) affirme que l'API refuse les IP non françaises [M]. L'accès a fonctionné depuis la machine de test.
4. Pagination non documentée ; `total` plafonné à 10 000 sur certaines requêtes.

### Autres pistes
- API info-financière (DILA) : https://www.info-financiere.gouv.fr/api/explore/v2.0. Présence des déclarations de dirigeants **non confirmée**.
- data.gouv.fr liste un jeu « Transactions des dirigeants publiées par l'AMF » (ID 58ffa37ac751df1633491606), sans organisation ni fraîcheur vérifiées.
- Seuil de déclaration : 20 000 € cumulés par année civile [M]. Délai : 3 jours ouvrés.

## 3. Autres pays [M]
- Royaume-Uni : notifications PDMR via les RNS et le National Storage Mechanism de la FCA, sans API simple.
- Allemagne : « Directors' Dealings » de la BaFin, en HTML avec export, sans API officielle.

## 4. Prix pour le backtest

| Source | Prix | Radiées US | Euronext Paris | Vérifié |
|---|---|---|---|---|
| Yahoo (chart v8) | gratuit | non (biais du survivant) | oui | oui |
| Stooq | gratuit | — | — | **inutilisable en script (anti-bot)** |
| Alpha Vantage | gratuit, 25 requêtes/jour | non [M] | partiel [M] | oui |
| Norgate | 630 $/an (Platinum), 787,50 $/an (Diamond) | **oui** | non | oui |
| Sharadar (Nasdaq Data Link) | environ 99 à 499 $/an | oui [M] | non | non |
| EODHD | 19,99 $/mois (EOD All-World) | oui (flag `delisted`) | oui ; radiées non confirmées | oui |
| Tiingo | environ 50 $/mois | oui [M] | limité [M] | non |
| Polygon | à partir de 29 $/mois | oui [M] | non | non |
| Databento | à l'usage | oui [M] | non | non |

- ISIN → ticker : OpenFIGI (`POST https://api.openfigi.com/v3/mapping`), testé sans clé. Filtrer `exchCode == "FP"` et `securityType == "Common Stock"`.

## 5. Fournisseurs de données insiders déjà nettoyées

| Fournisseur | API | Prix | France |
|---|---|---|---|
| OpenInsider | non (HTML) | gratuit | non |
| Finnhub | oui | gratuit incertain | non [M] |
| FMP | oui | environ 75 $/mois [M] | non [M] |
| Quiver | oui | 25 $/mois (annuel) | non [M] |
| InsiderScreener | oui | à partir de 49 $/mois | Europe ; France non confirmée par cet agent |
| 2iQ, Smart Insider | — | institutionnel | oui [M] |

Utilité : valider nos parseurs sur un échantillon, pas bâtir le produit dessus.

## 6. Hébergement
- GitHub Actions : 2 000 minutes/mois gratuites (privé compris). Un job horaire d'une minute consomme environ 720 minutes/mois. Disque non persistant, cron parfois retardé.
- Petit serveur : environ 4 à 6 €/mois, cron fiable, SQLite persistante.

## 7. Telegram
- Environ 1 message par seconde par conversation, 20 par minute dans un groupe.

## Recommandation
- **V1 (environ 0 €)** : jeux trimestriels SEC + flux Atom ; BDIF à débit très bas + `pdftotext` ; OpenFIGI ; prix Yahoo (biais annoncé) ; SQLite + Telegram ; petit serveur.
- **V2** : Norgate (US) et EODHD (Paris), après vérification de la couverture des radiées ; recoupement de la France avec une source commerciale ; supervision.
