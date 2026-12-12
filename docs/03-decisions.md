# Journal des décisions et questions ouvertes

## Décisions prises

| Date | Décision | Raison |
|---|---|---|
| 12/12/2026 | On copie les **achats** sur le marché des dirigeants, pas leurs ventes | Les ventes ne prédisent presque rien (impôts, diversification, plans programmés) |
| 12/12/2026 | **Backtest avant toute alerte** ; critères d'arrêt G1 à G4 fixés à l'avance | La rentabilité pour un particulier qui entre à la publication n'est pas démontrée après 2017 |
| 12/12/2026 | Entrée simulée **après la mise en ligne**, jamais à la date de transaction | Sinon le backtest est gonflé artificiellement |
| 12/12/2026 | Le programme **ne passe aucun ordre** | Charles décide et exécute lui-même |
| 12/12/2026 | Pas de diffusion des alertes à des tiers | Risque réglementaire (article 20 de MAR, statut CIF) |
| 12/12/2026 | V1 à coût nul : SEC + BDIF + Yahoo + SQLite + Telegram | On ne dépense rien avant la porte G1 |
| 12/12/2026 | Le code vit dans ce dépôt GitHub, hors de SharePoint | Projet personnel, sans rapport avec TerraGrow |

## Questions pour Charles (avant P1 ou P3)

1. **Contact pour la SEC** : quelle adresse e-mail mettre dans le User-Agent (fichier `.env`, jamais commité) ? Une adresse dédiée est préférable.
2. **Enveloppe** : quel montant maximum serait un jour alloué à cette stratégie ? Ça fixe le temps qu'il est raisonnable d'y passer (voir l'exemple chiffré dans l'audit, §4).
3. **Compte** : compte-titres (US + France) ou PEA pour la partie France ? Ça change la fiscalité nette mesurée.
4. **Courtier** : lequel est déjà ouvert ? L'accès aux petites valeurs US varie beaucoup.
5. **Serveur** : OK pour un petit serveur à environ 5 €/mois en phase P3 ?
6. **Prix payants (P5)** : budget de 250 à 650 €/an acceptable si G1 est prometteur mais incertain à cause du biais du survivant ?

## Points à revérifier sur source officielle

- Taux 2026 de la taxe sur les transactions financières (Légifrance) et du PFU (BOSS / BOFiP).
- Mentions légales de la BDIF sur la réutilisation des données.
- Chiffres de Seyhun (1998), Bettis et al. (1997), Fidrmuc et al. (2006), et de l'étude française HAL hal-02998232, dans les textes complets.
- Performance réelle des ETF NFO, INSD et KNOW contre leur indice jusqu'à leur fermeture.
