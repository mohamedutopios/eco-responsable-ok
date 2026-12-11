# Exemple : la grille RGESN de l'Arcep, remplie

Fichier : `grille-rgesn-hexalog-remplie.xlsx`. C'est la grille officielle de l'Arcep (78 critères), remplie pour le site web actuel d'HexaLog (pages « Accueil » et « Suivi des expéditions »), à la date du 9 décembre 2026. HexaLog est une entreprise fictive.

## Comment lire une ligne

| Colonne | Ce qu'elle contient |
|---|---|
| E — Évaluation | Le statut choisi dans la liste de la grille |
| F — Date | La date de l'évaluation |
| Ligne du dessous (C à G) | La justification : le constat, puis la preuve |
| I, J, K | L'action à mener, qui la fait, pour quand (seulement si le critère n'est pas validé) |
| N et O | La cible et le moyen de test, écrits par l'Arcep : c'est la règle à appliquer |

## Les quatre statuts utilisés

| Statut | Quand le choisir | Nombre |
|---|---|---|
| Validé | Une preuve montre que le critère est respecté | 7 |
| Non validé | Une preuve montre qu'il ne l'est pas, ou le document demandé n'existe pas | 40 |
| À évaluer | Le test n'a pas été fait, ou la preuve est à demander à un tiers (l'hébergeur) | 9 |
| Non applicable | La condition écrite en colonne N est remplie. Jamais pour un critère « Applicable à tous les services » | 22 |

## Le score : 13 %

Score = points des critères validés ÷ points des critères applicables. Un critère prioritaire vaut 1,5 point, un recommandé 1,25, un modéré 1.
Ici : 9,5 ÷ 72,75 = 13 %. Les 22 critères « Non applicable » sont retirés du calcul. Les critères « À évaluer » restent au dénominateur.

## Les preuves admises

1. Le code et la configuration du site (`demos/demo1/hexalog-ecoconception-v1.3/site-classique`).
2. Le rapport de mesure du 8 décembre 2026 (pièce 06 du dossier d'entreprise).
3. Les entretiens du 9 décembre 2026 (pièce 00) et la facture cloud (pièce 05).
4. Deux tests faits le 9 décembre 2026 sur le site en ligne : protocole servi (HTTP/1.1, pas de HTTPS) et affichage à 360, 768 et 1 200 pixels de large.

Aucune justification ne s'appuie sur une supposition : sans preuve, le critère n'est pas validé.

## Une différence avec le fichier officiel

Les formules des colonnes L et M (score par critère) utilisaient la fonction IFS, qui s'affichait en erreur après remplissage. Elles sont remplacées par des fonctions SI qui donnent le même résultat. Rien d'autre n'est modifié.
