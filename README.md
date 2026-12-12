# tradinginsight

Suivre les achats d'actions des dirigeants de sociétés cotées (États-Unis : Form 4 de la SEC ; France : déclarations à l'AMF). Mesurer ce que ces signaux rapportent vraiment, puis, seulement si c'est concluant, recevoir des alertes Telegram.

**Statut : phase P0 terminée (audit de faisabilité et design). Rien n'est encore construit.**

## En une minute

- **Faisable** : oui, à coût quasi nul. Données SEC gratuites et rapides (médiane 1 jour ouvré). Données AMF accessibles et exploitables (médiane 2 jours ouvrés, détail dans des PDF texte).
- **Rentable** : **non démontré**. L'effet historique (+4 à 10 %/an) est mesuré depuis la date de transaction, avant frais. Les études récentes, du point de vue d'un particulier qui entre à la publication, trouvent peu ou pas d'avantage après le premier jour.
- **Décision** : construire d'abord un backtest rigoureux, avec des critères d'arrêt fixés à l'avance (porte G1). Les alertes, la France et le serveur ne viennent qu'ensuite.
- **Jamais** : d'ordre passé automatiquement, ni de diffusion des alertes à des tiers.

## Documents

| Fichier | Contenu |
|---|---|
| [docs/01-audit-faisabilite.md](docs/01-audit-faisabilite.md) | Verdict, thèse, économie, critères d'arrêt, concurrence, cadre légal |
| [docs/02-design.md](docs/02-design.md) | Architecture, modèle de données, scoring v1, protocole de backtest, alertes, feuille de route |
| [docs/03-decisions.md](docs/03-decisions.md) | Décisions prises et questions ouvertes |
| [audit/mesures.md](audit/mesures.md) | Mesures sur données réelles (1 trimestre SEC, 200 déclarations AMF) |
| [audit/probes/](audit/probes/) | Scripts de mesure, bibliothèque standard Python uniquement |
| [audit/annexes/](audit/annexes/) | Rapports de recherche : littérature, sources de données, concurrence, droit et fiscalité |

## Reproduire les mesures

Données SEC (un trimestre) :

```bash
curl -A "tradinginsight <votre-contact>" -O https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/2025q3_form345.zip
```

```bash
unzip 2025q3_form345.zip -d sec_2025q3 && python3 -I audit/probes/sec_quarter_stats.py sec_2025q3
```

Échantillon AMF (nécessite `pdftotext`) :

```bash
python3 -I audit/probes/amf_sample_stats.py ./amf_pdfs 200
```

*Information générale, pas un conseil en investissement personnalisé.*
