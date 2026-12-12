# tradinginsight

Suivre les achats d'actions des dirigeants de sociétés cotées (États-Unis : Form 4 de la SEC ; France : déclarations à l'AMF). Mesurer ce que ces signaux rapportent vraiment, puis, seulement si c'est concluant, piloter une stratégie avec un rapport du matin sur Telegram et une tour de contrôle web.

**Statut (12/12/2026) : l'étape 1, test éliminatoire, a échoué** (excès brut annualisé de +3,73 % contre IWM, pour un seuil de 4 % ; voir [results/e1.md](results/e1.md)). Une dernière variante (achats « opportunistes », hors échantillon 2009-2016) a aussi échoué ([results/e2.md](results/e2.md)). **Projet arrêté.**

## En une minute

- **Faisable** : oui, à coût quasi nul. SEC : 95 % des dépôts sous 2 jours ouvrés. AMF : publication en un lot vers 18 h, médiane de 2 jours ouvrés, PDF lisibles.
- **Rentable** : **non démontré**. Les rendements historiques sont mesurés avant 2007, avant frais. L'étude la plus récente ne trouve aucun alpha significatif pour qui entre après le premier jour de publication.
- **Donc une expérience plafonnée, en étapes** :
  1. **test éliminatoire**, 15 h, données gratuites : il ne peut que tuer le projet ;
  2. **test rigoureux**, 25 h, environ 50 € de données ;
  3. **paper trading** 3 mois ;
  4. **argent réel**, petit.
  Arrêt dès qu'une porte n'est pas franchie, ou dès que les 40 h sont dépassées.
- **Pilotage** :
  - un **rapport du matin à 7 h 45**, seule fenêtre de décision ;
  - une **tour de contrôle web façon TradingView**, à partir de l'étape 3 ([maquette](docs/maquette/tour-de-controle.html)).
- **Jamais** : d'ordre passé automatiquement, ni de diffusion des alertes à des tiers.

## Documents

| Fichier | Contenu |
|---|---|
| [docs/01-audit-faisabilite.md](docs/01-audit-faisabilite.md) | Verdict, thèse, économie, étapes et portes, risques comportementaux, concurrence, cadre légal |
| [docs/02-design.md](docs/02-design.md) | Ce qu'on construit à chaque étape, modèle de données, protocole de backtest, scoring |
| [docs/03-decisions.md](docs/03-decisions.md) | Décisions prises et questions ouvertes |
| [docs/04-red-team.md](docs/04-red-team.md) | Les quatre red teams et l'arbitrage, critique par critique |
| [docs/05-tour-de-controle.md](docs/05-tour-de-controle.md) | Tour de contrôle web et rapport du matin Telegram |
| [docs/maquette/tour-de-controle.html](docs/maquette/tour-de-controle.html) | Maquette cliquable, données fictives (ouvrir dans un navigateur) |
| [results/e1.md](results/e1.md) | Résultat de l'étape 1 : verdict de la porte E1, couverture des prix, limites |
| [audit/mesures.md](audit/mesures.md) | Mesures sur données réelles (1 trimestre SEC, 200 déclarations AMF), v2 corrigée |
| [audit/probes/](audit/probes/) | Scripts de mesure, bibliothèque standard Python |
| [audit/annexes/](audit/annexes/) | Rapports de recherche : littérature (avec erratum), sources de données, concurrence, droit et fiscalité |

## Reproduire l'étape 1

Mettre un contact dans `.env` (voir `.env.example`), puis :

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python -I src/e1_backtest.py all
```

Les téléchargements (SEC, environ 400 Mo, et cours Yahoo) sont mis en cache dans `data/`. Les étapes de prix refusent de tourner si `config/e1.yaml` diffère de la version taguée `cfg-e1`.

## Reproduire les mesures de l'audit

Données SEC (un trimestre) :

```bash
curl -A "tradinginsight <votre-contact>" -O https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/2025q3_form345.zip
```

```bash
unzip 2025q3_form345.zip -d sec_2025q3 && python3 -I audit/probes/sec_quarter_stats.py sec_2025q3
```

Échantillon AMF (nécessite `pdftotext`, une requête toutes les 2 secondes) :

```bash
python3 -I audit/probes/amf_sample_stats.py ./amf_pdfs 200
```

*Information générale, pas un conseil en investissement personnalisé.*
