# Contexte pour Claude : tradinginsight

Projet personnel de Charles, sans rapport avec TerraGrow : rien ne va dans SharePoint. Répondre en français.

## Où on en est
- Audit et design v2 terminés le 12/12/2026, après une red team à quatre angles. Lire dans l'ordre :
  1. `docs/01-audit-faisabilite.md` ;
  2. `docs/04-red-team.md` ;
  3. `docs/02-design.md` ;
  4. `docs/05-tour-de-controle.md` ;
  5. `docs/03-decisions.md`.
- **Étape 1 terminée le 12/12/2026 : porte E1 échouée** (+3,73 %/an brut contre IWM, seuil 4 %). Voir `results/e1.md`. Règle pré-enregistrée : arrêt du projet ; ne pas relancer 2017-2026 avec une autre configuration. Variante E2 (opportunistes, 2009-2016, tag `cfg-e2`) également échouée : `results/e2.md`. **Projet arrêté définitivement** ; 2009-2026 est désormais lu, ne plus tester de variante sur ces données.

## Règles du projet
- **Aucun ordre de bourse** passé par le programme. Il alerte, Charles décide.
- **Aucune diffusion** des alertes à des tiers sans avis juridique.
- **Budget temps** : 15 h pour l'étape 1, 25 h pour l'étape 2. Tenir le compte des heures dans `docs/03-decisions.md`. Dépassement = arrêt, à signaler.
- **Pré-enregistrement** : configuration de score dans `config/score_vN.yaml`, figée par un tag git avant le test, jamais réécrite. 2017-2026 n'est lu qu'une fois.
- Entrée simulée **après la mise en ligne** de la déclaration. Sans heure connue, entrée à J+2.
- **Ne rien construire en avance d'étape** (voir le tableau du §2 de `docs/02-design.md`). La France et la tour de contrôle n'arrivent pas avant leur étape.
- **SEC** : User-Agent avec contact lu dans `.env`, moins de 10 requêtes par seconde. Pas d'heure de dépôt dans les TSV : la prendre dans l'en-tête EDGAR.
- **AMF** : API BDIF non documentée (`https://bdif.amf-france.org/back/api/v1/informations?typesInformation=DD&from=&size=`, PDF via `/back/api/v1/documents/<path>`), une requête toutes les 2 à 3 secondes, cache. PDF à plusieurs opérations. Holdings personnelles à rattacher au dirigeant.
- Secrets dans `.env`, jamais commités. Téléchargements dans `data/` (ignoré par git), lus avec `python3 -I`.
- Un chiffre mesuré s'écrit avec sa source ; un chiffre de mémoire se dit comme tel.
