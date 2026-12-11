"""Génère le TP « Diagnostic numérique responsable d'HexaLog » (3 h 30).

Lancement, depuis le dossier du TP :
    python _generation/generer.py

Tout part des données de ce fichier : fichiers du client, classeur à compléter, classeur corrigé,
modèle de rapport, rapport corrigé et guide de l'apprenant. Les valeurs attendues sont calculées
ici en Python, puis comparées à celles que le tableur recalcule (contrôle en fin de script).
Les numéros de page du support sont ceux de la version 1.3.
"""
import csv
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt, RGBColor
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ICI = Path(__file__).resolve().parent
TP = ICI.parent
CLIENT = TP / "dossier-client"
CORR = TP / "correction"
sys.path.insert(0, str(ICI))

# ───────────────────────────── 1. Données du cas (support p. 6, allégées) ─────────────────────────────
EFFECTIF = 450
PRIX_KWH = 0.20            # entretien DG ; même valeur que le support p. 72
FE_BAS, FE_HAUT = 0.052, 0.098   # kgCO2e/kWh : Base Carbone 2024 (0,0519, arrondi du support p. 72) | Datavizta, France
H_AN = 8760
H_HP_ACTUEL, H_HP_CIBLE = 168, 60   # heures par semaine hors production : constat | support p. 43 et 72, confirmé DSI

ORIG = ["Repère réglementaire", "Référentiel", "Étude de cas (support)", "Données du client", "Mesure"]

# type, nombre, durée actuelle, prix, en stock, reconditionnés, durée cible, origine, détail de l'origine,
# fabrication EcoDiag (kgCO2e/unité), empreinte Impact CO2 (kgCO2e/unité ; None = absent, valeur EcoDiag reprise)
PARC = [
    ("Ordinateur portable", 340, 3, 900, 22, 30, 5, ORIG[2], "Support p. 43 et p. 72 : postes 3 → 5 ans", 260, 193),
    ("Ordinateur fixe", 180, 3, 700, 14, 12, 5, ORIG[2], "Support p. 43 et p. 72 : postes 3 → 5 ans", 300, 259),
    ("Écran", 420, 5, 220, 20, 40, 7, ORIG[1],
     "Guide MiNumEco, fiche e.2 p. 53 : garanties « a minima 5, idéalement 7 ans » (support p. 43)", 430, 92.6),
    ("Smartphone", 160, 2, 550, 8, 10, 5, ORIG[0],
     "Règlement (UE) 2023/1670 : mises à jour au moins 5 ans (support p. 30 et 43)", 63, 80.2),
    ("Imprimante", 40, 5, 400, 2, 0, 7, ORIG[1],
     "Guide MiNumEco, fiche e.2 p. 53 : garanties « a minima 5, idéalement 7 ans » (support p. 43)", 430, None),
]
ECODIAG = dict(  # relevé de l'outil le 8 décembre 2026 (version 2025-09-01), saisie de la situation actuelle puis cible
    kwh=83380, fab_actuel=92067, elec=7004, total_actuel=99071, fab_cible=58753, total_cible=65757,
    lignes_actuel=(29467, 18000, 36120, 5040, 3440), lignes_cible=(17680, 10800, 25800, 2016, 2457))
SANS_VEILLE, EXEMPTES = 499, 49
IMP_INDIV, IMP_GARDEES = 18, 6

# famille, type, nombre, W unitaire, CPU moyen %, observation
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
PUE, PUE_CIBLE = 2.0, 1.6
HOTES_CIBLE, W_HOTE_CIBLE = 6, 600
INVEST = 80000
CONSIGNE = 19

PAR, FRA = "eu-west-3 (Paris)", "eu-central-1 (Francfort)"
CATS = ["Production correcte", "Hors-production en continu", "Surdimensionnée", "Orpheline", "Rétention non maîtrisée"]
# ressource, service, type, environnement, région, heures, CPU %, € par mois, propriétaire, remarque, constat attendu
CLOUD = [
    ("web-prod (2 machines)", "EC2", "2 × m5.xlarge", "prod", PAR, 720, 37, 304, "equipe-web", "", CATS[0]),
    ("api-prod-01", "EC2", "m5.2xlarge", "prod", PAR, 720, 9, 304, "equipe-web", "Une m5.xlarge coûte 152 € par mois", CATS[2]),
    ("db-prod", "RDS", "db.m5.xlarge", "prod", PAR, 720, 31, 290, "equipe-web", "", CATS[0]),
    ("web-rec et api-rec (2 machines)", "EC2", "2 × m5.xlarge", "recette", FRA, 720, 4, 332, "equipe-web", "", CATS[1]),
    ("db-rec", "RDS", "db.m5.large", "recette", FRA, 720, 5, 150, "equipe-web", "", CATS[1]),
    ("dev (4 machines)", "EC2", "4 × t3.large", "dev", FRA, 720, 5, 260, "equipe-web", "", CATS[1]),
    ("data-dev-01", "EC2", "r5.xlarge", "dev", FRA, 720, 2, 215, "equipe-data", "", CATS[1]),
    ("s3-donnees", "S3", "Standard, 6 To", "prod", PAR, 720, "", 138, "equipe-data", "", CATS[0]),
    ("s3-sauvegardes", "S3", "Standard, 9 To", "prod", PAR, 720, "", 207, "equipe-infra", "Aucune règle de cycle de vie", CATS[4]),
    ("volumes (3 × 500 Go)", "EBS", "Volumes", "", FRA, 720, "", 138, "", "Non attachés depuis plus de 6 mois", CATS[3]),
    ("instantanés 2023-2024", "EBS", "Instantanés, 4 To", "", FRA, 720, "", 184, "", "Instantanés de volumes supprimés ; plus de 2 ans", CATS[3]),
    ("ancien-poc-ia", "EC2", "g4dn.xlarge", "", FRA, 720, 0, 410, "", "Projet arrêté en mars 2026", CATS[3]),
]
TAUX_SURDIM = 0.5              # facture : m5.2xlarge 304 € → m5.xlarge 152 €
MOIS_GARDES, MOIS_UTILES = 30, 12
TAUX_RET = 1 - MOIS_UTILES / MOIS_GARDES

# Rapport de mesure du 8 décembre 2026 (démo 1 de la formation) : contrôle, intitulé, seuil du rapport,
# accueil actuel, suivi actuel, accueil maquette, suivi maquette
MESURES = [
    ("C01", "Poids transféré de la page", "≤ 1 024 Ko", "15 718 Ko", "6 109,9 Ko", "36,8 Ko", "6,4 Ko"),
    ("C02", "Nombre de requêtes HTTP", "≤ 40", "42", "28", "13", "5"),
    ("C03", "Taille du DOM (éléments)", "≤ 600", "232", "20 102", "148", "286"),
    ("C04", "Note EcoIndex", "A ou B", "C (66/100)", "E (32/100)", "A (89/100)", "A (85/100)"),
    ("C05", "Compression HTTP des ressources texte", "100 % compressées", "0 / 21 compressées", "0 / 20 compressées",
     "2 / 2 compressées", "4 / 4 compressées"),
    ("C06", "Cache navigateur des ressources statiques", "100 % cachables", "0 / 39 cachables", "0 / 26 cachables",
     "12 / 12 cachables", "2 / 2 cachables"),
    ("C07", "Poids d'une visite répétée", "≤ 10 % de la 1re visite", "15 718 Ko (100,0 %)", "6 109,9 Ko (100,0 %)",
     "0,2 Ko (0,5 %)", "0,6 Ko (9,1 %)"),
    ("C08", "Formats d'image adaptés (WebP, AVIF, SVG)", "0 JPEG/PNG/GIF > 10 Ko", "11 image(s) concernée(s)",
     "1 image(s) concernée(s)", "0 image(s) concernée(s)", "0 image(s) concernée(s)"),
    ("C09", "Images non surdimensionnées", "ratio ≤ 1,5", "14 image(s) surdimensionnée(s)", "1 image(s) surdimensionnée(s)",
     "0 image(s) surdimensionnée(s)", "0 image(s) surdimensionnée(s)"),
    ("C10", "Chargement différé des images hors écran", "0 image hors écran sans chargement différé", "15 image(s)",
     "0 image(s)", "0 image(s)", "0 image(s)"),
    ("C11", "Pas de vidéo en lecture automatique ni préchargée", "0 lecture auto, 0 octet vidéo",
     "1 lecture(s) auto, 4 465,5 Ko", "0 lecture(s) auto, 0 Ko", "0 lecture(s) auto, 0 Ko", "0 lecture(s) auto, 0 Ko"),
    ("C12", "Fichiers de polices téléchargés", "≤ 2", "9", "7", "0", "0"),
    ("C13", "Code JS et CSS inutilisé", "≤ 50 %", "65 % de 1 138 Ko", "63 % de 1 138,6 Ko", "40 % de 5,4 Ko", "27 % de 7,8 Ko"),
    ("C14", "Données échangées via API au chargement", "≤ 50 Ko", "97,3 Ko", "4 567 Ko", "0 Ko", "1,5 Ko"),
    ("C15", "Trafic réseau en inactivité", "≤ 1 Ko", "145,9 Ko / 30 s (3 req.)", "13 701 Ko / 30 s (3 req.)",
     "0 Ko / 30 s (0 req.)", "0 Ko / 30 s (0 req.)"),
    ("C16", "Activité CPU en inactivité (terminal)", "≤ 1 s / 30 s", "1,81 s / 30 s", "17,83 s / 30 s", "0,04 s / 30 s", "0,03 s / 30 s"),
    ("C17", "Page prête en 3G simulée", "≤ 5 s", "70,5 s", "62,2 s", "0,4 s", "0,6 s"),
    ("—", "EcoIndex : gCO2e par visite", "", "1,68", "2,36", "1,22", "1,30"),
]
# indicateur, accueil actuel, suivi actuel, repère, accueil maquette, suivi maquette
WEB_NUM = [
    ("Poids transféré (Ko)", 15718, 6109.9, 1024, 36.8, 6.4),
    ("Requêtes HTTP", 42, 28, 40, 13, 5),
    ("Éléments du DOM", 232, 20102, 600, 148, 286),
    ("Score EcoIndex (sur 100)", 66, 32, "", 89, 85),
    ("Note EcoIndex", "C", "E", "A ou B", "A", "A"),
    ("gCO2e par visite (EcoIndex)", 1.68, 2.36, "", 1.22, 1.30),
    ("Pages vues par mois", 100000, 60000, "", 100000, 60000),
]
STATUTS = ["Validé", "Non validé", "Non applicable", "À évaluer", "En cours"]   # liste de la grille officielle de l'Arcep
# niveau de priorité et niveau de difficulté de chaque critère, lus dans la grille officielle (fichier du 6 mai 2024)
PRIO = {"1.3": ("Recommandé", "Faible"), "1.5": ("Prioritaire", "Fort"), "2.3": ("Recommandé", "Moyen"), "3.7": ("Modéré", "Moyen"),
        "4.1": ("Prioritaire", "Faible"), "4.8": ("Modéré", "Faible"), "5.1": ("Recommandé", "Faible"), "6.1": ("Recommandé", "Moyen"),
        "6.2": ("Recommandé", "Moyen"), "6.3": ("Modéré", "Faible"), "6.4": ("Recommandé", "Moyen"), "6.5": ("Recommandé", "Fort"),
        "7.4": ("Prioritaire", "Fort"), "8.1": ("Prioritaire", "Moyen")}
POIDS = {"Prioritaire": 1.5, "Recommandé": 1.25, "Modéré": 1}
# n°, libellé officiel (RGESN, version de mai 2024, relu le 8 décembre 2026), source de la preuve,
# constat accueil, constat suivi, statut, commentaire
RGESN = [
    ("1.3", "Le service numérique a-t-il au moins un référent identifié en écoconception numérique ?",
     "Entretien, responsable du site", "Aucun référent", "Aucun référent", STATUTS[1], "À nommer : action de gouvernance"),
    ("1.5", "Le service numérique s’est-il fixé des objectifs en matière de réduction ou de limitation de ses propres impacts environnementaux ?",
     "Entretien, responsable du site", "Aucun objectif", "Aucun objectif", STATUTS[1], "Les objectifs sortiront du plan d'actions"),
    ("2.3", "Le service numérique est-il utilisable via une connexion bas débit ou hors connexion ?",
     "Fichier 4, contrôle C17", "Prête en 70,5 s en 3G simulée", "Prête en 62,2 s en 3G simulée", STATUTS[1],
     "Seuil du rapport : 5 s"),
    ("3.7", "Le service numérique optimise-t-il la sollicitation des environnements de développement, de préproduction ou de test en fonction de ses besoins ?",
     "Fichier 3 et entretien DSI", "Recette et développement allumés 720 h par mois", "Idem", STATUTS[1],
     "Besoin réel : 60 h par semaine"),
    ("4.1", "Le service numérique comporte-t-il uniquement des animations, vidéos et sons dont la lecture automatique est désactivée ?",
     "Fichier 4, contrôle C11", "1 vidéo en lecture automatique, 4 465,5 Ko", "Aucune", STATUTS[1], "Un seul écran en défaut suffit"),
    ("4.8", "Le service numérique limite-t-il le nombre des polices de caractères téléchargées ?",
     "Fichier 4, contrôle C12", "9 fichiers de polices", "7 fichiers de polices", STATUTS[1], "Seuil du rapport : 2"),
    ("5.1", "Le service numérique utilise-t-il un format de fichier adapté au contenu et au contexte de visualisation de chaque image ?",
     "Fichier 4, contrôle C08", "11 images JPEG, PNG ou GIF de plus de 10 Ko", "1 image", STATUTS[1], ""),
    ("6.1", "Le service numérique s’astreint-il à un poids maximum et une limite de requête par écran ?",
     "Entretien, responsable du site ; fichier 4, contrôles C01 et C02", "Aucune limite fixée ; 15 718 Ko, 42 requêtes",
     "Aucune limite fixée ; 6 109,9 Ko, 28 requêtes", STATUTS[1], "Limite à proposer : 1 024 Ko et 40 requêtes (repères d'ecoindex.fr)"),
    ("6.2", "Le service numérique utilise-t-il des mécanismes de mise en cache pour la totalité des contenus transférés dont il a le contrôle ?",
     "Fichier 4, contrôles C06 et C07", "0 ressource sur 39 mise en cache", "0 ressource sur 26", STATUTS[1], ""),
    ("6.3", "Le service numérique a-t-il mis en place des techniques de compression pour les ressources transférées dont il a le contrôle ?",
     "Fichier 4, contrôle C05", "0 ressource texte sur 21 compressée", "0 sur 20", STATUTS[1], ""),
    ("6.4", "Le service numérique affiche-t-il majoritairement des images dont les dimensions d’origine correspondent aux dimensions du contexte d’affichage ?",
     "Fichier 4, contrôle C09", "14 images surdimensionnées", "1 image surdimensionnée", STATUTS[1], ""),
    ("6.5", "Le service numérique évite-t-il de déclencher le chargement de ressources et de contenus inutilisés pour chaque fonctionnalité ?",
     "Fichier 4, contrôles C10 et C13", "15 images hors écran chargées ; 65 % du code inutilisé", "63 % du code inutilisé", STATUTS[1], ""),
    ("7.4", "Le service numérique s’appuie-t-il sur un mécanisme de consensus qui minimise sa consommation de ressources ?",
     "Entretien, responsable du site", "Pas de chaîne de blocs", "Pas de chaîne de blocs", STATUTS[2], "Critère sans objet pour ce site"),
    ("8.1", "Le service numérique utilise-t-il un hébergement ayant une démarche de réduction de son empreinte environnementale ?",
     "Entretien, responsable du site", "Aucun document de l'hébergeur", "Idem", STATUTS[3], "Document à demander à l'hébergeur"),
]

# axe, domaine, impact, effort, justification
AXES = [
    ("Éteindre la recette et le développement hors des heures ouvrées", "Cloud", "Fort", "Faible", "Un tiers de la facture ; une planification suffit"),
    ("Supprimer les ressources cloud orphelines", "Cloud", "Fort", "Faible", "732 € par mois sans aucun usage"),
    ("Retirer les 8 serveurs sans activité", "Serveurs", "Fort", "Faible", "Aucune connexion depuis 6 mois"),
    ("Généraliser la veille automatique", "Postes", "Fort", "Faible", "499 équipements concernés ; réglage central"),
    ("Allonger la durée de renouvellement", "Postes", "Fort", "Fort", "Premier gain en € et en CO2e ; passe par l'appel d'offres et la maintenance"),
    ("Regrouper les serveurs sur 6 hôtes et viser un PUE de 1,6", "Serveurs", "Fort", "Fort", "84 % de l'énergie de la salle ; projet de 80 000 €"),
    ("Refondre le site selon la maquette écoconçue", "Site web", "Fort", "Fort", "12 critères du RGESN non validés, dont 2 prioritaires ; refonte par l'agence"),
    ("Porter à 30 % la part de reconditionné dans les achats", "Postes", "Fort", "Fort", "Agit sur la fabrication ; à inscrire dans l'appel d'offres"),
    ("Redimensionner api-prod-01", "Cloud", "Faible", "Faible", "152 € par mois"),
    ("Limiter les sauvegardes à 12 mois", "Cloud", "Faible", "Faible", "124 € par mois"),
    ("Mutualiser les imprimantes", "Postes", "Faible", "Faible", "12 imprimantes individuelles à retirer"),
    ("Remplacer dès 2027 tous les ordinateurs par des modèles neufs « basse consommation »", "Postes", "Faible", "Fort",
     "Renouvellement prématuré : la fabrication pèse plus que l'usage (support p. 63)"),
]

ENTRETIENS = [
    ("Direction générale", [
        ("Qu'attendez-vous de cette mission ?",
         "Une vision claire de notre situation et les décisions à prendre en priorité. La facture d'électricité augmente et notre banque nous interroge sur notre trajectoire climat."),
        ("Quel prix payez-vous l'électricité ?", "0,20 € par kWh sur la dernière facture."),
        ("Avez-vous un bilan des émissions du numérique, un responsable désigné ?",
         "Non. Aucun bilan ne couvre le numérique et personne n'est chargé du numérique responsable."),
        ("Quelle est la taille de l'entreprise ?", "450 salariés sur 3 sites, 85 M€ de chiffre d'affaires."),
    ]),
    ("Achats", [
        ("À quel rythme renouvelez-vous les équipements ?",
         "Les ordinateurs tous les 3 ans, les smartphones tous les 2 ans, les écrans et les imprimantes tous les 5 ans. Les quantités et les prix sont dans le fichier 1."),
        ("Achetez-vous du matériel reconditionné ?", "92 équipements du parc ont été achetés reconditionnés. Nous n'avons pas d'objectif."),
        ("Un achat important est-il prévu ?",
         "Oui, l'appel d'offres de renouvellement du parc part en 2027. Le précédent ne contenait aucun critère environnemental."),
        ("Que deviennent les équipements sortis ?", "Le fournisseur les reprend. Nous n'avons pas de suivi."),
    ]),
    ("Direction juridique", [
        ("Quelles demandes recevez-vous de vos clients ?",
         "Nos grands comptes nous envoient des questionnaires sur nos engagements environnementaux et exigent des preuves."),
        ("Répondez-vous à des marchés publics ?", "Oui, un ou deux appels d'offres de collectivités par an."),
        ("Que dit votre communication commerciale ?",
         "Notre plaquette parle de « logistique verte ». Nos clients sont des entreprises, pas des particuliers."),
    ]),
    ("Direction des systèmes d'information", [
        ("Que contient la salle serveurs ?",
         "60 serveurs physiques, détaillés par famille dans le fichier 2. Les prises électriques pilotées (PDU) relèvent 18,0 kW en moyenne. Huit serveurs n'ont reçu aucune connexion depuis six mois. Les 4 hôtes de virtualisation hébergent 56 machines virtuelles."),
        ("Connaissez-vous le PUE de la salle ?",
         "Il n'y a pas de compteur séparé pour la climatisation. Notre mainteneur l'estime à 2,0. La consigne est à 19 °C et les baies ne sont pas confinées."),
        ("Un projet est-il à l'étude ?",
         "Un intégrateur propose de regrouper les serveurs utiles sur 6 hôtes de virtualisation de 600 W chacun et de confiner les baies, pour un PUE visé de 1,6. Budget annoncé : 80 000 €."),
        ("Les postes se mettent-ils en veille ?",
         "499 des 980 ordinateurs, écrans et imprimantes n'ont pas de mise en veille automatique. 49 postes de supervision d'entrepôt doivent rester allumés en permanence."),
        ("Et les imprimantes ?", "18 sont individuelles, 22 partagées. Six individuelles doivent rester : ressources humaines et direction."),
        ("Comment sont utilisés les environnements cloud ?",
         "La recette et le développement servent du lundi au vendredi, de 8 h à 20 h, soit 60 heures par semaine. Ils tournent pourtant 24 heures sur 24. En production, nous jugeons une machine trop grande quand son processeur reste sous 10 % en moyenne. Nous conservons 30 mois de sauvegardes ; 12 mois suffisent à nos obligations."),
        ("Avez-vous reçu d'autres propositions ?",
         "Un fournisseur propose de remplacer dès 2027 tous les ordinateurs par des modèles neufs « basse consommation »."),
        ("Quelle charge votre équipe peut-elle absorber ?", "L'équipe est réduite : pas plus de deux projets lourds à la fois."),
    ]),
    ("Responsable du site web", [
        ("Avez-vous des mesures du site ?",
         "Oui, le rapport de mesure du 8 décembre 2026, résumé dans le fichier 4. L'agence nous avait annoncé environ 5 Mo par page."),
        ("Comment l'écoconception est-elle organisée ?",
         "Nous n'avons ni référent en écoconception, ni objectif de réduction, ni poids maximal fixé par page."),
        ("Une nouvelle version est-elle prévue ?",
         "L'agence a livré une maquette écoconçue des deux pages, mesurée avec le même outil : ce sont les colonnes « maquette » du fichier 4."),
        ("Quelle est l'audience ?", "100 000 pages vues par mois pour l'accueil, 60 000 pour le suivi des expéditions."),
        ("Quelles technologies et quel hébergement ?",
         "Le site n'utilise ni intelligence artificielle ni chaîne de blocs. Il tourne sur les machines web-prod du fichier 3. Nous n'avons aucun document de l'hébergeur sur sa démarche environnementale."),
    ]),
]

CADRE = [  # texte, page, ce que prévoit le texte, statut attendu, fait du dossier, usage dans la mission
    ("Loi AGEC (2020) et décret n° 2024-134", 25,
     "Indices de réparabilité et de durabilité ; part minimale de réemploi dans les achats publics",
     "Effet indirect", "HexaLog est une entreprise privée : elle n'est pas un acheteur public, mais elle achète des équipements qui portent ces indices",
     "Indices dans la grille de l'appel d'offres 2027 ; le seuil de réemploi des acheteurs publics sert de repère, sans obligation"),
    ("Loi REEN (2021)", 26,
     "Obligations pour l'État, les collectivités, les opérateurs ; stratégie numérique responsable des communes et EPCI de plus de 50 000 habitants",
     "Non concernée", "HexaLog n'est ni une collectivité ni un opérateur", "Aucun ; le RGESN qu'elle prévoit sert de référentiel"),
    ("RGESN (2024)", 27, "78 critères d'écoconception des services numériques ; application volontaire",
     "Repère volontaire", "Référentiel d'application volontaire", "Grille du diagnostic du site web"),
    ("Loi Climat et Résilience (2021)", 28,
     "Critère environnemental obligatoire dans les marchés publics ; allégations de neutralité carbone encadrées",
     "Effet indirect", "HexaLog répond à un ou deux appels d'offres de collectivités par an",
     "Les résultats mesurés du diagnostic servent de preuves dans ses offres"),
    ("Directive EED (UE) 2023/1791", 29, "Déclaration annuelle des data centers d'au moins 500 kW de puissance informatique",
     "Non concernée", "La salle appelle 18 kW, très en dessous de 500 kW", "Le PUE reste l'indicateur de la salle"),
    ("Règlements écoconception (UE) 2019/424 et 2023/1670", 30,
     "Exigences imposées aux fabricants : serveurs, smartphones et tablettes (mises à jour 5 ans)",
     "Effet indirect", "HexaLog achète ces équipements, elle ne les fabrique pas",
     "Justifie la cible de 5 ans pour les smartphones"),
    ("Directive (UE) 2024/825 « EmpCo »", 31,
     "Allégations environnementales génériques et neutralité par compensation proscrites",
     "Effet indirect", "Plaquette « logistique verte » ; les clients sont des entreprises, or la directive protège les consommateurs (précision hors support, à confirmer par le juridique)",
     "Chiffres du rapport donnés avec périmètre, méthode et date ; point à soumettre au juridique"),
    ("CSRD et ESRS", 32, "Rapport de durabilité pour les entreprises de plus de 1 000 salariés et 450 M€ de chiffre d'affaires",
     "Effet indirect", "450 salariés et 85 M€ : hors champ, mais questionnaires des grands comptes",
     "Le rapport fournit des données traçables pour répondre aux questionnaires"),
]
STATUTS_CADRE = ["Obligation directe", "Effet indirect", "Repère volontaire", "Non concernée"]

# ───────────────────────────── 2. Calculs de référence (Python) ─────────────────────────────
R = {}
R["parc_total"] = sum(p[1] for p in PARC)
R["stock"], R["reco"] = sum(p[4] for p in PARC), sum(p[5] for p in PARC)
R["achats_actuel"] = [p[1] / p[2] for p in PARC]
R["achats_cible"] = [p[1] / p[6] for p in PARC]
R["evites"] = [a - c for a, c in zip(R["achats_actuel"], R["achats_cible"])]
R["evites_total"] = sum(R["evites"])
R["eur_postes"] = sum(e * p[3] for e, p in zip(R["evites"], PARC))
R["kg_ecodiag"] = sum(e * p[9] for e, p in zip(R["evites"], PARC))
R["kg_impact"] = sum(e * (p[10] if p[10] is not None else p[9]) for e, p in zip(R["evites"], PARC))
R["veille_base"] = sum(p[1] for p in PARC if p[0] != "Smartphone")
R["veille_actuel"] = (R["veille_base"] - SANS_VEILLE) / R["veille_base"]
R["veille_cible"] = (R["veille_base"] - EXEMPTES) / R["veille_base"]
NB_IMP = PARC[4][1]
R["imp_cible"] = NB_IMP - (IMP_INDIV - IMP_GARDEES)
R["w_total"] = sum(s[2] * s[3] for s in SERVEURS)
R["nb_srv"] = sum(s[2] for s in SERVEURS)
R["cpu"] = sum(s[2] * s[4] for s in SERVEURS) / R["nb_srv"]
R["kwh_actuel"] = R["w_total"] / 1000 * H_AN * PUE
R["kwh_cible"] = HOTES_CIBLE * W_HOTE_CIBLE / 1000 * H_AN * PUE_CIBLE
R["kwh_gain"] = R["kwh_actuel"] - R["kwh_cible"]
R["eur_srv"] = R["kwh_gain"] * PRIX_KWH
R["kwh_zombies"] = SERVEURS[-1][2] * SERVEURS[-1][3] / 1000 * H_AN * PUE
R["eur_zombies"] = R["kwh_zombies"] * PRIX_KWH
R["retour"] = INVEST / R["eur_srv"]
DEDIES = R["nb_srv"] - SERVEURS[0][2]
R["virtu"] = VM / (VM + DEDIES)
cat = lambda c: sum(l[7] for l in CLOUD if l[10] == c)
R["cloud_total"] = sum(l[7] for l in CLOUD)
R["taux_hp"] = 1 - H_HP_CIBLE / H_HP_ACTUEL
R["g_hp"], R["g_surdim"], R["g_orph"], R["g_ret"] = (cat(CATS[1]) * R["taux_hp"], cat(CATS[2]) * TAUX_SURDIM,
                                                      cat(CATS[3]), cat(CATS[4]) * TAUX_RET)
R["g_cloud_mois"] = R["g_hp"] + R["g_surdim"] + R["g_orph"] + R["g_ret"]
R["sans_tag"] = sum(l[8] == "" for l in CLOUD)
W = {w[0]: w for w in WEB_NUM}
PV = W["Pages vues par mois"]
R["web_go"] = ((W["Poids transféré (Ko)"][1] - W["Poids transféré (Ko)"][4]) * PV[1]
               + (W["Poids transféré (Ko)"][2] - W["Poids transféré (Ko)"][5]) * PV[2]) / 1024 / 1024
G = W["gCO2e par visite (EcoIndex)"]
R["web_kg"] = ((G[1] - G[4]) * PV[1] + (G[2] - G[5]) * PV[2]) * 12 / 1000
R["plan_eur"] = R["eur_postes"] + R["eur_srv"] + R["g_cloud_mois"] * 12
R["plan_bas"] = (R["kg_impact"] + R["kwh_gain"] * FE_BAS + R["web_kg"]) / 1000
R["plan_haut"] = (R["kg_ecodiag"] + R["kwh_gain"] * FE_HAUT + R["web_kg"]) / 1000

# Contrôles de cohérence avec le support (p. 6 et 72) et avec les relevés d'outils
assert R["parc_total"] == 1140 and R["stock"] == 66 and R["reco"] == 92
assert PARC[0][1] + PARC[1][1] == 520                                   # p. 6 : 520 postes de travail
assert R["nb_srv"] == 60 and R["w_total"] == 18000 and abs(R["cpu"] - 12) < 1e-9   # p. 6 et 72
assert round(R["kwh_actuel"]) == 315360 and round(R["kwh_cible"]) == 50458          # p. 72
assert round(R["retour"], 1) == 1.5                                     # p. 72
assert round(R["achats_actuel"][0] + R["achats_actuel"][1]) == 173 and R["achats_cible"][0] + R["achats_cible"][1] == 104
assert [round(p[1] * p[9] / p[2]) for p in PARC] == list(ECODIAG["lignes_actuel"])   # EcoDiag = nombre × facteur / durée
assert [round(p[1] * p[9] / p[6]) for p in PARC] == list(ECODIAG["lignes_cible"])
assert sum(ECODIAG["lignes_actuel"]) == ECODIAG["fab_actuel"] and sum(ECODIAG["lignes_cible"]) == ECODIAG["fab_cible"]
assert abs((ECODIAG["fab_actuel"] - ECODIAG["fab_cible"]) - R["kg_ecodiag"]) < 2
assert ECODIAG["fab_actuel"] + ECODIAG["elec"] == ECODIAG["total_actuel"]
assert len(CLOUD) == 12 and len(RGESN) == 14 and len(MESURES) == 18


def fr(x, d=0, unite=""):
    """Nombre au format français : espace insécable fine entre milliers, virgule décimale."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s + (" " + unite if unite else "")


# ───────────────────────────── 3. Fichiers du client ─────────────────────────────
def ecrire_csv(chemin, entetes, lignes):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(entetes)
        for l in lignes:
            w.writerow([str(v).replace(".", ",") if isinstance(v, float) else v for v in l])


def fichiers_client():
    CLIENT.mkdir(parents=True, exist_ok=True)
    ecrire_csv(CLIENT / "1-parc-equipements.csv",
               ["Type d'équipement", "Nombre", "Durée de renouvellement constatée (ans)", "Prix d'achat neuf (€ HT)",
                "Dont en stock, non attribués", "Dont achetés reconditionnés"],
               [p[:6] for p in PARC])
    ecrire_csv(CLIENT / "2-serveurs.csv",
               ["Famille", "Type", "Nombre", "Puissance moyenne par serveur (W)", "CPU moyen (%)", "Observation"], SERVEURS)
    ecrire_csv(CLIENT / "3-cloud-facture-2026-11.csv",
               ["Ressource", "Service", "Type", "Environnement", "Région", "Heures facturées", "CPU moyen (%)",
                "Coût mensuel (€)", "Propriétaire (étiquette)", "Remarque"], [l[:10] for l in CLOUD])
    ecrire_csv(CLIENT / "4-site-web-mesures.csv",
               ["Contrôle", "Ce qui est mesuré", "Seuil du rapport", "Accueil, site actuel", "Suivi, site actuel",
                "Accueil, maquette écoconçue", "Suivi, maquette écoconçue"], MESURES)
    blocs = "".join(
        f"<h2>{qui}</h2><dl>" + "".join(f"<dt>{q}</dt><dd>{r}</dd>" for q, r in qr) + "</dl>" for qui, qr in ENTRETIENS)
    (CLIENT / "entretiens.html").write_text(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<title>HexaLog — comptes rendus d'entretien</title><style>
body{{font:16px/1.55 Georgia,serif;max-width:820px;margin:2rem auto;padding:0 1rem;color:#1d2a33}}
h1{{font:700 1.6rem system-ui,sans-serif}}h2{{font:700 1.15rem system-ui,sans-serif;margin-top:2rem;border-bottom:2px solid #0b6e6e;padding-bottom:.2rem}}
dt{{font:600 .95rem system-ui,sans-serif;margin-top:.9rem}}dd{{margin:.2rem 0 0 0}}p.c{{color:#56646e;font-size:.9rem}}
</style></head><body><h1>HexaLog — comptes rendus d'entretien</h1>
<p class="c">Entreprise fictive, cas fil rouge de la formation (support, page 6). Entretiens du 9 décembre 2026.
Les réponses sont des déclarations : elles se notent avec le nom de la personne et la date.</p>{blocs}</body></html>""",
                                           encoding="utf-8")


# ───────────────────────────── 4. Classeur ─────────────────────────────
BLEU, JAUNE, GRIS, VERT = "0B4F5C", "FFF4BF", "EEF1F3", "E3F1E6"
FIN = Side(style="thin", color="B8C2C8")
BORD = Border(left=FIN, right=FIN, top=FIN, bottom=FIN)
REF = {}        # adresses de cellules citées par le guide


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

    def entetes(self, ligne, textes, col=1):
        for i, t in enumerate(textes):
            c = self.ws.cell(ligne, col + i, t)
            self._style(c, BLEU, True, color="FFFFFF")

    def pre(self, ref, v, fmt=None, bold=False):
        """Cellule déjà remplie dans les deux versions."""
        self.ws[ref] = v
        self._style(self.ws[ref], None, bold, fmt)

    def saisie(self, ref, v, fmt=None):
        """Cellule jaune : vide dans la version à compléter, remplie dans le corrigé."""
        self.ws[ref] = v if self.c else None
        self._style(self.ws[ref], JAUNE, False, fmt)

    def formule(self, ref, f, fmt=None, bold=False):
        self.ws[ref] = f
        self._style(self.ws[ref], GRIS, bold, fmt)

    def note(self, ref, t):
        self.ws[ref] = t
        self.ws[ref].font = Font(italic=True, color="56646E")
        self.ws[ref].alignment = Alignment(wrap_text=False, vertical="top")

    def liste(self, plage, valeurs):
        dv = DataValidation(type="list", formula1='"' + ",".join(valeurs) + '"', allow_blank=True)
        dv.showErrorMessage = False
        self.ws.add_data_validation(dv)
        dv.add(plage)


def si(deps, expr):
    """Formule qui reste vide tant que les cellules dont elle dépend ne sont pas saisies."""
    test = deps[0] + '=""' if len(deps) == 1 else "OR(" + ",".join(d + '=""' for d in deps) + ")"
    return f'=IF({test},"",{expr})'


NB, DEC1, DEC2, PCT, EUR = "#,##0", "#,##0.0", "#,##0.00", "0.0%", '#,##0 "€"'


def classeur(corrige):
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "Lisez-moi"
    ws0.column_dimensions["A"].width = 118
    lignes = [
        ("Diagnostic numérique responsable d'HexaLog — classeur de calcul" + (" (corrigé)" if corrige else ""), True),
        ("Ce classeur porte les calculs du diagnostic. Le rapport remis au client en reprend les résultats.", False),
        ("", False),
        ("Cellules jaunes : à saisir, à partir des fichiers du dossier client, des entretiens ou d'un outil. "
         "Chaque saisie est décrite dans le guide de l'apprenant, avec son origine.", False),
        ("Cellules grises : formules déjà écrites. Elles restent vides ou à zéro tant que les cellules jaunes dont elles dépendent ne sont pas remplies.", False),
        ("Cellules blanches : libellés, références et hypothèses sourcées.", False),
        ("", False),
        ("Ordre des onglets : Hypotheses, Cadre, Postes, Serveurs, Cloud, SiteWeb, Synthese, Plan, KPI.", False),
        ("Les numéros de page renvoient au support de formation, version 1.3. « MiNumEco » désigne le Guide de bonnes pratiques "
         "numérique responsable pour les organisations (version 1, 2023), présenté page 40 du support.", False),
    ]
    for i, (t, g) in enumerate(lignes, 1):
        ws0.cell(i, 1, t).font = Font(bold=g, size=14 if g else 11, color=BLEU if g else "000000")
        ws0.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")

    # ── Hypotheses
    h = Feuille(wb, "Hypotheses", "Hypothèses de calcul, avec leur source", [46, 14, 16, 74], corrige)
    h.entetes(3, ["Paramètre", "Valeur", "Unité", "Source et date du relevé"])
    hyp = [
        ("Prix de l'électricité", PRIX_KWH, "€/kWh", "Entretien, direction générale (dernière facture) ; même valeur que le support p. 72", DEC2),
        ("Facteur d'émission de l'électricité, valeur basse", FE_BAS, "kgCO2e/kWh",
         "Base Carbone (Base Empreinte, ADEME), mix moyen France continentale 2024 : 0,0519 ; arrondi à 0,052 comme au support p. 72", "0.000"),
        ("Facteur d'émission de l'électricité, valeur haute", FE_HAUT, "kgCO2e/kWh", "Datavizta (Boavizta), France ; relevé le 8 décembre 2026", "0.000"),
        ("Heures dans une année", H_AN, "h", "24 × 365", NB),
        ("Effectif", EFFECTIF, "salariés", "Support p. 6 ; entretien, direction générale", NB),
        ("Hors-production : heures allumées par semaine, aujourd'hui", H_HP_ACTUEL, "h", "24 × 7 ; fichier 3 : 720 heures facturées dans le mois", NB),
        ("Hors-production : heures utiles par semaine", H_HP_CIBLE, "h", "Entretien DSI : lundi au vendredi, 8 h à 20 h ; même valeur que le support p. 43 et 72", NB),
    ]
    for i, (a, b, c, d, f) in enumerate(hyp, 4):
        h.pre(f"A{i}", a); h.pre(f"B{i}", b, f); h.pre(f"C{i}", c); h.pre(f"D{i}", d)
    h.entetes(13, ["Empreinte d'un équipement neuf (kgCO2e)", "EcoDiag", "Impact CO2", "Source et date du relevé"])
    for i, p in enumerate(PARC, 14):
        h.pre(f"A{i}", p[0]); h.pre(f"B{i}", p[9], DEC1)
        h.pre(f"C{i}", p[10] if p[10] is not None else p[9], DEC1)
        h.pre(f"D{i}", "EcoDiag (CNRS, EcoInfo), version 2025-09-01 : fabrication et transport. Impact CO2 (ADEME) : cycle de vie, usage compris. "
                       "Relevés du 8 décembre 2026." if p[10] is not None else
                       "EcoDiag, modèle « Laser à poser (<40kg) ». Imprimante non relevée dans Impact CO2 : la valeur d'EcoDiag est reprise.")
    HB = {k: f"Hypotheses!$B${n}" for k, n in zip(("prix", "fe_bas", "fe_haut", "h_an", "eff", "h_act", "h_cib"), range(4, 11))}

    # ── Cadre
    c = Feuille(wb, "Cadre", "Cadre réglementaire et documentaire applicable à HexaLog", [34, 9, 46, 20, 44, 46], corrige)
    c.entetes(3, ["Texte", "Page du support", "Ce que le texte prévoit (support)", "HexaLog est-elle concernée ?",
                  "Fait du dossier qui le justifie", "Ce que vous en faites dans la mission"])
    for i, l in enumerate(CADRE, 4):
        c.pre(f"A{i}", l[0], bold=True); c.pre(f"B{i}", l[1]); c.pre(f"C{i}", l[2])
        c.saisie(f"D{i}", l[3]); c.saisie(f"E{i}", l[4]); c.pre(f"F{i}", l[5])
    c.liste("D4:D11", STATUTS_CADRE)
    c.entetes(14, ["Référentiel ou source", "Page du support", "Ce qu'il apporte", "Domaine du diagnostic"])
    docs = [
        ("Guide de bonnes pratiques numérique responsable pour les organisations (MiNumEco, 2023)", 40,
         "Une fiche par bonne pratique, avec ses indicateurs de pilotage", "Postes, serveurs, achats, gouvernance"),
        ("RGESN (Arcep, Arcom, 2024)", 27, "78 critères d'écoconception, chacun avec son moyen de test", "Site web ; critère 3.7 pour le cloud"),
        ("Base Empreinte (ADEME)", 15, "Facteurs d'émission officiels, dont l'électricité", "Conversion des kWh en CO2e"),
        ("EcoDiag (CNRS), Impact CO2 (ADEME), Datavizta (Boavizta), EcoIndex", "15, 39, 40", "Outils de calcul et de mesure gratuits", "Postes, serveurs, site web"),
        ("Hiérarchie des leviers, matrice impact / effort, fiche d'indicateur", "34, 63, 70", "Méthode de priorisation et de suivi", "Synthèse et plan d'actions"),
    ]
    for i, l in enumerate(docs, 15):
        for j, v in enumerate(l):
            c.pre(f"{chr(65 + j)}{i}", v, bold=(j == 0))

    # ── Postes
    p = Feuille(wb, "Postes", "Terminaux et environnement utilisateur", [30, 11, 12, 12, 10, 14, 11, 24, 13, 13, 13, 15, 17, 17], corrige)
    p.entetes(3, ["Type d'équipement", "Nombre", "Durée actuelle (ans)", "Prix neuf (€ HT)", "En stock", "Achetés reconditionnés",
                  "Durée cible (ans)", "Origine de la cible", "Achats par an, aujourd'hui", "Achats par an, cible",
                  "Achats évités par an", "Dépense évitée (€/an)", "CO2e évité, facteurs EcoDiag (kg/an)",
                  "CO2e évité, facteurs Impact CO2 (kg/an)"])
    for i, l in enumerate(PARC, 4):
        p.pre(f"A{i}", l[0], bold=True)
        for col, v, f in zip("BCDEF", l[1:6], (NB, NB, NB, NB, NB)):
            p.saisie(f"{col}{i}", v, f)
        p.saisie(f"G{i}", l[6], NB); p.saisie(f"H{i}", l[7])
        p.formule(f"I{i}", si([f"B{i}", f"C{i}"], f"B{i}/C{i}"), DEC1)
        p.formule(f"J{i}", si([f"B{i}", f"G{i}"], f"B{i}/G{i}"), DEC1)
        p.formule(f"K{i}", si([f"I{i}", f"J{i}"], f"I{i}-J{i}"), DEC1)
        p.formule(f"L{i}", si([f"K{i}", f"D{i}"], f"K{i}*D{i}"), EUR)
        p.formule(f"M{i}", si([f"K{i}"], f"K{i}*Hypotheses!$B${i + 10}"), NB)
        p.formule(f"N{i}", si([f"K{i}"], f"K{i}*Hypotheses!$C${i + 10}"), NB)
    p.liste("H4:H8", ORIG)
    p.pre("A9", "Total", bold=True)
    for col, f in zip("BEFIJKLMN", (NB, NB, NB, DEC1, DEC1, DEC1, EUR, NB, NB)):
        p.formule(f"{col}9", f"=SUM({col}4:{col}8)", f, True)
    p.pre("A11", "Résultats lus dans EcoDiag", bold=True)
    eco = [("Situation actuelle : fabrication et transport (kgCO2e/an)", ECODIAG["fab_actuel"], "s"),
           ("Situation actuelle : consommation électrique (kgCO2e/an)", ECODIAG["elec"], "s"),
           ("Situation actuelle : total (kgCO2e/an)", si(["B12", "B13"], "B12+B13"), "f"),
           ("Situation actuelle : consommation électrique (kWh/an)", ECODIAG["kwh"], "s"),
           ("Durées cibles : fabrication et transport (kgCO2e/an)", ECODIAG["fab_cible"], "s"),
           ("Fabrication évitée selon EcoDiag (kgCO2e/an)", si(["B12", "B16"], "B12-B16"), "f"),
           ("Recoupement : écart avec le total de la colonne M (kgCO2e/an)", si(["B17"], "B17-M9"), "f")]
    for i, (a, v, k) in enumerate(eco, 12):
        p.pre(f"A{i}", a)
        (p.saisie if k == "s" else p.formule)(f"B{i}", v, NB if i < 18 else DEC1)
    p.pre("A20", "Données des entretiens", bold=True)
    p.pre("A21", "Ordinateurs, écrans et imprimantes"); p.formule("B21", si(["B4", "B5", "B6", "B8"], "B4+B5+B6+B8"), NB)
    for i, (a, v) in enumerate([("dont sans mise en veille automatique", SANS_VEILLE), ("dont à laisser allumés en permanence", EXEMPTES),
                                ("Imprimantes individuelles", IMP_INDIV), ("Imprimantes individuelles à conserver", IMP_GARDEES)], 22):
        p.pre(f"A{i}", a); p.saisie(f"B{i}", v, NB)
    p.entetes(28, ["Indicateur", "Référence", "", "Valeur actuelle", "Valeur cible", "Origine de la cible", "", "",
                   "Votre constat", "", "", "", "", ""])
    for plage in ("B28:C28", "F28:H28", "I28:N28"):
        p.ws.merge_cells(plage)
    ind = [
        ("Empreinte du parc par collaborateur (kgCO2e/an)", "MiNumEco c.2, p. 40", si(["B14"], f"B14/{HB['eff']}"),
         si(["B16", "B13"], f"(B16+B13)/{HB['eff']}"), "Calcul : résultat d'EcoDiag avec les durées cibles", DEC1,
         "220 kgCO2e par collaborateur pour les seuls terminaux ; 93 % viennent de la fabrication"),
        ("Taux d'équipements en stock", "MiNumEco f.1, p. 59", si(["E4", "B4"], "E9/B9"), "", "Pas de repère publié : indicateur à suivre", PCT,
         "66 équipements dorment en stock : à réaffecter avant tout achat"),
        ("Part d'équipements achetés reconditionnés", "MiNumEco e.1, p. 52", si(["F4", "B4"], "F9/B9"), 0.30,
         "Repère réglementaire : décret n° 2024-134, 30 % en 2030 pour les acheteurs publics (support p. 43)", PCT,
         "8,1 % du parc ; le repère de 30 % porte sur la dépense annuelle d'achat"),
        ("Part des équipements avec veille automatique", "MiNumEco f.2, p. 60", si(["B21", "B22"], "(B21-B22)/B21"),
         si(["B21", "B23"], "(B21-B23)/B21"), "Données du client : tout le parc, sauf les 49 postes de supervision", PCT,
         "Un équipement sur deux reste allumé sans mise en veille"),
        ("Nombre d'utilisateurs par imprimante", "MiNumEco d.1, p. 45", si(["B8"], f"{HB['eff']}/B8"),
         si(["B8", "B24", "B25"], f"{HB['eff']}/(B8-(B24-B25))"), "Données du client : 12 imprimantes individuelles retirées, 6 conservées", DEC1,
         "Une imprimante pour 11 personnes"),
        ("Part d'imprimantes mutualisées", "MiNumEco d.1, p. 45", si(["B8", "B24"], "(B8-B24)/B8"),
         si(["B8", "B24", "B25"], "(B8-B24)/(B8-(B24-B25))"), "Données du client", PCT, "18 imprimantes individuelles sur 40"),
        ("Nombre d'écrans par utilisateur", "MiNumEco d.1, p. 45", si(["B6"], f"B6/{HB['eff']}"), "",
         "Pas d'action : moins d'un écran par personne", DEC2, "Point conforme : pas de double équipement généralisé"),
    ]
    for i, (a, b, v, cible, o, f, constat) in enumerate(ind, 29):
        p.pre(f"A{i}", a); p.pre(f"B{i}", b); p.pre(f"C{i}", None); p.formule(f"D{i}", v, f)
        if isinstance(cible, str) and cible.startswith("="):
            p.formule(f"E{i}", cible, f)
        else:
            p.pre(f"E{i}", cible if cible != "" else "—", f)
        p.pre(f"F{i}", o); p.pre(f"G{i}", None); p.pre(f"H{i}", None); p.saisie(f"I{i}", constat)
        for col in "JKLMN":
            p.saisie(f"{col}{i}", None)
        for plage in (f"B{i}:C{i}", f"F{i}:H{i}", f"I{i}:N{i}"):
            p.ws.merge_cells(plage)
        p.ws.row_dimensions[i].height = 34
    p.ws.row_dimensions[3].height = 48
    REF.update(postes_tot="L9", postes_m="M9", postes_n="N9", postes_k="K9", eco1="B12", eco2="B13", eco3="B15", eco4="B16",
               eco_ecart="B18", ent_veille="B22", ent_imp2="B25")

    # ── Serveurs
    s = Feuille(wb, "Serveurs", "Serveurs, stockage et salle informatique", [46, 20, 13, 16, 34, 46, 16], corrige)
    s.entetes(3, ["Famille", "Type", "Nombre", "Puissance par serveur (W)", "CPU moyen (%)", "Observation", "Puissance totale (W)"])
    for i, l in enumerate(SERVEURS, 4):
        s.saisie(f"A{i}", l[0]); s.saisie(f"B{i}", l[1]); s.saisie(f"C{i}", l[2], NB); s.saisie(f"D{i}", l[3], NB)
        s.saisie(f"E{i}", l[4], NB); s.saisie(f"F{i}", l[5])
        s.formule(f"G{i}", si([f"C{i}", f"D{i}"], f"C{i}*D{i}"), NB)
    s.pre("A11", "Total", bold=True); s.formule("C11", "=SUM(C4:C10)", NB, True); s.formule("G11", "=SUM(G4:G10)", NB, True)
    blocs = [
        (13, "Machines virtuelles hébergées par les hôtes", VM, "s", NB),
        (14, "PUE actuel", PUE, "s", DEC1),
        (15, "Le PUE est-il mesuré ou estimé ?", "Estimé par le mainteneur : pas de compteur séparé", "s", None),
        (16, "Énergie annuelle de la salle (kWh)", si(["C4", "B14"], f"G11/1000*{HB['h_an']}*B14"), "f", NB),
        (17, "Coût annuel de l'électricité (€)", si(["B16"], f"B16*{HB['prix']}"), "f", EUR),
        (19, "Cible : nombre d'hôtes de virtualisation", HOTES_CIBLE, "s", NB),
        (20, "Cible : puissance par hôte (W)", W_HOTE_CIBLE, "s", NB),
        (21, "Cible : PUE", PUE_CIBLE, "s", DEC1),
        (22, "Énergie annuelle cible (kWh)", si(["B19", "B20", "B21"], f"B19*B20/1000*{HB['h_an']}*B21"), "f", NB),
        (23, "Gain d'énergie (kWh/an)", si(["B16", "B22"], "B16-B22"), "f", NB),
        (24, "Gain financier (€/an)", si(["B23"], f"B23*{HB['prix']}"), "f", EUR),
        (25, "Gain d'émissions, valeur basse (tCO2e/an)", si(["B23"], f"B23*{HB['fe_bas']}/1000"), "f", DEC1),
        (26, "Gain d'émissions, valeur haute (tCO2e/an)", si(["B23"], f"B23*{HB['fe_haut']}/1000"), "f", DEC1),
        (27, "dont retrait des serveurs sans activité (kWh/an)", si(["C10", "B14"], f"G10/1000*{HB['h_an']}*B14"), "f", NB),
        (28, "dont retrait des serveurs sans activité (€/an)", si(["B27"], f"B27*{HB['prix']}"), "f", EUR),
        (29, "Investissement annoncé (€)", INVEST, "s", EUR),
        (30, "Temps de retour (années), comme au support p. 72", si(["B29", "B24"], "B29/B24"), "f", DEC1),
        (31, "Temps de retour sans compter les serveurs retirés (années)", si(["B29", "B24", "B28"], "B29/(B24-B28)"), "f", DEC1),
    ]
    for i, a, v, k, f in blocs:
        s.pre(f"A{i}", a); (s.saisie if k == "s" else s.formule)(f"B{i}", v, f)
    s.entetes(33, ["Indicateur", "Référence", "Valeur actuelle", "Valeur cible", "Origine de la cible", "Votre constat"])
    inds = [
        ("Part des serveurs virtualisés", "MiNumEco h.4, p. 85", si(["B13", "C4"], "B13/(B13+C11-C4)"), 1,
         "Étude de cas : projet de l'intégrateur, tous les serveurs utiles virtualisés", PCT, "Une machine sur deux est encore un serveur dédié"),
        ("Part des serveurs sans activité", "Support p. 36", si(["C10"], "C10/C11"), 0, "Données du client : 8 serveurs sans connexion depuis 6 mois", PCT,
         "8 serveurs sur 60 consomment sans servir"),
        ("CPU moyen des serveurs (%)", "Support p. 6 et p. 62", si(["C4", "E4"], "SUMPRODUCT(C4:C10,E4:E10)/C11"), "—",
         "Pas de cible : conséquence de la consolidation", DEC1, "12 % : la capacité installée est très peu utilisée"),
        ("PUE", "MiNumEco h.7, p. 88", si(["B14"], "B14"), PUE_CIBLE, "Étude de cas (support p. 43 et 72) ; valeur visée par l'intégrateur", DEC1,
         "2,0 : un kWh de climatisation et de pertes pour chaque kWh utile ; valeur estimée, à mesurer"),
        ("Puissance informatique de la salle (kW)", "Directive EED, support p. 29", si(["C4"], "G11/1000"), "—",
         "Seuil de déclaration : 500 kW. HexaLog n'est pas concernée", DEC1, "18 kW : pas d'obligation de déclaration"),
        ("Température de consigne (°C) ; part des baies confinées", "MiNumEco h.3, p. 84", f"{CONSIGNE} °C ; 0 %", "Consigne relevée ; baies confinées",
         "Support p. 36 : « consignes de température relevées », confinement", None, "Consigne basse et aucun confinement : deux causes du PUE élevé"),
    ]
    for i, (a, b, v, cible, o, f, constat) in enumerate(inds, 34):
        s.pre(f"A{i}", a); s.pre(f"B{i}", b)
        if isinstance(v, str) and v.startswith("="):
            s.formule(f"C{i}", v, f)
        else:
            s.saisie(f"C{i}", v)
        s.pre(f"D{i}", cible, f); s.pre(f"E{i}", o); s.saisie(f"F{i}", constat)
    REF.update(srv_w="G11", srv_kwh="B16", srv_cible="B22", srv_gain="B23", srv_eur="B24", srv_bas="B25", srv_haut="B26",
               srv_z="B27", srv_ze="B28", srv_retour="B30")

    # ── Cloud
    k = Feuille(wb, "Cloud", "Cloud et hébergement : facture de novembre 2026", [30, 9, 18, 14, 24, 10, 10, 12, 16, 34, 26], corrige)
    k.entetes(3, ["Ressource", "Service", "Type", "Environnement", "Région", "Heures facturées", "CPU moyen (%)", "Coût mensuel (€)",
                  "Propriétaire (étiquette)", "Remarque", "Votre constat"])
    for i, l in enumerate(CLOUD, 4):
        for col, v in zip("ABCDEFGHIJK", l):
            k.saisie(f"{col}{i}", v if v != "" else None, EUR if col == "H" else None)
    k.liste("K4:K15", CATS)
    k.pre("A16", "Total", bold=True); k.formule("H16", "=SUM(H4:H15)", EUR, True)
    k.entetes(18, ["Constat", "Coût mensuel (€)", "Part de la facture", "Taux de réduction", "Origine du taux", "", "", "Gain mensuel (€)",
                   "Gain annuel (€)"])
    lg = [
        (CATS[1], f"=1-{HB['h_cib']}/{HB['h_act']}", "f", "Étude de cas (support p. 43 et 72), confirmée par la DSI : 60 heures utiles sur 168"),
        (CATS[2], TAUX_SURDIM, "s", "Données du client : la taille inférieure coûte moitié moins (remarque de la facture)"),
        (CATS[3], 1.0, "s", "Données du client : ressources sans usage, à supprimer après vérification auprès des équipes"),
        (CATS[4], TAUX_RET, "s", "Données du client : 12 mois utiles sur 30 conservés"),
    ]
    for i, (a, t, kd, o) in enumerate(lg, 19):
        k.pre(f"A{i}", a); k.formule(f"B{i}", f"=SUMIF($K$4:$K$15,A{i},$H$4:$H$15)", EUR)
        k.formule(f"C{i}", si(["H4"], f"B{i}/$H$16"), PCT)
        (k.saisie if kd == "s" else k.formule)(f"D{i}", t, PCT)
        k.pre(f"E{i}", o); k.pre(f"F{i}", ""); k.pre(f"G{i}", "")
        k.formule(f"H{i}", si([f"D{i}"], f"B{i}*D{i}"), EUR); k.formule(f"I{i}", si([f"H{i}"], f"H{i}*12"), EUR)
    k.pre("A23", "Total", bold=True)
    for col in "BHI":
        k.formule(f"{col}23", f"=SUM({col}19:{col}22)", EUR, True)
    k.formule("C23", si(["H4"], "H23/H16"), PCT, True)
    k.note("D23", "← part de la facture économisée")
    k.entetes(26, ["Indicateur", "Référence", "Valeur", "", "Commentaire"])
    ki = [("Part de la dépense en hors-production", "Support p. 37", si(["H4"], "B19/H16"), PCT,
           "Environnements de recette et de développement, tous à Francfort"),
          ("Lignes sans propriétaire", "Support p. 37 : « propriétaire par ressource »", si(["A4"], "COUNTBLANK(I4:I15)"), NB,
           "Lignes dont l'étiquette de propriétaire est vide"),
          ("Machines de production sous 10 % de CPU", "Seuil de la DSI (entretien)", si(["G4"], 'COUNTIFS(D4:D15,"prod",G4:G15,"<10")'), NB,
           "Hors support : même seuil que le contrôle « Low utilization Amazon EC2 instances » d'AWS Trusted Advisor")]
    for i, (a, b, v, f, com) in enumerate(ki, 27):
        k.pre(f"A{i}", a); k.pre(f"B{i}", b); k.formule(f"C{i}", v, f); k.pre(f"D{i}", ""); k.pre(f"E{i}", com)
    REF.update(cl_total="H16", cl_gain="H23", cl_an="I23", cl_part="C23")

    # ── SiteWeb
    w = Feuille(wb, "SiteWeb", "Service numérique : pré-diagnostic du site sur 14 critères du RGESN", [7, 62, 30, 32, 30, 16, 34, 14, 14, 8], corrige)
    w.entetes(3, ["N°", "Critère (libellé officiel du RGESN, version de mai 2024)", "Où trouver la preuve", "Constat, page d'accueil",
                  "Constat, page de suivi", "Évaluation", "Commentaire", "Niveau de priorité", "Niveau de difficulté", "Poids"])
    for i, l in enumerate(RGESN, 4):
        w.pre(f"A{i}", l[0], bold=True); w.pre(f"B{i}", l[1]); w.pre(f"C{i}", l[2])
        for col, v in zip("DEFG", l[3:]):
            (w.pre if i < 10 and col in "DE" else w.saisie)(f"{col}{i}", v)
        w.pre(f"H{i}", PRIO[l[0]][0]); w.pre(f"I{i}", PRIO[l[0]][1])
        w.formule(f"J{i}", f'=IF(H{i}="Prioritaire",1.5,IF(H{i}="Recommandé",1.25,1))', DEC2)
    w.liste("F4:F17", STATUTS)
    w.pre("E19", "Critères prioritaires non validés")
    w.formule("F19", '=COUNTIFS($F$4:$F$17,"Non validé",$H$4:$H$17,"Prioritaire")', NB)
    w.pre("E20", "Score d'avancement sur ces 14 critères (pondération de la grille officielle)")
    w.formule("F20", '=IF(COUNTA(F4:F17)=0,"",SUMIF(F4:F17,"Validé",J4:J17)/(SUM(J4:J17)-SUMIF(F4:F17,"Non applicable",J4:J17)))', PCT)
    for i, st in enumerate(STATUTS, 19):
        w.pre(f"B{i}", f"Critères au statut « {st} »"); w.formule(f"C{i}", f'=COUNTIF($F$4:$F$17,"{st}")', NB)
    w.entetes(25, ["", "Mesure", "Accueil, site actuel", "Suivi, site actuel", "Repère", "Accueil, maquette", "Suivi, maquette"])
    for i, l in enumerate(WEB_NUM, 26):
        w.pre(f"A{i}", ""); w.pre(f"B{i}", l[0], bold=True)
        fmt = DEC2 if "gCO2e" in l[0] else (DEC1 if "Poids" in l[0] else NB)
        w.saisie(f"C{i}", l[1], fmt); w.saisie(f"D{i}", l[2], fmt)
        w.pre(f"E{i}", l[3] if l[3] != "" else "—", NB)
        if l[0].startswith("Pages vues"):
            w.formule(f"F{i}", si([f"C{i}"], f"C{i}"), fmt); w.formule(f"G{i}", si([f"D{i}"], f"D{i}"), fmt)
        else:
            w.saisie(f"F{i}", l[4], fmt); w.saisie(f"G{i}", l[5], fmt)
    w.note("B33", "Repères de poids, de requêtes et d'éléments : cibles affichées par ecoindex.fr (relevé du 8 décembre 2026).")
    w.pre("B35", "Données non transférées par mois avec la maquette (Go)")
    w.formule("C35", si(["C26", "F26", "C32"], "((C26-F26)*C32+(D26-G26)*D32)/1024/1024"), NB)
    w.pre("B36", "Émissions évitées par an selon EcoIndex (kgCO2e)")
    w.formule("C36", si(["C31", "F31", "C32"], "((C31-F31)*C32+(D31-G31)*D32)*12/1000"), NB)
    REF.update(web_go="C35", web_kg="C36", web_nr="C20")

    # ── Synthese
    y = Feuille(wb, "Synthese", "Axes d'amélioration et matrice impact / effort (support p. 63)", [58, 14, 12, 12, 22, 60], corrige)
    y.entetes(3, ["Axe d'amélioration", "Domaine", "Impact", "Effort", "Quadrant", "Justification en une phrase"])
    for i in range(4, 16):
        a = AXES[i - 4]
        for col, v in zip("ABCD", a[:4]):
            y.saisie(f"{col}{i}", v)
        y.formule(f"E{i}", f'=IF(OR(C{i}="",D{i}=""),"",IF(C{i}="Fort",IF(D{i}="Faible","Quick win","Projet structurant"),'
                           f'IF(D{i}="Faible","À faire si temps","À éviter")))')
        y.saisie(f"F{i}", a[4])
    y.liste("C4:C15", ["Fort", "Faible"]); y.liste("D4:D15", ["Faible", "Fort"])
    y.liste("B4:B15", ["Postes", "Serveurs", "Cloud", "Site web", "Gouvernance"])

    # ── Plan
    pl = Feuille(wb, "Plan", "Plan d'actions chiffré", [5, 44, 12, 40, 34, 18, 18, 30, 14, 12, 12, 18, 20, 16], corrige)
    pl.entetes(3, ["N°", "Action", "Domaine", "Référence (support, fiche, critère, texte)", "Indicateur de suivi", "Valeur actuelle",
                   "Cible", "Origine de la cible", "Gain (€/an)", "Gain bas (tCO2e/an)", "Gain haut (tCO2e/an)", "Priorité", "Pilote", "Échéance"])
    NC = "non chiffré"
    plan = [
        ("Éteindre la recette et le développement hors des heures ouvrées", "Cloud", "Support p. 37 ; RGESN, critère 3.7",
         "Heures d'allumage par semaine du hors-production", "168 h", "60 h", ORIG[2], "=Cloud!I19", NC, NC, "Quick win", "DSI", "1er trimestre 2027"),
        ("Supprimer les ressources cloud orphelines et instaurer une revue mensuelle", "Cloud", "Support p. 37",
         "Dépense mensuelle sans propriétaire", "732 €", "0 €", ORIG[3], "=Cloud!I21", NC, NC, "Quick win", "DSI", "1er trimestre 2027"),
        ("Retirer les 8 serveurs sans activité", "Serveurs", "Support p. 36 ; MiNumEco h.4, p. 85", "Serveurs sans activité", "8", "0", ORIG[3],
         "=Serveurs!B28", f"=Serveurs!B27*{HB['fe_bas']}/1000", f"=Serveurs!B27*{HB['fe_haut']}/1000", "Quick win", "DSI", "1er trimestre 2027"),
        ("Généraliser la mise en veille automatique", "Postes", "Support p. 35 ; MiNumEco f.2, p. 60", "Part des équipements avec veille automatique",
         "49 %", "95 %", ORIG[3], NC, NC, NC, "Quick win", "DSI", "2e trimestre 2027"),
        ("Allonger la durée de renouvellement des équipements", "Postes",
         "Support p. 35 ; MiNumEco d.3 p. 47, f.1 p. 59, e.2 p. 53 ; règlement (UE) 2023/1670",
         "Durée de renouvellement par type (ans)", "3 / 3 / 5 / 2 / 5", "5 / 5 / 7 / 5 / 7",
         "Étude de cas, référentiel et repère réglementaire selon le type", "=Postes!L9", "=Postes!N9/1000", "=Postes!M9/1000",
         "Projet structurant", "Achats et DSI", "Appel d'offres 2027"),
        ("Regrouper les serveurs utiles sur 6 hôtes et confiner les baies", "Serveurs",
         "Support p. 36 ; MiNumEco h.4 p. 85, h.3 p. 84, h.7 p. 88", "Énergie annuelle de la salle (kWh)", "315 360", "50 458",
         ORIG[2], "=Serveurs!B24-Serveurs!B28", f"=(Serveurs!B23-Serveurs!B27)*{HB['fe_bas']}/1000",
         f"=(Serveurs!B23-Serveurs!B27)*{HB['fe_haut']}/1000", "Projet structurant", "DSI", "2027-2028"),
        ("Refondre le site selon la maquette écoconçue et fixer un poids maximal par page", "Site web",
         "Support p. 38 ; RGESN, critères 6.1 à 6.5 ; MiNumEco g.3, p. 71", "Poids de la page d'accueil ; note EcoIndex",
         "15 718 Ko ; C", "1 024 Ko au plus ; A ou B", ORIG[4], NC, "=SiteWeb!C36/1000", "=SiteWeb!C36/1000", "Projet structurant",
         "Responsable du site", "2027"),
        ("Porter à 30 % la part de reconditionné dans les achats", "Postes", "Support p. 35 et 43 ; MiNumEco e.1, p. 52 ; décret n° 2024-134",
         "Part de reconditionné dans la dépense d'achat", "8,1 % du parc", "25 % en 2027, 30 % en 2030", ORIG[0], NC, NC, NC, "Projet structurant", "Achats",
         "Appel d'offres 2027, puis 2030"),
        ("Redimensionner api-prod-01", "Cloud", "Support p. 37", "Machines de production sous 10 % de CPU", "1", "0", ORIG[3],
         "=Cloud!I20", NC, NC, "À faire si temps", "DSI", "2e trimestre 2027"),
        ("Limiter la conservation des sauvegardes à 12 mois", "Cloud", "Support p. 36 ; MiNumEco f.4, p. 62", "Mois de sauvegardes conservés",
         "30", "12", ORIG[3], "=Cloud!I22", NC, NC, "À faire si temps", "DSI", "2e trimestre 2027"),
        ("Mutualiser les imprimantes", "Postes", "Support p. 35 ; MiNumEco d.1, p. 45", "Nombre d'imprimantes", "40", "28", ORIG[3],
         NC, NC, NC, "À faire si temps", "DSI", "2027"),
        ("Nommer un référent numérique responsable et suivre les indicateurs", "Gouvernance", "Support p. 62 ; RGESN, critère 1.3",
         "Référent désigné ; indicateurs relevés chaque trimestre", "non", "oui", ORIG[1], NC, NC, NC, "Quick win", "Direction générale",
         "1er trimestre 2027"),
    ]
    for i, l in enumerate(plan, 4):
        pl.pre(f"A{i}", i - 3)
        for col, v in zip("BCDEFGHIJKLMN", l):
            f = EUR if col == "I" else (DEC1 if col in "JK" else None)
            pl.saisie(f"{col}{i}", int(v) if isinstance(v, str) and v.isdigit() else v, f)
    pl.liste("H4:H15", ORIG); pl.liste("L4:L15", ["Quick win", "Projet structurant", "À faire si temps"])
    pl.liste("C4:C15", ["Postes", "Serveurs", "Cloud", "Site web", "Gouvernance"])
    pl.pre("B16", "Total des gains chiffrés", bold=True)
    pl.formule("I16", "=SUM(I4:I15)", EUR, True); pl.formule("J16", "=SUM(J4:J15)", DEC1, True); pl.formule("K16", "=SUM(K4:K15)", DEC1, True)
    pl.note("B18", "« non chiffré » : écrivez-le quand la donnée manque, avec ce qu'il faudrait mesurer. Un gain inventé décrédibilise tout le plan.")
    REF.update(plan_eur="I16", plan_bas="J16", plan_haut="K16")

    # ── KPI
    q = Feuille(wb, "KPI", "Fiches d'indicateur (modèle du support, p. 70)", [16, 40, 40, 40, 40], corrige)
    q.entetes(3, ["", "Indicateur 1", "Indicateur 2", "Indicateur 3", "Indicateur 4"])
    kpi = [
        ("Nom", "Énergie de la salle serveurs", "Durée de renouvellement des ordinateurs", "Heures d'allumage du hors-production", "Note EcoIndex du site"),
        ("Formule", "Somme des kW informatiques × 8 760 × PUE", "Nombre d'ordinateurs ÷ achats de l'année",
         "Heures facturées du mois ÷ nombre de semaines, par machine", "Mesure EcoIndex des pages d'accueil et de suivi"),
        ("Baseline", "315 360 kWh/an (2026)", "3 ans (2026)", "168 h par semaine (novembre 2026)", "C (66) et E (32), le 8 décembre 2026"),
        ("Cible", "50 458 kWh/an fin 2028, soit −84 %", "5 ans à l'issue de l'appel d'offres 2027", "60 h par semaine au 31 mars 2027", "A ou B fin 2027"),
        ("Source", "Relevé des PDU et compteur de la climatisation à installer", "Inventaire du parc et bons de commande", "Facture cloud", "ecoindex.fr ou même outil de mesure"),
        ("Fréquence", "Mensuelle", "Annuelle", "Mensuelle", "À chaque mise en ligne"),
        ("Responsable", "Responsable infrastructure", "Achats", "DSI", "Responsable du site"),
    ]
    for i, l in enumerate(kpi, 4):
        q.pre(f"A{i}", l[0], bold=True)
        for col, v in zip("BCDE", l[1:]):
            q.saisie(f"{col}{i}", v)
    for ws in wb.worksheets[1:]:
        ws.freeze_panes = "A4"
        ws.sheet_view.zoomScale = 90
    return wb


# ───────────────────────────── 5. Rapport (Word) ─────────────────────────────
def rapport(corrige):
    d = Document()
    for sec in d.sections:
        sec.page_width, sec.page_height = Mm(210), Mm(297)
    st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)

    def consigne(t):
        r = d.add_paragraph().add_run(t); r.italic = True; r.font.color.rgb = RGBColor(0x56, 0x64, 0x6E)

    def bloc(titre, aide, texte):
        d.add_heading(titre, 1)
        if corrige:
            for t in texte if isinstance(texte, list) else [texte]:
                d.add_paragraph(t)
        else:
            consigne(aide); d.add_paragraph("")

    def tableau(entetes, lignes, vides=3):
        t = d.add_table(rows=1, cols=len(entetes)); t.style = "Table Grid"
        for i, e in enumerate(entetes):
            t.rows[0].cells[i].text = e
            for r in t.rows[0].cells[i].paragraphs[0].runs:
                r.bold = True
        for l in (lignes if corrige else [[""] * len(entetes)] * vides):
            c = t.add_row().cells
            for i, v in enumerate(l):
                c[i].text = str(v)
        d.add_paragraph("")

    t = d.add_heading("HexaLog — Diagnostic numérique responsable et plan d'actions", 0)
    t.alignment = WD_ALIGN_PARAGRAPH.LEFT
    d.add_paragraph("Rapport remis à la direction générale" + (" — corrigé indicatif" if corrige else "") +
                    "\nDate du rapport : 10 décembre 2026 · Rédacteur : " + ("équipe de conseil" if corrige else "…"))
    if not corrige:
        consigne("Modèle à compléter. Trois pages au plus. Supprimez les consignes en italique. Chaque chiffre vient du classeur de calcul "
                 "et s'écrit avec son périmètre, sa méthode et sa date.")

    bloc("1. L'essentiel pour décider",
         "Cinq lignes pour la direction générale : la situation en une phrase, les trois décisions proposées, le gain total en euros et la fourchette en tCO2e.",
         [f"Le numérique d'HexaLog est surdimensionné et renouvelé trop vite : la salle serveurs consomme {fr(R['kwh_actuel'])} kWh par an pour des "
          f"machines utilisées à 12 %, les ordinateurs sont remplacés tous les 3 ans et un tiers de la facture cloud paie des environnements de test allumés en permanence.",
          f"Nous proposons trois décisions : lancer dès janvier quatre actions rapides (extinction du hors-production, suppression des ressources orphelines, "
          f"retrait de 8 serveurs, veille automatique) ; inscrire l'allongement des durées de renouvellement dans l'appel d'offres 2027 ; engager le regroupement des serveurs.",
          f"Gain chiffré du plan : environ {fr(round(R['plan_eur'], -3))} € par an et entre {fr(R['plan_bas'])} et {fr(R['plan_haut'])} tCO2e par an, "
          f"pour un investissement annoncé de {fr(INVEST)} € sur la salle serveurs."])

    bloc("2. Périmètre, méthode et sources",
         "Ce qui a été examiné (4 domaines), les données reçues et leur date, les outils utilisés, les référentiels. Dites ce qui est mesuré et ce qui est déclaré.",
         ["Périmètre : postes de travail et périphériques, salle serveurs, cloud, site web public. Données : quatre fichiers remis par HexaLog "
          "(inventaire résumé, serveurs par famille, facture cloud de novembre 2026, rapport de mesure du site du 8 décembre 2026) et cinq entretiens du 9 décembre 2026.",
          "Référentiels : Guide de bonnes pratiques numérique responsable pour les organisations (MiNumEco, 2023) pour les indicateurs ; "
          "RGESN (Arcep et Arcom, mai 2024) pour le site. Outils : EcoDiag (CNRS) et Impact CO2 (ADEME) pour la fabrication des équipements, "
          "Base Carbone (ADEME) et Datavizta (Boavizta) pour l'électricité, EcoIndex pour le site.",
          "Les puissances des serveurs sont mesurées (PDU). Le PUE est estimé par le mainteneur. Les durées de renouvellement et les usages sont déclarés en entretien."])

    d.add_heading("3. Cadre réglementaire applicable", 1)
    if not corrige:
        consigne("Reprenez l'onglet Cadre : pour chaque texte, HexaLog est-elle concernée, et pourquoi. Ne faites pas de conseil juridique : renvoyez au juridique du client.")
    tableau(["Texte", "HexaLog est-elle concernée ?", "Conséquence pour la mission"], [(l[0], l[3] + " — " + l[4], l[5]) for l in CADRE], 8)
    if corrige:
        d.add_paragraph("Aucun de ces textes n'impose aujourd'hui d'obligation directe à HexaLog sur son numérique. Les seuils évoluent : "
                        "ces points sont à confirmer avec la direction juridique.")

    d.add_heading("4. Constats par domaine", 1)
    if not corrige:
        consigne("Trois ou quatre indicateurs par domaine, avec la valeur, le repère et un constat en une phrase. Signalez aussi ce qui est conforme.")
    tableau(["Domaine", "Indicateur (référence)", "Valeur", "Repère ou cible", "Constat"], [
        ("Postes", "Durée de renouvellement des ordinateurs (MiNumEco d.3, f.1)", "3 ans", "5 ans", "Renouvellement rapide : 173 ordinateurs achetés par an"),
        ("Postes", "Empreinte du parc par collaborateur (MiNumEco c.2)", f"{fr(ECODIAG['total_actuel'] / EFFECTIF)} kgCO2e/an",
         f"{fr(ECODIAG['total_cible'] / EFFECTIF)} avec les durées cibles", "93 % viennent de la fabrication (EcoDiag)"),
        ("Postes", "Équipements avec veille automatique (MiNumEco f.2)", fr(R["veille_actuel"] * 100) + " %", fr(R["veille_cible"] * 100) + " %",
         "Un équipement sur deux sans mise en veille"),
        ("Postes", "Écrans par utilisateur (MiNumEco d.1)", fr(420 / EFFECTIF, 2), "—", "Conforme : pas de double équipement généralisé"),
        ("Serveurs", "Énergie annuelle de la salle", fr(R["kwh_actuel"]) + " kWh", fr(R["kwh_cible"]) + " kWh", "CPU moyen de 12 %, 8 serveurs sans activité"),
        ("Serveurs", "PUE (MiNumEco h.7)", "2,0 (estimé)", "1,6", "Consigne à 19 °C, baies non confinées, pas de compteur"),
        ("Serveurs", "Serveurs virtualisés (MiNumEco h.4)", fr(R["virtu"] * 100) + " %", "100 %", "56 serveurs dédiés pour 56 machines virtuelles"),
        ("Cloud", "Part de la dépense en hors-production", fr(cat(CATS[1]) / R["cloud_total"] * 100) + " %", "—", "Recette et développement allumés 168 h pour 60 h utiles"),
        ("Cloud", "Dépense sans propriétaire", f"{fr(cat(CATS[3]))} € par mois", "0 €", "Volumes, instantanés et une machine d'un projet arrêté"),
        ("Site web", "Critères du RGESN examinés", "12 non validés sur 14, dont 2 prioritaires", "—", "1 non applicable, 1 à évaluer ; pré-diagnostic, pas une déclaration"),
        ("Site web", "Poids de la page d'accueil ; note EcoIndex", "15 718 Ko ; C", "1 024 Ko ; A ou B", "L'agence annonçait 5 Mo : la mesure dit trois fois plus"),
    ], 8)

    d.add_heading("5. Axes d'amélioration et priorités", 1)
    if not corrige:
        consigne("Reprenez la matrice impact / effort de l'onglet Synthese : actions rapides, projets structurants, actions écartées et pourquoi.")
    else:
        quad = lambda i, e: [a[0] for a in AXES if (a[2], a[3]) == (i, e)]
        mini = lambda l: " ; ".join(x[0].lower() + x[1:] for x in l)
        d.add_paragraph("Actions rapides, ou « quick wins » (impact fort, effort faible) : " + mini(quad("Fort", "Faible")) + ".")
        d.add_paragraph("Projets structurants (impact fort, effort fort) : " + mini(quad("Fort", "Fort")) + ".")
        d.add_paragraph("À faire si le temps le permet : " + mini(quad("Faible", "Faible")) + ".")
        d.add_paragraph("Action écartée : remplacer dès 2027 tous les ordinateurs par des modèles neufs « basse consommation ». "
                        "La fabrication pèse 93 % de l'empreinte du parc : un renouvellement anticipé l'aggrave.")
        d.add_paragraph("La DSI ne peut mener que deux projets lourds à la fois : la refonte du site est confiée à l'agence, "
                        "l'allongement des durées est porté par les achats.")

    d.add_heading("6. Plan d'actions", 1)
    if not corrige:
        consigne("Six actions au moins, tirées de l'onglet Plan. Chaque cible porte son origine. Écrivez « non chiffré » quand la donnée manque.")
    eur = lambda x: fr(x) + " €"
    tableau(["Action", "Indicateur : actuel → cible", "Origine de la cible", "Gain par an", "Pilote, échéance"], [
        ("Éteindre le hors-production hors heures ouvrées", "168 → 60 h par semaine", "Étude de cas, confirmée par la DSI", eur(R["g_hp"] * 12), "DSI, T1 2027"),
        ("Supprimer les ressources orphelines", f"{fr(cat(CATS[3]))} → 0 € par mois", "Données du client", eur(R["g_orph"] * 12), "DSI, T1 2027"),
        ("Retirer 8 serveurs sans activité", "8 → 0", "Données du client",
         f"{eur(R['eur_zombies'])} ; {fr(R['kwh_zombies'] * FE_BAS / 1000, 1)} à {fr(R['kwh_zombies'] * FE_HAUT / 1000, 1)} tCO2e", "DSI, T1 2027"),
        ("Généraliser la veille automatique", "49 → 95 % des équipements", "Données du client", "non chiffré : mesure au wattmètre à faire", "DSI, T2 2027"),
        ("Allonger les durées de renouvellement", "3/3/5/2/5 → 5/5/7/5/7 ans", "Support, MiNumEco e.2, règlement (UE) 2023/1670",
         f"{eur(R['eur_postes'])} ; {fr(R['kg_impact'] / 1000, 1)} à {fr(R['kg_ecodiag'] / 1000, 1)} tCO2e", "Achats et DSI, appel d'offres 2027"),
        ("Regrouper les serveurs sur 6 hôtes, confiner les baies", f"{fr(R['kwh_actuel'])} → {fr(R['kwh_cible'])} kWh", "Étude de cas ; projet de l'intégrateur",
         f"{eur(R['eur_srv'] - R['eur_zombies'])} ; {fr((R['kwh_gain'] - R['kwh_zombies']) * FE_BAS / 1000, 1)} à "
         f"{fr((R['kwh_gain'] - R['kwh_zombies']) * FE_HAUT / 1000, 1)} tCO2e", "DSI, 2027-2028"),
        ("Refondre le site selon la maquette", "15 718 → 1 024 Ko au plus ; C → A ou B", "Mesure de la maquette ; repères d'ecoindex.fr",
         f"{fr(R['web_kg'] / 1000, 1)} tCO2e (ordre de grandeur EcoIndex)", "Responsable du site, 2027"),
        ("Porter la part de reconditionné dans les achats au niveau du repère", "8,1 % du parc → 25 % de la dépense en 2027, 30 % en 2030", "Repère : décret n° 2024-134 (acheteurs publics)", "non chiffré : devis à obtenir", "Achats, appel d'offres 2027"),
        ("Redimensionner api-prod-01 ; sauvegardes à 12 mois", "1 → 0 machine sous 10 % ; 30 → 12 mois", "Données du client",
         eur((R["g_surdim"] + R["g_ret"]) * 12), "DSI, T2 2027"),
        ("Nommer un référent numérique responsable", "non → oui", "RGESN 1.3 ; support p. 62", "—", "Direction générale, T1 2027"),
    ], 6)

    bloc("7. Gains attendus",
         "Total en euros par an, fourchette basse et haute en tCO2e, temps de retour de l'investissement. Expliquez d'où vient l'écart entre les deux valeurs.",
         [f"Total chiffré : {fr(R['plan_eur'])} € par an, dont {fr(R['eur_postes'])} € d'achats évités, {fr(R['eur_srv'])} € d'électricité et "
          f"{fr(R['g_cloud_mois'] * 12)} € de cloud ({fr(R['g_cloud_mois'] / R['cloud_total'] * 100)} % de la facture).",
          f"Émissions évitées : entre {fr(R['plan_bas'], 1)} et {fr(R['plan_haut'], 1)} tCO2e par an. L'écart vient des sources : "
          f"{fr(FE_BAS, 3)} kgCO2e par kWh pour la Base Carbone contre {fr(FE_HAUT, 3)} pour Datavizta ; pour un écran, 92,6 kgCO2e selon Impact CO2 contre 430 selon EcoDiag.",
          f"Salle serveurs : {fr(INVEST)} € investis pour {fr(R['eur_srv'])} € économisés par an, soit un retour en {fr(R['retour'], 1)} an ; {fr(INVEST / (R['eur_srv'] - R['eur_zombies']), 1)} an sans compter les 8 serveurs retirés, qui ne demandent aucun investissement."])

    bloc("8. Limites et hypothèses",
         "Ce qui est estimé, déclaré ou non chiffré ; ce qu'il faudrait mesurer pour le lever. C'est ce paragraphe qui rend le rapport crédible.",
         ["Le PUE de 2,0 est une estimation : un compteur sur la climatisation est nécessaire avant de s'engager sur 1,6.",
          "Les achats évités sont un rythme moyen ; ils n'intègrent ni la maintenance ni les garanties prolongées, à chiffrer dans l'appel d'offres. "
          "La fabrication des deux hôtes supplémentaires n'est pas déduite.",
          "La veille des postes, le reconditionné et les imprimantes ne sont pas chiffrés, faute de mesure ou de devis. "
          "Les émissions du cloud ne sont pas chiffrées : l'export du rapport carbone du fournisseur est à demander. "
          "Le gain du hors-production est un maximum : une base de données arrêtée continue de facturer son stockage. "
          "Le déplacement du hors-production de Francfort vers Paris reste à instruire.",
          "Fourchette des émissions : les valeurs d'Impact CO2 couvrent tout le cycle de vie, usage compris ; celles d'EcoDiag la fabrication et le transport.",
          "Le site a été examiné sur 14 des 78 critères du RGESN et sur deux pages : ce n'est pas une déclaration d'écoconception.",
          "Le repère de 30 % de reconditionné est une obligation des acheteurs publics : HexaLog le retient comme objectif volontaire."])

    bloc("9. Suivi et prochaines étapes",
         "Les quatre indicateurs de l'onglet KPI, qui les relève et quand ; la prochaine mesure de contrôle.",
         ["Quatre indicateurs suivis : énergie de la salle (mensuel), durée de renouvellement des ordinateurs (annuel), "
          "heures d'allumage du hors-production (mensuel), note EcoIndex du site (à chaque mise en ligne).",
          "Prochaine étape : validation des priorités par la direction générale, nomination du référent, puis nouvelle mesure fin mars 2027 "
          "sur la facture cloud et le relevé des PDU pour vérifier les gains des actions rapides."])
    return d


# ───────────────────────────── 6. Production et contrôles ─────────────────────────────
def recalcule(chemin):
    """Recalcule toutes les formules du classeur avec la bibliothèque « formulas » (moteur indépendant du tableur)
    et renvoie une fonction de lecture de cellule, plus la liste des cellules en erreur."""
    import warnings
    import formulas
    warnings.filterwarnings("ignore")
    sol = formulas.ExcelModel().loads(str(chemin)).finish().calculate()
    brut = load_workbook(chemin)

    def lire(feuille, ref):
        cle = f"'[{chemin.name}]{feuille.upper()}'!{ref}"
        if cle in sol:
            return sol[cle].value[0, 0]
        return brut[feuille][ref].value

    erreurs = []
    for ws in brut.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    v = lire(ws.title, c.coordinate)
                    if not isinstance(v, (int, float, str, bool)) or (isinstance(v, str) and v.startswith("#")):
                        erreurs.append(f"{ws.title}!{c.coordinate} = {v!r}")
    return lire, erreurs


def controle(corrige_path, vide_path):
    lire, err_c = recalcule(corrige_path)
    _, err_v = recalcule(vide_path)
    attendus = [
        ("Postes", "K9", R["evites_total"]), ("Postes", "L9", R["eur_postes"]), ("Postes", "M9", R["kg_ecodiag"]),
        ("Postes", "N9", R["kg_impact"]), ("Postes", "B14", ECODIAG["total_actuel"]),
        ("Postes", "B17", ECODIAG["fab_actuel"] - ECODIAG["fab_cible"]), ("Postes", "D29", ECODIAG["total_actuel"] / EFFECTIF),
        ("Postes", "E29", ECODIAG["total_cible"] / EFFECTIF), ("Postes", "D30", R["stock"] / R["parc_total"]),
        ("Postes", "D31", R["reco"] / R["parc_total"]), ("Postes", "D32", R["veille_actuel"]), ("Postes", "E32", R["veille_cible"]),
        ("Postes", "D33", EFFECTIF / NB_IMP), ("Postes", "E33", EFFECTIF / R["imp_cible"]),
        ("Postes", "E34", (NB_IMP - IMP_INDIV) / R["imp_cible"]),
        ("Serveurs", "G11", R["w_total"]), ("Serveurs", "B16", R["kwh_actuel"]), ("Serveurs", "B22", R["kwh_cible"]),
        ("Serveurs", "B23", R["kwh_gain"]), ("Serveurs", "B24", R["eur_srv"]), ("Serveurs", "B25", R["kwh_gain"] * FE_BAS / 1000),
        ("Serveurs", "B26", R["kwh_gain"] * FE_HAUT / 1000), ("Serveurs", "B27", R["kwh_zombies"]), ("Serveurs", "B28", R["eur_zombies"]),
        ("Serveurs", "B30", R["retour"]), ("Serveurs", "B31", INVEST / (R["eur_srv"] - R["eur_zombies"])), ("Serveurs", "C34", R["virtu"]), ("Serveurs", "C36", R["cpu"]), ("Serveurs", "C38", 18),
        ("Cloud", "H16", R["cloud_total"]), ("Cloud", "H19", R["g_hp"]), ("Cloud", "H20", R["g_surdim"]), ("Cloud", "H21", R["g_orph"]),
        ("Cloud", "H22", R["g_ret"]), ("Cloud", "H23", R["g_cloud_mois"]), ("Cloud", "I23", R["g_cloud_mois"] * 12),
        ("Cloud", "C28", R["sans_tag"]), ("Cloud", "C29", 1),
        ("SiteWeb", "C19", 0), ("SiteWeb", "C20", 12), ("SiteWeb", "C21", 1), ("SiteWeb", "C22", 1), ("SiteWeb", "C23", 0),
        ("SiteWeb", "F19", sum(PRIO[l[0]][0] == "Prioritaire" and l[5] == STATUTS[1] for l in RGESN)), ("SiteWeb", "F20", 0),
        ("SiteWeb", "C35", R["web_go"]), ("SiteWeb", "C36", R["web_kg"]),
        ("Plan", "I16", R["plan_eur"]), ("Plan", "J16", R["plan_bas"]), ("Plan", "K16", R["plan_haut"]),
    ]
    ko = 0
    for f, ref, att in attendus:
        v = lire(f, ref)
        if not isinstance(v, (int, float)) or abs(v - att) > 1e-6 * max(1, abs(att)):
            ko += 1
            print(f"  ÉCART {f}!{ref} : recalcul {v!r}, attendu {att!r}")
    grille = TP / "grille-rgesn-officielle-arcep.xlsx"
    if grille.exists():          # les 14 critères du TP sont comparés à la grille officielle de l'Arcep
        import re
        net = lambda s: re.sub(r"\s+", " ", s.replace("\xa0", " ").replace("\u202f", " ").replace("’", "'")).strip()
        officiel = {}
        for ws in load_workbook(grille).worksheets[1:]:
            for row in ws.iter_rows(min_row=3):
                if isinstance(row[1].value, str) and re.fullmatch(r"\d\.\d{1,2}", row[1].value.strip()):
                    officiel[row[1].value.strip()] = (net(row[2].value), row[3].value, row[7].value)
        assert len(officiel) == 78
        for l in RGESN:
            if officiel[l[0]] != (net(l[1]), PRIO[l[0]][0], PRIO[l[0]][1]):
                ko += 1; print("  ÉCART avec la grille officielle, critère", l[0], officiel[l[0]])
        print("Grille officielle du RGESN : 14 libellés, priorités et difficultés comparés.")
    else:
        print("Grille officielle du RGESN absente : comparaison NON faite.")
    quadrants = [lire("Synthese", f"E{i}") for i in range(4, 16)]
    att_q = [{"FortFaible": "Quick win", "FortFort": "Projet structurant", "FaibleFaible": "À faire si temps",
              "FaibleFort": "À éviter"}[a[2] + a[3]] for a in AXES]
    if quadrants != att_q:
        ko += 1; print("  ÉCART quadrants", quadrants)
    for nom, err in (("corrigé", err_c), ("à compléter", err_v)):
        for e in err:
            print(f"  ERREUR de formule, classeur {nom} : {e}")
    print(f"Contrôle des formules : {len(attendus) + 1 - ko}/{len(attendus) + 1} valeurs conformes au calcul indépendant, "
          f"{len(err_c) + len(err_v)} cellule(s) en erreur.")
    return ko == 0 and not err_c and not err_v


def main():
    CORR.mkdir(parents=True, exist_ok=True)
    fichiers_client()
    vide, corr = TP / "classeur-diagnostic.xlsx", CORR / "classeur-diagnostic-corrige.xlsx"
    classeur(False).save(vide)
    classeur(True).save(corr)
    rapport(False).save(TP / "modele-rapport-diagnostic.docx")
    rapport(True).save(CORR / "rapport-diagnostic-corrige.docx")
    ok = controle(corr, vide)
    import guide
    (TP / "guide-apprenant.html").write_text(guide.html(globals()), encoding="utf-8")
    print("Résultats de référence :")
    for k_, v in R.items():
        if isinstance(v, (int, float)):
            print(f"  {k_:14s} {v:,.2f}")
    if not ok:
        sys.exit("Contrôle non conforme.")


if __name__ == "__main__":
    main()
