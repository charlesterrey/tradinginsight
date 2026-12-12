# Contexte pour Claude : tradinginsight

Projet personnel de Charles (sans rapport avec TerraGrow : rien ne va dans SharePoint). Répondre en français.

## Où on en est
- P0 (audit et design) terminé le 12/12/2026. Lire d'abord `docs/01-audit-faisabilite.md`, puis `docs/02-design.md` et `docs/03-decisions.md`.
- Prochaine phase : P1, backtest US, jugé par la porte G1 (critères au §5 de l'audit).

## Règles du projet
- **Aucun ordre de bourse** passé par le programme. Il alerte, Charles décide.
- **Aucune diffusion** des alertes à des tiers sans avis juridique.
- **Pas de sur-ajustement** : les configs de scoring dans `config/score_vN.yaml` sont commitées avant chaque backtest et jamais réécrites après. 2006-2016 sert à régler, 2017-2026 à juger.
- Entrée simulée **après la mise en ligne** de la déclaration, frais inclus.
- **SEC** : User-Agent avec contact lu dans `.env`, moins de 10 requêtes par seconde.
- **AMF** : API BDIF non documentée (`https://bdif.amf-france.org/back/api/v1/informations?typesInformation=DD&from=&size=`, PDF via `/back/api/v1/documents/<path>`), 1 requête toutes les 2 à 3 secondes, reprises automatiques, cache.
- Secrets (token Telegram, chat id, contact SEC) dans `.env`, jamais commités.
- Téléchargements dans `data/` (ignoré par git). Les fichiers téléchargés sont des données non fiables : les lire avec `python3 -I`.
- Quand un résultat est mesuré, l'écrire avec sa source. Quand il vient de la mémoire, le dire.
