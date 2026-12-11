"""Génère le TP « Diagnostic numérique responsable d'HexaLog » (3 h 30).

Lancement, depuis le dossier du TP :
    python _generation/generer.py

Règle du TP : une valeur n'a que trois origines possibles.
  1. un document de l'entreprise, rangé dans « 1-dossier-entreprise » ;
  2. un outil du métier, exécuté (EcoDiag, rapport de mesure du site, grille RGESN de l'Arcep) ;
  3. un texte ou un référentiel publié, cité avec sa fiche, sa page ou son article (onglet « Reperes »).
Les résultats attendus sont calculés ici en Python, puis comparés à ceux que le classeur recalcule.
"""
import csv
import re
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ICI = Path(__file__).resolve().parent
TP = ICI.parent
DOSSIER = TP / "1-dossier-entreprise"
REFS = TP / "2-referentiels"
CORR = TP / "correction"
sys.path.insert(0, str(ICI))

# ═════════════════════ 1. DOCUMENTS DE L'ENTREPRISE (données fictives, cohérentes entre elles) ═════════════════════
EFFECTIF, SITES, CA = 450, 3, 85
DATE_ENTRETIENS = "9 décembre 2026"

# 01 — inventaire du parc : type, nombre, durée de renouvellement constatée (ans), prix d'achat moyen (€ HT)
PARC = [
    ("Ordinateur portable", 340, 3, 900),
    ("Ordinateur fixe", 180, 3, 700),
    ("Écran", 420, 5, 220),
    ("Smartphone", 160, 2, 550),
]
# 07 — proposition tarifaire du fournisseur de matériel : surcoût par équipement acheté (€ HT) pour tenir 5 ans
SURCOUT = {"Ordinateur portable": 90, "Ordinateur fixe": 60, "Écran": 0, "Smartphone": 40}
# 02 — facture d'électricité du siège, octobre 2026
FACT_KWH, FACT_HT = 71300, 11408.00
# 03 — relevé de la salle serveurs : famille, type, nombre, W par serveur, CPU moyen %, observation
SERVEURS = [
    ("Hôtes de virtualisation", "Hôte", 4, 450, 32, "56 machines virtuelles hébergées"),
    ("Serveurs applicatifs (entrepôt, transport)", "Dédié", 20, 320, 13, ""),
    ("Serveurs de bases de données", "Dédié", 8, 400, 18, ""),
    ("Serveurs de fichiers et d'impression", "Dédié", 8, 260, 9, ""),
    ("Serveurs web et intranet", "Dédié", 6, 280, 10, ""),
    ("Annuaire, supervision, sauvegarde", "Dédié", 6, 220, 8, ""),
    ("Serveurs sans activité", "Dédié", 8, 190, 1, "Aucune connexion depuis 6 mois"),
]
VM = 56
H_OCT = 744                                   # heures d'octobre
KWH_PDU = 18000 / 1000 * H_OCT                # 13 392 kWh relevés aux prises pilotées
KWH_SALLE = 26784                             # compteur divisionnaire de la salle
CONSIGNE = 19
# 04 — devis de l'intégrateur
HOTES_CIBLE, W_HOTE = 6, 600
PUE_ENGAGE = 1.6
INV_REGROUP, INV_CONFIN = 68000, 12000
# 05 — facture cloud de novembre 2026
PAR, FRA = "eu-west-3 (Paris)", "eu-central-1 (Francfort)"
CATS = ["Production correcte", "Hors-production en continu", "Surdimensionnée", "Orpheline", "Rétention non maîtrisée"]
# ressource, service, type, environnement, région, heures, CPU %, € par mois, propriétaire, remarque | constat attendu
CLOUD = [
    ("web-prod (2 machines)", "EC2", "2 × m5.xlarge", "prod", PAR, 720, 37, 304, "equipe-web", "", CATS[0]),
    ("api-prod-01", "EC2", "m5.2xlarge", "prod", PAR, 720, 9, 304, "equipe-web", "Tarif d'une m5.xlarge : 152 € par mois", CATS[2]),
    ("db-prod", "RDS", "db.m5.xlarge", "prod", PAR, 720, 31, 290, "equipe-web", "", CATS[0]),
    ("web-rec et api-rec (2 machines)", "EC2", "2 × m5.xlarge", "recette", FRA, 720, 4, 332, "equipe-web", "", CATS[1]),
    ("db-rec", "RDS", "db.m5.large", "recette", FRA, 720, 5, 150, "equipe-web", "", CATS[1]),
    ("dev (4 machines)", "EC2", "4 × t3.large", "dev", FRA, 720, 5, 260, "equipe-web", "", CATS[1]),
    ("data-dev-01", "EC2", "r5.xlarge", "dev", FRA, 720, 2, 215, "equipe-data", "", CATS[1]),
    ("s3-donnees", "S3", "Standard, 6 To", "prod", PAR, 720, "", 138, "equipe-data", "", CATS[0]),
    ("s3-sauvegardes", "S3", "Standard, 9 To", "prod", PAR, 720, "", 207, "equipe-infra", "Aucune règle de suppression", CATS[4]),
    ("volumes (3 × 500 Go)", "EBS", "Volumes", "", FRA, 720, "", 138, "", "Non attachés depuis plus de 6 mois", CATS[3]),
    ("instantanés 2023-2024", "EBS", "Instantanés, 4 To", "", FRA, 720, "", 184, "", "Instantanés de volumes supprimés", CATS[3]),
    ("ancien-poc-ia", "EC2", "g4dn.xlarge", "", FRA, 720, 0, 410, "", "Projet arrêté en mars 2026", CATS[3]),
]
H_UTILES, H_SEMAINE = 60, 168                 # entretien DSI : lundi-vendredi, 8 h-20 h
MOIS_GARDES, MOIS_UTILES = 30, 12             # entretien DSI
SEUIL_CPU = 10                                # entretien DSI : règle interne
# 06 — rapport de mesure du site web (8 décembre 2026) : contrôle, mesuré, accueil, suivi, accueil maquette, suivi maquette
MESURES = [
    ("Poids transféré de la page (Ko)", 15718, 6109.9, 36.8, 6.4),
    ("Nombre de requêtes HTTP", 42, 28, 13, 5),
    ("Nombre d'éléments de la page (DOM)", 232, 20102, 148, 286),
    ("Note EcoIndex", "C", "E", "A", "A"),
    ("Émissions par page vue, calcul EcoIndex (gCO2e)", 1.68, 2.36, 1.22, 1.30),
    ("Pages vues par mois (statistiques d'audience)", 100000, 60000, 100000, 60000),
]
MESURES_DETAIL = [
    ("Ressources texte compressées", "0 sur 21", "0 sur 20", "2 sur 2", "4 sur 4"),
    ("Ressources statiques mises en cache", "0 sur 39", "0 sur 26", "12 sur 12", "2 sur 2"),
    ("Vidéo en lecture automatique", "1 (4 465,5 Ko)", "0", "0", "0"),
    ("Page prête en 3G simulée (s)", "70,5", "62,2", "0,4", "0,6"),
]

# ═════════════════════ 2. REPÈRES PUBLIÉS (relus dans leur source ; voir « 2-referentiels ») ═════════════════════
MINUMECO = "Guide de bonnes pratiques numérique responsable pour les organisations (MiNumEco, version 1, 2023)"
URL_MIN = "https://ecoresponsable.numerique.gouv.fr/publications/bonnes-pratiques/"
URL_RGESN = "https://ecoresponsable.numerique.gouv.fr/publications/referentiel-general-ecoconception/"
URL_1670 = "https://eur-lex.europa.eu/legal-content/FR/TXT/HTML/?uri=CELEX:32023R1670"
URL_ECODIAG = "https://guenneba.gitlabpages.inria.fr/ecodiag"
# Adresses en ligne du site de démonstration (demos/demo1, déploiement VPS). Vides tant que le site n'est pas déployé :
# le guide demande alors à l'apprenant de les obtenir du formateur.
URL_SITE_ACTUEL, URL_SITE_MAQUETTE = "http://51.254.220.21:8081", "http://51.254.220.21:8082"
URL_SDES = "https://www.statistiques.developpement-durable.gouv.fr/prix-du-gaz-et-de-lelectricite-au-premier-semestre-2026"
FE_ELEC = 0.0519    # Base Carbone de l'ADEME, « Electricité, 2024 - mix moyen », France continentale (lu le 9 décembre 2026)
# n°, domaine, repère, valeur chiffrée (ou None), unité, source exacte, nature, lien
REPERES = [
    ("R1", "Postes", "Durée de garantie à exiger à l'achat, pour tous les matériels : 5 ans au minimum, 7 ans dans l'idéal",
     5, "ans", MINUMECO + ", fiche e.2, p. 53 : « aux garanties longues (a minima 5, idéalement 7 ans) pour tous les matériels »",
     "Référentiel public", URL_MIN),
    ("R2", "Postes", "Smartphones : mises à jour du système fournies pendant au moins 5 ans après la fin de la mise sur le marché du modèle ; "
     "pièces de rechange pendant au moins 7 ans après cette même date. S'applique aux modèles mis sur le marché depuis le 20 juin 2025",
     5, "ans", "Règlement (UE) 2023/1670, annexe II, partie B, points 1.1 et 1.2, dans sa version rectifiée le 20 novembre 2023 ; article 10", "Règlement européen", URL_1670),
    ("R3", "Postes", "Empreinte de fabrication d'un équipement : ordinateur portable 260, ordinateur fixe 300, écran 430, smartphone 63, serveur 1 300",
     None, "kgCO2e par unité", "Outil EcoDiag (CNRS, GDS EcoInfo), version 2025-09-01, modèles par défaut ; valeurs affichées par l'outil le 9 décembre 2026",
     "Outil du métier", URL_ECODIAG),
    ("R4", "Serveurs", "Arrêter et décommissionner les matériels et services qui ne servent plus",
     None, "", MINUMECO + ", fiche h.6, p. 87", "Référentiel public", URL_MIN),
    ("R5", "Serveurs", "Mutualiser les serveurs par la virtualisation ; indicateur : % des serveurs virtualisés",
     None, "", MINUMECO + ", fiche h.4, p. 85", "Référentiel public", URL_MIN),
    ("R6", "Serveurs", "PUE de l'hébergement inférieur à 1,5 (mesuré)",
     1.5, "", "RGESN (mai 2024), critère 8.3, niveau prioritaire : « un PUE inférieur à 1,5 en réel »", "Référentiel public", URL_RGESN),
    ("R7", "Serveurs", "Confiner les baies ; porter la température de fonctionnement à plus de 24 °C",
     24, "°C", MINUMECO + ", fiche h.3, p. 84", "Référentiel public", URL_MIN),
    ("R8", "Cloud", "Environnements de développement, de préproduction et de test désactivés sur les plages où ils sont inutilisés",
     None, "", "RGESN (mai 2024), critère 3.7", "Référentiel public", URL_RGESN),
    ("R9", "Cloud", "Stratégie de décommissionnement : lister les composants et environnements actifs, traiter ceux qui ne sont plus utilisés",
     None, "", "RGESN (mai 2024), critère 2.7, niveau prioritaire", "Référentiel public", URL_RGESN),
    ("R10", "Cloud", "Architecture qui adapte les ressources allouées au besoin réel",
     None, "", "RGESN (mai 2024), critère 3.2", "Référentiel public", URL_RGESN),
    ("R11", "Cloud", "Durée de conservation définie ; suppression ou archivage des données qui la dépassent",
     None, "", "RGESN (mai 2024), critère 7.2", "Référentiel public", URL_RGESN),
    ("R12", "Site web", "Cibles d'une page : 1 024 Ko, 40 requêtes, 600 éléments",
     1024, "Ko", "Cibles affichées par ecoindex.fr dans chaque résultat d'analyse (relevées le 8 décembre 2026)", "Outil du métier",
     "https://www.ecoindex.fr"),
    ("R13", "Site web", "78 critères d'écoconception des services numériques, d'application volontaire",
     None, "", "RGESN (mai 2024) ; grille de déclaration de l'Arcep, téléchargée sur arcep.fr le 8 décembre 2026, fournie dans « 2-referentiels »",
     "Référentiel public", URL_RGESN),
    ("R14", "Tous", "Facteur d'émission de l'électricité, mix moyen de la France continentale",
     FE_ELEC, "kgCO2e/kWh", "ADEME, Base Carbone, ligne « Electricité, 2024 - mix moyen », France continentale : 0,0519 "
     "(jeu de données ouvert, lu le 9 décembre 2026)", "Base de données publique", "https://data.ademe.fr/datasets/base-carboner"),
    ("R15", "Tous", "Prix moyen de l'électricité payé par les entreprises en France, hors TVA, 1er semestre 2026 : 150,0 €/MWh "
     "(156,7 €/MWh pour une consommation de 500 à 1 999 MWh par an). Sert à contrôler la facture, pas à la remplacer",
     0.1567, "€/kWh", "SDES, « Prix du gaz et de l'électricité au premier semestre 2026 », 4 décembre 2026 ; Eurostat, table nrg_pc_205",
     "Statistique publique", URL_SDES),
    ("R16", "Pilotage", "Nommer une personne chargée de coordonner la démarche ; mettre en place et suivre des indicateurs de pilotage",
     None, "", MINUMECO + ", fiches a.1, p. 24, et a.3, p. 27, toutes deux de niveau prioritaire", "Référentiel public", URL_MIN),
]
PDF, GRILLE = "2-referentiels/guide-bonnes-pratiques-minumeco-v1.pdf", "2-referentiels/grille-rgesn-officielle-arcep.xlsx"
COL = "colonnes « Libellé du critère » et « Synthèse du moyen de test ou de contrôle »"
RPDF = "2-referentiels/rgesn-2024-referentiel-officiel.pdf"
# page du PDF officiel du RGESN (131 pages, 29 mai 2024) où commence chaque critère utilisé
PAGE_RGESN = {"1.5": 26, "2.3": 39, "2.7": 45, "3.2": 52, "3.7": 59, "4.1": 61, "6.1": 93, "6.2": 94, "6.3": 95, "7.2": 103, "8.1": 108, "8.3": 111}
# critères dont la rubrique « Moyen de test ou de contrôle » est sur la page suivante (vérifié dans le PDF le 9 décembre 2026)
PAGE_TEST = {"1.5": 27, "4.1": 62, "8.1": 109}
# onglet de la grille de l'Arcep où se trouve chaque critère examiné
ONGLET_GRILLE = {"1.5": "1 Stratégie (1)", "2.3": "2 Spécifications (1)", "4.1": "4 UX UI (1)", "6.1": "6 Frontend", "6.2": "6 Frontend",
                 "6.3": "6 Frontend", "8.1": "8 Hébergement (1)"}


def pages(n):
    return f"p. {PAGE_RGESN[n]}-{PAGE_TEST[n]}" if n in PAGE_TEST else f"p. {PAGE_RGESN[n]}"


# où vérifier chaque repère soi-même : fichier fourni et emplacement, ou outil et manipulation
OU = {
    "R1": f"Fichier fourni {PDF}, page 53 du PDF, fiche e.2, liste « Un achat responsable se traduit par un choix de matériels »",
    "R2": "En ligne seulement (EUR-Lex, lien ci-contre) : annexe II, partie B, point 1.2, 6) a) pour les mises à jour, à lire avec le rectificatif du 20 novembre 2023 (« date de fin de mise sur le marché ») ; point 1.1, 1) a) pour les pièces ; article 10 pour la date",
    "R3": "Dans EcoDiag, méthode « Par liste d'inventaire (stock) » : saisir une quantité de 1 sur chaque ligne et choisir « unité » dans l'en-tête "
          "de la colonne « kgCO2e » ; l'outil affiche 260, 300, 430, 63 et, pour la ligne « Serveur – Modèle par défaut », 1 300. Les données de l'outil sont publiées : "
          "gitlab.inria.fr/ecodiag/ecodiag-lib, fichier src/devices.js",
    "R4": f"Fichier fourni {PDF}, page 87 du PDF, fiche h.6",
    "R5": f"Fichier fourni {PDF}, page 85 du PDF, fiche h.4 (texte et encadré « Exemple d'indicateur de pilotage »)",
    "R6": f"Fichier fourni {RPDF}, pages 111 et 112, critère 8.3, « Moyen de test ou de contrôle ». Aussi : {GRILLE}, onglet « 8 Hébergement (1) », {COL}",
    "R7": f"Fichier fourni {PDF}, page 84 du PDF, fiche h.3",
    "R8": f"Fichier fourni {RPDF}, page 59, critère 3.7. Aussi : {GRILLE}, onglet « 3 Architecture », {COL}",
    "R9": f"Fichier fourni {RPDF}, page 45, critère 2.7. Aussi : {GRILLE}, onglet « 2 Spécifications (2) », {COL}",
    "R10": f"Fichier fourni {RPDF}, page 52, critère 3.2. Aussi : {GRILLE}, onglet « 3 Architecture », {COL}",
    "R11": f"Fichier fourni {RPDF}, page 103, critère 7.2. Aussi : {GRILLE}, onglet « 7 Backend », {COL}",
    "R12": "Sur ecoindex.fr : lancer l'analyse de n'importe quelle page ; le résultat affiche la « cible » à côté du poids, de la complexité et des requêtes",
    "R13": f"Fichier fourni {RPDF} (131 pages ; liste des 78 critères pages 15 à 18). Aussi : {GRILLE}, onglets 1 à 9",
    "R14": "En ligne seulement (jeu de données ouvert de la Base Carbone, lien ci-contre) : rechercher « Electricité 2024 mix moyen », ligne « France continentale »",
    "R16": f"Fichier fourni {PDF}, pages 24 (fiche a.1) et 27 (fiche a.3) du PDF",
    "R15": "En ligne seulement (page du SDES, lien ci-contre) : paragraphe sur le prix payé par les entreprises",
}
FAB = {"Ordinateur portable": 260, "Ordinateur fixe": 300, "Écran": 430, "Smartphone": 63}
# durée cible, repère, justification
CIBLES = {
    "Ordinateur portable": (5, "R1", "Garantie de 5 ans exigée à l'achat : l'ordinateur reste couvert pendant toute sa durée d'usage"),
    "Ordinateur fixe": (5, "R1", "Même raisonnement que pour les portables"),
    "Écran": (5, "R1", "Déjà gardés 5 ans : durée égale au repère, aucune action"),
    "Smartphone": (5, "R2", "Mises à jour dues au moins 5 ans après la fin de la mise sur le marché du modèle : un smartphone acheté pendant que son modèle est commercialisé reste mis à jour au moins 5 ans"),
}
# relevés de l'outil EcoDiag (exécuté le 9 décembre 2026 avec ce parc), fabrication par ligne, kgCO2e par an
ECODIAG_ACTUEL = {"Ordinateur portable": 29467, "Ordinateur fixe": 18000, "Écran": 36120, "Smartphone": 5040}
ECODIAG_CIBLE = {"Ordinateur portable": 17680, "Ordinateur fixe": 10800, "Écran": 36120, "Smartphone": 2016}
FAB_SERVEUR, DUREE_HOTES = 1300, 5        # EcoDiag, « Serveur – Modèle par défaut » ; durée = garantie du devis (pièce 04)
ECODIAG_HOTES = 1560                      # relevé EcoDiag : 6 serveurs, durée de vie 5 ans, kgCO2e par an

STATUTS = ["Validé", "Non validé", "Non applicable", "À évaluer", "En cours"]      # liste de la grille de l'Arcep
# n°, libellé officiel, priorité, preuve attendue, statut attendu
RGESN = [
    ("1.5", "Le service numérique s’est-il fixé des objectifs en matière de réduction ou de limitation de ses propres impacts environnementaux ?",
     "Prioritaire", "Entretien, responsable du site : aucun objectif", STATUTS[1]),
    ("2.3", "Le service numérique est-il utilisable via une connexion bas débit ou hors connexion ?",
     "Recommandé", "Rapport de mesure : en 3G simulée, page prête en 70,5 s (accueil) et 62,2 s (suivi) ; jugée inutilisable", STATUTS[1]),
    ("4.1", "Le service numérique comporte-t-il uniquement des animations, vidéos et sons dont la lecture automatique est désactivée ?",
     "Prioritaire", "Rapport de mesure : 1 vidéo en lecture automatique sur l'accueil", STATUTS[1]),
    ("6.1", "Le service numérique s’astreint-il à un poids maximum et une limite de requête par écran ?",
     "Recommandé", "Entretien : aucune limite fixée ; 15 718 Ko et 42 requêtes sur l'accueil", STATUTS[1]),
    ("6.2", "Le service numérique utilise-t-il des mécanismes de mise en cache pour la totalité des contenus transférés dont il a le contrôle ?",
     "Recommandé", "Rapport de mesure : 0 ressource sur 39 mise en cache", STATUTS[1]),
    ("6.3", "Le service numérique a-t-il mis en place des techniques de compression pour les ressources transférées dont il a le contrôle ?",
     "Modéré", "Rapport de mesure : 0 ressource texte sur 21 compressée", STATUTS[1]),
    ("8.1", "Le service numérique utilise-t-il un hébergement ayant une démarche de réduction de son empreinte environnementale ?",
     "Prioritaire", "Entretien : aucun document de l'hébergeur ; preuve à demander", STATUTS[3]),
]

# ═════════════════════ 3. CALCULS DE RÉFÉRENCE ═════════════════════
R = {}
R["prix_kwh"] = FACT_HT / FACT_KWH
R["achats_actuel"] = [p[1] / p[2] for p in PARC]
R["achats_cible"] = [p[1] / CIBLES[p[0]][0] for p in PARC]
R["evites"] = [a - c for a, c in zip(R["achats_actuel"], R["achats_cible"])]
R["eur_ligne"] = [e * p[3] for e, p in zip(R["evites"], PARC)]
R["kg_ligne"] = [e * FAB[p[0]] for e, p in zip(R["evites"], PARC)]
R["net_ligne"] = [x - c * SURCOUT[p[0]] for x, c, p in zip(R["eur_ligne"], R["achats_cible"], PARC)]
R["eur_postes"], R["kg_postes"], R["net_postes"] = sum(R["eur_ligne"]), sum(R["kg_ligne"]), sum(R["net_ligne"])
R["eco_actuel"], R["eco_cible"] = sum(ECODIAG_ACTUEL.values()), sum(ECODIAG_CIBLE.values())
R["pue"] = KWH_SALLE / KWH_PDU
R["w_total"] = sum(s[2] * s[3] for s in SERVEURS)
R["nb_srv"] = sum(s[2] for s in SERVEURS)
R["cpu"] = sum(s[2] * s[4] for s in SERVEURS) / R["nb_srv"]
R["virtu"] = VM / (VM + R["nb_srv"] - SERVEURS[0][2])
R["kwh_actuel"] = R["w_total"] / 1000 * 8760 * R["pue"]
W_ZOMBIES = SERVEURS[-1][2] * SERVEURS[-1][3]
W_CIBLE = HOTES_CIBLE * W_HOTE
R["kwh_s1"] = W_ZOMBIES / 1000 * 8760 * R["pue"]
R["kwh_s2"] = (R["w_total"] - W_ZOMBIES - W_CIBLE) / 1000 * 8760 * R["pue"]
R["kwh_s3"] = W_CIBLE / 1000 * 8760 * (R["pue"] - PUE_ENGAGE)
R["kwh_srv"] = R["kwh_s1"] + R["kwh_s2"] + R["kwh_s3"]
R["kwh_cible"] = R["kwh_actuel"] - R["kwh_srv"]
cat = lambda c: sum(l[7] for l in CLOUD if l[10] == c)
R["cloud_total"] = sum(l[7] for l in CLOUD)
TAUX = [1 - H_UTILES / H_SEMAINE, 0.5, 1.0, 1 - MOIS_UTILES / MOIS_GARDES]      # dans l'ordre de CATS[1:]
R["g_cloud"] = [cat(c) * t for c, t in zip(CATS[1:], TAUX)]
R["g_cloud_mois"] = sum(R["g_cloud"])
M = {m[0]: m for m in MESURES}
PV, PO, GC = M["Pages vues par mois (statistiques d'audience)"], M["Poids transféré de la page (Ko)"], \
    M["Émissions par page vue, calcul EcoIndex (gCO2e)"]
R["web_go"] = ((PO[1] - PO[3]) * PV[1] + (PO[2] - PO[4]) * PV[2]) / 1024 / 1024
R["web_kg"] = ((GC[1] - GC[3]) * PV[1] + (GC[2] - GC[4]) * PV[2]) * 12 / 1000

assert abs(R["pue"] - 2.0) < 1e-9 and R["w_total"] == 18000 and R["nb_srv"] == 60
assert abs(KWH_PDU - 13392) < 1e-9
assert all(round(p[1] * FAB[p[0]] / p[2]) == ECODIAG_ACTUEL[p[0]] for p in PARC)             # EcoDiag = nombre × facteur / durée
assert all(round(p[1] * FAB[p[0]] / CIBLES[p[0]][0]) == ECODIAG_CIBLE[p[0]] for p in PARC)
assert abs((R["eco_actuel"] - R["eco_cible"]) - R["kg_postes"]) < 2
assert abs(R["kwh_cible"] - W_CIBLE / 1000 * 8760 * PUE_ENGAGE) < 1e-6
assert abs(R["prix_kwh"] - 0.16) < 1e-9
assert HOTES_CIBLE * FAB_SERVEUR / DUREE_HOTES == ECODIAG_HOTES


def plan():
    """Les douze actions du plan : n°, action, domaine, constat, repère, €/an (None = non chiffré), kgCO2e/an (None = non estimé),
    investissement (None = non chiffré), effort, échéance, indicateur de suivi et cible."""
    p, e = R["prix_kwh"], FE_ELEC
    g = R["g_cloud"]
    return [
        ("G1", "Nommer un référent numérique responsable et suivre les indicateurs du plan", "Pilotage",
         "Ni responsable désigné ni bilan du numérique (entretien, direction générale)", "R16",
         None, None, 0, "Faible", "3 mois", "Référent nommé ; indicateurs du plan suivis"),
        ("P1", "Porter de 3 à 5 ans la durée de renouvellement des ordinateurs, avec 5 ans de garantie", "Postes",
         "520 ordinateurs renouvelés tous les 3 ans : 173 achats par an", "R1",
         R["net_ligne"][0] + R["net_ligne"][1], R["kg_ligne"][0] + R["kg_ligne"][1], 0, "Fort", "12 mois",
         "Durée de renouvellement des ordinateurs : 5 ans"),
        ("P2", "Porter de 2 à 5 ans la durée de renouvellement des smartphones, avec 5 ans de mises à jour", "Postes",
         "160 smartphones renouvelés tous les 2 ans : 80 achats par an", "R2",
         R["net_ligne"][3], R["kg_ligne"][3], 0, "Fort", "12 mois", "Durée de renouvellement des smartphones : 5 ans"),
        ("S1", "Arrêter les 8 serveurs sans activité", "Serveurs", "8 serveurs sans connexion depuis 6 mois, 1 520 W en continu", "R4",
         R["kwh_s1"] * p, R["kwh_s1"] * e, 0, "Faible", "3 mois", "Serveurs sans activité : 0"),
        ("S2", "Regrouper les serveurs utiles sur 6 hôtes de virtualisation", "Serveurs",
         "48 serveurs dédiés utiles ; processeurs utilisés à 12 % en moyenne", "R5",
         R["kwh_s2"] * p, R["kwh_s2"] * e - ECODIAG_HOTES, INV_REGROUP, "Fort", "12 mois", "Serveurs physiques : 6"),
        ("S3", "Confiner les baies", "Serveurs", "PUE mesuré de 2,0 ; baies non confinées", "R6, R7",
         R["kwh_s3"] * p, R["kwh_s3"] * e, INV_CONFIN, "Fort", "24 mois", "PUE mesuré : 1,6 après confinement (devis) ; repère : moins de 1,5"),
        ("S4", "Relever la consigne de climatisation au-dessus de 24 °C, par paliers", "Serveurs", "Consigne à 19 °C", "R7",
         None, None, 0, "Faible", "3 mois", "Consigne de climatisation : plus de 24 °C"),
        ("C1", "Éteindre la recette et le développement hors des heures de travail", "Cloud",
         "957 € par mois d'environnements allumés 168 h par semaine pour 60 h utiles", "R8",
         g[0] * 12, None, 0, "Faible", "3 mois", "Heures de fonctionnement hors production : 60 h par semaine"),
        ("C2", "Réduire la taille de api-prod-01", "Cloud", "Machine à 304 € par mois, processeur à 9 % en moyenne", "R10",
         g[1] * 12, None, 0, "Faible", "3 mois", "Machines de production sous 10 % de processeur : 0"),
        ("C3", "Supprimer les ressources sans propriétaire ni usage", "Cloud", "3 lignes sans étiquette de propriétaire : 732 € par mois", "R9",
         g[2] * 12, None, 0, "Faible", "3 mois", "Ressources sans étiquette de propriétaire : 0"),
        ("C4", "Limiter les sauvegardes à 12 mois", "Cloud", "30 mois de sauvegardes conservés, 12 mois nécessaires", "R11",
         g[3] * 12, None, 0, "Faible", "3 mois", "Durée de conservation des sauvegardes : 12 mois"),
        ("W1", "Mettre en ligne la maquette écoconçue du site", "Site web",
         "Accueil : 15 718 Ko ; 6 critères du RGESN non validés sur 7 examinés", "R12, R13",
         None, R["web_kg"], None, "Fort", "24 mois", "Poids de chaque page : moins de 1 024 Ko"),
    ]


def ans(x):
    return fr(x, 1) + (" an" if x < 2 else " ans")


def fr(x, d=0, unite=""):
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s + (" " + unite if unite else "")


# ═════════════════════ 4. DOSSIER DE L'ENTREPRISE ═════════════════════
CSS = """body{font:16px/1.55 Georgia,serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1d2a33}
h1{font:700 1.5rem system-ui,sans-serif;margin-bottom:.2rem}h2{font:700 1.1rem system-ui,sans-serif;margin-top:1.8rem;
border-bottom:2px solid #0b4f5c;padding-bottom:.2rem}p.c{color:#56646e;font-size:.9rem}
table{border-collapse:collapse;width:100%;margin:.8rem 0;font:.92rem system-ui,sans-serif}
th,td{border:1px solid #b8c2c8;padding:.35rem .5rem;text-align:left;vertical-align:top}th{background:#eef1f3}
td.n{text-align:right;white-space:nowrap}dt{font:600 .95rem system-ui,sans-serif;margin-top:.9rem}dd{margin:.2rem 0 0 0}
.entete{display:flex;justify-content:space-between;gap:2rem;font:.9rem system-ui,sans-serif}"""


def page(titre, corps):
    return ('<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{titre}</title><style>{CSS}</style></head><body>{corps}</body></html>")


def table(entetes, lignes, num=()):
    h = "".join(f"<th>{e}</th>" for e in entetes)
    b = "".join("<tr>" + "".join(f'<td class="n">{c}</td>' if i in num else f"<td>{c}</td>" for i, c in enumerate(l)) + "</tr>"
                for l in lignes)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def ecrire_csv(chemin, entetes, lignes):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(entetes)
        for l in lignes:
            w.writerow([str(v).replace(".", ",") if isinstance(v, float) else v for v in l])


ENTRETIENS = [
    ("Direction générale", [
        ("Qu'attendez-vous de cette mission ?",
         "Une vision claire de notre situation et les décisions à prendre en priorité. La facture d'électricité pèse sur nos comptes "
         "et notre banque nous interroge sur notre trajectoire climat."),
        ("Par quoi voulez-vous commencer ?",
         "Par ce qui ne demande ni budget ni projet. Les investissements passeront au budget 2027 s'ils sont justifiés par un gain chiffré."),
        ("Avez-vous un bilan des émissions du numérique, un responsable désigné ?",
         "Non. Aucun bilan ne couvre le numérique et personne n'est chargé du sujet."),
    ]),
    ("Achats", [
        ("À quel rythme renouvelez-vous les équipements ?",
         "Les ordinateurs tous les 3 ans, les smartphones tous les 2 ans, les écrans tous les 5 ans : c'est la durée de nos contrats. "
         "Le détail est dans l'inventaire (pièce 01)."),
        ("Quelle garantie achetez-vous ?", "3 ans sur les ordinateurs, 2 ans sur les smartphones. Nous n'avons jamais demandé plus."),
        ("Un achat important est-il prévu ?",
         "Oui, l'appel d'offres de renouvellement du parc part en 2027. Notre fournisseur actuel nous a déjà chiffré des garanties plus longues (pièce 07)."),
    ]),
    ("Direction des systèmes d'information", [
        ("Que contient la salle serveurs ?",
         "60 serveurs physiques, détaillés dans le relevé (pièce 03). Huit n'ont reçu aucune connexion depuis six mois. "
         "Les 4 hôtes de virtualisation hébergent 56 machines virtuelles."),
        ("Comment la salle est-elle refroidie ?", "La consigne de climatisation est à 19 °C. Les baies ne sont pas confinées."),
        ("Un projet est-il à l'étude ?", "Oui : le devis de notre intégrateur (pièce 04)."),
        ("Comment sont utilisés les environnements cloud ?",
         "La recette et le développement servent du lundi au vendredi, de 8 h à 20 h, soit 60 heures par semaine. Ils tournent pourtant "
         "24 heures sur 24. En production, nous jugeons une machine trop grande quand son processeur reste sous 10 % en moyenne. "
         "Nous conservons 30 mois de sauvegardes ; 12 mois suffisent à nos obligations."),
        ("Quelle charge votre équipe peut-elle absorber ?", "Pas plus de deux projets lourds à la fois."),
    ]),
    ("Responsable du site web", [
        ("Avez-vous des mesures du site ?", "Oui, le rapport de mesure du 8 décembre 2026 (pièce 06)."),
        ("Comment l'écoconception est-elle organisée ?", "Nous n'avons ni objectif de réduction, ni poids maximal fixé par page."),
        ("Une nouvelle version est-elle prévue ?",
         "L'agence a livré une maquette écoconçue des deux pages, mesurée avec le même outil : ce sont les colonnes « maquette » du rapport."),
        ("Quel hébergement ?",
         "Le site tourne sur les machines web-prod de la facture cloud (pièce 05). Nous n'avons aucun document de l'hébergeur "
         "sur sa démarche environnementale."),
    ]),
]


def dossier():
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for f in DOSSIER.iterdir():
        f.unlink()
    blocs = "".join(f"<h2>{qui}</h2><dl>" + "".join(f"<dt>{q}</dt><dd>{r}</dd>" for q, r in qr) + "</dl>" for qui, qr in ENTRETIENS)
    (DOSSIER / "00-fiche-entreprise-et-entretiens.html").write_text(page("HexaLog — fiche et entretiens", f"""
<h1>HexaLog — fiche de l'entreprise et comptes rendus d'entretien</h1>
<p class="c">Entreprise fictive créée pour la formation. Entretiens du {DATE_ENTRETIENS}.</p>
<h2>Fiche de l'entreprise</h2>
{table(["Rubrique", "Information"], [("Activité", "Logistique et transport pour le compte d'entreprises"),
    ("Effectif", f"{EFFECTIF} salariés"), ("Sites", f"{SITES} : un siège avec la salle serveurs, deux entrepôts"),
    ("Chiffre d'affaires", f"{CA} M€"),
    ("Numérique", "Parc de postes, une salle serveurs au siège, un compte chez un fournisseur de cloud, un site web public")])}
<h2>Pièces du dossier</h2>
{table(["Pièce", "Document", "Fourni par"], [
    ("01", "Inventaire du parc d'équipements, extrait de l'outil de gestion de parc (30 novembre 2026)", "Achats"),
    ("02", "Facture d'électricité du siège, octobre 2026", "Comptabilité"),
    ("03", "Relevé de la salle serveurs, octobre 2026", "DSI"),
    ("04", "Devis de l'intégrateur pour le regroupement des serveurs", "DSI"),
    ("05", "Facture cloud détaillée, novembre 2026", "DSI"),
    ("06", "Rapport de mesure du site web, 8 décembre 2026", "Responsable du site web"),
    ("07", "Proposition tarifaire du fournisseur de matériel pour l'appel d'offres de 2027", "Achats")])}
<h2>Comptes rendus d'entretien</h2>
<p class="c">Les réponses sont des déclarations. Dans le rapport, elles se citent avec la fonction de la personne et la date.</p>{blocs}"""),
        encoding="utf-8")
    ecrire_csv(DOSSIER / "01-inventaire-parc.csv",
               ["Type d'équipement", "Nombre", "Durée de renouvellement (ans)", "Prix d'achat moyen (€ HT)"], PARC)
    (DOSSIER / "02-facture-electricite-2026-10.html").write_text(page("Facture d'électricité — octobre 2026", f"""
<h1>Facture d'électricité</h1>
<div class="entete"><p><strong>Client :</strong> HexaLog SAS, siège<br><strong>Point de livraison :</strong> siège (bureaux et salle serveurs)</p>
<p><strong>Période :</strong> du 1er au 31 octobre 2026<br><strong>Facture n° :</strong> 2026-10-0457</p></div>
<p class="c">Document fictif créé pour la formation.</p>
{table(["Poste", "Montant (€ HT)"], [("Fourniture d'électricité", "6 987,40"), ("Acheminement (réseau)", "2 495,50"),
    ("Taxes et contributions, hors TVA", "1 925,10"), ("<strong>Total hors TVA</strong>", f"<strong>{fr(FACT_HT, 2)}</strong>"),
    ("TVA (20 %)", fr(FACT_HT * 0.2, 2)), ("<strong>Total TTC</strong>", f"<strong>{fr(FACT_HT * 1.2, 2)}</strong>")], num=(1,))}
<p><strong>Consommation de la période : {fr(FACT_KWH)} kWh</strong></p>"""), encoding="utf-8")
    lignes = [(s[0], s[1], s[2], s[3], s[4], s[5]) for s in SERVEURS]
    (DOSSIER / "03-releve-salle-serveurs.html").write_text(page("Relevé de la salle serveurs — octobre 2026", f"""
<h1>Relevé de la salle serveurs — octobre 2026</h1>
<p class="c">Document fictif créé pour la formation. Établi par la DSI d'HexaLog. Le tableau est aussi fourni au format CSV (pièce 03, fichier .csv).</p>
<h2>Serveurs physiques</h2>
<p>Puissance moyenne relevée sur le mois aux prises électriques pilotées (PDU) ; taux d'utilisation moyen du processeur relevé par la supervision.</p>
{table(["Famille", "Type", "Nombre", "Puissance moyenne par serveur (W)", "Processeur, moyenne (%)", "Observation"], lignes, num=(2, 3, 4))}
<h2>Compteurs du mois ({H_OCT} heures)</h2>
{table(["Compteur", "Ce qu'il mesure", "Énergie (kWh)"], [
    ("Prises pilotées (PDU)", "Serveurs seuls", fr(KWH_PDU)),
    ("Compteur divisionnaire de la salle", "Serveurs, climatisation, onduleurs", fr(KWH_SALLE))], num=(2,))}
<h2>Refroidissement</h2><p>Consigne de climatisation : {CONSIGNE} °C. Baies non confinées.</p>"""), encoding="utf-8")
    ecrire_csv(DOSSIER / "03-releve-salle-serveurs.csv",
               ["Famille", "Type", "Nombre", "Puissance moyenne par serveur (W)", "Processeur, moyenne (%)", "Observation"], SERVEURS)
    (DOSSIER / "04-devis-integrateur.html").write_text(page("Devis — regroupement des serveurs", f"""
<h1>Devis n° D-2026-118 — regroupement et confinement de la salle serveurs</h1>
<div class="entete"><p><strong>Émetteur :</strong> Intégra Systèmes (société fictive)<br><strong>Client :</strong> HexaLog SAS</p>
<p><strong>Date :</strong> 20 novembre 2026<br><strong>Validité :</strong> 3 mois</p></div>
<p class="c">Document fictif créé pour la formation.</p>
{table(["Lot", "Prestation", "Engagement de l'intégrateur", "Prix (€ HT)"], [
    ("1", f"Regroupement des serveurs utiles sur {HOTES_CIBLE} hôtes de virtualisation neufs, garantis 5 ans ; migration ; reprise des anciens serveurs",
     f"Puissance moyenne de {W_HOTE} W par hôte à la charge constatée", fr(INV_REGROUP)),
    ("2", "Confinement des allées froides ; réglage de la climatisation",
     f"PUE de {fr(PUE_ENGAGE, 1)} mesuré au compteur divisionnaire, six mois après la mise en service", fr(INV_CONFIN)),
    ("", "<strong>Total</strong>", "", f"<strong>{fr(INV_REGROUP + INV_CONFIN)}</strong>")], num=(3,))}
<p>Les serveurs sans activité ne sont pas migrés : leur arrêt est à la charge du client.</p>"""), encoding="utf-8")
    ecrire_csv(DOSSIER / "05-facture-cloud-2026-11.csv",
               ["Ressource", "Service", "Type", "Environnement", "Région", "Heures facturées", "Processeur, moyenne (%)",
                "Coût mensuel (€ HT)", "Propriétaire (étiquette)", "Remarque"], [l[:10] for l in CLOUD])
    def f2(v, d=1):
        return v if isinstance(v, str) else (fr(v) if float(v).is_integer() and d == 1 else fr(v, d))
    (DOSSIER / "06-rapport-mesure-site-web.html").write_text(page("Rapport de mesure du site web", f"""
<h1>Rapport de mesure du site web d'HexaLog</h1>
<p class="c">Mesures du 8 décembre 2026, faites avec un navigateur automatisé sur le site de démonstration de la formation
(site actuel et maquette écoconçue livrée par l'agence). La note et les émissions par page vue suivent la méthode EcoIndex.
Les pages vues viennent des statistiques d'audience d'HexaLog.</p>
<h2>Mesures principales</h2>
{table(["Mesure", "Accueil, site actuel", "Suivi d'expédition, site actuel", "Accueil, maquette", "Suivi, maquette"],
       [(m[0],) + tuple(f2(v, 2 if m[0].startswith("Émissions") else 1) for v in m[1:]) for m in MESURES], num=(1, 2, 3, 4))}
<h2>Mesures de détail</h2>
{table(["Mesure", "Accueil, site actuel", "Suivi d'expédition, site actuel", "Accueil, maquette", "Suivi, maquette"], MESURES_DETAIL, num=(1, 2, 3, 4))}"""),
        encoding="utf-8")


def piece07():
    (DOSSIER / "07-proposition-fournisseur-materiel.html").write_text(page("Proposition tarifaire — matériel", f"""
<h1>Proposition tarifaire n° P-2026-311 — garanties et mises à jour longues</h1>
<div class="entete"><p><strong>Émetteur :</strong> Bureautique Ouest (société fictive)<br><strong>Client :</strong> HexaLog SAS, service Achats</p>
<p><strong>Date :</strong> 25 novembre 2026<br><strong>Objet :</strong> préparation de l'appel d'offres de 2027</p></div>
<p class="c">Document fictif créé pour la formation. Les surcoûts s'ajoutent, pour chaque équipement acheté, au prix d'achat moyen de l'inventaire.</p>
{table(["Équipement", "Engagement", "Surcoût par équipement acheté (€ HT)"], [
    ("Ordinateur portable", "Garantie portée de 3 à 5 ans, intervention sur site, batterie comprise", SURCOUT["Ordinateur portable"]),
    ("Ordinateur fixe", "Garantie portée de 3 à 5 ans, intervention sur site", SURCOUT["Ordinateur fixe"]),
    ("Smartphone", "Modèle dont le fabricant fournit les mises à jour jusqu'à 5 ans après la livraison ; garantie de 5 ans ; un remplacement de batterie compris",
     SURCOUT["Smartphone"])], num=(2,))}
<p>Les écrans ne sont pas concernés : leurs conditions actuelles sont maintenues, sans surcoût.</p>"""), encoding="utf-8")


def referentiels():
    REFS.mkdir(parents=True, exist_ok=True)
    for src, nom in ((TP.parent / "archives/tp-diagnostic-hexalog/grille-rgesn-officielle-arcep.xlsx", "grille-rgesn-officielle-arcep.xlsx"),
                     (TP.parent.parent / "tools/guide-de-bonnes-pratiques-numerique-responsable-version-1.pdf",
                      "guide-bonnes-pratiques-minumeco-v1.pdf")):
        if src.exists() and not (REFS / nom).exists():
            shutil.copy2(src, REFS / nom)
    lignes = [(r[0], r[1], r[2], r[5], OU[r[0]], f'<a href="{r[7]}">{r[7]}</a>') for r in REPERES]
    (REFS / "reperes-et-sources.html").write_text(page("Repères et sources du diagnostic", f"""
<h1>Repères et sources du diagnostic</h1>
<p>Un repère est une valeur ou une règle <strong>publiée</strong> à laquelle on compare la situation de l'entreprise.
Chaque préconisation du rapport cite le numéro du repère qui la justifie. Les mêmes repères figurent dans l'onglet « Reperes » du classeur.</p>
<p>La colonne « Où le vérifier » dit, pour chaque repère, quel fichier ouvrir et à quel endroit, ou quelle manipulation faire dans l'outil.
Le RGESN est fourni sous deux formes : le référentiel complet (PDF de 131 pages) et la grille de déclaration de l'Arcep (tableur).</p>
{table(["N°", "Domaine", "Repère", "Source exacte", "Où le vérifier", "Lien"], lignes)}
<h2>Documents fournis dans ce dossier</h2>
<ul><li><strong>guide-bonnes-pratiques-minumeco-v1.pdf</strong> : le guide de la MiNumEco. Les numéros de page cités sont ceux du PDF.</li>
<li><strong>rgesn-2024-referentiel-officiel.pdf</strong> : le Référentiel général d'écoconception des services numériques, version 2024 (131 pages, fichier du 29 mai 2024),
téléchargé sur arcep.fr le 9 décembre 2026, non modifié. Les numéros de page cités sont ceux du PDF.</li>
<li><strong>grille-rgesn-officielle-arcep.xlsx</strong> : la grille de déclaration du RGESN publiée par l'Arcep, téléchargée sur arcep.fr le 8 décembre 2026, non modifiée.</li></ul>
<h2>Cinq règles de lecture</h2>
<ul><li>Le repère R1 porte sur la <strong>garantie</strong>. Le raisonnement du consultant est le suivant : un matériel acheté avec 5 ans de garantie
peut être gardé 5 ans sans risque de panne non couverte. La cible de 5 ans vient de là.</li>
<li>Le repère R2 ne vaut que pour les smartphones mis sur le marché depuis le 20 juin 2025, et les 5 ans courent à partir de la <strong>fin</strong> de la mise sur le marché
du modèle (rectificatif du 20 novembre 2023 ; la première version française écrivait « mise sur le marché »). Un smartphone acheté pendant que son modèle est commercialisé
reste donc mis à jour au moins 5 ans. Le texte n'oblige le fabricant à diffuser que les mises à jour qu'il produit : la clause de l'appel d'offres
(mises à jour fournies jusqu'à 5 ans après la livraison) reste utile pour en faire un engagement du fournisseur.</li>
<li>Le repère R6 est écrit pour le choix d'un hébergeur. Il est appliqué ici, par transposition, à la salle interne d'HexaLog : on l'écrit dans le rapport.</li>
<li>Le repère R10 vise une architecture qui adapte ses ressources au besoin. Réduire la taille d'une machine sous-utilisée en est l'application la plus simple.</li>
<li>Le repère R15 ne sert qu'à vérifier que le prix tiré de la facture est plausible. Le calcul utilise le prix de la facture.</li></ul>"""),
        encoding="utf-8")


# ═════════════════════ 5. CLASSEUR ═════════════════════
BLEU, JAUNE, GRIS = "0B4F5C", "FFF4BF", "EEF1F3"
FIN = Side(style="thin", color="B8C2C8")
BORD = Border(left=FIN, right=FIN, top=FIN, bottom=FIN)
NB, DEC1, DEC2, DEC3, PCT, EUR = "#,##0", "#,##0.0", "#,##0.00", "0.000", "0.0%", '#,##0 "€"'


from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink


class Feuille:
    def __init__(self, wb, nom, titre, largeurs, corrige):
        self.ws = wb.create_sheet(nom)
        self.c = corrige
        for i, l in enumerate(largeurs):
            self.ws.column_dimensions[chr(65 + i)].width = l
        self.ws["A1"] = titre
        self.ws["A1"].font = Font(bold=True, size=14, color=BLEU)

    def _style(self, cell, fill=None, bold=False, fmt=None, color=None):
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cell.border = BORD
        if fill:
            cell.fill = PatternFill("solid", fgColor=fill)
        if bold or color:
            cell.font = Font(bold=bold, color=color or "000000")
        if fmt:
            cell.number_format = fmt

    def titre(self, ref, t):
        self.ws[ref] = t
        self.ws[ref].font = Font(bold=True, size=12, color=BLEU)

    def entetes(self, ligne, textes, col=1):
        for i, t in enumerate(textes):
            self._style(self.ws.cell(ligne, col + i, t), BLEU, True, color="FFFFFF")

    def pre(self, ref, v, fmt=None, bold=False):
        self.ws[ref] = v
        self._style(self.ws[ref], None, bold, fmt)

    def saisie(self, ref, v, fmt=None):
        self.ws[ref] = v if self.c else None
        self._style(self.ws[ref], JAUNE, False, fmt)

    def formule(self, ref, f, fmt=None, bold=False):
        self.ws[ref] = f
        self._style(self.ws[ref], GRIS, bold, fmt)

    def notice(self, ligne, plages, lignes, entetes=None):
        """Bloc d'explication en bas d'onglet : pour chaque chiffre, d'où il vient, comment il est calculé, à quoi il sert."""
        ws = self.ws
        entetes = entetes or ["Cellule et chiffre", "D'où il vient", "Comment il est calculé", "À quoi il sert"]
        ws.cell(ligne, 1, "Notice de l'onglet : d'où vient chaque chiffre, comment il est calculé, à quoi il sert").font = Font(bold=True, size=12, color=BLEU)
        larg = [sum(ws.column_dimensions[get_column_letter(c)].width or 10 for c in range(a, b + 1)) for a, b in plages]
        for k, lig in enumerate([entetes] + lignes):
            r = ligne + 1 + k
            for (a, b), txt in zip(plages, lig):
                for c in range(a, b + 1):
                    self._style(ws.cell(r, c), BLEU if k == 0 else None, k == 0, color="FFFFFF" if k == 0 else None)
                ws.cell(r, a, txt)
                if b > a:
                    ws.merge_cells(start_row=r, start_column=a, end_row=r, end_column=b)
            ws.row_dimensions[r].height = 6 + 15 * max(-(-len(str(x)) // max(1, int(w * 1.05))) for x, w in zip(lig, larg))
        ws["A1"] = f"{ws['A1'].value} — explication de chaque chiffre : notice en bas de l'onglet, ligne {ligne}"
        ws["A1"].hyperlink = Hyperlink(ref="A1", location=f"'{ws.title}'!A{ligne}")
        ws["A1"].font = Font(bold=True, size=14, color=BLEU)

    def liste(self, plage, valeurs):
        dv = DataValidation(type="list", formula1='"' + ",".join(valeurs) + '"', allow_blank=True)
        dv.showErrorMessage = False
        self.ws.add_data_validation(dv)
        dv.add(plage)


def si(deps, expr):
    """Formule qui reste vide tant que les cellules dont elle dépend ne sont pas saisies."""
    test = deps[0] + '=""' if len(deps) == 1 else "OR(" + ",".join(d + '=""' for d in deps) + ")"
    return f'=IF({test},"",{expr})'


def classeur(corrige):
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "Lisez-moi"
    ws0.column_dimensions["A"].width = 120
    for i, (t, g) in enumerate([
        ("Diagnostic numérique responsable d'HexaLog — classeur de calcul" + (" (corrigé)" if corrige else ""), True),
        ("Chaque onglet de domaine répond aux quatre questions du guide : A. données de l'entreprise, B. état actuel comparé aux repères, "
         "C. préconisation et repère qui la justifie, D. gain calculé.", False),
        ("", False),
        ("Cellules jaunes : à saisir. La valeur vient d'une pièce du dossier de l'entreprise, d'un outil ou d'un repère de l'onglet « Reperes ».", False),
        ("Cellules grises : formules déjà écrites. Elles restent vides tant que les cellules jaunes dont elles dépendent ne sont pas remplies. Exception : le facteur d'émission de l'onglet « Serveurs », repris de l'onglet « Reperes ».", False),
        ("Cellules blanches : libellés, repères et valeurs fixes.", False),
        ("Un repère se saisit sous la forme R1. Si une action s'appuie sur deux repères : R6, R7.", False),
        ("", False),
        ("Ordre de travail : Reperes (lecture), Postes, Serveurs, Cloud, SiteWeb, Plan.", False),
        ("", False),
        ("Comprendre un chiffre", True),
        ("Chaque onglet se termine par une notice. Pour chaque cellule, elle dit trois choses : d'où vient le chiffre (pièce du dossier, outil, repère ou calcul), "
         "comment il est calculé (avec un exemple), à quoi il sert (cellule ou document qui le reprend). Le titre de l'onglet, en A1, indique la ligne de la notice ; un clic dessus y conduit.", False),
        ("", False),
        ("Comment les onglets s'enchaînent", True),
        ("Reperes : valeurs publiées. Le facteur d'émission (R14) est repris par l'onglet Serveurs ; les autres repères servent de cibles ou de justifications.", False),
        ("Postes, Serveurs, Cloud, SiteWeb : chaque onglet part des pièces de l'entreprise, compare aux repères et calcule un gain par action.", False),
        ("Plan : reprend par formule le gain en euros, le gain en kgCO2e et l'investissement de chaque action. Ses totaux vont dans le rapport de diagnostic.", False),
    ], 1):
        ws0.cell(i, 1, t).font = Font(bold=g, size=14 if g else 11, color=BLEU if g else "000000")
        ws0.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")

    # ── Reperes
    r = Feuille(wb, "Reperes", "Repères publiés : valeurs et règles auxquelles on compare l'entreprise", [7, 11, 62, 11, 16, 70, 70], corrige)
    r.entetes(3, ["N°", "Domaine", "Repère", "Valeur", "Unité", "Source exacte", "Où le vérifier"])
    for i, rep in enumerate(REPERES, 4):
        for j, v in enumerate(rep[:6] + (OU[rep[0]],)):
            r.pre(f"{chr(65 + j)}{i}", v, "0.0000" if j == 3 and isinstance(v, float) and v < 1 else None)
    L_FE = 4 + [x[0] for x in REPERES].index("R14")

    # ── Postes
    p = Feuille(wb, "Postes", "1. Postes de travail et smartphones", [24, 10, 12, 12, 11, 10, 12, 12, 12, 14, 14, 14, 24, 14, 14], corrige)
    p.titre("A2", "A à D. Inventaire (pièce 01), durée cible, repère et gains")
    p.entetes(3, ["Type d'équipement", "Nombre", "Durée de renouvellement (ans)", "Prix d'achat moyen (€ HT)", "Durée cible (ans)", "Repère n°",
                  "Achats par an, actuels", "Achats par an, cible", "Achats évités par an", "Économie brute (€ par an)",
                  "Fabrication (kgCO2e par unité)", "kgCO2e évités par an", "Constat",
                  "Surcoût par achat (€ HT), pièce 07", "Économie nette (€ par an)",
                  "EcoDiag : fabrication, durées actuelles (kgCO2e par an)", "EcoDiag : fabrication, durées cibles (kgCO2e par an)"])
    p.ws.column_dimensions["P"].width = 20; p.ws.column_dimensions["Q"].width = 20
    for i, eq in enumerate(PARC, 4):
        p.pre(f"A{i}", eq[0])
        p.saisie(f"B{i}", eq[1], NB); p.saisie(f"C{i}", eq[2], NB); p.saisie(f"D{i}", eq[3], EUR)
        p.saisie(f"E{i}", CIBLES[eq[0]][0], NB); p.saisie(f"F{i}", CIBLES[eq[0]][1])
        p.formule(f"G{i}", si([f"B{i}", f"C{i}"], f"B{i}/C{i}"), DEC1)
        p.formule(f"H{i}", si([f"B{i}", f"E{i}"], f"B{i}/E{i}"), DEC1)
        p.formule(f"I{i}", si([f"G{i}", f"H{i}"], f"G{i}-H{i}"), DEC1)
        p.formule(f"J{i}", si([f"I{i}", f"D{i}"], f"I{i}*D{i}"), EUR)
        p.saisie(f"K{i}", FAB[eq[0]], NB)
        p.formule(f"L{i}", si([f"I{i}", f"K{i}"], f"I{i}*K{i}"), NB)
        p.formule(f"M{i}", si([f"C{i}", f"E{i}"], f'IF(C{i}>=E{i},"Conforme au repère","Écart : "&(E{i}-C{i})&" an(s)")'))
        p.saisie(f"N{i}", SURCOUT[eq[0]], EUR)
        p.formule(f"O{i}", si([f"J{i}", f"H{i}", f"N{i}"], f"J{i}-H{i}*N{i}"), EUR)
        p.saisie(f"P{i}", ECODIAG_ACTUEL[eq[0]], NB); p.saisie(f"Q{i}", ECODIAG_CIBLE[eq[0]], NB)
    p.pre("A8", "Total", bold=True)
    for col, fmt in (("I", DEC1), ("J", EUR), ("L", NB), ("O", EUR)):
        p.formule(f"{col}8", f'=IF(COUNT({col}4:{col}7)=0,"",SUM({col}4:{col}7))', fmt, True)   # somme dès qu'une ligne est remplie
    p.titre("A10", "Contrôle : le gain en CO2e du tableau (L8) est-il le même que celui de l'outil EcoDiag ?")
    p.pre("A11", "1. Fabrication du parc aux durées actuelles, selon EcoDiag (kgCO2e par an) = somme de P4:P7"); p.formule("B11", '=IF(COUNT(P4:P7)=0,"",SUM(P4:P7))', NB)
    p.pre("A12", "2. Fabrication du parc aux durées cibles, selon EcoDiag (kgCO2e par an) = somme de Q4:Q7"); p.formule("B12", '=IF(COUNT(Q4:Q7)=0,"",SUM(Q4:Q7))', NB)
    p.pre("A13", "3. Gain selon EcoDiag (kgCO2e par an) = ligne 1 − ligne 2"); p.formule("B13", si(["B11", "B12"], "B11-B12"), NB)
    p.pre("A14", "4. Différence entre le gain selon EcoDiag (B13) et le gain du tableau (L8), en kgCO2e par an"); p.formule("B14", si(["B13", "L8"], "B13-L8"), DEC1)
    p.pre("A15", "5. Verdict"); p.formule("B15", '=IF(B14="","",IF(ABS(B14)<=4,"Les deux calculs donnent le même gain","Différence anormale : vérifiez les valeurs saisies en K, P et Q"))')
    p.ws.merge_cells("B15:F15")

    # ── Serveurs
    s = Feuille(wb, "Serveurs", "2. Salle serveurs", [46, 14, 14, 16, 16, 34, 14], corrige)
    s.titre("A2", "A. Données du relevé (pièce 03)")
    s.entetes(3, ["Famille", "Type", "Nombre", "Puissance moyenne par serveur (W)", "Processeur, moyenne (%)", "Observation", "Puissance totale (W)"])
    for i, sv in enumerate(SERVEURS, 4):
        for j, v in enumerate(sv):
            s.saisie(f"{chr(65 + j)}{i}", v, NB if j in (2, 3, 4) else None)
        s.formule(f"G{i}", si([f"C{i}", f"D{i}"], f"C{i}*D{i}"), NB)
    s.pre("A11", "Total", bold=True)
    s.formule("C11", si(["C4", "C10"], "SUM(C4:C10)"), NB, True)
    s.formule("E11", si(["C11", "E10"], "SUMPRODUCT(C4:C10,E4:E10)/C11"), DEC1, True)
    s.formule("G11", si(["G4", "G10"], "SUM(G4:G10)"), NB, True)
    s.titre("A13", "A (suite). Électricité : facture (pièce 02), compteurs (pièce 03), facteur d'émission (repère R14)")
    for ref, lib, v, fmt in (("14", "Consommation de la période (kWh), pièce 02", FACT_KWH, NB), ("15", "Total hors TVA (€), pièce 02", FACT_HT, DEC2)):
        s.pre("A" + ref, lib); s.saisie("B" + ref, v, fmt)
    s.pre("A16", "Prix du kWh (€ HT)"); s.formule("B16", si(["B14", "B15"], "B15/B14"), DEC3)
    s.pre("A17", "Prises pilotées (PDU), serveurs seuls (kWh), pièce 03"); s.saisie("B17", int(KWH_PDU), NB)
    s.pre("A18", "Compteur divisionnaire de la salle (kWh), pièce 03"); s.saisie("B18", KWH_SALLE, NB)
    s.pre("A19", "PUE mesuré = salle ÷ serveurs"); s.formule("B19", si(["B17", "B18"], "B18/B17"), DEC2)
    s.pre("A20", "Facteur d'émission de l'électricité (kgCO2e/kWh)"); s.formule("B20", f"=Reperes!D{L_FE}", "0.0000")
    s.pre("A21", "Machines virtuelles hébergées (pièce 03, colonne « Observation »)"); s.saisie("B21", VM, NB)
    s.pre("A22", "Consigne de climatisation (°C), pièce 03, rubrique « Refroidissement »"); s.saisie("B22", CONSIGNE, NB)
    s.titre("A24", "B. État actuel comparé aux repères")
    s.entetes(25, ["Indicateur", "Valeur", "Repère", "Repère n°", "", "Constat (à rédiger)"])
    ind = [("Consommation annuelle de la salle (kWh)", si(["G11", "B19"], "G11/1000*8760*B19"), NB, "", ""),
           ("Coût annuel de l'électricité (€ HT)", si(["B26", "B16"], "B26*B16"), EUR, "", ""),
           ("Émissions annuelles de l'électricité (kgCO2e)", si(["B26"], "B26*B20"), NB, "", ""),
           ("PUE", si(["B19"], "B19"), DEC2, "moins de 1,5", "R6"),
           ("Part des serveurs virtualisés", si(["B21", "C11", "C4"], "B21/(B21+C11-C4)"), PCT, "à faire progresser", "R5"),
           ("Utilisation moyenne des processeurs (%)", si(["E11"], "E11"), DEC1, "", ""),
           ("Serveurs sans activité", si(["C10"], "C10"), NB, "0", "R4"),
           ("Consigne de climatisation (°C)", si(["B22"], "B22"), NB, "plus de 24", "R7")]
    for i, (lib, f, fmt, rep, n) in enumerate(ind, 26):
        s.pre(f"A{i}", lib); s.formule(f"B{i}", f, fmt); s.pre(f"C{i}", rep); s.pre(f"D{i}", n)
        if i < 29 or i == 31:
            continue
        s.saisie(f"F{i}", {29: "2,0 pour un repère de moins de 1,5", 30: "50 % ; 56 serveurs dédiés ne sont pas virtualisés, dont 8 sans activité",
                           32: "8 serveurs à arrêter", 33: "19 °C pour un repère de plus de 24 °C"}[i])
    s.titre("A35", "C et D. Préconisations et gains — données du devis (pièce 04)")
    for ref, lib, v, fmt in (("36", "Nombre d'hôtes après regroupement", HOTES_CIBLE, NB), ("37", "Puissance par hôte (W)", W_HOTE, NB),
                             ("38", "PUE sur lequel l'intégrateur s'engage", PUE_ENGAGE, DEC2),
                             ("39", "Prix du lot 1, regroupement (€ HT)", INV_REGROUP, EUR), ("40", "Prix du lot 2, confinement (€ HT)", INV_CONFIN, EUR)):
        s.pre("A" + ref, lib); s.saisie("B" + ref, v, fmt)
    s.pre("A41", "Fabrication des 6 hôtes neufs, étalée sur leur durée de vie (kgCO2e par an, relevé EcoDiag)"); s.saisie("B41", ECODIAG_HOTES, NB)
    s.entetes(42, ["Action", "Repère n°", "kWh évités par an", "Économie (€ par an)", "kgCO2e évités par an", "", "Investissement (€ HT)"])
    s.ws["H42"] = "Retour (années)"; s._style(s.ws["H42"], BLEU, True, color="FFFFFF"); s.ws.column_dimensions["H"].width = 12
    act = [("S1. Arrêter les serveurs sans activité", "R4", si(["G10", "B19"], "G10/1000*8760*B19"), "=0"),
           ("S2. Regrouper les serveurs utiles sur les hôtes du devis", "R5", si(["G11", "B36", "B37", "B19"], "(G11-G10-B36*B37)/1000*8760*B19"),
            si(["B39"], "B39")),
           ("S3. Confiner les baies (PUE du devis)", "R6, R7", si(["B36", "B37", "B38", "B19"], "B36*B37/1000*8760*(B19-B38)"), si(["B40"], "B40"))]
    s.pre("A49", "S4. Relever la consigne de climatisation au-dessus de 24 °C, par paliers : gain non chiffrable avec les pièces du dossier ; "
          "aucun investissement (réglage).")
    s.ws.merge_cells("A49:H49"); s.ws.row_dimensions[49].height = 30
    for i, (lib, n, f, inv) in enumerate(act, 43):
        s.pre(f"A{i}", lib); s.saisie(f"B{i}", n); s.formule(f"C{i}", f, NB)
        s.formule(f"D{i}", si([f"C{i}", "B16"], f"C{i}*B16"), EUR); s.formule(f"E{i}", si([f"C{i}"], f"C{i}*B20"), NB)
        (s.pre(f"G{i}", 0, EUR) if inv == "=0" else s.formule(f"G{i}", inv, EUR)); s.formule(f"H{i}", si([f"D{i}", f"G{i}"], f"G{i}/D{i}"), DEC1)
    s.formule("E44", si(["C44", "B41"], "C44*B20-B41"), NB)        # électricité évitée, moins la fabrication des hôtes neufs
    s.pre("A46", "Total", bold=True)
    for col, fmt in (("C", NB), ("D", EUR), ("E", NB), ("G", EUR)):
        s.formule(f"{col}46", f'=IF(COUNT({col}{44 if col == "G" else 43}:{col}45)=0,"",SUM({col}43:{col}45))', fmt, True)   # G43 vaut 0 par construction : on attend le devis
    s.formule("H46", si(["D46", "G46"], "G46/D46"), DEC1, True)
    s.pre("A47", "Consommation annuelle après les trois actions (kWh)"); s.formule("C47", si(["B26", "C46"], "B26-C46"), NB)

    # ── Cloud
    c = Feuille(wb, "Cloud", "3. Cloud", [30, 9, 18, 13, 22, 10, 12, 12, 16, 34, 26], corrige)
    c.titre("A2", "A et B. Données de la facture (pièce 05) et constat par ligne")
    c.entetes(3, ["Ressource", "Service", "Type", "Environnement", "Région", "Heures facturées", "Processeur, moyenne (%)", "Coût mensuel (€ HT)",
                  "Propriétaire (étiquette)", "Remarque", "Constat (liste)"])
    for i, l in enumerate(CLOUD, 4):
        for j, v in enumerate(l[:10]):
            c.saisie(f"{chr(65 + j)}{i}", v if v != "" else None, NB if j in (5, 6, 7) else None)
        c.saisie(f"K{i}", l[10])
    c.liste("K4:K15", CATS)
    c.ws["K2"] = "Règle de tri : guide, étape 3"; c.ws["K2"].font = Font(italic=True, color="56646E")
    c.pre("A16", "Total", bold=True); c.formule("H16", si(["H4", "H15"], "SUM(H4:H15)"), EUR, True)
    c.titre("A18", "C et D. Préconisations et gains")
    c.entetes(19, ["Constat", "Repère n°", "Coût mensuel concerné (€ HT)", "Part évitable", "Gain mensuel (€)", "Gain annuel (€)"])
    for i, (ct, n, t) in enumerate(zip(CATS[1:], ["R8", "R10", "R9", "R11"], TAUX), 20):
        c.pre(f"A{i}", ct); c.saisie(f"B{i}", n)
        c.formule(f"C{i}", si(["K4", "K15"], f"SUMIF(K4:K15,A{i},H4:H15)"), EUR)
        c.saisie(f"D{i}", t, PCT)
        c.formule(f"E{i}", si([f"C{i}", f"D{i}"], f"C{i}*D{i}"), EUR); c.formule(f"F{i}", si([f"E{i}"], f"E{i}*12"), EUR)
    c.pre("A24", "Total", bold=True)
    for col in "CEF":
        c.formule(f"{col}24", f'=IF(COUNT({col}20:{col}23)=0,"",SUM({col}20:{col}23))', EUR, True)
    c.pre("A25", "Part de la facture évitable"); c.formule("E25", si(["E24", "H16"], "E24/H16"), PCT)
    c.pre("A26", "Ressources sans étiquette de propriétaire"); c.formule("E26", si(["A4", "A15"], "COUNTBLANK(I4:I15)"), NB)

    # ── SiteWeb
    w = Feuille(wb, "SiteWeb", "4. Site web", [44, 16, 16, 16, 16, 16], corrige)
    w.titre("A2", "A. Données du rapport de mesure (pièce 06)")
    w.entetes(3, ["Mesure", "Accueil, site actuel", "Suivi d'expédition, site actuel", "Repère (R12)", "Accueil, maquette", "Suivi, maquette"])
    reps = [1024, 40, 600, "", "", ""]
    for i, (m, rep) in enumerate(zip(MESURES, reps), 4):
        w.pre(f"A{i}", m[0]); w.pre(f"D{i}", rep)
        for col, v in zip("BCEF", m[1:]):
            w.saisie(f"{col}{i}", v, DEC1 if i == 4 else (DEC2 if i == 8 else (NB if i != 7 else None)))
    w.titre("A11", "B. État actuel : critères du RGESN (repère R13), jugés sur le site actuel")
    w.entetes(12, ["Critère (libellé officiel)", "N° et page du PDF", "Priorité", "Statut (liste)", "Preuve : pièce et valeur"])
    w.ws.merge_cells("E12:F12")
    for i, cr in enumerate(RGESN, 13):
        w.pre(f"A{i}", cr[1]); w.pre(f"B{i}", f"{cr[0]} ({pages(cr[0])})"); w.pre(f"C{i}", cr[2]); w.saisie(f"D{i}", cr[4]); w.saisie(f"E{i}", cr[3])
        w.ws.merge_cells(f"E{i}:F{i}"); w.ws.row_dimensions[i].height = 48
    fin = 12 + len(RGESN)
    w.liste(f"D13:D{fin}", STATUTS)
    w.pre("A22", "Critères non validés"); w.formule("B22", si(["D13", f"D{fin}"], f'COUNTIF(D13:D{fin},"Non validé")'), NB)
    w.pre("A23", "Dont prioritaires")
    w.formule("B23", si(["D13", f"D{fin}"], f'COUNTIFS(D13:D{fin},"Non validé",C13:C{fin},"Prioritaire")'), NB)
    w.pre("A24", "Critères à évaluer (preuve manquante)"); w.formule("B24", si(["D13", f"D{fin}"], f'COUNTIF(D13:D{fin},"À évaluer")'), NB)
    w.titre("A26", "C et D. Préconisation (mettre en ligne la maquette) et gain attendu")
    w.pre("A27", "Données non transférées (Go par mois)")
    w.formule("B27", si(["B4", "C4", "E4", "F4", "B9", "C9"], "((B4-E4)*B9+(C4-F4)*C9)/1024/1024"), NB)
    w.pre("A28", "Émissions évitées, calcul EcoIndex (kgCO2e par an)")
    w.formule("B28", si(["B8", "C8", "E8", "F8", "B9", "C9"], "((B8-E8)*B9+(C8-F8)*C9)*12/1000"), NB)

    # ── Plan
    pl = Feuille(wb, "Plan", "Plan d'actions", [6, 44, 10, 46, 11, 14, 14, 14, 10, 11, 44], corrige)
    pl.entetes(3, ["N°", "Action", "Domaine", "Constat", "Repère n°", "Gain (€ par an)", "Gain (kgCO2e par an)",
                   "Investissement (€ HT)", "Effort", "Échéance", "Indicateur de suivi et cible"])
    liens = {"G1": (None, None, None, []),
             "P1": ("Postes!O4+Postes!O5", "Postes!L4+Postes!L5", None, ["Postes!O4", "Postes!O5", "Postes!L4"]),
             "P2": ("Postes!O7", "Postes!L7", None, ["Postes!O7", "Postes!L7"]),
             "S1": ("Serveurs!D43", "Serveurs!E43", "Serveurs!G43", ["Serveurs!D43"]),
             "S2": ("Serveurs!D44", "Serveurs!E44", "Serveurs!G44", ["Serveurs!D44"]),
             "S3": ("Serveurs!D45", "Serveurs!E45", "Serveurs!G45", ["Serveurs!D45"]), "S4": (None, None, None, []),
             "C1": ("Cloud!F20", None, None, ["Cloud!F20"]), "C2": ("Cloud!F21", None, None, ["Cloud!F21"]),
             "C3": ("Cloud!F22", None, None, ["Cloud!F22"]), "C4": ("Cloud!F23", None, None, ["Cloud!F23"]),
             "W1": (None, "SiteWeb!B28", None, ["SiteWeb!B28"])}
    for i, a in enumerate(plan(), 4):
        eur, kg, inv, deps = liens[a[0]]
        pl.pre(f"A{i}", a[0]); pl.pre(f"B{i}", a[1]); pl.pre(f"C{i}", a[2])
        pl.pre(f"D{i}", a[3]); pl.saisie(f"E{i}", a[4])
        pl.formule(f"F{i}", si(deps, eur), EUR) if eur else pl.pre(f"F{i}", "non chiffré")
        pl.formule(f"G{i}", si(deps, kg), NB) if kg else pl.pre(f"G{i}", "non chiffré")
        pl.formule(f"H{i}", si(deps, inv), EUR) if inv else pl.pre(f"H{i}", "non chiffré" if a[7] is None else 0, EUR)
        pl.saisie(f"I{i}", a[8]); pl.saisie(f"J{i}", a[9]); pl.saisie(f"K{i}", a[10])
        pl.ws.row_dimensions[i].height = 34
    pl.liste("I4:I15", ["Faible", "Fort"]); pl.liste("J4:J15", ["3 mois", "12 mois", "24 mois"])
    pl.pre("A16", ""); pl.pre("B16", "Total des gains et des investissements chiffrés", bold=True)
    deps_tot = ["Postes!O4", "Postes!O7", "Serveurs!E44", "Serveurs!D43", "Serveurs!D45", "Cloud!F20", "Cloud!F23", "SiteWeb!B28"]
    for col, fmt in (("F", EUR), ("G", NB), ("H", EUR)):
        pl.formule(f"{col}16", f'=IF(COUNT({"F" if col == "H" else col}4:{"F" if col == "H" else col}15)=0,"",SUM({col}4:{col}15))', fmt, True)   # total dès le premier gain repris ; H contient des 0 fixes, d'où le test sur F
    pl.pre("B18", "Gain des actions à effort faible (€ par an)"); pl.formule("F18", '=IF(COUNT(F4:F15)=0,"",SUMIF(I4:I15,"Faible",F4:F15))', EUR)

    # ── Notices : d'où vient chaque chiffre, comment il est calculé, à quoi il sert
    SAISI = "Saisi tel quel, sans calcul"
    ex = (lambda s: s) if corrige else (lambda s: "")   # exemples chiffrés : dans le corrigé seulement
    x = PARC[0]; xc, xa, xb = CIBLES[x[0]][0], PARC[0][1] / PARC[0][2], PARC[0][1] / CIBLES[PARC[0][0]][0]
    r.notice(len(REPERES) + 6, [(1, 5), (6, 6), (7, 7)], [
        ("Colonnes A à C — numéro, domaine et texte du repère", "Texte ou outil publié, cité en colonne F « Source exacte ». La colonne G « Où le vérifier » donne le fichier et la page",
         "Le numéro (R1 à R16) se saisit dans les onglets pour justifier une cible ou une action. Les numéros sont propres à ce TP"),
        ("Colonne D — valeur chiffrée du repère, colonne E — unité", "Même source que le repère. Aucun calcul dans cet onglet",
         "Cible à laquelle on compare l'entreprise : durée cible (R1, R2), PUE (R6), consigne (R7), cibles d'une page web (R12)"),
        (f"Ligne R3 — fabrication d'un équipement (kgCO2e par unité)", "Outil EcoDiag, valeurs des modèles par défaut", "Se saisit dans l'onglet Postes, colonne K, et sert à calculer le CO2e évité"),
        (f"Ligne R14 — facteur d'émission de l'électricité ({str(FE_ELEC).replace('.', ',')} kgCO2e/kWh)", "Base Carbone de l'ADEME, mix moyen 2024",
         "Repris automatiquement par l'onglet Serveurs, cellule B20 : convertit les kWh en kgCO2e"),
        ("Ligne R15 — prix moyen de l'électricité", "Statistique publique (SDES)", "Sert seulement à contrôler le prix calculé à partir de la facture (Serveurs, B16). Il ne le remplace pas"),
    ], ["Colonne ou ligne", "D'où vient l'information", "À quoi elle sert"])

    p.notice(17, [(1, 3), (4, 6), (7, 10), (11, 15)], [
        ("B4:D7 — nombre, durée de renouvellement, prix d'achat moyen", "Pièce 01, inventaire du parc", SAISI, "Base de tous les calculs de l'onglet"),
        ("E4:E7 — durée cible ; F4:F7 — repère", "Onglet Reperes : R1 (ordinateurs, écrans), R2 (smartphones)", "Saisi : la valeur du repère", "Fixe l'objectif ; sert à calculer les achats cible (colonne H)"),
        ("G4:G7 — achats par an, actuels", "Calcul", f"Nombre ÷ Durée de renouvellement" + ex(f". Exemple, portables : {fr(x[1])} ÷ {x[2]} = {fr(xa, 1)}"),
         "Ce que l'entreprise achète aujourd'hui, en moyenne par an, pour renouveler son parc"),
        ("H4:H7 — achats par an, cible", "Calcul", f"Nombre ÷ Durée cible" + ex(f". Exemple, portables : {fr(x[1])} ÷ {xc} = {fr(xb, 1)}"), "Ce qu'elle achètera une fois la durée cible atteinte. Sert aux colonnes I et O"),
        ("I4:I7 — achats évités par an", "Calcul", f"Achats actuels − achats cible (G − H)" + ex(f". Exemple, portables : {fr(xa, 1)} − {fr(xb, 1)} = {fr(xa - xb, 1)}"), "Sert à calculer l'économie (J) et le CO2e évité (L)"),
        ("J4:J7 — économie brute (€ par an)", "Calcul", f"Achats évités × prix d'achat (I × D)" + ex(f". Exemple, portables : {fr(xa - xb, 1)} × {fr(x[3])} = {fr((xa - xb) * x[3])} €"), "Dépense d'achat évitée, avant surcoût. Sert à la colonne O"),
        ("K4:K7 — fabrication (kgCO2e par unité)", "Outil EcoDiag (repère R3)", SAISI, "Sert à calculer le CO2e évité (L)"),
        ("L4:L7 — kgCO2e évités par an", "Calcul", f"Achats évités × fabrication par unité (I × K)" + ex(f". Exemple, portables : {fr(xa - xb, 1)} × {FAB[x[0]]} = {fr((xa - xb) * FAB[x[0]])}"),
         "Gain en CO2e repris dans l'onglet Plan : action P1 (lignes 4 et 5), action P2 (ligne 7)"),
        ("M4:M7 — constat", "Calcul", "Compare la durée actuelle (C) à la durée cible (E) : « Conforme au repère » ou l'écart en années", "Constat à citer dans le rapport, rubrique « état actuel »"),
        ("N4:N7 — surcoût par achat (€ HT)", "Pièce 07, proposition du fournisseur", SAISI, "Coût à payer pour tenir la durée cible. Sert à la colonne O"),
        ("O4:O7 — économie nette (€ par an)", "Calcul", f"Économie brute − achats cible × surcoût (J − H × N)" + ex(f". Exemple, portables : {fr((xa - xb) * x[3])} − {fr(xb, 1)} × {SURCOUT[x[0]]} = {fr((xa - xb) * x[3] - xb * SURCOUT[x[0]])} €"),
         "Gain en euros repris dans l'onglet Plan : action P1 (lignes 4 et 5), action P2 (ligne 7)"),
        ("Ligne 8 — totaux", "Calcul", "Somme des lignes 4 à 7, affichée dès qu'une ligne est remplie", "Points de contrôle du guide (I8 et O8)"),
        ("P4:P7, Q4:Q7 — fabrication selon EcoDiag, par équipement, aux durées actuelles puis aux durées cibles", "Outil EcoDiag, colonne « kgCO2e/an » de la ligne du même équipement", SAISI, "Servent aux sommes B11 et B12"),
        ("B11, B12 — fabrication totale selon EcoDiag", "Calcul", "B11 = somme de P4:P7 ; B12 = somme de Q4:Q7", "Contrôle du calcul du tableau par un outil indépendant"),
        ("B13 — gain en CO2e selon EcoDiag", "Calcul", f"B11 − B12" + ex(f" : {fr(R['eco_actuel'])} − {fr(R['eco_cible'])} = {fr(R['eco_actuel'] - R['eco_cible'])}"), "Deuxième calcul du même gain que L8, fait par un outil extérieur au classeur"),
        ("B14 — différence entre les deux calculs du gain", "Calcul", f"B13 − L8" + ex(f" : {fr(R['eco_actuel'] - R['eco_cible'])} − {fr(R['kg_postes'], 1)} = {fr(R['eco_actuel'] - R['eco_cible'] - R['kg_postes'], 1)}"),
         "Preuve que le gain en CO2e du tableau est juste : deux calculs indépendants donnent le même résultat. La différence n'est pas exactement 0 parce qu'EcoDiag affiche des valeurs arrondies à l'unité"),
        ("B15 — verdict", "Calcul", "Si la différence est de 4 kgCO2e ou moins : même gain. 4 = 8 valeurs relevées dans EcoDiag × 0,5 d'arrondi au plus par valeur",
         "Au-delà de 4, une valeur est mal saisie en K, P ou Q : la corriger avant de reporter le gain dans le plan"),
    ])
    s.ws.column_dimensions["I"].width = 30
    s.notice(52, [(1, 1), (2, 4), (5, 6), (7, 9)], [
        ("A4:F10 — relevé des serveurs par famille", "Pièce 03, relevé de la salle serveurs", SAISI, "Base des calculs de puissance"),
        ("G4:G10 — puissance totale de la famille (W)", "Calcul", f"Nombre × puissance par serveur (C × D)" + ex(f". Exemple, ligne 10 : {SERVEURS[-1][2]} × {SERVEURS[-1][3]} = {fr(SERVEURS[-1][2] * SERVEURS[-1][3])} W"), "Sert à la consommation (B26) et aux gains S1 et S2"),
        ("C11, E11, G11 — totaux", "Calcul", "C11 et G11 : sommes. E11 : moyenne des processeurs pondérée par le nombre de serveurs", "G11 sert à B26 ; E11 à B31 ; C11 à B30"),
        ("B14, B15 — kWh et montant hors TVA de la facture", "Pièce 02, facture d'électricité", SAISI, "Servent à calculer le prix du kWh (B16)"),
        ("B16 — prix du kWh (€ HT)", "Calcul", f"Montant ÷ kWh (B15 ÷ B14)" + ex(f" : {fr(FACT_HT, 2)} ÷ {fr(FACT_KWH)} = {fr(R['prix_kwh'], 2)} €"), "Convertit tous les kWh en euros (B27 et colonne D). À comparer au repère R15"),
        ("B17, B18 — énergie des serveurs seuls, énergie de la salle", "Pièce 03, relevé des compteurs", SAISI, "Servent à calculer le PUE (B19)"),
        ("B19 — PUE mesuré", "Calcul", f"Énergie de la salle ÷ énergie des serveurs (B18 ÷ B17)" + ex(f" : {fr(KWH_SALLE)} ÷ {fr(KWH_PDU)} = {fr(R['pue'], 1)}"), "Multiplie la consommation des serveurs pour obtenir celle de la salle. À comparer au repère R6"),
        ("B20 — facteur d'émission (kgCO2e/kWh)", "Onglet Reperes, repère R14, repris automatiquement", "Aucun calcul", "Convertit les kWh en kgCO2e (B28 et colonne E)"),
        ("B21, B22 — machines virtuelles, consigne de climatisation", "Pièce 03", SAISI, "B21 sert à B30 ; B22 à B33"),
        ("B26 — consommation annuelle de la salle (kWh)", "Calcul", f"Puissance totale ÷ 1 000 × 8 760 heures × PUE (G11 ÷ 1 000 × 8 760 × B19)" + ex(f" : {fr(R['w_total'])} ÷ 1 000 × 8 760 × {fr(R['pue'], 1)} = {fr(R['kwh_actuel'])}"),
         "État actuel, à citer dans le rapport. Base de C47"),
        ("B27 — coût annuel ; B28 — émissions annuelles", "Calcul", "B27 = B26 × prix du kWh (B16) ; B28 = B26 × facteur d'émission (B20)", "État actuel en euros et en kgCO2e, à citer dans le rapport"),
        ("B29 à B33 — PUE, part virtualisée, processeurs, serveurs sans activité, consigne", "Calcul",
         f"Reprises des cellules du haut. B30 = machines virtuelles ÷ (machines virtuelles + serveurs dédiés)" + ex(f" : {VM} ÷ ({VM} + {sum(v[2] for v in SERVEURS if v[1] == 'Dédié')}) = {fr(R['virtu'] * 100)} %"),
         "À comparer aux repères de la colonne C ; le constat se rédige en colonne F et se cite dans le rapport"),
        ("B36:B40 — hôtes, puissance, PUE et prix du devis", "Pièce 04, devis de l'intégrateur", SAISI, "Servent aux gains S2 et S3 et aux investissements (colonne G)"),
        ("B41 — fabrication des hôtes neufs (kgCO2e par an)", "Outil EcoDiag : 6 serveurs, durée de vie 5 ans", SAISI, "Déduit du gain en CO2e de l'action S2 (E44)"),
        ("C43 — kWh évités, S1", "Calcul", f"Puissance des serveurs sans activité ÷ 1 000 × 8 760 × PUE (G10 ÷ 1 000 × 8 760 × B19)" + ex(f" = {fr(R['kwh_s1'])}"), "Base de l'économie et du CO2e de S1"),
        ("C44 — kWh évités, S2", "Calcul", f"(Puissance totale − serveurs sans activité − hôtes du devis) ÷ 1 000 × 8 760 × PUE" + ex(f" = {fr(R['kwh_s2'])}"), "Base de l'économie et du CO2e de S2"),
        ("C45 — kWh évités, S3", "Calcul", f"Puissance des hôtes ÷ 1 000 × 8 760 × (PUE mesuré − PUE du devis)" + ex(f" = {fr(R['kwh_s3'])}"), "Base de l'économie et du CO2e de S3"),
        ("D43:D45 — économie (€ par an)", "Calcul", "kWh évités × prix du kWh (C × B16)", "Gain en euros repris dans l'onglet Plan (S1, S2, S3)"),
        ("E43:E45 — kgCO2e évités par an", "Calcul", "kWh évités × facteur d'émission (C × B20). Pour S2 : moins la fabrication des hôtes neufs (B41)", "Gain en CO2e repris dans l'onglet Plan (S1, S2, S3)"),
        ("G43:G45 — investissement (€ HT)", "0 pour S1 (simple arrêt) ; devis pour S2 (B39) et S3 (B40)", "Aucun calcul", "Repris dans l'onglet Plan ; sert au temps de retour"),
        ("H43:H45 — retour (années)", "Calcul", "Investissement ÷ économie annuelle (G ÷ D)", "Argument pour le décideur, à citer dans le rapport"),
        ("Ligne 46 — totaux ; C47 — consommation après les trois actions", "Calcul", "Sommes des lignes 43 à 45 ; C47 = B26 − C46", "Point de contrôle du guide ; situation cible à citer dans le rapport"),
    ])
    c.notice(29, [(1, 3), (4, 5), (6, 9), (10, 11)], [
        ("A4:J15 — lignes de la facture", "Pièce 05, facture cloud", SAISI, "Base du tri et des gains"),
        ("K4:K15 — constat de chaque ligne", "Votre jugement, selon la règle de tri du guide (étape 3)", "Choix dans la liste", "Classe chaque ligne ; sert à la somme par constat (C20:C23)"),
        ("H16 — total de la facture (€ par mois)", "Calcul", "Somme des coûts mensuels (H4:H15)", "Sert à la part évitable (E25)"),
        ("B20:B23 — repère de chaque action", "Onglet Reperes (R8 à R11)", SAISI, "Justifie l'action dans le plan et le rapport"),
        ("C20:C23 — coût mensuel concerné (€)", "Calcul", "Somme des coûts (colonne H) des lignes qui portent ce constat en colonne K", "Montant sur lequel porte l'action"),
        ("D20:D23 — part évitable", "Entretien avec la DSI et remarques de la facture (pièce 00 et pièce 05)", "Saisie sous forme de formule, par exemple =1-60/168 : part des heures où la ressource ne sert pas", "Part du coût que l'action supprime"),
        ("E20:E23 — gain mensuel ; F20:F23 — gain annuel", "Calcul", "E = coût concerné × part évitable (C × D) ; F = E × 12", "F est repris dans l'onglet Plan : actions C1 à C4"),
        ("Ligne 24 — totaux ; E25 — part de la facture évitable", "Calcul", "Sommes ; E25 = total des gains mensuels ÷ total de la facture (E24 ÷ H16)", "Point de contrôle du guide ; chiffre clé du rapport"),
        ("E26 — ressources sans étiquette de propriétaire", "Calcul", "Nombre de cellules vides en colonne I, lignes 4 à 15", "Constat de l'action C3 ; indicateur de suivi (cible : 0)"),
    ])
    w.ws.column_dimensions["G"].width = 50
    w.notice(31, [(1, 1), (2, 3), (4, 6), (7, 7)], [
        ("B4:C9 et E4:F9 — mesures du site actuel et de la maquette", "Pièce 06, rapport de mesure (méthode EcoIndex)", SAISI, "État actuel et base des deux gains"),
        ("D4:D6 — cibles d'une page", "Onglet Reperes, R12 (cibles affichées par ecoindex.fr)", "Valeurs fixes", "À comparer aux colonnes B et C : la page dépasse-t-elle la cible ?"),
        ("A13:C19 — critères, pages et priorités", "RGESN et grille de l'Arcep (dossier 2-referentiels)", "Valeurs fixes", "Disent ce qu'il faut vérifier et où le lire"),
        ("D13:D19 — statut ; E13:E19 — preuve", "Votre jugement, appuyé sur la pièce 06 et les entretiens (pièce 00)", "Choix dans la liste ; la preuve cite la pièce et la valeur", "À reporter dans la grille de l'Arcep et dans le rapport"),
        ("B22, B23, B24 — critères non validés, dont prioritaires, à évaluer", "Calcul", "Nombre de lignes 13 à 19 qui portent ce statut (et la priorité « Prioritaire » pour B23)", "Constat de l'action W1 ; point de contrôle du guide"),
        ("B27 — données non transférées (Go par mois)", "Calcul", "(écart de poids de l'accueil × pages vues + écart de poids du suivi × pages vues) ÷ 1 024 ÷ 1 024, pour passer des Ko aux Go", "Gain à citer dans le rapport"),
        ("B28 — émissions évitées (kgCO2e par an)", "Calcul", "(écart d'émissions par page de l'accueil × pages vues + écart du suivi × pages vues) × 12 mois ÷ 1 000, pour passer des grammes aux kilogrammes",
         "Gain en CO2e repris dans l'onglet Plan : action W1"),
    ])
    pl.notice(21, [(1, 2), (3, 4), (5, 8), (9, 11)], [
        ("A4:D15 — numéro, action, domaine, constat", "Déjà rédigés. Le constat reprend les chiffres de l'onglet du domaine", "Aucun calcul", "À vérifier : le constat doit correspondre à ce que vous avez trouvé"),
        ("E4:E15 — repère", "Onglet Reperes", SAISI, "Justifie l'action : une action sans repère n'entre pas dans le plan"),
        ("F4:F15 — gain (€ par an)", "Onglets des domaines, par formule", "P1 = Postes O4 + O5 ; P2 = Postes O7 ; S1 à S3 = Serveurs D43 à D45 ; C1 à C4 = Cloud F20 à F23", "Classe les actions ; va dans le tableau du rapport"),
        ("G4:G15 — gain (kgCO2e par an)", "Onglets des domaines, par formule", "P1 = Postes L4 + L5 ; P2 = Postes L7 ; S1 à S3 = Serveurs E43 à E45 ; W1 = SiteWeb B28", "Va dans le tableau du rapport"),
        ("H4:H15 — investissement (€ HT)", "Onglet Serveurs (G43 à G45) pour S1 à S3 ; 0 pour les autres actions chiffrées : réglage, décision, ou surcoût déjà déduit du gain (P1, P2)", "Aucun calcul", "Sert à juger l'effort et à présenter le budget"),
        ("« non chiffré »", "Aucune pièce du dossier ne permet le calcul", "Aucun calcul", "À écrire tel quel dans le rapport, avec la raison ; on n'invente pas de chiffre"),
        ("I4:K15 — effort, échéance, indicateur et cible", "Vos décisions, selon les règles du guide (étape 5)", "Choix dans la liste ; l'indicateur se rédige", "Forment le calendrier et le suivi du plan"),
        ("Ligne 16 — totaux", "Calcul", "Sommes des colonnes F, G et H, lignes 4 à 15. Elles s'affichent dès qu'un premier gain est repris d'un onglet et se complètent au fil de la saisie", "Chiffres clés du rapport : gain annuel, CO2e évité, investissement"),
        ("F18 — gain des actions à effort faible", "Calcul", "Somme des gains (colonne F) des actions dont l'effort (colonne I) est « Faible ». Vaut 0 tant qu'aucun effort n'est choisi en colonne I", "Ce que l'entreprise peut gagner sans achat ni prestataire"),
    ])
    return wb


# ═════════════════════ 6. RAPPORT ═════════════════════
def rapport(corrige):
    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, m, Mm(20))
    d.styles["Normal"].font.name, d.styles["Normal"].font.size = "Calibri", Pt(10.5)

    def tab(entetes, lignes):
        t = d.add_table(rows=1, cols=len(entetes)); t.style = "Table Grid"
        for cl, e in zip(t.rows[0].cells, entetes):
            cl.text = e; cl.paragraphs[0].runs[0].bold = True
        for l in lignes:
            for cl, v in zip(t.add_row().cells, l):
                cl.text = str(v)
        d.add_paragraph()

    def consigne(t):
        r_ = d.add_paragraph().add_run(t); r_.italic = True; r_.font.color.rgb = RGBColor(0x56, 0x64, 0x6E)

    vide = lambda n, k: [[""] * k for _ in range(n)]
    A = plan()
    d.add_heading("HexaLog — diagnostic numérique responsable" + (" (corrigé)" if corrige else ""), 0)
    d.add_paragraph("Rapport remis à la direction générale. Chiffres tirés du classeur de diagnostic.")

    d.add_heading("1. Synthèse pour la direction", 1)
    if corrige:
        faible = sum(a[5] or 0 for a in A if a[8] == "Faible")
        tot_eur, tot_kg, tot_inv = sum(a[5] or 0 for a in A), sum(a[6] or 0 for a in A), sum(a[7] or 0 for a in A)
        for t in (
            f"Le numérique d'HexaLog présente trois écarts majeurs par rapport aux repères publiés : des équipements renouvelés trop tôt "
            f"(ordinateurs tous les 3 ans, smartphones tous les 2 ans, pour un repère de 5 ans), une salle serveurs qui consomme "
            f"{fr(R['kwh_actuel'])} kWh par an avec un PUE de {fr(R['pue'], 1)} pour un repère de 1,5, et {fr(R['g_cloud_mois'] / R['cloud_total'] * 100)} % "
            f"de la facture cloud évitables.",
            f"Douze actions sont proposées. Les gains chiffrés représentent {fr(tot_eur)} € par an d'économies nettes et {fr(tot_kg / 1000, 1)} tCO2e par an "
            f"évitées, pour {fr(tot_inv)} € d'investissement chiffré par devis. Le surcoût des garanties longues est déduit des gains ; "
            f"le coût de mise en ligne du nouveau site reste à chiffrer.",
            f"Sept actions ne demandent ni budget ni projet. Cinq d'entre elles rapportent {fr(faible)} € par an ; les deux autres, la nomination "
            f"d'un référent et le relèvement de la consigne de climatisation, ne sont pas chiffrables. Elles sont à lancer dans les 3 mois."):
            d.add_paragraph(t)
    else:
        consigne("Dix lignes au plus : les trois écarts principaux, le gain total du plan, ce qui se lance tout de suite.")

    d.add_heading("2. Périmètre, méthode et sources", 1)
    if corrige:
        d.add_paragraph(f"Périmètre : postes de travail et smartphones, salle serveurs du siège, compte cloud, site web public. "
                        f"Données : sept pièces remises par HexaLog et entretiens du {DATE_ENTRETIENS}.")
        d.add_paragraph("Méthode : chaque indicateur est calculé à partir des pièces de l'entreprise, puis comparé à un repère publié. "
                        "Chaque préconisation cite son repère et son gain est calculé dans le classeur.")
        tab(["N°", "Repère", "Source"], [(x[0], x[2], x[5]) for x in REPERES])
    else:
        consigne("Périmètre, pièces utilisées, date des entretiens. Tableau des repères réellement utilisés, avec leur source. Supprimez les lignes vides.")
        tab(["N°", "Repère", "Source"], vide(len(REPERES), 3))

    d.add_heading("3. État actuel", 1)
    ent = ["Domaine", "Indicateur", "Valeur", "Repère", "Source de la valeur"]
    if corrige:
        tab(ent, [
            ("Pilotage", "Responsable désigné, bilan du numérique", "Aucun", "Une personne nommée, des indicateurs suivis (R16)", "Entretien, direction générale"),
            ("Postes", "Durée de renouvellement des ordinateurs", "3 ans", "5 ans (R1)", "Inventaire, pièce 01"),
            ("Postes", "Durée de renouvellement des smartphones", "2 ans", "5 ans (R2)", "Inventaire, pièce 01"),
            ("Postes", "Durée de renouvellement des écrans", "5 ans", "5 ans (R1) : conforme", "Inventaire, pièce 01"),
            ("Postes", "Empreinte de fabrication du parc", f"{fr(R['eco_actuel'])} kgCO2e par an", "", "EcoDiag"),
            ("Serveurs", "Consommation annuelle de la salle", f"{fr(R['kwh_actuel'])} kWh, soit {fr(R['kwh_actuel'] * R['prix_kwh'])} €", "",
             "Relevé, pièce 03 ; facture, pièce 02"),
            ("Serveurs", "PUE mesuré", fr(R["pue"], 1), "moins de 1,5 (R6, repère des hébergeurs, transposé)", "Compteurs, pièce 03"),
            ("Serveurs", "Part des serveurs virtualisés", f"{fr(R['virtu'] * 100)} %", "à faire progresser (R5)", "Relevé, pièce 03"),
            ("Serveurs", "Utilisation moyenne des processeurs", f"{fr(R['cpu'])} %", "", "Relevé, pièce 03"),
            ("Serveurs", "Serveurs sans activité", "8", "0 (R4)", "Relevé, pièce 03"),
            ("Serveurs", "Consigne de climatisation", f"{CONSIGNE} °C", "plus de 24 °C (R7)", "Relevé, pièce 03"),
            ("Cloud", "Facture mensuelle", f"{fr(R['cloud_total'])} €", "", "Facture, pièce 05"),
            ("Cloud", "Part de la facture évitable", f"{fr(R['g_cloud_mois'] / R['cloud_total'] * 100)} %", "", "Classeur, onglet Cloud"),
            ("Cloud", "Ressources sans propriétaire", "3", "0 (R9)", "Facture, pièce 05"),
            ("Site web", "Poids de la page d'accueil", "15 718 Ko", "1 024 Ko (R12)", "Rapport de mesure, pièce 06"),
            ("Site web", "Note EcoIndex", "C (accueil), E (suivi)", "", "Rapport de mesure, pièce 06"),
            ("Site web", "Critères du RGESN non validés", "6 sur 7 examinés, dont 2 prioritaires ; 1 à évaluer", "(R13)", "Classeur, onglet SiteWeb"),
        ])
        d.add_paragraph("Point conforme : les écrans sont déjà gardés 5 ans.")
    else:
        consigne("Un tableau : pour chaque indicateur, sa valeur, le repère auquel on la compare et la pièce d'où elle vient. Citez aussi ce qui est conforme.")
        tab(ent, vide(12, 5))

    d.add_heading("4. Préconisations et plan d'actions", 1)
    ent = ["N°", "Action", "Justification (repère)", "Gain par an", "Investissement", "Effort", "Échéance", "Indicateur de suivi et cible"]
    if corrige:
        gain = lambda a: " ; ".join(x for x in ((fr(a[5]) + " €") if a[5] else "", (fr(a[6]) + " kgCO2e") if a[6] else "") if x)
        tab(ent, [(a[0], a[1], a[4], gain(a) or "non chiffré", "non chiffré" if a[7] is None else fr(a[7]) + " €", a[8], a[9], a[10]) for a in A])
        d.add_paragraph(f"3 mois : les sept actions à effort faible, conformément à la demande de la direction générale. "
                        f"12 mois : les actions qui passent par le budget ou l'appel d'offres de 2027. Le regroupement des serveurs se rembourse en "
                        f"{ans(INV_REGROUP / (R['kwh_s2'] * R['prix_kwh']))} : c'est le projet lourd prioritaire de la DSI. "
                        f"24 mois : le confinement, qui se rembourse en {ans(INV_CONFIN / (R['kwh_s3'] * R['prix_kwh']))} et laisse le PUE à 1,6, au-dessus du repère "
                        f"de 1,5 ; il se décide après le regroupement, une fois le PUE remesuré. La mise en ligne du nouveau site vient aussi à 24 mois : "
                        f"son gain est le plus faible du plan ({fr(R['web_kg'])} kgCO2e par an, aucun gain en euros) et son coût n'est pas connu. "
                        f"Elle se décide après le chiffrage de l'agence.")
    else:
        consigne("Reprenez l'onglet « Plan ». Chaque action cite le repère qui la justifie et son gain calculé. Expliquez l'ordre proposé.")
        tab(ent, vide(len(A), 8))

    d.add_heading("5. Limites du diagnostic", 1)
    if corrige:
        for t in ("Hypothèses de calcul : le PUE reste à 2,0 après l'arrêt et le regroupement des serveurs ; le prix du kWh est le prix moyen de la facture, "
                  "parts fixes comprises ; le coût des sauvegardes est proportionnel au nombre de mois conservés.",
                  "Le coût de mise en ligne de la maquette ne figure dans aucune pièce : il est à demander à l'agence avant décision.",
                  "Les gains sur les postes sont nets du surcoût de la proposition du fournisseur (pièce 07), qui n'est pas encore un prix d'appel d'offres.",
                  "Le gain en CO2e du regroupement des serveurs est net de la fabrication des 6 hôtes neufs (EcoDiag, 1 300 kgCO2e par serveur, étalés sur 5 ans). "
                  "Le devenir des 48 serveurs retirés (reprise par l'intégrateur) n'est pas compté.",
                  "EcoDiag juge sa méthode par inventaire moins fiable que sa méthode par achats quand les durées de vie réelles sont mal connues : "
                  "les durées utilisées ici sont celles déclarées par les Achats.",
                  "Le repère R6 (PUE inférieur à 1,5) est écrit pour le choix d'un hébergeur ; il est transposé à la salle interne.",
                  "Les données de l'inventaire, des relevés et des factures sont celles fournies par HexaLog ; elles n'ont pas été contrôlées sur place.",
                  "Le PUE repose sur un seul mois de relevé (octobre 2026).",
                  "L'empreinte du cloud en CO2e n'est pas estimée : le fournisseur n'a communiqué aucune donnée.",
                  "Les gains sur les postes supposent que l'appel d'offres de 2027 impose 5 ans de garantie (R1) et, pour les smartphones, "
                  "des mises à jour fournies jusqu'à 5 ans après la livraison (R2).",
                  "Les émissions du site web suivent le calcul EcoIndex, qui est un ordre de grandeur.",
                  "Seuls 7 des 78 critères du RGESN ont été examinés. Le critère 8.1 reste à évaluer : la preuve est à demander à l'hébergeur."):
            d.add_paragraph(t, style="List Bullet")
    else:
        consigne("Ce que le diagnostic ne couvre pas, ce qui repose sur une déclaration ou une seule mesure, ce qui reste à vérifier.")
    return d


# ═════════════════════ 7. CONTRÔLE ═════════════════════
def recalcule(chemin):
    import warnings
    import formulas
    warnings.filterwarnings("ignore")
    sol = formulas.ExcelModel().loads(str(chemin)).finish().calculate()
    brut = load_workbook(chemin)

    def lire(feuille, ref):
        cle = f"'[{chemin.name}]{feuille.upper()}'!{ref}"
        return sol[cle].value[0, 0] if cle in sol else brut[feuille][ref].value

    erreurs = []
    for ws in brut.worksheets:
        for row in ws.iter_rows():
            for cl in row:
                if isinstance(cl.value, str) and cl.value.startswith("="):
                    v = lire(ws.title, cl.coordinate)
                    if not isinstance(v, (int, float, str, bool)) or (isinstance(v, str) and v.startswith("#")):
                        erreurs.append(f"{ws.title}!{cl.coordinate} = {v!r}")
    return lire, erreurs


def controle(corr, vide):
    lire, err_c = recalcule(corr)
    lire_v, err_v = recalcule(vide)
    A = plan()
    p, e = R["prix_kwh"], FE_ELEC
    att = [("Postes", "I8", sum(R["evites"])), ("Postes", "O8", R["net_postes"]), ("Serveurs", "E44", R["kwh_s2"] * e - ECODIAG_HOTES),
           ("Postes", "J8", R["eur_postes"]), ("Postes", "L8", R["kg_postes"]),
           ("Postes", "B13", R["eco_actuel"] - R["eco_cible"]),
           ("Serveurs", "G11", R["w_total"]), ("Serveurs", "E11", R["cpu"]), ("Serveurs", "B16", p), ("Serveurs", "B19", R["pue"]),
           ("Serveurs", "B26", R["kwh_actuel"]), ("Serveurs", "B27", R["kwh_actuel"] * p), ("Serveurs", "B28", R["kwh_actuel"] * e),
           ("Serveurs", "B30", R["virtu"]), ("Serveurs", "C43", R["kwh_s1"]), ("Serveurs", "C44", R["kwh_s2"]), ("Serveurs", "C45", R["kwh_s3"]),
           ("Serveurs", "D46", R["kwh_srv"] * p), ("Serveurs", "E46", R["kwh_srv"] * e - ECODIAG_HOTES), ("Serveurs", "H44", INV_REGROUP / (R["kwh_s2"] * p)),
           ("Serveurs", "H45", INV_CONFIN / (R["kwh_s3"] * p)), ("Serveurs", "C47", R["kwh_cible"]),
           ("Cloud", "H16", R["cloud_total"]), ("Cloud", "E20", R["g_cloud"][0]), ("Cloud", "E21", R["g_cloud"][1]),
           ("Cloud", "E22", R["g_cloud"][2]), ("Cloud", "E23", R["g_cloud"][3]), ("Cloud", "F24", R["g_cloud_mois"] * 12),
           ("Cloud", "E25", R["g_cloud_mois"] / R["cloud_total"]), ("Cloud", "E26", sum(l[8] == "" for l in CLOUD)),
           ("SiteWeb", "B22", sum(c[4] == STATUTS[1] for c in RGESN)),
           ("SiteWeb", "B23", sum(c[4] == STATUTS[1] and c[2] == "Prioritaire" for c in RGESN)), ("SiteWeb", "B24", 1),
           ("SiteWeb", "B27", R["web_go"]), ("SiteWeb", "B28", R["web_kg"]),
           ("Plan", "F16", sum(a[5] or 0 for a in A)), ("Plan", "G16", sum(a[6] or 0 for a in A)), ("Plan", "H16", sum(a[7] or 0 for a in A)),
           ("Plan", "F18", sum(a[5] or 0 for a in A if a[8] == "Faible"))]
    for i, a in enumerate(A, 4):
        if a[5] is not None:
            att.append(("Plan", f"F{i}", a[5]))
        if a[6] is not None:
            att.append(("Plan", f"G{i}", a[6]))
    ko = 0
    for f, ref, v_att in att:
        v = lire(f, ref)
        if not isinstance(v, (int, float)) or abs(v - v_att) > 1e-6 * max(1, abs(v_att)):
            ko += 1
            print(f"  ÉCART {f}!{ref} : recalcul {v!r}, attendu {v_att!r}")
    # classeur à compléter : aucune formule ne doit afficher de valeur avant la saisie (sauf le facteur d'émission et les zéros fixes)
    brut = load_workbook(vide)
    pleines = []
    for ws in brut.worksheets:
        for row in ws.iter_rows():
            for cl in row:
                if isinstance(cl.value, str) and cl.value.startswith("=IF("):
                    v = lire_v(ws.title, cl.coordinate)
                    if v not in ("", None):
                        pleines.append(f"{ws.title}!{cl.coordinate}={v!r}")
    if pleines:
        ko += 1
        print("  Formules non vides dans le classeur à compléter :", pleines[:8])
    grille = REFS / "grille-rgesn-officielle-arcep.xlsx"
    if grille.exists():
        net = lambda t: re.sub(r"\s+", " ", t.replace("\xa0", " ").replace(" ", " ").replace("’", "'")).strip()
        off = {}
        for ws in load_workbook(grille).worksheets[1:]:
            for row in ws.iter_rows(min_row=3):
                if isinstance(row[1].value, str) and re.fullmatch(r"\d\.\d{1,2}", row[1].value.strip()):
                    off[row[1].value.strip()] = (net(row[2].value), row[3].value)
        assert len(off) == 78
        for cr in RGESN:
            if off[cr[0]] != (net(cr[1]), cr[2]):
                ko += 1
                print("  ÉCART avec la grille officielle, critère", cr[0], off[cr[0]])
        for n, prio in (("3.7", "Modéré"), ("2.7", "Prioritaire"), ("3.2", "Recommandé"), ("7.2", "Recommandé"), ("8.3", "Prioritaire")):
            if off[n][1] != prio:
                ko += 1
                print("  ÉCART de priorité, critère", n, off[n][1])
        print(f"Grille officielle du RGESN : {len(RGESN)} libellés et priorités comparés, 5 priorités de repères contrôlées.")
    else:
        ko += 1
        print("Grille officielle du RGESN absente : comparaison NON faite.")
    for nom, err in (("corrigé", err_c), ("à compléter", err_v)):
        for x in err:
            print(f"  ERREUR de formule, classeur {nom} : {x}")
    print(f"Contrôle des formules : {len(att) - ko}/{len(att)} valeurs conformes au calcul indépendant, "
          f"{len(err_c) + len(err_v)} cellule(s) en erreur.")
    return ko == 0 and not err_c and not err_v


def main():
    CORR.mkdir(parents=True, exist_ok=True)
    dossier()
    piece07()
    referentiels()
    vide, corr = TP / "classeur-diagnostic.xlsx", CORR / "classeur-diagnostic-corrige.xlsx"
    classeur(False).save(vide)
    classeur(True).save(corr)
    rapport(False).save(TP / "modele-rapport-diagnostic.docx")
    rapport(True).save(CORR / "rapport-diagnostic-corrige.docx")
    ok = controle(corr, vide)
    import guide
    (TP / "guide-apprenant.html").write_text(guide.html(globals()), encoding="utf-8")
    (CORR / "corrige-resultats.html").write_text(guide.corrige(globals()), encoding="utf-8")
    print("Résultats de référence :")
    for k_, v in R.items():
        if isinstance(v, (int, float)):
            print(f"  {k_:14s} {v:,.2f}")
    for a in plan():
        print("  ", a[0], a[5] and round(a[5]), a[6] and round(a[6]), a[7])
    if not ok:
        sys.exit("Contrôle non conforme.")


if __name__ == "__main__":
    main()
