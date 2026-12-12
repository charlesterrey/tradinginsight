# Journal des décisions et questions ouvertes

## Décisions prises

| Date | Décision | Raison |
|---|---|---|
| 12/12/2026 | On copie les **achats** sur le marché des dirigeants, pas leurs ventes | Les ventes prédisent peu |
| 12/12/2026 | Entrée simulée **après la mise en ligne**, jamais à la date de transaction | Sinon le backtest est gonflé |
| 12/12/2026 | Le programme **ne passe aucun ordre** | Charles décide et exécute |
| 12/12/2026 | Pas de diffusion des alertes à des tiers | Risque réglementaire (article 20 de MAR, statut CIF) |
| 12/12/2026 | Code dans ce dépôt GitHub, hors SharePoint | Projet personnel |
| 12/12/2026 *(red team)* | **Étape 1 éliminatoire (15 h, gratuite) avant tout le reste** | Les données gratuites gonflent le résultat : un échec est concluant |
| 12/12/2026 *(red team)* | **Budget temps de l'étude : 40 h au maximum.** Dépassement = arrêt | Le gain maximal est petit |
| 12/12/2026 *(red team)* | Une configuration primaire unique, figée par un tag git ; 2017-2026 lu une seule fois | Éviter les tests multiples et le sur-ajustement |
| 12/12/2026 *(red team)* | **France mise en attente** (étape 5, optionnelle) | Moins de 150 événements attendus : test non concluant par construction |
| 12/12/2026 *(red team)* | Paper trading avec un outil **acheté** ; pipeline temps réel maison seulement après la porte E3 | Construire seulement ce qu'on ne peut pas acheter |
| 12/12/2026 *(red team)* | Règles de comportement écrites, journal des dérogations | Le backtest suppose un robot discipliné |
| 12/12/2026 *(Charles)* | **Tour de contrôle web façon TradingView + rapport du matin Telegram à 7 h 45** ; aucun signal d'achat en instantané | Pilotage et historique de performance ; une seule fenêtre de décision par jour |
| 12/12/2026 | La tour de contrôle arrive à l'étape 3, quand il y a une performance à suivre ; à l'étape 2, seul l'écran Backtests existe, en rapport statique | Une belle interface sur une stratégie non prouvée donnerait une fausse impression de pilotage |

## Questions pour Charles

**Avant l'étape 1 (bloquantes)**
1. **Contact pour la SEC** : quelle adresse e-mail mettre dans le User-Agent (fichier `.env`, jamais commité) ? Une adresse dédiée est préférable.
2. **Enveloppe** : quel montant maximum serait un jour alloué à cette stratégie ? Sous 50 000 €, on classe le projet comme apprentissage.
3. **Budget temps** : 40 h au total pour les étapes 1 et 2, d'accord ?

**Avant l'étape 2**
4. Environ 50 € pour un mois de prix sans biais du survivant (Norgate ou EODHD) : d'accord ?

**Avant l'étape 3**
5. Compte-titres ou PEA ? Quel courtier est déjà ouvert ?
6. Un petit serveur à environ 5 €/mois avec accès privé (Tailscale) pour le rapport du matin et la tour de contrôle : d'accord ?
7. Insider Screener (environ 20 $/mois) pendant les 3 mois de paper trading, ou rapport du matin maison US uniquement ?

## Points à revérifier sur source officielle
- Taux 2026 de la taxe sur les transactions financières (Légifrance, CGI art. 235 ter ZD).
- Mentions légales de la BDIF sur la réutilisation.
- Chiffres de Jeng et al. sur la vitesse de l'effet ; étude française HAL hal-02998232 ; rendements des clusters (Kang, Kim et Wang, 2018).
- Licence de TradingView Lightweight Charts au moment de l'intégrer (mention de TradingView demandée).

## Compte des heures

Budget : 15 h pour l'étape 1, 25 h pour l'étape 2. Dépassement = arrêt, à signaler.

| Date | Étape | Travail | Heures | Cumul étape 1 |
|---|---|---|---|---|
| 12/12/2026 | 1 | Lecture de la passation, `config/e1.yaml`, `src/e1_backtest.py`, environnement, tests synthétiques (13 h 34 - 13 h 50) | 0,3 | 0,3 |
