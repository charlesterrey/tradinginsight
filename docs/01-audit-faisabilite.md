# Audit de faisabilité : copier les achats des dirigeants (US + France)

*12/12/2026. Point de vue adopté : celui du CEO d'une petite société de stratégies quantitatives qui doit décider s'il investit du temps et de l'argent dans cette stratégie.*

*Ce document est de l'information générale, pas un conseil en investissement personnalisé.*

---

## 1. Verdict

**Feu vert pour construire, feu rouge pour investir de l'argent tant que le backtest n'a pas parlé.**

1. **Techniquement, c'est faisable et peu cher.** Les données US sont gratuites, propres et rapides. Les données françaises sont accessibles et exploitables, au prix d'un parseur de PDF. Coût de la V1 : environ 0 €, ou 5 €/mois avec un petit serveur. Les mesures sont dans [`audit/mesures.md`](../audit/mesures.md).
2. **La rentabilité, elle, n'est pas acquise.** Le résultat académique historique est solide : les achats des dirigeants battent le marché de 4 à 10 % par an. Mais il est mesuré **depuis la date de transaction, avant frais, sur 1975-2007**. Les travaux récents qui se placent dans la position d'un particulier (entrée à la **publication**, après frais, sur 2018-2024) trouvent **peu ou pas d'avantage une fois passé le premier jour** (Zhao, 2026). Détail en [annexe](../audit/annexes/litterature.md).
3. **Je corrige donc mon estimation de la conversation.** J'avais avancé « +2 à +4 % par an au-dessus de l'indice ». Ce chiffre n'est pas démontré. L'hypothèse de travail honnête est : **zéro tant que notre propre backtest ne prouve pas le contraire**.
4. **Le projet devient une expérience à tuer vite si elle ne marche pas.** Il faut d'abord un backtest rigoureux (1 à 2 semaines de travail), avec des critères d'arrêt fixés **avant** de voir les résultats. On ne construit le reste (alertes, France, serveur) que si ce backtest passe.

> Le vrai concurrent de ce projet n'est pas OpenInsider. C'est un ETF monde à 0,2 % de frais par an, qui ne demande aucun travail. La stratégie doit faire mieux que lui **après impôts, frais et temps passé**.

---

## 2. La thèse à tester

| # | Hypothèse | Pourquoi on y croit | Ce qui la tuerait |
|---|---|---|---|
| H1 | Un sous-ensemble étroit d'achats bat encore l'indice **après frais, en entrant à la publication**. Ce sont les achats opportunistes, en cluster, par le CEO ou le CFO, de montant élevé et hors plan 10b5-1. | Cohen, Malloy et Pomorski (2012) : 82 pb/mois sur les achats opportunistes, environ 0 sur les routiniers. Alldredge et Blank (2019) : plus de 2 % le mois suivant sur les clusters. | Un excès de rendement net inférieur au seuil fixé au §5, ou qui disparaît sur 2017-2026. |
| H2 | La France est moins exploitée que les États-Unis. | Peu d'outils grand public la couvrent : Insider Screener est le seul concurrent sérieux identifié. La donnée AMF est mal servie (des PDF). | Pas d'effet mesurable sur 4 à 6 ans de données AMF, ou un échantillon trop petit pour conclure. |
| H3 | L'essentiel de l'effet se joue dans les 1 à 3 séances qui suivent la publication. La **vitesse d'entrée** compte donc plus que le scoring. | Zhao (2026) : réaction de +0,9 à +4,1 % au premier jour, puis plus rien. Brochet (2010) : la réaction à la publication s'est renforcée depuis 2002. | Si le gain se fait dans la nuit qui suit le dépôt (écart à l'ouverture), un particulier ne peut pas le capter. |

**Conséquence pour le design** : le backtest doit comparer explicitement trois moments d'entrée :
- l'ouverture qui suit la publication ;
- la clôture du premier jour ;
- l'ouverture du deuxième jour.

On saura ainsi si l'avantage est accessible à quelqu'un qui reçoit un message Telegram le soir et passe son ordre le lendemain matin.

---

## 3. Ce qu'on sait faire (faisabilité technique)

| Brique | Statut | Preuve |
|---|---|---|
| Historique US 2006-2026 | ✅ Gratuit, structuré (TSV trimestriels SEC) | 1 trimestre téléchargé et analysé : 2 806 dépôts d'achat, 969 sociétés |
| Flux US en quasi temps réel | ✅ Gratuit (flux Atom SEC + XML des Form 4) | Testé par l'agent « sources », réponses 200 |
| Délai de publication US | ✅ Médiane 1 jour ouvré, 90 % sous 2 jours | Mesuré sur T3 2025 |
| Flag plan 10b5-1 | ⚠️ Structuré depuis avril 2023 seulement ; avant, il faut le chercher dans les notes de bas de page | Vérifié sur la documentation SEC |
| Historique France | ⚠️ API JSON non documentée de la BDIF + PDF par déclaration. Historique probablement limité à 2020-2022 et après | 200 PDF téléchargés et parsés avec succès |
| Délai de publication France | ✅ Médiane 2 jours ouvrés après la transaction ; mise en ligne le jour de la réception | Mesuré sur 200 déclarations |
| Prix pour le backtest | ⚠️ Gratuit (Yahoo) mais **biais du survivant** : les sociétés radiées manquent, ce qui gonfle les résultats. Sans biais : Norgate (630 $/an, US) ou EODHD (environ 20 $/mois) | Prix des fournisseurs vérifiés en ligne par l'agent |
| Lien ISIN → ticker (France) | ✅ OpenFIGI, gratuit | Testé sur Infotel |
| Alertes Telegram | ✅ Trivial, limites de débit très larges | Documentation Telegram |
| Exécution horaire | ✅ Petit serveur à environ 5 €/mois (recommandé) ou GitHub Actions | — |

**Risques techniques principaux**
1. **L'API de l'AMF n'est ni documentée ni garantie.** Elle peut changer ou nous bloquer. Il faut un débit très bas (1 requête toutes les 2 à 3 secondes), des reprises automatiques, et une alerte « la collecte France est cassée ».
2. **Biais du survivant** dans un backtest sur données gratuites. À annoncer, et à corriger en V2 avec des prix payants si la V1 est prometteuse.
3. **Entités liées** : un tiers des « acheteurs » US sont des fonds ou holdings qui déposent à plusieurs pour une même opération. Sans regroupement, on compte de faux clusters.

---

## 4. Économie du projet

### Ce qu'on peut raisonnablement espérer

| Scénario | Excès de rendement net / an | Probabilité (avis personnel) |
|---|---|---|
| Rien de mieux que l'indice une fois les frais payés | 0 % ou moins | **50 %** |
| Petit avantage, sur un sous-ensemble étroit | +1 à +3 % | 35 % |
| Avantage net clair et stable | > +3 % | 15 % |

Ces probabilités sont un jugement, pas une mesure. Le backtest sert à les remplacer par des chiffres.

### Ce qui grignote le rendement (particulier résident en France)

| Frottement | Ordre de grandeur | Source |
|---|---|---|
| Écart achat-vente sur petites capitalisations | 0,3 à 2 % aller-retour | estimation, à modéliser dans le backtest |
| Courtage | ~1 $ par ordre (IBKR), ~1 à 2 € (Trade Republic, Degiro) | comparateurs, à vérifier |
| Taxe sur les transactions financières (France, capitalisations > 1 Md€) | **0,4 % à l'achat** | loi de finances 2025, relèvement 2026 non confirmé |
| Change EUR/USD | quasi nul chez IBKR | — |
| Impôt sur les plus-values (compte-titres) | **31,4 %** en 2026 (CSG relevée) | à confirmer sur le BOSS |
| PEA | possible pour la partie France seulement ; pas d'actions US | — |

**Exemple** : un avantage brut de 4 %/an sur des petites valeurs peut tomber à environ 2 % après l'écart achat-vente, puis à environ 1,4 % après impôt. Le **gain en euros** reste modeste tant que le capital investi est modeste. Avec 20 000 € alloués, 2 % d'avantage net représentent 400 €/an. **Il faut garder ça en tête pour dimensionner le temps passé.**

### Budget

| Poste | V1 (expérience) | V2 (si on continue) |
|---|---|---|
| Données insiders | 0 € | 0 € |
| Prix | 0 € (Yahoo) | 240 à 630 €/an (EODHD ou Norgate) |
| Serveur | 0 à 60 €/an | 60 €/an |
| Temps | 1 à 2 semaines pour le backtest US | quelques jours par trimestre de maintenance |

---

## 5. Critères d'arrêt, fixés avant de voir les résultats

C'est la règle la plus importante de cet audit. Sans elle, on finira par trouver une combinaison de filtres qui « marche » sur le passé par hasard (sur-ajustement).

**Protocole**
- Les règles de scoring sont **écrites et commitées avant** de lancer le backtest (`config/score_v1.yaml`).
- On découpe l'historique en deux périodes :
  - **2006-2016 pour régler** les seuils ;
  - **2017-2026 pour juger**, sans y toucher avant le verdict.
- Entrée à la **date de publication** (pas de transaction), aux prix d'ouverture ou de clôture réels, frais inclus.
- Résultats rapportés avec leur incertitude (intervalle de confiance, nombre de trades, part des gains venant des 10 meilleurs trades).

**Porte G1, backtest US.** On continue seulement si, sur 2017-2026 hors échantillon et après frais, la meilleure configuration fixée à l'avance remplit les cinq conditions :
- excès de rendement annualisé **≥ 3 %** contre l'indice de même taille (Russell 2000 pour les petites valeurs) ;
- statistique t **≥ 2** ;
- au moins **150 trades** ;
- un résultat qui ne dépend pas de sociétés inachetables (capitalisation < 50 M$ ou volume quotidien < 100 000 $) ;
- pas plus de 3 années négatives sur 10.

**Si G1 échoue** : on arrête la stratégie de trading. On peut garder, au mieux, un outil de veille (« qui achète quoi ») sans prétention de performance.

**Porte G2, France.** Même protocole sur 2020-2026. Avec moins de 150 trades, le résultat est déclaré **non concluant**, pas positif.

**Porte G3, paper trading.** 3 mois d'alertes réelles sans argent. On note chaque prix d'entrée réellement disponible au moment de l'alerte. On ne passe à l'argent réel que si l'écart entre le backtest et le paper trading reste dans l'intervalle de confiance.

**Porte G4, argent réel, petit.** Une enveloppe plafonnée, choisie par Charles. Positions de 2 à 5 % de l'enveloppe, 10 à 25 lignes. Revue après 12 mois contre l'ETF de référence.

---

## 6. Paysage concurrentiel

Détail en [annexe](../audit/annexes/concurrence-legal-fiscal.md).

- **US** : la donnée est gratuite et tout le monde la lit en même temps (OpenInsider, Quiver, Finviz, des canaux Telegram). **Aucun avantage d'information ni de vitesse** n'est possible pour nous.
- **France** : Insider Screener (environ 19 à 39 $/mois) couvre l'AMF. MarketScreener et FinancialReports.eu agrègent aussi. Très peu d'outils grand public au total.
- **ETF** : au moins deux ETF construits sur ce signal (Direxion INSD et KNOW) ont **fermé faute d'actifs**. Le Guggenheim/Invesco NFO a fermé ou végète, les sources divergent. C'est un indice défavorable, mais pas une preuve : leurs indices n'étaient pas une copie stricte des achats.
- **Ce que l'outil maison apporte vraiment** : un scoring à nous et transparent, des alertes sans plafond de titres suivis, la France à coût nul, et surtout **la mesure honnête de ce que la stratégie rapporte**, qu'aucun service ne publie.

**Question de CEO** : faut-il construire, ou payer Insider Screener 20 $/mois et passer le temps gagné ailleurs ? Ma réponse : **construire le backtest d'abord**, parce que c'est la seule chose qu'on ne peut pas acheter. Si G1 échoue, on n'aura dépensé ni abonnement ni serveur.

---

## 7. Cadre légal

- **Usage personnel : aucun problème.** Les déclarations sont publiques. Agir sur une information publique n'est pas un abus de marché.
- **Partager les alertes**, même gratuitement, dans un canal public, c'est autre chose. On peut alors tomber sous les règles des recommandations d'investissement (article 20 de MAR : présentation objective, conflits d'intérêts) ou du conseil en investissement (statut CIF). L'AMF a sanctionné en 2022 et en janvier 2026. **Ne rien diffuser à des tiers sans avis d'un avocat en droit financier.**
- **Données** : la SEC est du domaine public. Les conditions de réutilisation de la BDIF ne sont pas explicites : à vérifier si l'outil sort un jour de l'usage personnel. Les données de Yahoo sont réservées à un usage personnel.
- **Le programme ne passe jamais d'ordre lui-même** (choix de design).

---

## 8. Ce qui reste incertain

1. La performance réelle post-2017 à la date de publication. **C'est l'objet de la porte G1.**
2. La profondeur de l'historique AMF accessible (2020 ? 2022 ?).
3. La pérennité de l'API BDIF.
4. Les chiffres fiscaux 2026 : PFU à 31,4 %, taux de la taxe sur les transactions financières. À confirmer sur les sources officielles avant tout calcul de rendement net.
5. Des chiffres académiques vérifiés seulement par des résumés (Seyhun, Bettis et al., l'étude française sur HAL). À relire dans le texte avant de s'en servir comme référence.
