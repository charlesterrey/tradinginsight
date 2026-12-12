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
| 12/12/2026 | Config `e1` ajustée avant le tag (nouveau chemin SEC à partir de 2026T2 ; titres non ordinaires exclus : actions de préférence, dette, bons), après lecture des seuls dépôts, sans aucun prix | Erreurs de données vues sur les dépôts (achats d'obligations à 10 000 $ le titre) |
| 12/12/2026 | **Porte E1 : échec.** Excès brut moyen annualisé de +3,73 % contre IWM (seuil 4 %), 12 752 événements, couverture des prix de 78,7 % ([results/e1.md](../results/e1.md)) | Règle pré-enregistrée : **arrêt du projet**. Données gratuites favorables et frais ignorés : l'échec est concluant |
| 12/12/2026 | La tour de contrôle arrive à l'étape 3, quand il y a une performance à suivre ; à l'étape 2, seul l'écran Backtests existe, en rapport statique | Une belle interface sur une stratégie non prouvée donnerait une fausse impression de pilotage |
| 12/12/2026 *(Charles)* | Audit du paramétrage d'E1 : code P seul (rémunération exclue), souscriptions et plans salariés marginaux, 10b5-1 filtré, IWM déjà la référence la plus favorable ([results/e1_audit.md](../results/e1_audit.md)) | Vérifier que l'échec ne vient pas d'un mauvais réglage |
| 12/12/2026 *(Charles)* | Dernière chance : **une** variante, les achats « opportunistes » (Cohen, Malloy et Pomorski 2012), figée par le tag `cfg-e2`, testée une fois sur 2009-2016 jamais lu ; porte : ≥ 4 %/an **et** t ≥ 3 | Seul filtre bien documenté non testé ; seuil relevé pour les essais déjà faits |
| 12/12/2026 | **Porte E2 : échec.** +3,73 %/an brut contre IWM, t = 1,88, 841 événements, couverture des prix de 51 % ([results/e2.md](../results/e2.md)). Hors 2009, l'excès est négatif | **Arrêt définitif du projet**, comme pré-enregistré. Aucune autre variante ne sera testée |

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
| 12/12/2026 | 1 | Lecture de la passation, `config/e1.yaml`, `src/e1_backtest.py`, environnement, tests synthétiques (13 h 34 - 13 h 38) | 0,1 | 0,1 |
| 12/12/2026 | 1 | Téléchargements SEC, événements, tag `cfg-e1`, cours Yahoo (limitation de débit), rendements, `results/e1.md` (13 h 51 - 14 h 35, attente du contact SEC exclue) | 0,7 | 0,8 |

| 12/12/2026 | 1 bis | Audit, `config/e2.yaml`, `src/e2_backtest.py`, SEC 2006-2016, tag `cfg-e2`, cours Yahoo, `results/e2.md` | 0,9 | 1,7 |

**Étude close à 1,7 h sur 40 h.** Portes E1 et E2 échouées : arrêt définitif.

**Étape 1 close à 0,8 h sur 15 h.** Porte E1 échouée : l'étape 2 n'est pas engagée, son budget de 25 h n'est pas consommé.
