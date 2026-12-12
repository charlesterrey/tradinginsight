# Annexe : concurrence, cadre légal et fiscalité

*Rapport de recherche produit le 12/12/2026 par un agent de recherche (recherches web). Information générale, pas de conseil personnalisé. Légende : [V] vérifié en ligne ; [M] mémoire, à revérifier.*

## A. Paysage concurrentiel

| Outil | Ce qu'il fait | France | Prix | Apport d'un outil maison |
|---|---|---|---|---|
| OpenInsider | Form 4 US, filtres, clusters [M] | non | gratuit | alertes et scoring personnels |
| Quiver Quantitative | insiders US (achats et ventes sur le marché), alertes en Premium, API à part [V] | non [M] | — | alertes libres, scoring maison |
| **Insider Screener** | US, Europe, Canada, Inde ; couvre l'AMF ; alertes, screeners, exports ; 25 à 500 titres suivis selon l'offre [V] | **oui** | Pro environ 19 $/mois, Premium environ 39 $/mois [V, partiel] | concurrent direct sur la France ; l'outil maison apporte le scoring, l'absence de plafond, le coût nul |
| MarketScreener, Eulerpool, FinancialReports.eu | agrégation des déclarations, France comprise [V] | oui | FinancialReports.eu annoncé gratuit | alertes et scoring |
| TipRanks | score de confiance des dirigeants [M] | non | payant | — |
| Finviz | insiders dans le screener US [M] | non | gratuit / Elite | — |
| 2iQ, Smart Insider | données institutionnelles, Europe comprise [M] | oui | entreprise | inaccessibles à un particulier |
| Canaux Telegram / Discord | alertes Form 4 automatiques, qualité inégale [M] | rarement | gratuit / payant | — |
| Apify « France AMF Insider Trades » | extraction de la BDIF, environ 100 $ pour 1 000 déclarations [V] | oui | payant | prouve que la donnée française est accessible mais mal servie |
| Guggenheim / Invesco NFO | ETF sur indice « Insider Sentiment » [V] | non | — | fermeture probable vers 2020 [V, douteux] |

**Conclusion** : la donnée US est gratuite et saturée, sans avantage d'information ni de vitesse possible. La valeur d'un outil maison tient au scoring personnalisé, aux alertes sans plafond, et à la France, peu couverte.

## B. Cadre légal et fiscal

### B1. Copier des déclarations publiques
Aucun obstacle : agir sur une information publique n'est pas un abus de marché [M].

### B2. Partager les alertes

| Sujet | Règle | Statut |
|---|---|---|
| Recommandation d'investissement (MAR art. 20, règlement délégué 2016/958) | une suggestion diffusée au public sur un titre coté est une recommandation : présentation objective, conflits d'intérêts, heure de diffusion. https://www.amf-france.org/en/news-publications/news-releases/amf-news-releases/investment-recommendations-social-media-amf-backs-esmas-reminder | [V] |
| Sanctions | Mauna Kea (mars 2022) ; décision du 22/01/2026, 850 000 € (conflits non mentionnés) | [V] |
| Conseil en investissement | une recommandation personnalisée est un service agréé (CIF / PSI). https://esma.europa.eu/sites/default/files/2026-01/FR_France_fr_-_Finfluencers_factsheet.pdf | [V] |
| Alertes factuelles (« X a acheté Y ») | risque faible, mais frontière floue dès qu'apparaît un score ou un « achète » | interprétation |
| Informations fausses ou trompeuses | art. 632-1 RG AMF | [V] |
| États-Unis | Investment Advisers Act, « publisher exclusion » à valider par un avocat | [M] |

**Usage strictement personnel : permis.** Avant toute ouverture à des tiers, consulter un avocat en droit financier.

### B3. Conditions des données
- SEC : domaine public, accès équitable (User-Agent, 10 requêtes/s) [M].
- BDIF : pas de licence explicite trouvée ; les jeux ouverts de l'AMF sont sous Licence Ouverte 2.0 ; loi Informatique et Libertés applicable au réutilisateur (noms de personnes). https://www.amf-france.org/fr/actualites-publications/publications/open-data/lopen-data-lamf
- Yahoo Finance : usage personnel, non commercial [M].

### B4. Fiscalité (résident fiscal français)

| Point | Constat | Statut |
|---|---|---|
| PFU 2026 | **31,4 %** (12,8 % d'impôt sur le revenu + 18,6 % de prélèvements sociaux, la CSG passant de 9,2 % à 10,6 %) ; calendrier d'application aux plus-values à vérifier au BOSS / BOFiP | [V] |
| Option pour le barème | possible, sur option globale | [M] |
| PEA | actions de l'UE et de l'EEE seulement, plafond 150 000 €, exonération d'impôt sur le revenu après 5 ans (prélèvements sociaux dus) ; les arbitrages internes ne sont pas imposés | [M] |
| Dividendes US | retenue de 15 % avec le formulaire W-8BEN, crédit d'impôt en France | [M] |

### B5. Courtiers (frais indicatifs à confirmer sur les grilles officielles)

| Courtier | Frais par ordre | PEA | API d'ordres | Petites valeurs US |
|---|---|---|---|---|
| Interactive Brokers | environ 0,005 $/action, minimum environ 1 $ ; change très bas | avis contradictoires | oui | large accès |
| Trade Republic | environ 1 € | non | non officielle | univers restreint |
| Degiro | environ 2 € | non | non officielle | moyen |
| Saxo | — | oui | oui | large |
| BoursoBank | — | oui | non | US limité |
| Fortuneo | — | oui | non | US limité |

### B6. Taxe sur les transactions financières
**0,4 %** sur les achats d'actions de sociétés françaises dont la capitalisation dépasse 1 Md€ (loi de finances 2025, art. 235 ter ZD du CGI) [V partiel]. Des amendements de 2026 proposaient 0,5 à 1 %, adoption non confirmée : **à vérifier sur Légifrance.**

## À revérifier en priorité
1. Taux 2026 de la taxe sur les transactions financières.
2. Calendrier des 18,6 % de prélèvements sociaux.
3. Mentions légales de la BDIF.
4. Grilles officielles IBKR et Saxo, éligibilité PEA d'IBKR.
5. Avis juridique avant tout partage d'alertes.
