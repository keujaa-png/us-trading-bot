# Famille options / volatilité / sondages / actualités. Règles écrites AVANT tout résultat (2 janv. 2027)

Conventions
- rang(x) = place de x parmi ses 252 dernières valeurs (0 à 1). VR21 = variance réalisée annualisée sur 21 séances (moyenne des carrés x 252).
- Retards de publication : indices CBOE cotés en séance (VIX, VIX9D, VVIX, COR1M, RVX, VXN, VXTLT, GVZ...) = connus à la clôture. DIX/GEX, put/call, SKEW = publiés le soir, donc +1 séance. Sentiment de la Fed (mise à jour hebdomadaire) = +8 séances. GPR quotidien (mis à jour le lundi) = +7 séances. EPU quotidien = +2 séances.
- Poches : 5 % d'agitation, taille max 2 fois, 1 pb par échange (ETF liquides), 2 pb + prêt si jambe vendue.
- « Long » = rien en dehors du signal. Mensuel = décidé à la dernière clôture du mois.

Contrôle supplémentaire décidé d'avance pour toute idée qui n'achète que des actions (ou un seul actif) : elle doit battre la simple détention permanente de cet actif. Je régresse son gain sur l'actif : alpha avec t > 2, sinon ce n'est qu'une dose d'actions de plus. Témoins inscrits au journal sous « TEMOIN ».
Hasard : 25 essais + 10 au plus ; sous le hasard pur, environ 8 % passent le seuil « Sharpe > 0,2 sur chaque moitié ». Je demanderai t > 3 environ sur l'ensemble pour y croire.

| n | idée | qui paie, pourquoi | règle exacte |
|---|---|---|---|
| 1 | GEX négatif | les teneurs de marché vendent dans la baisse, la pression est mécanique et se défait ensuite | GEX < 0 : SPY long |
| 2 | DIX élevé | les teneurs vendent à découvert pour servir de gros acheteurs hors bourse | moyenne 5 j de DIX, rang > 0,8 : SPY long |
| 3 | Gamma : suivre ou contrer | gamma négatif = couverture dans le sens du marché, positif = à contresens (Barbon-Buraschi 2021) | GEX < 0 : position = signe du gain du jour ; GEX > médiane 252 j : position = moins le signe ; sinon rien. SPY, 1 jour |
| 4 | Zone de bruit plus grosse quand GEX bas | même raison, l'élan dans la séance vient des couvertures (Baltussen et al. 2021) | gain zone x (+0,5 si GEX < médiane 252 j, -0,5 sinon), GEX de l'avant-veille |
| 5 | Achat du soir plus gros quand GEX bas | les ventes forcées de clôture se rendent la nuit | gain soir x (+0,5 / -0,5), même signal |
| 6 | Prime de variance S&P (Bollerslev-Tauchen-Zhou) | prix de l'assurance élevé = aversion au risque élevée, donc actions mieux payées | VIX² - VR21 > médiane des 60 dernières fins de mois (36 mini) : SPY long un mois |
| 7 | Prime de variance du Trésor | idem pour les taux (Choi-Mueller-Vedolin) | VXTLT² - VR21(TLT), même règle : TLT long |
| 8 | Prime de variance de l'or | idem | GVZ² - VR21(GLD), même règle (24 mois mini) : GLD long |
| 9 | Prime de variance relative entre indices | l'indice dont l'assurance est la plus chère paie plus | pour IWM, QQQ, EEM contre SPY : log(vol implicite/vol réalisée 21 j) moins le même pour SPY ; au-dessus de sa médiane 252 j : long l'indice, vendu SPY ; sinon l'inverse ; mensuel ; moyenne des trois |
| 10 | Assurance chère contre pas chère, 11 ETF | idem, entre marchés (SPY QQQ IWM DIA EEM EWZ GLD SLV USO GDX TLT) | score log(implicite/réalisée 21 j), 3 plus hauts contre 3 plus bas, chaque actif ramené à la même agitation, mensuel |
| 11 | Prime de corrélation | l'assurance d'indice est chère face aux titres quand on craint un choc commun | COR1M - corrélation réalisée 21 j moyenne entre 9 secteurs, > médiane 60 mois : SPY long un mois |
| 12 | Pic de VVIX | panique d'achat d'options VIX, se défait | VVIX > moyenne + 2 écarts-types 252 j dans les 5 dernières séances : SPY long |
| 13 | VIX 9 jours > VIX | peur très courte, payée à qui la prend | VIX9D/VIX > 1 : SPY long |
| 14 | SKEW élevé | prime de krach élevée (Bollerslev-Todorov 2015) | SKEW rang > 0,8 : SPY long |
| 15 | Portage réel du contrat VIX couvert (Simon-Campasano 2014) | acheteurs d'assurance volatilité | contrat le plus proche à 10 séances au moins ; portage = (contrat - VIX)/séances restantes ; vendu si > 0,10, acheté si < -0,10 ; sortie à 0,05 ou à moins de 10 séances ; couvert en S&P par régression sur 756 séances passées (gain S&P, et gain S&P x séances restantes). Coût : 0,0275 pt par contrat et par passage |
| 16 | Écart de calendrier VIX | la prime est dans l'échéance proche, demandée par les produits cotés | contango : vendu le proche (10 séances au moins), acheté l'échéance 3 mois plus loin, proportion par régression 126 j ; sinon rien. Coûts 0,0275 et 0,035 pt |
| 17 | Prime de Cheng (2019) | contrat VIX trop cher face à la prévision statistique du VIX | ARMA(2,2) estimé sur 1990-2003 seulement ; (contrat - prévision à l'échéance) > 0 : vendu ; < 0 : acheté ; couvert en S&P comme 15 |
| 18 | Put/call actions à contre-pied | les particuliers achètent des puts trop tard | put/call actions moyenne 5 j, rang > 0,8 : SPY long |
| 19 | Calls des particuliers et titres nerveux | l'euphorie surpaye les actions nerveuses | put/call actions moyenne 10 j : rang < 0,2 long SPLV / vendu SPHB (à bêta égal, 126 j) ; rang > 0,8 l'inverse ; sinon rien |
| 20 | Sentiment des actualités suivi | l'économie suit le ton des journaux, les prix tardent | moyenne 30 j plus haute qu'il y a 63 séances : SPY long ; sinon IEF long |
| 21 | Sentiment des actualités à contre-pied | pessimisme extrême = prime élevée | moyenne 30 j, rang sur 1260 séances < 0,2 : SPY long |
| 22 | Choc géopolitique et or | demande d'abri étalée | GPR 7 j > moyenne + 2 écarts-types 252 j dans les 21 dernières séances : GLD long |
| 23 | Choc géopolitique et actions | la peur se rend | même signal : SPY long |
| 24 | Incertitude politique (Brogaard-Detzel 2015) | prime d'incertitude | EPU moyenne 30 j, rang > 0,8 : SPY long |
| 25 | Ventes à découvert FINRA des ETF sectoriels (logique DIX) | le teneur vend à découvert face à un vrai acheteur | 16 ETF de secteurs : part vendue à découvert, moyenne 21 j, en écarts-types de ses 252 j ; 3 plus hauts contre 3 plus bas ; mensuel |

Écartés avant essai : NAAIM (payant depuis août 2026, gratuit avec 3 mois de retard, historique gratuit depuis avril 2024 seulement) ; vente du contrat VIX la nuit (le coût, 0,28 % par jour, dépasse l'effet attendu) ; AAII (fichier refusé).

---
# Deuxième et dernière vague (écrite après lecture des 25 premiers verdicts, avant tout calcul de ce qui suit)

Constat : aucun signal « acheter le S&P quand... » ne bat la détention permanente (alpha t entre -0,9 et +0,7). Deux essais ont une vraie marge propre mais dépassent la perte permise : 04 (zone de bruit selon GEX) et 17 (prime de Cheng). Je ne les retouche pas. La vague 2 teste d'autres signaux sur les mêmes mécanismes (taille des poches du robot selon les options, contrat VIX couvert), et le contrôle évident de 04 : GEX n'est-il que le VIX déguisé ?

« x (+0,5/-0,5) » : gain de la poche du robot x +0,5 si le signal est vrai, -0,5 sinon. Médiane = 252 j.

| n | idée | raison | règle |
|---|---|---|---|
| 26 | Zone de bruit quand l'assurance courte est chère | demande d'options très courtes = teneurs vendeurs de gamma | VIX9D/VIX3M > médiane, connu la veille : zone x (+0,5/-0,5) |
| 27 | Contrôle de 04 : zone de bruit selon le VIX seul | si 27 fait aussi bien, GEX n'apporte rien | VIX > médiane, la veille : zone x (+0,5/-0,5) |
| 28 | Fin de mois obligations quand la volatilité des taux est haute | les teneurs ont moins de bilan, la pression des fonds indiciels déplace plus les prix | VXTLT > médiane, décidé 8 séances avant la fin du mois, gardé un mois : fin_de_mois x (+0,5/-0,5) |
| 29 | Rééquilibrage 60/40 quand le VIX est haut | flux plus gros, moins de contrepartie | VIX > médiane, même calendrier : pensions x (+0,5/-0,5) |
| 30 | Dual Momentum quand la corrélation implicite est basse | le classement des secteurs ne paie que s'ils divergent | COR3M < médiane, décidé en fin de mois : dual_momentum x (+0,5/-0,5), 2 pb par changement |
| 31 | Contrat VIX couvert selon les options VIX | achats de calls VIX = assurance demandée, contrat trop cher | put/call VIX moyenne 5 j (+1 séance) : rang < 0,2 vendu ; rang > 0,8 acheté ; sinon rien ; couverture et coûts de 15 |
| 32 | Contrat VIX couvert après un choc | les produits cotés à levier achètent en clôture, puis l'excès se rend | résidu du jour (contrat - couverture) > 2 écarts-types (126 j) : vendu 5 séances |
| 33 | Ton des journaux et obligations | le ton des journaux précède l'économie et la banque centrale | ton 30 j (+8 séances) plus bas qu'il y a 63 séances : IEF long ; sinon IEF vendu (prêt 0,3 %) |
| 34 | Prime de variance et crédit | même aversion au risque, payée dans le crédit | signal de l'idée 06 : HYG - bêta(126 j) x IEF, long un mois ; 2 pb |
| 35 | Assurance krach seulement quand le contrat VIX est bon marché | Cheng : en début de crise la prime tombe sous zéro, l'assurance est bradée | prime de l'idée 17 < 0, la veille : krach x (+0,5/-0,5) |
