# Tour de contrôle et rapport du matin

*12/12/2026. Demande de Charles : une interface pour piloter tout le système et l'historique de performance, « un peu comme TradingView », plus des alertes Telegram ou un rapport quotidien du matin. Maquette visuelle : [`docs/maquette/tour-de-controle.html`](maquette/tour-de-controle.html), avec des données fictives.*

*v3 de la maquette (12/12/2026), style terminal façon Bloomberg : thème sombre et thème clair (bouton soleil/lune ou touche T, mémorisé), icônes au trait, chiffres en police à chasse fixe, panneaux à en-têtes, raccourcis 1 à 7, palette ⌘K, barre d'état (connexion, dernières collectes, horloge). Captures : [cockpit sombre](maquette/cockpit.png), [cockpit clair](maquette/cockpit-clair.png), [fiche valeur](maquette/fiche-valeur.png), [signaux](maquette/signaux.png), [performance](maquette/performance.png). Pour forcer un thème : `tour-de-controle.html?theme=light#cockpit`.*

## 1. Le rôle de chaque canal

| Canal | Rôle | Quand |
|---|---|---|
| **Rapport du matin (Telegram)** | **Le seul moment de décision.** Ce qu'il faut acheter, vendre ou surveiller aujourd'hui. | Chaque jour de bourse à 7 h 45, heure de Paris |
| **Alerte instantanée (Telegram)** | Seulement ce qui ne peut pas attendre : panne d'un collecteur, perte d'une position au-delà du seuil, cession massive des dirigeants d'une valeur détenue. **Aucun signal d'achat en instantané.** | à l'événement |
| **Tour de contrôle (web)** | Comprendre, vérifier, revoir : performance, signaux, positions, backtests, santé du système. | revue de 15 minutes par semaine ou par mois, et à la demande |

**Pourquoi un rapport du matin plutôt que des alertes en continu**
- **Le calendrier s'y prête.** L'AMF publie tout vers 18 h (mesuré). Les Form 4 américains sont surtout déposés en fin de journée à New York, donc la nuit à Paris. À 7 h 45, tout ce qui a été publié la veille est connu. Il reste 1 h 15 avant l'ouverture de Paris et 7 h 45 avant celle de New York.
- **C'est la réponse à la red team « comportement »** : une seule fenêtre de décision, pas de fatigue d'alertes, pas d'ordre passé à l'impulsion. Le backtest simule exactement ce calendrier.

## 2. Rapport du matin

Format (Telegram, texte court, liens vers la tour de contrôle) :

```text
☀️ Rapport du 15/12 · portefeuille papier · EXEMPLE FICTIF
Valeur 21 840 € · veille +0,4 % · depuis le début +9,2 % (ETF +6,1 %)

🟢 À ACHETER AUJOURD'HUI (2)
1. ACMR · Acme Robotics (US, fictif) · score 84
   CEO + CFO + 1 administrateur : 1,4 M$ en 9 jours
   Prix payé 18,20 $ · dernier cours 18,65 $ (+2,5 %)
   ▶ Ordre limité 19,00 $ à l'ouverture US · taille 1 000 €
2. DEMO · Démo Industries (FR, fictif) · score 77
   PDG via sa holding : 820 k€ · prix payé 31,40 € · dernier 31,10 €
   ▶ Ordre limité 31,70 € à l'ouverture · taille 1 000 €

🔴 À VENDRE (1)
· FCTV · échéance des 3 mois atteinte · +14,8 % (vs groupe +3,1 %)

👀 À SURVEILLER (3 signaux sous le seuil) → tour de contrôle

⚠️ Suivi
· XMPL (détenue) : le CFO a vendu 240 k$ (vente isolée, pas d'action)

🩺 Système : SEC ✅ 214 Form 4 · AMF ✅ 18 déclarations · prix ✅
```

Règles intégrées :
- **limite de prix** = dernier cours + 2 % (paramètre de `config/regles_comportement.yaml`) ;
- **taille fixe**, calculée sur l'enveloppe ;
- un signal non exécuté à l'ouverture est **abandonné**, pas reporté ;
- le rapport part **même s'il n'y a rien à faire** (« rien aujourd'hui »). Son absence est elle-même une alerte.

**Saisie des ordres, en V1** : une réponse au message (`/pris ACMR 18.92`, `/passe DEMO`) enregistre la décision. Tout écart à la règle (`/pris` sans signal, taille différente) va dans le journal des dérogations.

## 3. Tour de contrôle (web)

### Écrans

| Écran | Ce qu'on y voit | Questions auxquelles il répond |
|---|---|---|
| **Cockpit** | Valeur du portefeuille contre l'ETF de référence et contre la bande attendue du backtest ; chiffres clés (excès depuis le début, pire perte, nombre de positions, taux de signaux suivis) ; actions du jour ; santé du système | « Est-ce que ça marche ? Qu'est-ce que je dois faire aujourd'hui ? » |
| **Signaux** | Tous les événements détectés, filtrables (pays, score, rôle, cluster, taille) ; état : suivi, passé, expiré | « Qu'est-ce qui se passe sur le marché des achats de dirigeants ? » |
| **Fiche valeur** (façon TradingView) | Graphique en chandeliers avec marqueurs ▲ achats et ▼ ventes des dirigeants, prix payé par chacun, ligne d'entrée et de sortie de nos positions ; table des déclarations ; historique de ce dirigeant (ses achats passés et ce qu'ils ont rapporté) | « Pourquoi ce signal ? Ce dirigeant a-t-il bon nez ? » |
| **Positions et journal** | Positions ouvertes (prix d'entrée obtenu, gain, échéance), positions fermées, **écart d'exécution** (prix obtenu contre prix du backtest), journal des dérogations | « Est-ce que j'applique les règles ? Combien me coûte l'exécution ? » |
| **Performance** | Courbe cumulée réelle et papier contre l'ETF ; bande attendue du backtest ; performance par tranche de score, par rôle, par pays ; pertes maximales ; mois par mois | « La réalité suit-elle le backtest ? » |
| **Backtests** | Liste des tests avec leur config (hash et tag git), date, verdict de porte ; ouverture du rapport HTML complet | « Qu'est-ce qui a été testé, et qu'est-ce qui a été décidé ? » |
| **Santé** | Dernière exécution de chaque collecteur, volumes du jour contre la normale, erreurs de parsing, rapports envoyés | « Puis-je faire confiance aux données ce matin ? » |

### Technique recommandée

| Brique | Choix | Pourquoi |
|---|---|---|
| Serveur web | **FastAPI** (Python), pages rendues côté serveur avec HTMX | Même langage que le reste, pas de chaîne JavaScript à maintenir |
| Graphiques de cours | **TradingView Lightweight Charts** (open source, licence Apache 2.0, qui demande de mentionner TradingView) | Le rendu TradingView (chandeliers, marqueurs, zoom) dans une bibliothèque de 45 Ko |
| Autres graphiques | une petite bibliothèque de graphiques (courbes, barres) | — |
| Données | la même base SQLite que le moteur, en lecture seule | Une seule source de vérité |
| Accès | **réseau privé Tailscale** vers le petit serveur, plus un mot de passe | Rien d'exposé sur Internet |
| Mobile | la page est lisible sur téléphone ; le rapport du matin reste le canal mobile principal | — |

**Écarté** :
- Streamlit : plus rapide à monter, mais loin du rendu TradingView et moins maîtrisable ;
- Grafana : excellent pour la santé du système, mauvais pour une fiche valeur.

### Ce qui est livré, et quand

| Étape | Livré | Effort |
|---|---|---|
| 1. Test éliminatoire | Rien de tout ça : une page de résultat | — |
| 2. Test rigoureux | **Écran Backtests** sous forme de rapport HTML statique (graphiques compris), généré par le moteur | inclus dans les 25 h |
| 3. Paper trading | **Rapport du matin** Telegram + **tour de contrôle v1** : Cockpit, Fiche valeur, Positions, Santé | 3 à 4 jours |
| 4. Argent réel | Performance complète, journal des dérogations, Signaux avec filtres | 2 jours |

C'est volontaire : **une belle interface sur une stratégie qui ne marche pas serait le pire résultat possible.** Elle donnerait l'impression de piloter quelque chose. La tour de contrôle arrive au moment où il y a une performance à suivre.
