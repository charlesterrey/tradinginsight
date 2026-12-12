# Passation : développement de l'étape 1 (test éliminatoire)

*12/12/2026. Fichier de reprise pour une session neuve. La session d'audit, de red team et de maquette est close.*

## Objectif
Coder et exécuter l'**étape 1, test éliminatoire**, puis rendre le verdict de la **porte E1**. Rien d'autre.

Charles a demandé « développer tout le système » le 12/12. On lui a rappelé la règle « ne rien construire en avance d'étape ». Il a choisi l'étape 1 d'abord : le reste (base SQLite, AMF, Telegram, tour de contrôle) ne se code que si E1 passe.

## À lire avant de coder
1. `CLAUDE.md`, pour les règles du projet.
2. `docs/01-audit-faisabilite.md` §« Étape 1, test éliminatoire ».
3. `docs/02-design.md` §2, pour ce qu'on construit à l'étape 1 et ce qu'on ne construit pas.
4. `docs/03-decisions.md`, pour les décisions et les questions ouvertes.
5. `audit/mesures.md` et `audit/probes/sec_quarter_stats.py`. La sonde v2 contient déjà le parsing des TSV SEC à réutiliser : exclusion des 4/A, rôles, entités, 10b5-1 lu aussi dans les notes de bas de page, jours fériés US.

## Configuration unique de l'étape 1 (déjà écrite, ne pas la modifier)
- **Événements** :
  - achats sur le marché (code P) ;
  - par des dirigeants ou administrateurs personnes physiques ;
  - hors plan 10b5-1 ;
  - montant d'au moins 100 000 $ ;
  - capitalisation d'au moins 50 M$.
- **Période** : 2017-2026, TSV trimestriels SEC (Insider Transactions Data Sets). Elle n'est lue qu'une fois.
- **Entrée** : à l'ouverture du **2e jour de bourse** après la date de dépôt, car les TSV ne donnent pas l'heure.
- **Sortie** : 3 mois plus tard.
- **Référence** : ETF IWM.
- **Prix** : Yahoo, gratuits. Leur biais du survivant joue en faveur de la stratégie, ce qui est voulu.
- **Porte E1** : excès brut moyen par événement, annualisé, **d'au moins 4 %**. Sinon, **arrêt du projet**.

## Livrables attendus
- `config/e1.yaml` : la configuration ci-dessus, **commitée puis figée par le tag git `cfg-e1` avant tout calcul de rendement**.
- `src/` :
  - un script unique et reproductible, par exemple `src/e1_backtest.py`, qui lit `data/` (téléchargements SEC et cache des prix, ignoré par git) ;
  - la liste des événements ;
  - les rendements à 3 mois et l'excès sur IWM.
- `results/e1.md`, la page de résultat :
  - nombre d'événements par an ;
  - excès moyen et médian ;
  - excès annualisé ;
  - répartition des excès ;
  - verdict E1 ;
  - limites connues (survivant, frais ignorés, pas d'heure de dépôt) ;
  - titres sans prix (taux de couverture).
- Compte des heures passées, tenu dans `docs/03-decisions.md`. Budget de 15 h : au-delà, on arrête et on le signale.

## Contraintes
- **Ne pas construire** de base de données, de France, d'alertes ni d'interface. La maquette `docs/maquette/` reste une maquette.
- **SEC** :
  - le User-Agent porte un contact lu dans `.env` (`SEC_CONTACT=...`) ;
  - fournir `.env.example` ;
  - moins de 10 requêtes par seconde ;
  - tout est mis en cache.
- Fichiers téléchargés : dans `data/`, lus avec `python3 -I`, et jamais exécutés.
- Dépendances : environnement virtuel local `.venv` (ignoré par git) et `requirements.txt`. yfinance et pandas suffisent sans doute.
- Les ISIN et tickers SEC sont parfois absents ou faux : mesurer et afficher le taux d'événements sans prix.
- Un chiffre se publie avec sa source.

## Questions encore ouvertes pour Charles (à poser en début de session)
1. **Adresse e-mail pour la SEC**. Charles la met lui-même dans `.env`, qui n'est jamais commité. Sans elle, pas de téléchargement : on peut écrire le code en attendant.
2. **Enveloppe maximale** un jour allouée. Sous 50 000 €, le projet compte comme un apprentissage.
3. **Budget de 40 h** pour les étapes 1 et 2 : accord à confirmer.

## Pistes écartées (ne pas y revenir)
- Construire tout le système avant E1 (décision du 12/12).
- La France à l'étape 1, faute d'événements.
- Le chiffre « +2 % pour les clusters », retiré parce que faux.
