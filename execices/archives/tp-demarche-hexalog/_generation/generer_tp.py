"""Génère le TP « démarche numérique responsable chez HexaLog » (données 100 % fictives).

Produit, dans le dossier parent :
  dossier-client/…csv                 données de la situation initiale
  dossier-client/preuve-6-mois/…csv   données mesurées six mois après
  classeur-mission-a-completer.xlsx   classeur de l'apprenant
  classeur-mission-corrige.xlsx       corrigé du formateur
  pas-a-pas.html                      guide, rendu depuis pas-a-pas.modele.html

Usage : python generer_tp.py     (dépendance : openpyxl)
Réservé au formateur : les apprenants n'ont pas besoin de ce script.
"""
import csv
import json
import random
import re
from datetime import date, datetime, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ICI = Path(__file__).resolve().parent
TP = ICI.parent
CLIENT = TP / "dossier-client"
PREUVE = CLIENT / "preuve-6-mois"
PREUVE.mkdir(parents=True, exist_ok=True)
INVENTAIRE_SOURCE = TP.parent.parent / "demos" / "demo-parc-hexalog" / "ui" / "exemple-hexalog.csv"
random.seed(33_39)

TYPES = ["Ordinateur portable", "Ordinateur fixe", "Écran", "Smartphone", "Imprimante"]
# ---------------------------------------------------------------- hypothèses
HYP = {
    "fe": (0.052, 0.098),            # kgCO2e/kWh : ADEME (valeur du support) | Datavizta, France
    "prix_kwh": (0.20, 0.20),
    "fab": {                          # kgCO2e par équipement neuf : Datavizta | EcoDiag (min | max des deux)
        "Ordinateur portable": (181, 260),
        "Ordinateur fixe": (277, 300),
        "Écran": (64.7, 430),
        "Smartphone": (63, 84),
        "Imprimante": (430, 430),      # EcoDiag, « Laser à poser (<40kg) » : seule source testée
    },
    "fab_serveur": (609, 609),        # Datavizta, serveur dédié type
    "fab_hote": (948, 948),           # Datavizta, hôte de virtualisation
    "reduc_reco": (0.50, 0.90),       # ADEME 2022, cité page 35 du support
    "decote_reco": (0.35, 0.35),
    "prix_go": (0.08, 0.08),
    "ratio_region": (0.2325, 0.2325),  # Datavizta : usage m5.xlarge France 9,3 / Allemagne 40,0
}
ACHATS = {  # entretien achats : durée de renouvellement actuelle, durée cible, prix neuf
    "Ordinateur portable": (3, 5, 900),     # 900 € : hypothèse du support, page 72
    "Ordinateur fixe": (3, 5, 700),         # page 6 : 520 postes renouvelés tous les 3 ans
    "Écran": (5, 7, 220),          # cible : garantie « idéalement 7 ans », MiNumEco e.2 (p. 53)
    "Smartphone": (2, 5, 550),     # cible : 5 ans de mises à jour, règlement (UE) 2023/1670 (support p. 30)
    "Imprimante": (5, 7, 400),     # cible : MiNumEco e.2 (p. 53)
}
PUISS = {  # W en usage, allumé inactif, veille ; heures d'usage par jour (mêmes valeurs que l'interface locale)
    "Ordinateur portable": (30, 12, 1, 7),
    "Ordinateur fixe": (70, 45, 2, 7),
    "Écran": (25, 20, 0.5, 7),
    "Smartphone": (3, 1, 0.5, 4),
    "Imprimante": (400, 30, 3, 0.5),
}
JOURS, SEUIL_BATT, RAM_MIN = 220, 70, 8
COUT_REP = dict(batt=90, ssd=70, ram=45)                 # coûts unitaires de réparation de l'interface locale
# Résultats LUS dans les outils le 8 décembre 2026 avec les données de ce TP (à relire si les données changent)
OUTILS = dict(
    wenr_kg=500,                                         # WeNR Light, catégorie ETI, 450 collaborateurs
    eco_import="100 756", eco_fixes="105 256", eco_smart="103 576",   # EcoDiag : après import, fixes à 3 ans, smartphones à 2 ans
    eco_total="99 071", eco_fab="92 067", eco_elec="7 004", eco_kwh="83 380",
    eco_l_fix="18 000", eco_l_pt="29 467", eco_l_ec="36 120", eco_l_sm="5 040", eco_l_im="3 440", eco_t="99,1",
    int_kg="57 794", int_t="57,8",                       # interface « Diagnostic de parc », total du bloc 2
)
DCIBLE_INTERFACE = dict(zip(TYPES, (5, 6, 8, 4, 7)))   # durées cibles par défaut de l'interface locale


# ================================================================ P1 — postes
def lire_inventaire(chemin):
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def ecrire_csv(chemin, entetes, lignes):
    with open(chemin, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(entetes)
        w.writerows([[str(v).replace(".", ",") if isinstance(v, float) else v for v in l] for l in lignes])


def num(v):
    return None if v in ("", None) else float(str(v).replace(",", "."))


def analyser_parc(lignes, ref):
    """Même calcul que l'interface locale (grandeurs physiques uniquement)."""
    t = {k: dict(nb=0, age=0.0, kwh=0.0, kwh_ok=0.0, batt=0, ssd=0, ram=0, reco=0) for k in TYPES}
    r = dict(dormants=0, fin=0, non_conf=0, conf=0)
    for e in lignes:
        typ, service = e["Type"], e["Statut"] == "En service"
        achat = datetime.strptime(e["Date d'achat"], "%d/%m/%Y").date()
        age = round((ref - achat).days / 365.25, 1)
        pa, pi, pv, h = PUISS[typ]
        h_an = JOURS * h
        conso = lambda p: (h_an * pa + (8760 - h_an) * p) / 1000 if service else 0
        veille = "N/A" if typ == "Smartphone" else e["Veille conforme"]
        batt, ram = num(e["Santé batterie (%)"]), num(e["RAM (Go)"])
        if not service:
            reco = "stock"
        elif typ in ("Ordinateur portable", "Smartphone") and batt is not None and batt < SEUIL_BATT:
            reco = "batt"
        elif e["Stockage"] == "HDD":
            reco = "ssd"
        elif ram is not None and ram < RAM_MIN:
            reco = "ram"
        elif age >= DCIBLE_INTERFACE[typ]:
            reco = "fin"
        else:
            reco = "ok"
        e["_reco"], e["_age"] = reco, age
        if not service:
            r["dormants"] += 1
            continue
        x = t[typ]
        x["nb"] += 1
        x["age"] += age
        x["kwh"] += conso(pi if veille == "Non" else pv)
        x["kwh_ok"] += conso(pv)
        if reco in ("batt", "ssd", "ram"):
            x[reco] += 1
        if reco == "fin":
            r["fin"] += 1
        if veille == "Non":
            r["non_conf"] += 1
        elif veille == "Oui":
            r["conf"] += 1
        if e["État à l'achat"] == "Reconditionné":
            x["reco"] += 1
    nb = sum(x["nb"] for x in t.values())
    r.update(
        types=t, nb=nb, total=len(lignes),
        age_moy=sum(x["age"] for x in t.values()) / nb,
        kwh=sum(x["kwh"] for x in t.values()), kwh_ok=sum(x["kwh_ok"] for x in t.values()),
        part_reco=sum(x["reco"] for x in t.values()) / nb,
        conformite=r["conf"] / (r["conf"] + r["non_conf"]),
        reparables=sum(x["batt"] + x["ssd"] + x["ram"] for x in t.values()),
    )
    r["kwh_evitable"] = r["kwh"] - r["kwh_ok"]
    return r


REF0, REF6 = date(2026, 12, 7), date(2027, 6, 7)
COLS_INV = ["ID", "Nom", "Type", "Marque", "Modèle", "N° de série", "Site", "Service", "Affectation", "Date d'achat",
            "État à l'achat", "RAM (Go)", "Stockage", "Santé batterie (%)", "Veille conforme", "Statut"]
SITES = [("Lyon", "LYO", 0.6), ("Nantes", "NAN", 0.25), ("Lille", "LIL", 0.15)]          # page 6 : 3 sites
SERVICES = ["Direction", "Commercial", "Exploitation logistique", "Comptabilité", "RH", "DSI", "Service client"]
# type : code, en service, dormants, âge (min, max, mode), modèles. Page 6 : 520 postes = 340 portables + 180 fixes.
CATALOGUE = {
    "Ordinateur portable": ("PRT", 340, 24, (0, 3.3, 1.4), [("Novatek", "Novabook 14"), ("Orion", "Trailbook 13"), ("Kestrel", "K-Lite 15")]),
    "Ordinateur fixe": ("FIX", 180, 10, (0.1, 3.4, 1.6), [("Novatek", "Novastation Mini"), ("Orion", "Deskline 500")]),
    "Écran": ("ECR", 420, 20, (0, 5.4, 2.4), [("Lumio", "View 24"), ("Lumio", "View 27"), ("Orion", "Panel 22")]),
    "Smartphone": ("TEL", 160, 12, (0, 2.3, 0.9), [("Kestrel", "K-Phone"), ("Novatek", "Pocket S")]),
    "Imprimante": ("IMP", 40, 0, (0.3, 5.5, 2.8), [("Printavia", "L310 (individuelle)"), ("Printavia", "MFP 5500 (partagée)")]),
}
IMP_INDIVIDUELLES = 18
VEILLE_OK = {"Ordinateur portable": 0.6, "Ordinateur fixe": 0.4, "Écran": 0.45, "Imprimante": 0.5}


def generer_inventaire():
    lignes, n = [], 0
    for t in TYPES:
        code, nb_service, nb_dormants, (lo, hi, mode), modeles = CATALOGUE[t]
        for k in range(1, nb_service + nb_dormants + 1):
            n += 1
            site, scode, _ = random.choices(SITES, weights=[s[2] for s in SITES])[0]
            age = random.triangular(lo, hi, mode)
            achat = REF0 - timedelta(days=int(age * 365.25))
            marque, modele = random.choice(modeles)
            if t == "Imprimante":
                marque, modele = modeles[0 if k <= IMP_INDIVIDUELLES else 1]
            else:
                modele = f"{modele} G{max(1, 6 - int(age // 1.5))}"
            ram = stock = batt = ""
            if t in ("Ordinateur portable", "Ordinateur fixe"):
                ram = random.choices([4, 8, 16, 32], weights=[15, 45, 35, 5] if age > 2 else [2, 40, 48, 10])[0]
                p_hdd = (0.35 if age > 2.2 else 0.05) if t == "Ordinateur fixe" else (0.12 if age > 2.6 else 0)
                stock = "HDD" if random.random() < p_hdd else "SSD"
            if t in ("Ordinateur portable", "Smartphone"):
                batt = max(48, min(100, round(100 - age * (9 if t == "Ordinateur portable" else 12) + random.uniform(-8, 6))))
            veille = "N/A" if t == "Smartphone" else ("Oui" if random.random() < VEILLE_OK[t] else "Non")
            if k <= nb_service:
                statut = "En service"
            else:
                statut = "En stock" if random.random() < 0.6 else "À réformer"
            if statut != "En service":
                affect = "Non affecté"
            elif t in ("Imprimante", "Écran"):
                affect = "Partagé"
            else:
                affect = f"U-{random.randint(1, 450):04d}"
            lignes.append(dict(zip(COLS_INV, [
                f"HXL-{n:04d}", f"{scode}-{code}-{k:03d}", t, marque, modele,
                f"{marque[:2].upper()}{random.randint(10**7, 10**8 - 1)}", site,
                "DSI" if statut != "En service" else random.choice(SERVICES), affect, achat.strftime("%d/%m/%Y"),
                "Reconditionné" if random.random() < 0.07 else "Neuf", str(ram), stock, str(batt), veille, statut])))
    return lignes


inv0 = generer_inventaire()
P1 = analyser_parc(inv0, REF0)
assert P1["types"]["Ordinateur portable"]["nb"] + P1["types"]["Ordinateur fixe"]["nb"] == 520
ecrire_csv(CLIENT / "03-inventaire-postes-2026-12.csv", COLS_INV, [[e[c] for c in COLS_INV] for e in inv0])

# --- inventaire six mois après : actions partiellement réalisées
inv6 = [dict(e) for e in inv0]
for e in inv6:
    if e["Statut"] == "En service" and e["Veille conforme"] == "Non" and random.random() < 0.88:
        e["Veille conforme"] = "Oui"                      # A4 : GPO / MDM déployés
    if e["_reco"] == "batt":
        e["Santé batterie (%)"] = "100"                   # A3 : batteries remplacées
    if e["_reco"] == "ssd":
        e["Stockage"] = "SSD"                             # A3 : passage en SSD
ram_a_faire = [e for e in inv6 if e["_reco"] == "ram"]
for e in ram_a_faire[:round(len(ram_a_faire) * 0.6)]:
    e["RAM (Go)"] = "16"                                  # A3 : 60 % des ajouts de RAM
dormants = [e for e in inv6 if e["Statut"] != "En service"]
sortis = {e["ID"] for e in dormants[:40]}                 # 40 dormants réaffectés, donnés ou recyclés
impr = [e for e in inv6 if e["Type"] == "Imprimante" and e["Statut"] == "En service" and "individuelle" in e["Modèle"]]
sortis |= {e["ID"] for e in impr[:10]}                    # A5 : 10 imprimantes individuelles retirées
ecrans = sorted((e for e in inv6 if e["Type"] == "Écran" and e["Statut"] == "En service"), key=lambda e: -e["_age"])
sortis |= {e["ID"] for e in ecrans[:40]}                  # A5 : 40 écrans secondaires retirés
vieux = sorted((e for e in inv6 if e["Type"] == "Ordinateur portable" and e["Statut"] == "En service"), key=lambda e: -e["_age"])
sortis |= {e["ID"] for e in vieux[:30]}                   # les 30 portables les plus anciens, remplacés par les 30 reconditionnés
inv6 = [e for e in inv6 if e["ID"] not in sortis]
N_INV0 = len(inv0)
for i in range(30):                                       # A2 : 30 portables achetés reconditionnés
    achat = date(2027, 1, 18) + timedelta(days=4 * i)
    inv6.append({
        "ID": f"HXL-{N_INV0 + 1 + i:04d}", "Nom": f"LYO-PRT-{365 + i:03d}", "Type": "Ordinateur portable", "Marque": "Novatek",
        "Modèle": "Novabook 14 G4", "N° de série": f"NO{71200345 + 977 * i}", "Site": "Lyon",
        "Service": ["Commercial", "Service client", "Exploitation logistique", "RH", "Comptabilité"][i % 5],
        "Affectation": f"U-{i * 13 % 450 + 1:04d}", "Date d'achat": achat.strftime("%d/%m/%Y"), "État à l'achat": "Reconditionné",
        "RAM (Go)": "16", "Stockage": "SSD", "Santé batterie (%)": "92", "Veille conforme": "Oui", "Statut": "En service",
    })
P1b = analyser_parc(inv6, REF6)
ecrire_csv(PREUVE / "inventaire-postes-2027-06.csv", COLS_INV, [[e[c] for c in COLS_INV] for e in inv6])

# ================================================================ P2 — salle serveur
# Page 6 et page 72 du support : 60 serveurs physiques à 300 W en moyenne, CPU moyen 12 %, PUE 2,0.
CFG_H, CFG_D = "2 × 16 cœurs, 256 Go, 4 SSD 1 To", "2 × 8 cœurs, 64 Go, 2 SSD 480 Go, 2 HDD"
SERVEURS = [(f"HV-{i + 1:02d}", "Hôte de virtualisation (14 VM)", "Hôte", 2021, CFG_H, 450, c, 0) for i, c in enumerate((35, 33, 30, 28))]
FAMILLES = [  # préfixe, rôle, nombre, W, CPU %
    ("WMS", "Gestion d'entrepôt (WMS)", 6, 360, 18), ("TMS", "Gestion du transport (TMS)", 4, 340, 16),
    ("SQL", "Base de données", 6, 380, 22), ("APP", "Serveur d'applications métier", 6, 320, 14),
    ("EDI", "Échanges de données clients (EDI)", 3, 300, 12), ("FIC", "Serveur de fichiers", 4, 290, 6),
    ("AD", "Annuaire", 3, 240, 5), ("MSG", "Messagerie", 2, 280, 9), ("BKP", "Sauvegarde", 3, 330, 12),
    ("WEB", "Intranet et portail interne", 3, 260, 7), ("IMP", "Serveur d'impression", 2, 220, 2),
    ("SUP", "Supervision", 2, 250, 8), ("BI", "Décisionnel", 2, 350, 15), ("CTX", "Bureau à distance", 2, 340, 13),
]
UTILES = [[f"SRV-{p}-{k:02d}", r, "Dédié", 2015 + (i + k) % 6, CFG_D, w + (-20, 0, 10, -10, 20, 0)[(i + k) % 6], c, 0]
          for i, (p, r, nb, w, c) in enumerate(FAMILLES) for k in range(1, nb + 1)]
W_UTILES, CPU_UTILES = 14_680, 582            # pour que les 60 serveurs fassent 18 000 W et 12,0 % de CPU en moyenne
k = 0
while sum(s[5] for s in UTILES) != W_UTILES:
    UTILES[k % len(UTILES)][5] += 10 if sum(s[5] for s in UTILES) < W_UTILES else -10
    k += 1
k = 0
while sum(s[6] for s in UTILES) != CPU_UTILES:
    if UTILES[k % len(UTILES)][6] >= 7:
        UTILES[k % len(UTILES)][6] += 1 if sum(s[6] for s in UTILES) < CPU_UTILES else -1
    k += 1
ZOMBIES = [
    ("SRV-TEST-02", "Ancien serveur de test", 2015, 170, 1, 19), ("SRV-GED-OLD", "Ancienne GED (remplacée en 2024)", 2014, 190, 2, 26),
    ("SRV-FTP-01", "Ancien serveur FTP", 2015, 150, 1, 14), ("SRV-REC-01", "Ancienne recette WMS", 2016, 180, 2, 16),
    ("SRV-CRM-OLD", "Ancien CRM (remplacé en 2023)", 2014, 200, 1, 31), ("SRV-POC-02", "Maquette de projet abandonné", 2017, 210, 2, 13),
    ("SRV-ARC-01", "Ancienne archive comptable", 2013, 190, 1, 22), ("SRV-MIG-01", "Serveur de migration (2024)", 2016, 230, 2, 18),
]
SERVEURS += [tuple(s) for s in UTILES] + [(n, r, "Dédié", a, CFG_D, w, c, m) for n, r, a, w, c, m in ZOMBIES]
assert len(SERVEURS) == 60 and sum(s[5] for s in SERVEURS) == 18_000 and sum(s[6] for s in SERVEURS) == 720
AUTRES_IT = []                                # page 6 : le périmètre est celui des 60 serveurs
ENT_SRV = ["Nom", "Rôle", "Catégorie", "Année de mise en service", "Configuration", "Puissance moyenne (W)",
           "CPU moyen (%)", "Mois depuis la dernière connexion applicative"]


def ecrire_serveurs(chemin, serveurs, autres):
    ecrire_csv(chemin, ENT_SRV, [list(s) for s in serveurs] + [[n, r, "Autre équipement", "", "", w, "", ""] for n, r, w in autres])


ecrire_serveurs(CLIENT / "04-serveurs-salle-lyon.csv", SERVEURS, AUTRES_IT)
zombie = lambda s: s[2] == "Dédié" and s[6] < 3 and s[7] >= 12
P2 = dict(
    hotes=sum(s[2] == "Hôte" for s in SERVEURS), dedies=sum(s[2] == "Dédié" for s in SERVEURS),
    zombies=sum(zombie(s) for s in SERVEURS),
    w_hotes=sum(s[5] for s in SERVEURS if s[2] == "Hôte"),
    w_dedies_utiles=sum(s[5] for s in SERVEURS if s[2] == "Dédié" and not zombie(s)),
    w_zombies=sum(s[5] for s in SERVEURS if zombie(s)),
    w_autres=sum(a[2] for a in AUTRES_IT),
)
P2["w_it"] = P2["w_hotes"] + P2["w_dedies_utiles"] + P2["w_zombies"] + P2["w_autres"]
P2["dedies_utiles"] = P2["dedies"] - P2["zombies"]


def releve(chemin, debut, kw_it, pue, bruit):
    """Relevé de 7 jours : kWh IT (PDU des baies) et kWh du compteur de la salle."""
    it = [kw_it * 24 * (1 + b) for b in bruit]
    it = [round(v * kw_it * 168 / sum(it), 1) for v in it]
    it[-1] = round(kw_it * 168 - sum(it[:-1]), 1)
    tot = [round(v * pue * (1 + b / 2), 1) for v, b in zip(it, reversed(bruit))]
    tot[-1] = round(kw_it * 168 * pue - sum(tot[:-1]), 1)
    ecrire_csv(chemin, ["Date", "Énergie des équipements informatiques (kWh)", "Énergie totale de la salle (kWh)"],
               [[(debut + timedelta(days=i)).strftime("%d/%m/%Y"), str(a).replace(".", ","), str(b).replace(".", ",")]
                for i, (a, b) in enumerate(zip(it, tot))])
    return round(sum(it), 1), round(sum(tot), 1)


BRUIT = [0.012, -0.008, 0.004, 0.015, -0.011, -0.02, 0.008]
P2["kwh_it_7j"], P2["kwh_tot_7j"] = releve(CLIENT / "05-releve-electrique-salle.csv", date(2026, 11, 23), P2["w_it"] / 1000, 2.0, BRUIT)
P2["pue"] = P2["kwh_tot_7j"] / P2["kwh_it_7j"]
P2["kw_it"] = P2["kwh_it_7j"] / 168
P2["kwh_an"] = P2["kwh_tot_7j"] / 7 * 365
# cible du support, page 72 : 6 hôtes à 600 W, PUE 1,6
CIBLE2 = dict(hotes=6, w_hote=600, pue=1.6)
P2["kw_it_cible"] = (CIBLE2["hotes"] * CIBLE2["w_hote"] + P2["w_autres"]) / 1000
P2["kwh_conso"] = (P2["kw_it"] - P2["kw_it_cible"]) * P2["pue"] * 8760         # gain de la consolidation, à PUE constant
P2["kwh_pue"] = P2["kw_it_cible"] * (P2["pue"] - CIBLE2["pue"]) * 8760          # gain du PUE sur la nouvelle puissance
P2["kwh_an_cible"] = P2["kw_it_cible"] * CIBLE2["pue"] * 8760
# six mois après (feuille de route page 96) : zombies retirés, pilote de 10 serveurs migrés, HV-05 ajouté, PUE mesuré 1,85
PILOTE = {s[0] for s in UTILES if s[0].split("-")[1] in ("FIC", "AD", "WEB")}
assert len(PILOTE) == 10
SERVEURS6 = [(n, r, c, a, cfg, 520, cpu + 9, m) for n, r, c, a, cfg, w, cpu, m in SERVEURS if c == "Hôte"]
SERVEURS6.append(("HV-05", "Hôte de virtualisation (10 VM)", "Hôte", 2027, CFG_H, 520, 38, 0))
SERVEURS6 += [tuple(s) for s in UTILES if s[0] not in PILOTE]
ecrire_serveurs(PREUVE / "serveurs-salle-lyon-2027-05.csv", SERVEURS6, AUTRES_IT)
P2b = dict(serveurs=len(SERVEURS6), w_it=sum(s[5] for s in SERVEURS6) + P2["w_autres"])
P2b["kwh_it_7j"], P2b["kwh_tot_7j"] = releve(PREUVE / "releve-electrique-salle-2027-05.csv", date(2027, 5, 24),
                                             P2b["w_it"] / 1000, 1.85, BRUIT[::-1])
P2b["pue"] = P2b["kwh_tot_7j"] / P2b["kwh_it_7j"]
P2b["kw_it"] = P2b["kwh_it_7j"] / 168
P2b["kwh_an"] = P2b["kwh_tot_7j"] / 7 * 365

# ================================================================ P3 — cloud
ENT_CLOUD = ["Ressource", "Service", "Type", "Environnement", "Région", "Heures facturées", "CPU moyen (%)",
             "Coût mensuel (€)", "Émissions mensuelles (kgCO2e)", "Propriétaire (tag)", "Remarque"]
PAR, FRA = "eu-west-3 (Paris)", "eu-central-1 (Francfort)"
CLOUD = [  # ressource, service, type, env, région, heures, cpu, €, kgCO2e, tag, remarque, famille
    ("web-prod-01", "EC2", "m5.xlarge", "prod", PAR, 720, 38, 152, 6, "equipe-web", "", "prod"),
    ("web-prod-02", "EC2", "m5.xlarge", "prod", PAR, 720, 35, 152, 6, "equipe-web", "", "prod"),
    ("api-prod-01", "EC2", "m5.2xlarge", "prod", PAR, 720, 9, 304, 9, "equipe-web", "", "surdim"),
    ("batch-prod-01", "EC2", "c5.2xlarge", "prod", PAR, 720, 6, 270, 8, "equipe-data", "Traitement nocturne de 2 h", "surdim"),
    ("db-prod", "RDS", "db.m5.xlarge", "prod", PAR, 720, 31, 290, 9, "equipe-web", "", "prod"),
    ("web-rec-01", "EC2", "m5.xlarge", "recette", FRA, 720, 4, 166, 19, "equipe-web", "", "horsprod"),
    ("api-rec-01", "EC2", "m5.xlarge", "recette", FRA, 720, 3, 166, 19, "equipe-web", "", "horsprod"),
    ("db-rec", "RDS", "db.m5.large", "recette", FRA, 720, 5, 150, 12, "equipe-web", "", "horsprod"),
    ("dev-01", "EC2", "t3.large", "dev", FRA, 720, 7, 65, 7, "equipe-web", "", "horsprod"),
    ("dev-02", "EC2", "t3.large", "dev", FRA, 720, 5, 65, 7, "equipe-web", "", "horsprod"),
    ("dev-03", "EC2", "t3.large", "dev", FRA, 720, 3, 65, 7, "equipe-data", "", "horsprod"),
    ("dev-04", "EC2", "t3.large", "dev", FRA, 720, 4, 65, 7, "equipe-data", "", "horsprod"),
    ("data-dev-01", "EC2", "r5.xlarge", "dev", FRA, 720, 2, 215, 24, "equipe-data", "", "horsprod"),
    ("db-dev", "RDS", "db.t3.medium", "dev", FRA, 720, 4, 60, 5, "equipe-web", "", "horsprod"),
    ("s3-donnees", "S3", "Standard, 6 To", "prod", PAR, 720, "", 138, 4, "equipe-data", "", "stockage"),
    ("s3-sauvegardes", "S3", "Standard, 9 To", "prod", PAR, 720, "", 207, 6, "equipe-infra", "Aucune règle de cycle de vie", "retention"),
    ("vol-0a1f", "EBS", "Volume 500 Go", "", FRA, 720, "", 46, 1, "", "Non attaché depuis 9 mois", "orphelin"),
    ("vol-0b7c", "EBS", "Volume 500 Go", "", FRA, 720, "", 46, 1, "", "Non attaché depuis 14 mois", "orphelin"),
    ("vol-0c3e", "EBS", "Volume 500 Go", "", FRA, 720, "", 46, 1, "", "Non attaché depuis 6 mois", "orphelin"),
    ("snapshots-2023-2024", "EBS", "Instantanés, 4 To", "", FRA, 720, "", 184, 3, "", "Plus de 2 ans", "orphelin"),
    ("eip-x3", "EC2", "3 adresses IP fixes", "", FRA, 720, "", 10, 0, "", "Non associées", "orphelin"),
    ("ancien-poc-ia", "EC2", "g4dn.xlarge", "", FRA, 720, 0, 410, 31, "", "Projet arrêté en mars 2026", "orphelin"),
]
ecrire_csv(CLIENT / "06-cloud-ressources-2026-11.csv", ENT_CLOUD, [list(l[:11]) for l in CLOUD])
fam = lambda f, k, lignes=None: sum(l[k] for l in (lignes or CLOUD) if l[11] == f)
P3 = dict(
    cout=sum(l[7] for l in CLOUD), kg=sum(l[8] for l in CLOUD), nb=len(CLOUD),
    cout_horsprod=fam("horsprod", 7), kg_horsprod=fam("horsprod", 8),
    cout_surdim=fam("surdim", 7), kg_surdim=fam("surdim", 8),
    cout_orph=fam("orphelin", 7), kg_orph=fam("orphelin", 8), nb_orph=sum(l[11] == "orphelin" for l in CLOUD),
    cout_ret=fam("retention", 7), kg_ret=fam("retention", 8),
    sans_tag=sum(l[9] == "" for l in CLOUD),
)
CIBLE3 = dict(h_avant=168, h_apres=60, reduc_surdim=0.5, reduc_ret=0.6)
P3["reduc_h"] = 1 - CIBLE3["h_apres"] / CIBLE3["h_avant"]
# six mois après : extinction planifiée (268 h mesurées), 1 redimensionnement sur 2, orphelins presque tous supprimés
CLOUD6 = []
for l in CLOUD:
    l = list(l)
    if l[11] == "horsprod":
        l[5], l[7], l[8] = 268, round(l[7] * 268 / 720), round(l[8] * 268 / 720, 1)
    if l[0] == "api-prod-01":
        l[2], l[6], l[7], l[8] = "m5.xlarge", 19, 152, 4.5
    if l[0] == "s3-sauvegardes":
        l[2], l[7], l[8], l[10] = "Standard, 4,1 To", 95, 3, "Purge au-delà de 12 mois active"
    if l[11] == "orphelin":
        if l[0] != "snapshots-2023-2024":
            continue
        l[2], l[7], l[8], l[10] = "Instantanés, 1 To", 46, 1, "Purge en cours"
    CLOUD6.append(l)
ecrire_csv(PREUVE / "cloud-ressources-2027-05.csv", ENT_CLOUD, [l[:11] for l in CLOUD6])
P3b = dict(cout=sum(l[7] for l in CLOUD6), kg=sum(l[8] for l in CLOUD6), heures_horsprod=268 / 720 * 168,
           cout_orph=fam("orphelin", 7, CLOUD6), nb=len(CLOUD6))

# ================================================================ P4 — site web (mesures de référence de la démo 1)
WEB = {  # page : pages vues par mois, puis (octets, requêtes, éléments HTML, score, note, gCO2e par visite) avant / après
    "Accueil": (100_000, (16_095_631, 42, 232, 66, "C", 1.68), (37_727, 13, 148, 89, "A", 1.22)),
    "Suivi d'expédition": (60_000, (6_256_764, 28, 20_102, 32, "E", 2.36), (6_564, 5, 286, 85, "A", 1.30)),
}
ecrire_csv(CLIENT / "07-site-web-audience.csv", ["Page", "Adresse", "Pages vues par mois"],
           [["Accueil", "/", 100000], ["Suivi d'expédition", "/suivi.html", 60000]])
P4 = dict(
    go_avant=sum(v * a[0] for v, a, _ in WEB.values()) * 12 / 1e9, go_apres=sum(v * b[0] for v, _, b in WEB.values()) * 12 / 1e9,
    kg_avant=sum(v * a[5] for v, a, _ in WEB.values()) * 12 / 1000, kg_apres=sum(v * b[5] for v, _, b in WEB.values()) * 12 / 1000,
)

# ================================================================ calcul attendu (contrôle indépendant du classeur)
CIBLE1 = dict(part_reco=0.30, capte_veille=0.90, imp=12, ecr=60)
# d'où viennent ces cibles (données déclarées par le client, annexe A du guide)
EXEMPTES = 49                      # équipements d'entrepôt qui ne peuvent pas être mis en veille (DSI)
IMP_GARDEES = 6                    # imprimantes individuelles conservées pour confidentialité (DSI)
DOUBLES_ECRANS, DOUBLES_UTILES = 100, 40
CONF_BASE = round(P1["non_conf"] / (1 - P1["conformite"]))
CONF_CIBLE = round(1 - EXEMPTES / CONF_BASE, 2)
assert CONF_CIBLE == 0.95 and round((P1["non_conf"] - EXEMPTES) / P1["non_conf"], 1) == CIBLE1["capte_veille"]
assert IMP_INDIVIDUELLES - IMP_GARDEES == CIBLE1["imp"] and DOUBLES_ECRANS - DOUBLES_UTILES == CIBLE1["ecr"]
RECO_NB = round(P1["part_reco"] * P1["nb"])
RECO6 = round((RECO_NB + 30) / P1["nb"], 3)   # cible à six mois : le premier lot de 30 portables reconditionnés


def scenario(i):
    """i = 0 : hypothèse basse ; i = 1 : hypothèse haute."""
    fe, pk = HYP["fe"][i], HYP["prix_kwh"][i]
    fab = {t: HYP["fab"][t][i] for t in TYPES}
    T = P1["types"]
    inv = lambda t: 1 / ACHATS[t][0] - 1 / ACHATS[t][1]
    s = {}
    # situation initiale
    s["b1"] = sum(T[t]["nb"] * fab[t] / ACHATS[t][0] for t in TYPES) + P1["kwh"] * fe
    fab_srv_avant = (P2["hotes"] * HYP["fab_hote"][i] + P2["dedies"] * HYP["fab_serveur"][i]) / 6
    fab_srv_apres = CIBLE2["hotes"] * HYP["fab_hote"][i] / 6
    s["b2"] = fab_srv_avant + P2["kwh_an"] * fe
    s["b3"] = P3["kg"] * 12
    s["b4"] = P4["kg_avant"]
    s["base"] = s["b1"] + s["b2"] + s["b3"] + s["b4"]
    # gains : (kWh/an, €/an, kgCO2e/an, équipements évités/an)
    prog = max(0, CIBLE1["part_reco"] - P1["part_reco"])
    achats_apres = {t: T[t]["nb"] / ACHATS[t][1] for t in TYPES}
    kwh_veille = P1["kwh_evitable"] * CIBLE1["capte_veille"]
    mut = [("Imprimante", CIBLE1["imp"]), ("Écran", CIBLE1["ecr"])]
    kwh_mut = sum(n * T[t]["kwh"] / T[t]["nb"] for t, n in mut)
    g = {
        "duree": (0, sum(T[t]["nb"] * ACHATS[t][2] * inv(t) for t in TYPES), sum(T[t]["nb"] * fab[t] * inv(t) for t in TYPES),
                  sum(T[t]["nb"] * inv(t) for t in TYPES)),
        "reco": (0, sum(achats_apres[t] * ACHATS[t][2] for t in TYPES) * prog * HYP["decote_reco"][i],
                 sum(achats_apres[t] * fab[t] for t in TYPES) * prog * HYP["reduc_reco"][i], 0),
        "veille": (kwh_veille, kwh_veille * pk, kwh_veille * fe, 0),
        "mutual": (kwh_mut, sum(n * ACHATS[t][2] / ACHATS[t][0] for t, n in mut) + kwh_mut * pk,
                   sum(n * fab[t] / ACHATS[t][0] for t, n in mut) + kwh_mut * fe, sum(n / ACHATS[t][0] for t, n in mut)),
        "conso": (P2["kwh_conso"], P2["kwh_conso"] * pk + (P2["hotes"] * 14000 + P2["dedies"] * 6000 - CIBLE2["hotes"] * 14000) / 6,
                  P2["kwh_conso"] * fe + fab_srv_avant - fab_srv_apres, (P2["hotes"] + P2["dedies"] - CIBLE2["hotes"]) / 6),
        "pue": (P2["kwh_pue"], P2["kwh_pue"] * pk, P2["kwh_pue"] * fe, 0),
        "extinction": (0, P3["cout_horsprod"] * P3["reduc_h"] * 12, P3["kg_horsprod"] * P3["reduc_h"] * 12, 0),
        "surdim": (0, P3["cout_surdim"] * CIBLE3["reduc_surdim"] * 12, P3["kg_surdim"] * CIBLE3["reduc_surdim"] * 12, 0),
        "orphelins": (0, P3["cout_orph"] * 12, P3["kg_orph"] * 12, 0),
        "retention": (0, P3["cout_ret"] * CIBLE3["reduc_ret"] * 12, P3["kg_ret"] * CIBLE3["reduc_ret"] * 12, 0),
        "region": (0, 0, P3["kg_horsprod"] * (1 - P3["reduc_h"]) * (1 - HYP["ratio_region"][i]) * 12, 0),
        "web": (0, (P4["go_avant"] - P4["go_apres"]) * HYP["prix_go"][i], P4["kg_avant"] - P4["kg_apres"], 0),
    }
    s["g"] = g
    s["gain"] = sum(v[2] for v in g.values())
    s["eur"] = sum(v[1] for v in g.values())
    s["kwh"] = sum(v[0] for v in g.values())
    s["evites"] = sum(v[3] for v in g.values())
    return s


S = [scenario(0), scenario(1)]

# ================================================================ classeur de mission
F = "Arial"
f_base, f_bold = Font(name=F, size=10), Font(name=F, size=10, bold=True)
f_title = Font(name=F, size=15, bold=True, color="0F5A4A")
f_h2 = Font(name=F, size=11, bold=True, color="0F5A4A")
f_head = Font(name=F, size=10, bold=True, color="FFFFFF")
f_in = Font(name=F, size=10, color="0000FF")
f_note = Font(name=F, size=9, italic=True, color="555555")
fill_head, fill_tot, fill_in = (PatternFill("solid", fgColor=c) for c in ("0F5A4A", "E3EFE9", "FFF9D6"))
thin = Side(style="thin", color="BBBBBB")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
centre = Alignment(horizontal="center", vertical="center", wrap_text=True)
wrap = Alignment(wrap_text=True, vertical="top")
N0, N1, N2, N3, PCT, EUR = "#,##0", "#,##0.0", "#,##0.00", "0.000", "0.0%", '#,##0 "€"'


def classeur(corrige):
    wb = Workbook()
    noms = {}  # nom logique -> référence absolue 'Feuille'!$C$4

    def put(ws, ref, v, font=f_base, fmt=None, fill=None, align=None, b=True):
        c = ws[ref]
        c.value, c.font = v, font
        if fmt:
            c.number_format = fmt
        if fill:
            c.fill = fill
        if align:
            c.alignment = align
        if b:
            c.border = border
        return c

    def entree(ws, ref, v, fmt=N0, nom=None, toujours=False):
        """Cellule à saisir (jaune). Vide dans la version apprenant, sauf si `toujours`."""
        put(ws, ref, v if (corrige or toujours) else None, f_in, fmt, fill_in)
        if nom:
            noms[nom] = f"'{ws.title}'!${re.sub(r'[0-9]', '', ref)}${re.sub(r'[A-Z]', '', ref)}"

    def calc(ws, ref, formule, fmt=N0, nom=None, gras=False, fill=None):
        put(ws, ref, formule, f_bold if gras else f_base, fmt, fill)
        if nom:
            noms[nom] = f"'{ws.title}'!${re.sub(r'[0-9]', '', ref)}${re.sub(r'[A-Z]', '', ref)}"

    def tete(ws, row, labels, col=1):
        for i, lab in enumerate(labels):
            put(ws, f"{get_column_letter(col + i)}{row}", lab, f_head, fill=fill_head, align=centre)
        ws.row_dimensions[row].height = 40

    def titre(ws, t, sous):
        put(ws, "A1", t, f_title, b=False)
        put(ws, "A2", sous, f_note, b=False)

    def h2(ws, row, t):
        put(ws, f"A{row}", t, f_h2, b=False)

    def larg(ws, ws_w):
        for i, w in enumerate(ws_w, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w

    n = lambda k: noms[k]
    inv = lambda k: f"IF(N({n(k)})=0,0,1/{n(k)})"   # inverse protégé contre les cellules vides

    # ---------------------------------------------------------------- 0-Contexte
    c0 = wb.active
    c0.title = "0-Contexte"
    titre(c0, "Mission HexaLog — classeur de travail" + (" (corrigé)" if corrige else ""),
          "Démarche des pages 35 à 43 du support : baseline, hypothèses, projection, traduction, preuve.")
    lignes = [
        ("Client", "HexaLog, entreprise de taille intermédiaire fictive du secteur logistique : 450 salariés, 3 sites (Lyon, Nantes, Lille), 520 postes de travail, 60 serveurs physiques. C'est le cas de la page 6 du support."),
        ("Périmètres", "P1 postes de travail · P2 salle serveur de Lyon · P3 cloud · P4 site web."),
        ("Mode d'emploi", "Suivre le guide pas-a-pas.html. Chaque étape a son onglet : c'est la trame où consigner ses résultats. Les remplir dans l'ordre, de 0 à 6."),
        ("Cellules jaunes", "À saisir : une mesure relevée dans un outil ou un fichier du dossier client, ou une hypothèse."),
        ("Cellules blanches", "Calculées par formule : ne pas les modifier."),
        ("Hypothèses basse et haute", "Chaque résultat carbone est donné en fourchette, comme le recommande la page 42."),
        ("Données", "Toutes les données sont inventées pour la formation."),
    ]
    for i, (a, b) in enumerate(lignes):
        put(c0, f"A{4 + i}", a, f_bold, align=wrap)
        put(c0, f"B{4 + i}", b, align=wrap)
    larg(c0, [26, 110])

    # ---------------------------------------------------------------- 2-Hypothèses (créé avant, référencé partout)
    hy = wb.create_sheet("2-Hypothèses")
    titre(hy, "Étape 2 — Hypothèses", "Expliciter chaque facteur et sa source. Basse = valeur la plus faible trouvée, haute = la plus élevée.")
    tete(hy, 4, ["Hypothèse", "Basse", "Haute", "Unité", "Source ou outil"])
    L = [
        ("fe", "Facteur d'émission de l'électricité", HYP["fe"], N3, "kgCO2e/kWh", "Basse : Base Carbone ADEME (data.ademe.fr), Electricité, 2022 - mix moyen, France continentale. Haute : Datavizta, localisation France."),
        ("prix_kwh", "Prix de l'électricité", HYP["prix_kwh"], N2, "€/kWh", "Contrat HexaLog 2026 (entretien avec la DAF)."),
        ("fab_Ordinateur portable", "Fabrication d'un ordinateur portable", HYP["fab"]["Ordinateur portable"], N1, "kgCO2e", "Basse : Datavizta, terminaux, laptop-pro. Haute : EcoDiag, PC portable."),
        ("fab_Ordinateur fixe", "Fabrication d'un ordinateur fixe", HYP["fab"]["Ordinateur fixe"], N1, "kgCO2e", "Basse : Datavizta, desktop-pro. Haute : EcoDiag, PC fixe (moy.)."),
        ("fab_Écran", "Fabrication d'un écran", HYP["fab"]["Écran"], N1, "kgCO2e", "Basse : Datavizta, monitor. Haute : EcoDiag, écran."),
        ("fab_Smartphone", "Fabrication d'un smartphone", HYP["fab"]["Smartphone"], N1, "kgCO2e", "Basse : EcoDiag. Haute : Datavizta, smartphone."),
        ("fab_Imprimante", "Fabrication d'une imprimante", HYP["fab"]["Imprimante"], N1, "kgCO2e", "EcoDiag, Imprimante, modèle « Laser à poser (<40kg) ». Seule source : BoaviztAPI et Impact CO2 ne couvrent pas les imprimantes."),
        ("fab_serveur", "Fabrication d'un serveur dédié", HYP["fab_serveur"], N1, "kgCO2e", "Datavizta, impact des serveurs (configuration du dossier client)."),
        ("fab_hote", "Fabrication d'un hôte de virtualisation", HYP["fab_hote"], N1, "kgCO2e", "Datavizta, impact des serveurs (configuration du dossier client)."),
        ("duree_serveur", "Durée de vie d'un serveur", (6, 6), N0, "ans", "Entretien avec le responsable infrastructure."),
        ("prix_serveur", "Prix d'un serveur dédié", (6000, 6000), N0, "€", "Entretien avec les achats."),
        ("prix_hote", "Prix d'un hôte de virtualisation", (14000, 14000), N0, "€", "Entretien avec les achats."),
        ("reduc_reco", "Réduction d'impact d'un équipement reconditionné", HYP["reduc_reco"], "0%", "du neuf", "ADEME 2022, citée page 35 du support : 50 à 90 % selon l'équipement."),
        ("decote_reco", "Décote de prix d'un équipement reconditionné", HYP["decote_reco"], "0%", "du neuf", "Devis du reconditionneur (entretien avec les achats)."),
        ("ratio_region", "Émissions d'usage à Paris rapportées à Francfort", HYP["ratio_region"], "0.0000", "ratio", "Datavizta, impact du cloud : m5.xlarge, France 9,3 kgCO2e contre Allemagne 40,0."),
        ("prix_go", "Prix du transfert de données sortant", HYP["prix_go"], N2, "€/Go", "Entretien DSI (annexe A) : tarif facturé par le fournisseur cloud."),
    ]
    for i, (cle, lab, (bas, haut), fmt, unite, src) in enumerate(L):
        r = 5 + i
        put(hy, f"A{r}", lab, f_bold)
        put(hy, f"B{r}", bas if corrige else None, f_in, fmt, fill_in)
        put(hy, f"C{r}", haut if corrige else None, f_in, fmt, fill_in)
        put(hy, f"D{r}", unite)
        put(hy, f"E{r}", src, f_note, align=wrap)
        noms[cle + "_b"], noms[cle + "_h"] = f"'2-Hypothèses'!$B${r}", f"'2-Hypothèses'!$C${r}"
    larg(hy, [48, 12, 12, 12, 95])
    hyp_ref = lambda cle, i: noms[cle + ("_b", "_h")[i]]

    # ---------------------------------------------------------------- 1-Baseline
    b = wb.create_sheet("1-Baseline", 1)
    titre(b, "Étape 1 — Baseline", "Mesurer la situation actuelle en grandeurs physiques : équipements, kWh, euros, durées. Pas encore de CO2.")
    h2(b, 4, "P1 — Postes de travail (interface « Diagnostic de parc » et entretien avec les achats)")
    tete(b, 5, ["Type d'équipement", "Nombre en service", "Âge moyen (ans)", "Électricité (kWh/an)",
                "Durée de renouvellement actuelle (ans)", "Prix neuf (€)", "Renouvelés par an"])
    for i, t in enumerate(TYPES):
        r = 6 + i
        x = P1["types"][t]
        put(b, f"A{r}", t, f_bold)
        entree(b, f"B{r}", x["nb"], N0, f"nb_{t}")
        entree(b, f"C{r}", round(x["age"] / x["nb"], 1), N1)
        entree(b, f"D{r}", round(x["kwh"]), N0, f"kwh_{t}")
        entree(b, f"E{r}", ACHATS[t][0], N0, f"dact_{t}")
        entree(b, f"F{r}", ACHATS[t][2], N0, f"prix_{t}")
        calc(b, f"G{r}", f"=B{r}*IF(N(E{r})=0,0,1/E{r})", N1)
    put(b, "A11", "Total", f_bold, fill=fill_tot)
    calc(b, "B11", "=SUM(B6:B10)", N0, "nb_postes", True, fill_tot)
    calc(b, "D11", "=SUM(D6:D10)", N0, "kwh_postes", True, fill_tot)
    calc(b, "G11", "=SUM(G6:G10)", N1, "renouv_avant", True, fill_tot)
    autres1 = [
        ("Électricité évitable par la mise en veille (kWh/an)", round(P1["kwh_evitable"]), N0, "kwh_evitable"),
        ("Équipements non conformes à la politique de veille", P1["non_conf"], N0, "non_conf"),
        ("Taux de conformité à la politique de veille", round(P1["conformite"], 3), PCT, "conformite"),
        ("Part de matériel reconditionné", round(P1["part_reco"], 3), PCT, "part_reco"),
        ("Âge moyen du parc en service (ans)", round(P1["age_moy"], 1), N1, "age_moy"),
        ("Équipements dormants (en stock ou à réformer)", P1["dormants"], N0, "dormants"),
        ("Machines prolongeables par une réparation simple", P1["reparables"], N0, "reparables"),
    ]
    for i, (lab, v, fmt, nom) in enumerate(autres1):
        put(b, f"A{12 + i}", lab, f_bold)
        entree(b, f"B{12 + i}", v, fmt, nom)

    h2(b, 20, "P2 — Salle serveur de Lyon (inventaire des serveurs et relevé électrique de 7 jours)")
    tete(b, 21, ["Mesure", "Valeur", "Unité", "Où la trouver"])
    L2 = [
        ("hotes", "Hôtes de virtualisation", P2["hotes"], N0, "serveurs", "04-serveurs-salle-lyon.csv, colonne Catégorie"),
        ("dedies", "Serveurs dédiés (y compris les serveurs sans activité)", P2["dedies"], N0, "serveurs", "04-serveurs-salle-lyon.csv, colonne Catégorie"),
        ("zombies", "dont serveurs « zombies »", P2["zombies"], N0, "serveurs", "CPU moyen < 3 % et aucune connexion depuis 12 mois ou plus"),
        ("w_zombies", "Puissance des serveurs zombies", P2["w_zombies"], N0, "W", "Somme de leur puissance moyenne"),
        ("kwh_it_7j", "Énergie des équipements informatiques sur 7 jours", P2["kwh_it_7j"], N1, "kWh", "05-releve-electrique-salle.csv, somme de la colonne 2"),
        ("kwh_tot_7j", "Énergie totale de la salle sur 7 jours", P2["kwh_tot_7j"], N1, "kWh", "05-releve-electrique-salle.csv, somme de la colonne 3"),
    ]
    for i, (nom, lab, v, fmt, u, ou) in enumerate(L2):
        r = 22 + i
        put(b, f"A{r}", lab, f_bold)
        entree(b, f"B{r}", v, fmt, nom)
        put(b, f"C{r}", u)
        put(b, f"D{r}", ou, f_note)
    C2 = [
        ("kw_it", "Puissance informatique moyenne", f"={n('kwh_it_7j')}/168", N2, "kW", "Énergie sur 7 jours ÷ 168 heures"),
        ("pue", "PUE", f"=IF(N({n('kwh_it_7j')})=0,0,{n('kwh_tot_7j')}/{n('kwh_it_7j')})", N2, "", "Énergie totale ÷ énergie informatique"),
        ("kwh_salle", "Électricité de la salle sur un an", f"={n('kwh_tot_7j')}/7*365", N0, "kWh/an", "Extrapolation du relevé de 7 jours"),
        ("eur_salle", "Coût de l'électricité de la salle", f"={n('kwh_tot_7j')}/7*365*{hyp_ref('prix_kwh', 0)}", EUR, "€/an", "kWh × prix du kWh (onglet 2)"),
    ]
    for i, (nom, lab, f, fmt, u, ou) in enumerate(C2):
        r = 28 + i
        put(b, f"A{r}", lab, f_bold)
        calc(b, f"B{r}", f, fmt, nom, True)
        put(b, f"C{r}", u)
        put(b, f"D{r}", ou, f_note)

    h2(b, 33, "P3 — Cloud (consolidation de la facture et du rapport carbone du fournisseur, novembre 2026)")
    tete(b, 34, ["Famille de ressources", "Coût mensuel (€)", "Émissions mensuelles (kgCO2e)", "Comment la repérer dans 06-cloud-ressources-2026-11.csv"])
    L3 = [
        ("tot", "Toutes les ressources", P3["cout"], P3["kg"], "Total des deux colonnes"),
        ("horsprod", "Recette et développement (EC2 et RDS)", P3["cout_horsprod"], P3["kg_horsprod"], "Environnement = recette ou dev"),
        ("surdim", "Production surdimensionnée", P3["cout_surdim"], P3["kg_surdim"], "Environnement = prod et CPU moyen < 10 %"),
        ("orph", "Ressources orphelines", P3["cout_orph"], P3["kg_orph"], "Propriétaire (tag) vide"),
        ("ret", "Sauvegardes sans règle de cycle de vie", P3["cout_ret"], P3["kg_ret"], "Ligne s3-sauvegardes"),
    ]
    for i, (nom, lab, c, k, ou) in enumerate(L3):
        r = 35 + i
        put(b, f"A{r}", lab, f_bold)
        entree(b, f"B{r}", c, N0, f"c3_{nom}")
        entree(b, f"C{r}", k, N0, f"k3_{nom}")
        put(b, f"D{r}", ou, f_note)
    put(b, "A40", "Heures de fonctionnement du hors-production par semaine", f_bold)
    entree(b, "B40", 168, N0, "h_avant")
    put(b, "D40", "720 heures facturées sur 30 jours = 24 h/24, 7 j/7", f_note)

    h2(b, 42, "P4 — Site web (rapport de mesure du site, méthode EcoIndex, et statistiques d'audience)")
    tete(b, 43, ["Page", "Pages vues par mois", "Poids (Ko)", "Requêtes", "Éléments DOM", "Score EcoIndex", "Note", "gCO2e par page vue"])
    for i, (page, (vues, a, _)) in enumerate(WEB.items()):
        r = 44 + i
        put(b, f"A{r}", page, f_bold)
        entree(b, f"B{r}", vues, N0, f"vues_{i}")
        entree(b, f"C{r}", round(a[0] / 1024), N0, f"ko_{i}")
        entree(b, f"D{r}", a[1], N0)
        entree(b, f"E{r}", a[2], N0)
        entree(b, f"F{r}", a[3], N0)
        entree(b, f"G{r}", a[4], "@")
        entree(b, f"H{r}", a[5], N2, f"g_{i}")
    larg(b, [58, 18, 18, 16, 22, 16, 14, 16])
    b.column_dimensions["D"].width = 60

    # ---------------------------------------------------------------- 3-Projection
    p = wb.create_sheet("3-Projection")
    titre(p, "Étape 3 — Projection", "Fixer la situation cible et calculer l'écart, toujours en grandeurs physiques.")
    h2(p, 4, "P1 — Postes de travail")
    tete(p, 5, ["Type d'équipement", "Durée actuelle (ans)", "Durée cible (ans)", "Renouvelés par an, avant", "Renouvelés par an, après", "Équipements évités par an"])
    for i, t in enumerate(TYPES):
        r = 6 + i
        put(p, f"A{r}", t, f_bold)
        calc(p, f"B{r}", f"={n('dact_' + t)}", N0)
        entree(p, f"C{r}", ACHATS[t][1], N0, f"dcible_{t}")
        calc(p, f"D{r}", f"={n('nb_' + t)}*{inv('dact_' + t)}", N1)
        calc(p, f"E{r}", f"={n('nb_' + t)}*{inv('dcible_' + t)}", N1, f"apres_{t}")
        calc(p, f"F{r}", f"=D{r}-E{r}", N1)
    put(p, "A11", "Total", f_bold, fill=fill_tot)
    for col, nom in (("D", None), ("E", "renouv_apres"), ("F", "evites_postes")):
        calc(p, f"{col}11", f"=SUM({col}6:{col}10)", N1, nom, True, fill_tot)
    L1 = [
        ("part_reco_cible", "Part de reconditionné visée dans les achats", CIBLE1["part_reco"], "0%"),
        ("capte_veille", "Part de l'électricité évitable captée par la politique de veille", CIBLE1["capte_veille"], "0%"),
        ("imp_retirees", "Imprimantes individuelles retirées (mutualisation)", CIBLE1["imp"], N0),
        ("ecr_retires", "Écrans secondaires retirés (mutualisation)", CIBLE1["ecr"], N0),
    ]
    for i, (nom, lab, v, fmt) in enumerate(L1):
        put(p, f"A{12 + i}", lab, f_bold)
        entree(p, f"C{12 + i}", v, fmt, nom)
    put(p, "A16", "Électricité des postes après action (kWh/an)", f_bold)
    calc(p, "C16", f"={n('kwh_postes')}-{n('kwh_evitable')}*{n('capte_veille')}-{n('imp_retirees')}*IF(N({n('nb_Imprimante')})=0,0,{n('kwh_Imprimante')}/{n('nb_Imprimante')})"
                   f"-{n('ecr_retires')}*IF(N({n('nb_Écran')})=0,0,{n('kwh_Écran')}/{n('nb_Écran')})", N0, "kwh_postes_cible", True)

    h2(p, 18, "P2 — Salle serveur")
    tete(p, 19, ["Paramètre de la cible", "Valeur", "Unité", "Justification"])
    L2 = [
        ("hotes_cible", "Hôtes de virtualisation après consolidation", CIBLE2["hotes"], N0, "serveurs", f"Les {P2['dedies_utiles']} serveurs dédiés utiles sont migrés en machines virtuelles ; {CIBLE2['hotes'] - P2['hotes']} hôtes ajoutés. Cible du support, page 72."),
        ("w_hote_cible", "Puissance moyenne d'un hôte après consolidation", CIBLE2["w_hote"], N0, "W", "Hôtes plus chargés : 450 W → 600 W. Cible du support, page 72."),
        ("w_autres", "Autres équipements informatiques conservés", P2["w_autres"], N0, "W", "0 : le fichier 04-serveurs-salle-lyon.csv ne contient que les 60 serveurs (stockage local, réseau hors de la salle)."),
        ("pue_cible", "PUE visé", CIBLE2["pue"], N2, "", "Confinement de l'allée froide et consigne relevée de 21 à 25 °C."),
    ]
    for i, (nom, lab, v, fmt, u, j) in enumerate(L2):
        r = 20 + i
        put(p, f"A{r}", lab, f_bold)
        entree(p, f"B{r}", v, fmt, nom)
        put(p, f"C{r}", u)
        put(p, f"D{r}", j, f_note)
    C2 = [
        ("kw_it_cible", "Puissance informatique cible", f"=({n('hotes_cible')}*{n('w_hote_cible')}+{n('w_autres')})/1000", N2, "kW"),
        ("kwh_conso", "Électricité économisée par la consolidation", f"=({n('kw_it')}-B24)*{n('pue')}*8760", N0, "kWh/an"),
        ("kwh_pue", "Électricité économisée par le PUE", f"=B24*({n('pue')}-{n('pue_cible')})*8760", N0, "kWh/an"),
        ("kwh_salle_cible", "Électricité de la salle après action", f"=B24*{n('pue_cible')}*8760", N0, "kWh/an"),
        ("srv_evites", "Serveurs physiques en moins", f"={n('hotes')}+{n('dedies')}-{n('hotes_cible')}", N0, "serveurs"),
    ]
    for i, (nom, lab, f, fmt, u) in enumerate(C2):
        r = 24 + i
        put(p, f"A{r}", lab, f_bold)
        calc(p, f"B{r}", f, fmt, nom, True)
        put(p, f"C{r}", u)
    put(p, "D25", "Formule de la page 44 : nombre × kW × 8 760 h × PUE.", f_note)

    h2(p, 30, "P3 — Cloud")
    tete(p, 31, ["Levier", "Paramètre", "Valeur", "Réduction obtenue"])
    put(p, "A32", "Extinction du hors-production", f_bold)
    put(p, "B32", "Heures par semaine après action")
    entree(p, "C32", CIBLE3["h_apres"], N0, "h_apres")
    calc(p, "D32", f"=IF(N({n('h_avant')})=0,0,1-C32/{n('h_avant')})", PCT, "reduc_h", True)
    put(p, "A33", "Redimensionnement de la production", f_bold)
    put(p, "B33", "Réduction de taille (une taille en dessous)")
    entree(p, "C33", CIBLE3["reduc_surdim"], "0%", "reduc_surdim")
    calc(p, "D33", "=C33", PCT)
    put(p, "A34", "Suppression des ressources orphelines", f_bold)
    put(p, "B34", "Part supprimée")
    entree(p, "C34", 1, "0%", "reduc_orph")
    calc(p, "D34", "=C34", PCT)
    put(p, "A35", "Cycle de vie des sauvegardes", f_bold)
    put(p, "B35", "Réduction du coût par la purge au-delà de 12 mois")
    entree(p, "C35", CIBLE3["reduc_ret"], "0%", "reduc_ret")
    calc(p, "D35", "=C35", PCT)
    put(p, "A36", "Coût mensuel après action (€)", f_bold, fill=fill_tot)
    calc(p, "C36", f"={n('c3_tot')}-{n('c3_horsprod')}*D32-{n('c3_surdim')}*D33-{n('c3_orph')}*D34-{n('c3_ret')}*D35", N0, "c3_cible", True, fill_tot)

    h2(p, 38, "P4 — Site web (valeurs mesurées sur la maquette écoconçue)")
    tete(p, 39, ["Page", "Poids cible (Ko)", "Requêtes", "Éléments DOM", "Score EcoIndex", "Note", "gCO2e par page vue"])
    for i, (page, (_, _, c)) in enumerate(WEB.items()):
        r = 40 + i
        put(p, f"A{r}", page, f_bold)
        entree(p, f"B{r}", round(c[0] / 1024, 1), N1, f"ko_cible_{i}")
        entree(p, f"C{r}", c[1], N0)
        entree(p, f"D{r}", c[2], N0)
        entree(p, f"E{r}", c[3], N0)
        entree(p, f"F{r}", c[4], "@")
        entree(p, f"G{r}", c[5], N2, f"g_cible_{i}")
    put(p, "A42", "Données transférées évitées (Go/an)", f_bold)
    calc(p, "B42", f"=({n('vues_0')}*({n('ko_0')}-{n('ko_cible_0')})+{n('vues_1')}*({n('ko_1')}-{n('ko_cible_1')}))*12*1024/1000000000", N0, "go_evites", True)
    larg(p, [58, 26, 18, 26, 26, 24, 16])
    p.column_dimensions["D"].width = 70

    # ---------------------------------------------------------------- 4-Traduction
    t4 = wb.create_sheet("4-Traduction")
    titre(t4, "Étape 4 — Traduction", "kWh → € → tCO2e → équipements évités. Une ligne par solution, comme le tableau de la page 41.")
    tete(t4, 4, ["Périmètre", "Solution", "Électricité économisée (kWh/an)", "Économie (€/an)",
                 "Carbone évité, hypothèse basse (kgCO2e/an)", "Carbone évité, hypothèse haute (kgCO2e/an)",
                 "Équipements évités par an", "Interlocuteur le plus sensible"])
    somme = lambda f: "+".join(f(t) for t in TYPES)
    achats_fab = lambda i: somme(lambda t: f"{n('apres_' + t)}*{hyp_ref('fab_' + t, i)}")
    achats_prix = somme(lambda t: f"{n('apres_' + t)}*{n('prix_' + t)}")
    prog = f"MAX(0,{n('part_reco_cible')}-{n('part_reco')})"
    kwh_veille = f"{n('kwh_evitable')}*{n('capte_veille')}"
    moy = lambda t: f"IF(N({n('nb_' + t)})=0,0,{n('kwh_' + t)}/{n('nb_' + t)})"
    kwh_mut = f"({n('imp_retirees')}*{moy('Imprimante')}+{n('ecr_retires')}*{moy('Écran')})"
    fab_mut = lambda i: f"({n('imp_retirees')}*{hyp_ref('fab_Imprimante', i)}*{inv('dact_Imprimante')}+{n('ecr_retires')}*{hyp_ref('fab_Écran', i)}*{inv('dact_Écran')})"
    prix_mut = f"({n('imp_retirees')}*{n('prix_Imprimante')}*{inv('dact_Imprimante')}+{n('ecr_retires')}*{n('prix_Écran')}*{inv('dact_Écran')})"
    dsrv = lambda i: f"IF(N({hyp_ref('duree_serveur', i)})=0,0,1/{hyp_ref('duree_serveur', i)})"
    fab_srv = lambda i: f"(({n('hotes')}-{n('hotes_cible')})*{hyp_ref('fab_hote', i)}+{n('dedies')}*{hyp_ref('fab_serveur', i)})*{dsrv(i)}"
    prix_srv = f"(({n('hotes')}-{n('hotes_cible')})*{hyp_ref('prix_hote', 0)}+{n('dedies')}*{hyp_ref('prix_serveur', 0)})*{dsrv(0)}"
    pk = hyp_ref("prix_kwh", 0)
    fe = lambda i: hyp_ref("fe", i)
    web_kg = f"({n('vues_0')}*({n('g_0')}-{n('g_cible_0')})+{n('vues_1')}*({n('g_1')}-{n('g_cible_1')}))*12/1000"
    LIGNES = [  # clé, périmètre, solution, kWh, €, CO2(i), équipements, interlocuteur
        ("duree", "P1 Postes", "Allongement de la durée de vie des postes", "0",
         somme(lambda t: f"{n('nb_' + t)}*{n('prix_' + t)}*({inv('dact_' + t)}-{inv('dcible_' + t)})"),
         lambda i: somme(lambda t: f"{n('nb_' + t)}*{hyp_ref('fab_' + t, i)}*({inv('dact_' + t)}-{inv('dcible_' + t)})"),
         n("evites_postes"), "DAF, achats"),
        ("reco", "P1 Postes", "Matériel reconditionné", "0", f"({achats_prix})*{prog}*{hyp_ref('decote_reco', 0)}",
         lambda i: f"({achats_fab(i)})*{prog}*{hyp_ref('reduc_reco', i)}", "0", "Achats, RSE"),
        ("veille", "P1 Postes", "Veille et extinction automatiques (GPO / MDM)", kwh_veille, f"{kwh_veille}*{pk}",
         lambda i: f"{kwh_veille}*{fe(i)}", "0", "DSI"),
        ("mutual", "P1 Postes", "Mutualisation des imprimantes et des écrans", kwh_mut, f"{prix_mut}+{kwh_mut}*{pk}",
         lambda i: f"{fab_mut(i)}+{kwh_mut}*{fe(i)}",
         f"{n('imp_retirees')}*{inv('dact_Imprimante')}+{n('ecr_retires')}*{inv('dact_Écran')}", "DSI, services généraux"),
        ("conso", "P2 Salle", "Virtualisation et consolidation", n("kwh_conso"), f"{n('kwh_conso')}*{pk}+{prix_srv}",
         lambda i: f"{n('kwh_conso')}*{fe(i)}+{fab_srv(i)}", f"{n('srv_evites')}*{dsrv(0)}", "DSI, DAF"),
        ("pue", "P2 Salle", "Optimisation de la salle (PUE)", n("kwh_pue"), f"{n('kwh_pue')}*{pk}",
         lambda i: f"{n('kwh_pue')}*{fe(i)}", "0", "Services généraux, DAF"),
        ("extinction", "P3 Cloud", "Extinction du hors-production", "0", f"{n('c3_horsprod')}*{n('reduc_h')}*12",
         lambda i: f"{n('k3_horsprod')}*{n('reduc_h')}*12", "0", "DSI, DAF"),
        ("surdim", "P3 Cloud", "Redimensionnement (right-sizing)", "0", f"{n('c3_surdim')}*{n('reduc_surdim')}*12",
         lambda i: f"{n('k3_surdim')}*{n('reduc_surdim')}*12", "0", "DSI, DAF"),
        ("orphelins", "P3 Cloud", "Suppression des ressources orphelines", "0", f"{n('c3_orph')}*{n('reduc_orph')}*12",
         lambda i: f"{n('k3_orph')}*{n('reduc_orph')}*12", "0", "DAF"),
        ("retention", "P3 Cloud", "Politique de rétention des données", "0", f"{n('c3_ret')}*{n('reduc_ret')}*12",
         lambda i: f"{n('k3_ret')}*{n('reduc_ret')}*12", "0", "DSI, juridique"),
        ("region", "P3 Cloud", "Hors-production déplacé vers une région bas carbone", "0", "0",
         lambda i: f"{n('k3_horsprod')}*(1-{n('reduc_h')})*(1-{hyp_ref('ratio_region', i)})*12", "0", "RSE"),
        ("web", "P4 Site web", "Écoconception du site", "0", f"{n('go_evites')}*{hyp_ref('prix_go', 0)}",
         lambda i: web_kg, "0", "Marketing, DSI"),
    ]
    for i, (cle, per, sol, kwh, eur, co2, eq, qui) in enumerate(LIGNES):
        r = 5 + i
        put(t4, f"A{r}", per, f_bold)
        put(t4, f"B{r}", sol)
        calc(t4, f"C{r}", f"={kwh}", N0)
        calc(t4, f"D{r}", f"={eur}", N0)
        calc(t4, f"E{r}", f"={co2(0)}", N0)
        calc(t4, f"F{r}", f"={co2(1)}", N0)
        calc(t4, f"G{r}", f"={eq}", N1)
        put(t4, f"H{r}", qui)
        noms["ligne_" + cle] = r
    rt = 5 + len(LIGNES)
    put(t4, f"A{rt}", "Total", f_bold, fill=fill_tot)
    put(t4, f"B{rt}", "", fill=fill_tot)
    for col, nom, fmt in (("C", "tot_kwh", N0), ("D", "tot_eur", N0), ("E", "tot_co2_b", N0), ("F", "tot_co2_h", N0), ("G", "tot_eq", N1)):
        calc(t4, f"{col}{rt}", f"=SUM({col}5:{col}{rt - 1})", fmt, nom, True, fill_tot)

    r0 = rt + 3
    h2(t4, r0 - 1, "Empreinte carbone de la situation initiale (kgCO2e/an)")
    tete(t4, r0, ["Périmètre", "Calcul", "", "", "Hypothèse basse", "Hypothèse haute"])
    base = [
        ("P1 Postes", "Σ nombre × fabrication ÷ durée actuelle + kWh × facteur électricité",
         lambda i: somme(lambda t: f"{n('nb_' + t)}*{hyp_ref('fab_' + t, i)}*{inv('dact_' + t)}") + f"+{n('kwh_postes')}*{fe(i)}"),
        ("P2 Salle", "Fabrication des serveurs ÷ durée de vie + kWh de la salle × facteur électricité",
         lambda i: f"({n('hotes')}*{hyp_ref('fab_hote', i)}+{n('dedies')}*{hyp_ref('fab_serveur', i)})*{dsrv(i)}+{n('kwh_salle')}*{fe(i)}"),
        ("P3 Cloud", "Émissions mensuelles du rapport du fournisseur × 12", lambda i: f"{n('k3_tot')}*12"),
        ("P4 Site web", "Pages vues × gCO2e par page vue (modèle EcoIndex) × 12", lambda i: f"({n('vues_0')}*{n('g_0')}+{n('vues_1')}*{n('g_1')})*12/1000"),
    ]
    for i, (per, txt, f) in enumerate(base):
        r = r0 + 1 + i
        put(t4, f"A{r}", per, f_bold)
        put(t4, f"B{r}", txt, f_note)
        calc(t4, f"E{r}", f"={f(0)}", N0)
        calc(t4, f"F{r}", f"={f(1)}", N0)
    rb = r0 + 5
    put(t4, f"A{rb}", "Total situation initiale", f_bold, fill=fill_tot)
    calc(t4, f"E{rb}", f"=SUM(E{r0 + 1}:E{rb - 1})", N0, "base_b", True, fill_tot)
    calc(t4, f"F{rb}", f"=SUM(F{r0 + 1}:F{rb - 1})", N0, "base_h", True, fill_tot)
    put(t4, f"A{rb + 1}", "Réduction visée", f_bold, fill=fill_tot)
    calc(t4, f"E{rb + 1}", f"=IF(N(E{rb})=0,0,{n('tot_co2_b')}/E{rb})", PCT, "reduc_b", True, fill_tot)
    calc(t4, f"F{rb + 1}", f"=IF(N(F{rb})=0,0,{n('tot_co2_h')}/F{rb})", PCT, "reduc_h_co2", True, fill_tot)
    put(t4, f"A{rb + 3}", "Le carbone du cloud et du site web vient d'un seul outil (rapport du fournisseur, EcoIndex) : "
        "basse et haute sont identiques. Les lignes s'additionnent, sauf deux recouvrements mineurs : extinction et région ; durée de vie et mutualisation (les écrans et imprimantes retirés sont aussi comptés dans l'allongement).", f_note, b=False)
    larg(t4, [16, 52, 18, 16, 20, 20, 16, 30])
    ch = BarChart()
    ch.type, ch.title = "bar", "Carbone évité par solution, hypothèse basse et haute (kgCO2e/an)"
    ch.add_data(Reference(t4, min_col=5, max_col=6, min_row=4, max_row=rt - 1), titles_from_data=True)
    ch.set_categories(Reference(t4, min_col=2, min_row=5, max_row=rt - 1))
    ch.series[0].graphicalProperties.solidFill = "0F5A4A"
    ch.series[1].graphicalProperties.solidFill = "C85F22"
    ch.legend.position = "b"
    ch.height, ch.width = 12, 24
    ch.roundedCorners = False
    ch.legend.overlay = ch.title.overlay = False
    ch.x_axis.delete = ch.y_axis.delete = False
    t4.add_chart(ch, f"A{rb + 5}")

    # ---------------------------------------------------------------- 5-Preuve
    v = wb.create_sheet("5-Preuve")
    titre(v, "Étape 5 — Preuve", "Six mois après : remesurer avec les mêmes outils, comparer à la baseline et à la cible.")
    tete(v, 4, ["Périmètre", "Indicateur", "Baseline", "Cible", "Mesuré à 6 mois", "Évolution mesurée", "Part de la cible atteinte", "Fichier ou outil de la mesure"])
    ko = lambda d: round(d / 1024, 1)
    acc0, acc1 = WEB["Accueil"][1], WEB["Accueil"][2]
    PV = [  # périmètre, indicateur, baseline, cible, mesuré, format, source
        ("P1 Postes", "Électricité des postes (kWh/an)", f"={n('kwh_postes')}", f"={n('kwh_postes_cible')}", round(P1b["kwh"]), N0, "Interface « Diagnostic de parc », inventaire-postes-2027-06.csv"),
        ("P1 Postes", "Conformité à la politique de veille", f"={n('conformite')}", CONF_CIBLE, round(P1b["conformite"], 3), PCT, "Interface « Diagnostic de parc », bloc 4"),
        ("P1 Postes", "Part de matériel reconditionné", f"={n('part_reco')}", RECO6, round(P1b["part_reco"], 3), PCT, "Interface « Diagnostic de parc », bloc 4"),
        ("P1 Postes", "Âge moyen du parc (ans)", f"={n('age_moy')}", 2.4, round(P1b["age_moy"], 1), N1, "Interface « Diagnostic de parc », bloc 4"),
        ("P1 Postes", "Équipements dormants", f"={n('dormants')}", 0, P1b["dormants"], N0, "Interface « Diagnostic de parc », Constats clés"),
        ("P1 Postes", "Machines restant à réparer", f"={n('reparables')}", 0, P1b["reparables"], N0, "Interface « Diagnostic de parc », Constats clés"),
        ("P2 Salle", "Serveurs physiques", f"={n('hotes')}+{n('dedies')}", f"={n('hotes_cible')}", P2b["serveurs"], N0, "serveurs-salle-lyon-2027-05.csv"),
        ("P2 Salle", "Puissance informatique (kW)", f"={n('kw_it')}", f"={n('kw_it_cible')}", P2b["kw_it"], N2, "releve-electrique-salle-2027-05.csv"),
        ("P2 Salle", "PUE", f"={n('pue')}", f"={n('pue_cible')}", P2b["pue"], N2, "releve-electrique-salle-2027-05.csv"),
        ("P2 Salle", "Électricité de la salle (kWh/an)", f"={n('kwh_salle')}", f"={n('kwh_salle_cible')}", round(P2b["kwh_an"]), N0, "Relevé de 7 jours ÷ 7 × 365"),
        ("P3 Cloud", "Coût mensuel (€)", f"={n('c3_tot')}", f"={n('c3_cible')}", P3b["cout"], N0, "cloud-ressources-2027-05.csv"),
        ("P3 Cloud", "Heures de hors-production par semaine", f"={n('h_avant')}", f"={n('h_apres')}", round(P3b["heures_horsprod"], 1), N1, "Heures facturées ÷ 720 × 168"),
        ("P3 Cloud", "Coût des ressources orphelines (€/mois)", f"={n('c3_orph')}", 0, P3b["cout_orph"], N0, "cloud-ressources-2027-05.csv"),
        ("P3 Cloud", "Émissions mensuelles (kgCO2e)", f"={n('k3_tot')}", "", round(P3b["kg"], 1), N1, "cloud-ressources-2027-05.csv"),
        ("P4 Site web", "Poids de la page d'accueil (Ko)", f"={n('ko_0')}", f"={n('ko_cible_0')}", ko(acc1[0]), N1, "Rapport de mesure du site, colonne Écoconçue"),
        ("P4 Site web", "Requêtes de la page d'accueil", "='1-Baseline'!$D$44", "='3-Projection'!$C$40", acc1[1], N0, "Rapport de mesure du site, colonne Écoconçue"),
        ("P4 Site web", "Score EcoIndex de la page d'accueil", "='1-Baseline'!$F$44", "='3-Projection'!$E$40", acc1[3], N0, "Rapport de mesure du site, colonne Écoconçue"),
    ]
    for i, (per, ind, base_v, cible, mes, fmt, src) in enumerate(PV):
        r = 5 + i
        put(v, f"A{r}", per, f_bold)
        put(v, f"B{r}", ind)
        if isinstance(base_v, str):
            calc(v, f"C{r}", base_v, fmt)
        else:
            entree(v, f"C{r}", base_v, fmt)
        if isinstance(cible, str) and cible.startswith("="):
            calc(v, f"D{r}", cible, fmt)
        elif cible == "":
            put(v, f"D{r}", "—", align=centre)
        else:
            entree(v, f"D{r}", cible, fmt, toujours=True)
        entree(v, f"E{r}", mes, fmt)
        calc(v, f"F{r}", f'=IF(OR(E{r}="",N(C{r})=0),"",E{r}/C{r}-1)', "+0.0%;-0.0%;0.0%")
        calc(v, f"G{r}", f'=IF(OR(E{r}="",NOT(ISNUMBER(D{r})),N(D{r})=N(C{r})),"",(E{r}-C{r})/(D{r}-C{r}))', "0%")
        put(v, f"H{r}", src, f_note)
    put(v, f"A{6 + len(PV)}", "Part de la cible atteinte = (mesuré − baseline) ÷ (cible − baseline). 100 % : cible atteinte ; au-delà : dépassée.", f_note, b=False)
    larg(v, [14, 44, 14, 14, 16, 16, 16, 48])

    # ---------------------------------------------------------------- Synthèse
    sy = wb.create_sheet("Synthèse")
    titre(sy, "Synthèse pour la restitution", "Les mêmes résultats, dans la langue de chaque interlocuteur (page 42).")
    tete(sy, 4, ["Interlocuteur", "Message chiffré", "Valeur", "Unité"])
    SY = [
        ("DAF", "Économies annuelles, toutes solutions", f"={n('tot_eur')}", EUR, "€/an"),
        ("DAF", "dont électricité économisée", f"={n('tot_kwh')}*{pk}", EUR, "€/an"),
        ("RSE", "Carbone évité, hypothèse basse", f"={n('tot_co2_b')}/1000", N1, "tCO2e/an"),
        ("RSE", "Carbone évité, hypothèse haute", f"={n('tot_co2_h')}/1000", N1, "tCO2e/an"),
        ("RSE", "Réduction de l'empreinte, hypothèse basse", f"={n('reduc_b')}", PCT, ""),
        ("RSE", "Réduction de l'empreinte, hypothèse haute", f"={n('reduc_h_co2')}", PCT, ""),
        ("DSI", "Électricité économisée", f"={n('tot_kwh')}", N0, "kWh/an"),
        ("DSI", "Équipements non renouvelés chaque année", f"={n('tot_eq')}", N1, "équipements/an"),
        ("DSI", "Serveurs physiques en moins", f"={n('srv_evites')}", N0, "serveurs"),
        ("Achats", "Postes et périphériques évités par an", f"={n('evites_postes')}", N1, "équipements/an"),
    ]
    for i, (qui, msg, f, fmt, u) in enumerate(SY):
        r = 5 + i
        put(sy, f"A{r}", qui, f_bold)
        put(sy, f"B{r}", msg)
        calc(sy, f"C{r}", f, fmt, gras=True)
        put(sy, f"D{r}", u)
    larg(sy, [16, 50, 16, 18])

    # ---------------------------------------------------------------- 0-Cadrage (trame de l'étape 0)
    cd = wb.create_sheet("0-Cadrage")
    titre(cd, "Étape 0 — Cadrage", "Trame : périmètres retenus, données demandées et reçues, ordre de grandeur WeNR Light.")
    h2(cd, 4, "A. Périmètres et données demandées")
    tete(cd, 5, ["Périmètre", "Donnée demandée", "Interlocuteur", "Fichier reçu", "Reçu le", "Utilisable ? (oui / non / à compléter)"])
    DEM = [
        ("P1 Postes", "Export de l'inventaire des postes et périphériques", "Claire Vasseur (DSI)", "03-inventaire-postes-2026-12.csv", "07/12/2026", "oui"),
        ("P1 Postes", "Durées de renouvellement, prix d'achat, part de reconditionné", "Karim Benali (achats)", "Compte rendu, annexe A", "07/12/2026", "oui"),
        ("P2 Salle", "Liste des serveurs avec puissance et taux d'utilisation", "Thomas Leroy (infrastructure)", "04-serveurs-salle-lyon.csv", "07/12/2026", "oui"),
        ("P2 Salle", "Relevé électrique de la salle sur 7 jours", "Thomas Leroy (infrastructure)", "05-releve-electrique-salle.csv", "07/12/2026", "oui"),
        ("P3 Cloud", "Facture par ressource et rapport carbone du fournisseur", "Claire Vasseur (DSI), Hélène Marchetti (DAF)", "06-cloud-ressources-2026-11.csv", "07/12/2026", "oui"),
        ("P4 Site web", "Pages principales et pages vues par mois", "Claire Vasseur (DSI)", "07-site-web-audience.csv", "07/12/2026", "oui"),
        ("Tous", "Prix du kWh", "Hélène Marchetti (DAF)", "Compte rendu, annexe A", "07/12/2026", "oui"),
    ]
    for i, (per, don, qui, fic, quand, ok) in enumerate(DEM):
        r = 6 + i
        put(cd, f"A{r}", per, f_bold)
        put(cd, f"B{r}", don, align=wrap)
        for col, val in zip("CDEF", (qui, fic, quand, ok)):
            entree(cd, f"{col}{r}", val, "@")
    r0 = 6 + len(DEM) + 2
    h2(cd, r0 - 1, "B. Ordre de grandeur avec WeNR Light (wenrlight.org)")
    tete(cd, r0, ["Question de WeNR Light", "Votre réponse", "Source du chiffre"])
    T0 = P1["types"]
    WQ = [
        ("Structure de l'organisation", "Secteur public ou ETI inférieur à 5000 personnes", "Fiche entreprise : ETI de 450 salariés", "@"),
        ("Nombre de collaborateurs", 450, "Fiche entreprise", N0),
        ("Nombre d'ordinateurs portables", T0["Ordinateur portable"]["nb"], "Entretien DSI", N0),
        ("Nombre d'ordinateurs de bureau", T0["Ordinateur fixe"]["nb"], "Entretien DSI", N0),
        ("Nombre d'écrans", T0["Écran"]["nb"], "Entretien DSI", N0),
        ("Nombre d'imprimantes", T0["Imprimante"]["nb"], "Entretien DSI", N0),
        ("Nombre de matériels annexes", 950, "Entretien DSI", N0),
        ("Nombre de serveurs physiques", P2["hotes"] + P2["dedies"], "Entretien infrastructure", N0),
        ("Nombre de téléphones portables", T0["Smartphone"]["nb"], "Entretien DSI", N0),
    ]
    for i, (q, v0, src, fmt) in enumerate(WQ):
        r = r0 + 1 + i
        put(cd, f"A{r}", q)
        entree(cd, f"B{r}", v0, fmt)
        put(cd, f"C{r}", src, f_note)
    rw = r0 + 1 + len(WQ)
    put(cd, f"A{rw}", "Résultat affiché par WeNR Light (kgCO2e par collaborateur et par an)", f_bold)
    entree(cd, f"B{rw}", OUTILS["wenr_kg"], N0, "wenr_kg")
    put(cd, f"C{rw}", "Bouton « Voir mon résultat »", f_note)
    put(cd, f"A{rw + 1}", "Ordre de grandeur pour l'entreprise (tCO2e par an)", f_bold, fill=fill_tot)
    calc(cd, f"B{rw + 1}", f"=N(B{rw})*N(B{r0 + 2})/1000", N1, "wenr_t", True, fill_tot)
    put(cd, f"C{rw + 1}", "Résultat × nombre de collaborateurs ÷ 1 000", f_note)
    larg(cd, [44, 52, 40, 34, 14, 26])

    # ---------------------------------------------------------------- 6-Restitution (trame de la note finale)
    rs = wb.create_sheet("6-Restitution")
    titre(rs, "Restitution — trame de la note au comité de direction",
          "Les chiffres clés se remplissent seuls à partir des onglets précédents. Rédigez la colonne jaune.")
    tete(rs, 4, ["Rubrique de la note", "Chiffre clé", "Valeur", "Unité", "Votre rédaction"])
    _b, _h = S
    _fr = lambda x: f"{x:,.0f}".replace(",", " ")
    _t = lambda x: _fr(round(x / 1000))
    RS = [
        ("1. Situation de départ", "Empreinte initiale, hypothèse basse", f"={n('base_b')}/1000", N1, "tCO2e/an",
         f"Entre {_t(_b['base'])} et {_t(_h['base'])} tCO2e par an sur quatre périmètres (postes, salle serveur, cloud, site web), mesurés en décembre 2026."),
        ("1. Situation de départ", "Empreinte initiale, hypothèse haute", f"={n('base_h')}/1000", N1, "tCO2e/an", ""),
        ("2. Constats", "Serveurs zombies", f"={n('zombies')}", N0, "serveurs", f"{P2['zombies']} serveurs allumés sans activité sur {P2['hotes'] + P2['dedies']}, et un PUE de {P2['pue']:.1f}".replace(".", ",") + "."),
        ("2. Constats", "Part de la facture cloud sans propriétaire", f"=IF(N({n('c3_tot')})=0,0,{n('c3_orph')}/{n('c3_tot')})", PCT, "",
         "Près d'un quart de la facture cloud paie des ressources que personne ne revendique."),
        ("2. Constats", "Machines prolongeables par une réparation simple", f"={n('reparables')}", N0, "machines",
         f"Les postes sont renouvelés tous les 3 ans alors que {P1['reparables']} réparations simples suffisent à prolonger les plus fragiles."),
        ("3. Plan d'actions", "Nombre de solutions chiffrées", "=12", N0, "solutions", "Douze solutions, une par ligne de l'onglet 4-Traduction, avec un responsable chacune."),
        ("4. Bénéfices — DAF", "Économies annuelles", f"={n('tot_eur')}", EUR, "€/an", f"Environ {_fr(round(_b['eur'], -3))} € par an, dont {_fr(round(sum(_b['g'][k][1] for k in ('extinction', 'surdim', 'orphelins', 'retention')), -2))} € sur la facture cloud dès les premiers mois."),
        ("4. Bénéfices — RSE", "Carbone évité, hypothèse basse", f"={n('tot_co2_b')}/1000", N1, "tCO2e/an", f"Entre {_t(_b['gain'])} et {_t(_h['gain'])} tCO2e évitées par an, soit environ {round(_b['gain'] / _b['base'] * 100)} % de l'empreinte mesurée."),
        ("4. Bénéfices — RSE", "Carbone évité, hypothèse haute", f"={n('tot_co2_h')}/1000", N1, "tCO2e/an", ""),
        ("4. Bénéfices — DSI", "Électricité économisée", f"={n('tot_kwh')}", N0, "kWh/an", f"{P2['hotes'] + P2['dedies'] - CIBLE2['hotes']} serveurs physiques en moins et environ {_fr(round(_b['kwh'], -2))} kWh économisés par an."),
        ("4. Bénéfices — Achats", "Équipements non renouvelés chaque année", f"={n('tot_eq')}", N1, "équipements/an", "Durées de renouvellement allongées et 30 % de reconditionné."),
        ("5. Hypothèses et limites", "Facteur électricité, hypothèse basse", f"={n('fe_b')}", N3, "kgCO2e/kWh",
         "Facteurs sourcés dans l'onglet 2-Hypothèses. Gains de durée de vie atteints en régime de croisière. Coûts de mise en œuvre à déduire."),
        ("6. Preuve", "Date de la prochaine mesure", None, "@", "", "Indicateurs remesurés en juin 2027 (onglet 5-Preuve). Prochaine mesure en décembre 2027, avec les mêmes outils."),
    ]
    for i, (rub, lab, f, fmt, u, txt) in enumerate(RS):
        r = 5 + i
        put(rs, f"A{r}", rub, f_bold)
        put(rs, f"B{r}", lab)
        if f is None:
            entree(rs, f"C{r}", "07/12/2027", "@")
        else:
            calc(rs, f"C{r}", f, fmt, gras=True)
        put(rs, f"D{r}", u)
        entree(rs, f"E{r}", txt, "@")
        rs[f"E{r}"].alignment = wrap
    larg(rs, [26, 44, 14, 16, 90])

    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
    wb._sheets = [wb[s] for s in ("0-Contexte", "0-Cadrage", "1-Baseline", "2-Hypothèses", "3-Projection", "4-Traduction", "5-Preuve", "Synthèse", "6-Restitution")]
    return wb, noms


for corrige, nom in ((True, "classeur-mission-corrige.xlsx"), (False, "classeur-mission-a-completer.xlsx")):
    wb, NOMS = classeur(corrige)
    wb.save(TP / nom)

# ================================================================ résultats pour le guide et le contrôle
R = dict(P1=P1, P1b=P1b, P2=P2, P2b=P2b, P3=P3, P3b=P3b, P4=P4, S=S, HYP=HYP, noms={k: v for k, v in NOMS.items()},
         CIBLE1=CIBLE1, CIBLE2=CIBLE2, CIBLE3=CIBLE3)
(ICI / "resultats.json").write_text(json.dumps(R, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print("P1", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in P1.items() if k != "types"})
print("P1 types", {t: (x["nb"], round(x["kwh"]), x["batt"], x["ssd"], x["ram"]) for t, x in P1["types"].items()})
print("P1b", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in P1b.items() if k != "types"})
print("P2", {k: round(v, 3) for k, v in P2.items()}, "\nP2b", {k: round(v, 3) for k, v in P2b.items()})
print("P3", {k: round(v, 3) for k, v in P3.items()}, "\nP3b", {k: round(v, 3) for k, v in P3b.items()})
print("P4", {k: round(v, 1) for k, v in P4.items()})
for i, s in enumerate(S):
    print("scénario", i, "base", round(s["base"]), [round(s[k]) for k in ("b1", "b2", "b3", "b4")], "gain", round(s["gain"]),
          "eur", round(s["eur"]), "kwh", round(s["kwh"]), "évités", round(s["evites"], 1))
    print("   ", {k: tuple(round(x, 1) for x in v) for k, v in s["g"].items()})


# ================================================================ trames de collecte à envoyer au client
def trames_collecte():
    wb = Workbook()
    F2 = "Arial"
    gras, ital = Font(name=F2, size=10, bold=True), Font(name=F2, size=10, italic=True, color="777777")
    tete_f, tete_fill = Font(name=F2, size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0F5A4A")
    lm = wb.active
    lm.title = "Lisez-moi"
    L = [("Trames de collecte — diagnostic numérique responsable", gras),
         ("Un onglet par jeu de données. Remplir une ligne par équipement, serveur, jour ou ressource.", None),
         ("La ligne grise est un exemple : la remplacer. Ne pas changer les titres de colonnes.", None),
         ("Aucune donnée nominative n'est nécessaire : ne pas indiquer de nom d'utilisateur.", None),
         ("Un export de vos outils (GLPI, supervision, console cloud) avec les mêmes colonnes convient aussi.", None),
         ("", None), ("Onglet", gras)]
    for i, (txt, f) in enumerate(L):
        c = lm.cell(row=1 + i, column=1, value=txt)
        c.font = f or Font(name=F2, size=10)
    lm.cell(row=7, column=2, value="À remplir par").font = gras
    lm.cell(row=7, column=3, value="Outil d'où sort la donnée").font = gras
    lm.column_dimensions["A"].width, lm.column_dimensions["B"].width, lm.column_dimensions["C"].width = 34, 30, 70
    T = [("Postes", "03-inventaire-postes-2026-12.csv", "DSI", "Inventaire (GLPI), outil de gestion des terminaux (MDM) pour la batterie et la veille"),
         ("Serveurs", "04-serveurs-salle-lyon.csv", "Responsable infrastructure", "Supervision, prises mesurées des baies (PDU)"),
         ("Relevé électrique", "05-releve-electrique-salle.csv", "Responsable infrastructure, services généraux", "Sous-compteur de la salle, prises mesurées des baies"),
         ("Cloud", "06-cloud-ressources-2026-11.csv", "DSI, DAF", "Console du fournisseur : facturation et outil carbone"),
         ("Site web", "07-site-web-audience.csv", "Marketing, DSI", "Outil de statistiques d'audience")]
    for i, (nom, fic, qui, outil) in enumerate(T):
        for j, v0 in enumerate((nom, qui, outil)):
            lm.cell(row=8 + i, column=1 + j, value=v0).font = Font(name=F2, size=10)
        with open(TP / "dossier-client" / fic, encoding="utf-8-sig", newline="") as fh:
            lignes = list(csv.reader(fh, delimiter=";"))
        ws = wb.create_sheet(nom)
        for j, lab in enumerate(lignes[0]):
            c = ws.cell(row=1, column=1 + j, value=lab)
            c.font, c.fill, c.alignment = tete_f, tete_fill, Alignment(wrap_text=True, vertical="center")
            ws.cell(row=2, column=1 + j, value=lignes[1][j]).font = ital
            ws.column_dimensions[get_column_letter(1 + j)].width = max(14, min(34, len(lab) + 4))
        ws.row_dimensions[1].height = 42
        ws.freeze_panes = "A2"
    wb.save(TP / "trames-de-collecte.xlsx")


trames_collecte()


# ================================================================ guide des apprenants (pas-a-pas.html)
def fr(x, d=0):
    """Nombre au format français : espace des milliers, virgule décimale."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


def pct(x, d=1):
    return fr(x * 100, d) + " %"


def classeur_calcule():
    """Recalcule le corrigé comme le fait le tableur et renvoie une fonction de lecture de cellule."""
    import warnings
    import formulas
    from openpyxl import load_workbook
    warnings.filterwarnings("ignore")
    nom = "classeur-mission-corrige.xlsx"
    sol = formulas.ExcelModel().loads(str(TP / nom)).finish().calculate()
    brut = load_workbook(TP / nom)

    def lire(feuille, ref):
        cle = f"'[{nom}]{feuille.upper()}'!{ref}"
        if cle in sol:
            return sol[cle].value[0, 0]
        return brut[feuille][ref].value
    return lire


# ================================================================ à quoi sert chaque saisie (guide + contrôle)
# (étape du guide, onglet, plages, ce que l'apprenant saisit, à quoi ça sert)
USAGES = [
    ("e0", "0-Cadrage", "C6:F12", "Registre des données demandées : interlocuteur, fichier reçu, date, donnée utilisable ou non",
     "Traçabilité. Vous devez pouvoir dire d'où vient chaque donnée et à quelle date : c'est ce que demande le responsable RSE (« des hypothèses que je puisse défendre devant un auditeur ») et ce que la page 31 du support exige de toute communication chiffrée."),
    ("e0", "0-Cadrage", "B16:B24", "Vos neuf réponses à WeNR Light",
     "Trace de ce que vous avez saisi dans l'outil, pour pouvoir refaire le test à l'identique. Seul le nombre de collaborateurs (B17) entre dans un calcul."),
    ("e0", "0-Cadrage", "B25", "Résultat affiché par WeNR Light, en kgCO2e par collaborateur",
     "Donne l'ordre de grandeur de l'entreprise (B26). À l'étape 2.5, vous le comparez à votre propre diagnostic : si les deux diffèrent d'un facteur 3, l'un des deux est faux."),
    ("e1a", "1-Baseline", "B6:B10", "Nombre d'équipements en service, par type",
     "Base de tout le périmètre P1 : nombre d'équipements renouvelés chaque année, empreinte de fabrication du parc (étape 2.5), gains de la durée de vie, du reconditionné et de la mutualisation (étape 4)."),
    ("e1a", "1-Baseline", "C6:C10", "Âge moyen, par type",
     "Sert à juger si l'allongement de la durée de vie est réaliste : un parc dont les portables ont moins de 2 ans d'âge moyen et sont renouvelés à 3 ans remplace des machines qui fonctionnent encore. C'est votre argument à l'étape 3 et à la restitution."),
    ("e1a", "1-Baseline", "D6:D10", "Électricité consommée par an, par type",
     "Leur total (D11) est la baseline de l'indicateur « Électricité des postes » de l'étape 5. Les lignes écrans et imprimantes servent au gain de la mutualisation."),
    ("e1a", "1-Baseline", "E6:E10", "Durée de renouvellement actuelle, par type",
     "Divise le parc pour obtenir le nombre d'équipements achetés chaque année (colonne G). C'est le point de départ du levier « durée de vie » : étape 3.1, puis lignes 5 (durée de vie) et 8 (mutualisation) de l'étape 4."),
    ("e1a", "1-Baseline", "F6:F10", "Prix d'achat neuf, par type",
     "Convertit les équipements évités en euros : économies de la durée de vie, du reconditionné et de la mutualisation (étape 4, colonne D)."),
    ("e1a", "1-Baseline", "B12", "Électricité évitable par la mise en veille",
     "C'est le gisement du levier « veille et extinction automatiques ». À l'étape 3 vous déciderez quelle part en capter ; l'étape 4 le convertit en kWh, en euros et en CO2e."),
    ("e1a", "1-Baseline", "B13", "Nombre d'équipements non conformes à la politique de veille",
     "Dimensionne le chantier pour la DSI : c'est le nombre de postes à paramétrer. À citer dans la restitution, face à la crainte de la charge projet."),
    ("e1a", "1-Baseline", "B14", "Taux de conformité à la politique de veille",
     "Baseline d'un indicateur de preuve : étape 5, ligne 6."),
    ("e1a", "1-Baseline", "B15", "Part de matériel reconditionné dans le parc",
     "Point de départ du levier « reconditionné » : le gain de l'étape 4 porte sur l'écart entre cette part et la cible de 30 %. Baseline de l'étape 5, ligne 7."),
    ("e1a", "1-Baseline", "B16", "Âge moyen du parc en service", "Baseline d'un indicateur de preuve : étape 5, ligne 8."),
    ("e1a", "1-Baseline", "B17", "Équipements dormants (en stock ou à réformer)",
     "Baseline d'un indicateur de preuve : étape 5, ligne 9. Ce sont des équipements à réemployer avant tout achat."),
    ("e1a", "1-Baseline", "B18", "Machines prolongeables par une réparation simple",
     "Prouve que la durée de vie cible est tenable : un des trois constats de la restitution. Baseline de l'étape 5, ligne 10."),
    ("e1b", "1-Baseline", "B22:B23", "Nombre d'hôtes de virtualisation et de serveurs dédiés",
     "Empreinte de fabrication des serveurs (étape 2.5), nombre de serveurs supprimés par la consolidation (étape 3.2), achats de serveurs évités (étape 4), baseline de l'étape 5, ligne 11."),
    ("e1b", "1-Baseline", "B24", "Nombre de serveurs zombies", "Premier constat de la restitution : des serveurs allumés qui ne servent à personne."),
    ("e1b", "1-Baseline", "B25", "Puissance cumulée des serveurs zombies",
     "Chiffre l'argument du retrait immédiat : puissance × 8 760 h × PUE donne les kWh perdus chaque année, à multiplier par le prix du kWh. Le classeur ne fait pas ce calcul : faites-le à la main (voir « Vérifier mon résultat »)."),
    ("e1b", "1-Baseline", "B26:B27", "Énergie informatique et énergie totale de la salle sur 7 jours",
     "Le classeur en tire la puissance informatique, le PUE, les kWh et le coût annuels (lignes 28 à 31). Ce sont les bases des deux gains de la salle : consolidation et PUE."),
    ("e1c", "1-Baseline", "B35:C35", "Coût et émissions de toutes les ressources cloud",
     "Empreinte du périmètre P3 (émissions × 12, étape 2.5), coût après action (étape 3.3), baselines de l'étape 5, lignes 15 et 18."),
    ("e1c", "1-Baseline", "B36:C36", "Coût et émissions du hors-production",
     "Gisement de deux leviers : extinction la nuit et le week-end, et déplacement vers une région à l'électricité moins carbonée."),
    ("e1c", "1-Baseline", "B37:C37", "Coût et émissions de la production surdimensionnée", "Gisement du levier « redimensionnement »."),
    ("e1c", "1-Baseline", "B38:C38", "Coût et émissions des ressources orphelines",
     "Gisement du levier « suppression des ressources orphelines », baseline de l'étape 5 ligne 17, et deuxième constat de la restitution."),
    ("e1c", "1-Baseline", "B39:C39", "Coût et émissions des sauvegardes sans règle de cycle de vie", "Gisement du levier « politique de rétention »."),
    ("e1c", "1-Baseline", "B40", "Heures de fonctionnement du hors-production par semaine",
     "Point de départ du calcul de réduction d'heures (étape 3.3) et baseline de l'étape 5, ligne 16."),
    ("e1d", "1-Baseline", "B44:B45", "Pages vues par mois",
     "Multiplie tout ce qui est mesuré par page : empreinte du périmètre P4 et volume de données évité. Sans audience, une note EcoIndex ne se convertit ni en tonnes ni en euros."),
    ("e1d", "1-Baseline", "C44:C45", "Poids de chaque page",
     "Volume de données transféré, donc économie sur la facture de transfert (étape 4) ; baseline de l'étape 5, ligne 19."),
    ("e1d", "1-Baseline", "D44:G45", "Requêtes, éléments, score et note EcoIndex",
     "Expliquent la note : c'est le nombre d'éléments de la page de suivi, pas son poids, qui lui vaut un E. Ils orientent le travail de l'agence. Les requêtes et le score de l'accueil sont les baselines de l'étape 5, lignes 20 et 21."),
    ("e1d", "1-Baseline", "H44:H45", "gCO2e par page vue", "Empreinte du périmètre P4 et gain de l'écoconception (étapes 2.5 et 4)."),
    ("e2", "2-Hypothèses", "B5:C5", "Facteur d'émission de l'électricité", "Convertit tous les kWh du classeur en CO2e : postes, salle serveur, gains de veille, de consolidation et de PUE."),
    ("e2", "2-Hypothèses", "B6:C6", "Prix du kWh", "Convertit tous les kWh en euros. Une seule valeur, celle du contrat : la colonne C est identique à la colonne B."),
    ("e2", "2-Hypothèses", "B7:C11", "Empreinte de fabrication d'un terminal, par type",
     "Empreinte du parc de postes et gains des trois leviers qui évitent des achats : durée de vie, reconditionné, mutualisation."),
    ("e2", "2-Hypothèses", "B12:C14", "Empreinte de fabrication et durée de vie d'un serveur", "Empreinte de la salle serveur et carbone évité par les serveurs supprimés."),
    ("e2", "2-Hypothèses", "B15:C16", "Prix d'un serveur dédié et d'un hôte", "Économie de renouvellement des serveurs supprimés par la consolidation, nette de l'hôte à acheter."),
    ("e2", "2-Hypothèses", "B17:C17", "Réduction d'impact d'un équipement reconditionné", "Carbone évité par le levier « reconditionné »."),
    ("e2", "2-Hypothèses", "B18:C18", "Décote de prix du reconditionné", "Économie en euros du levier « reconditionné »."),
    ("e2", "2-Hypothèses", "B19:C19", "Émissions d'usage à Paris rapportées à Francfort", "Carbone évité en déplaçant le hors-production vers une région moins carbonée."),
    ("e2", "2-Hypothèses", "B20:C20", "Prix du transfert de données sortant", "Économie en euros de l'écoconception du site."),
    ("e3", "3-Projection", "C6:C10", "Durée de renouvellement cible, par type", "Nombre d'équipements évités chaque année, puis euros et CO2e de la ligne « Allongement de la durée de vie » de l'étape 4."),
    ("e3", "3-Projection", "C12", "Part de reconditionné visée dans les achats", "Ligne « Matériel reconditionné » de l'étape 4."),
    ("e3", "3-Projection", "C13", "Part de l'électricité évitable captée par la veille", "Ligne « Veille et extinction automatiques » de l'étape 4 et électricité cible des postes (étape 5, ligne 5)."),
    ("e3", "3-Projection", "C14:C15", "Imprimantes et écrans retirés par la mutualisation", "Ligne « Mutualisation » de l'étape 4 : électricité, achats évités, carbone."),
    ("e3", "3-Projection", "B20:B22", "Nombre d'hôtes cible, puissance d'un hôte, puissance des autres équipements conservés",
     "Puissance informatique cible de la salle, donc électricité économisée par la consolidation ; cible de l'étape 5, ligne 11."),
    ("e3", "3-Projection", "B23", "PUE visé", "Électricité économisée par l'optimisation de la salle ; cible de l'étape 5, ligne 13."),
    ("e3", "3-Projection", "C32", "Heures de hors-production par semaine après action", "Réduction des heures facturées, donc ligne « Extinction du hors-production » de l'étape 4 ; cible de l'étape 5, ligne 16."),
    ("e3", "3-Projection", "C33:C35", "Réductions visées : redimensionnement, ressources orphelines, rétention", "Les trois lignes cloud correspondantes de l'étape 4 et le coût mensuel cible (étape 5, ligne 15)."),
    ("e3", "3-Projection", "B40:G41", "Mesures de la maquette écoconçue",
     "Le poids donne le volume de données évité ; les gCO2e par page vue donnent le carbone évité (étape 4, ligne « Écoconception du site »). Poids, requêtes et score de l'accueil sont les cibles de l'étape 5, lignes 19 à 21."),
    ("e5", "5-Preuve", "E5:E21", "Les dix-sept indicateurs remesurés à six mois", "Le classeur calcule pour chacun l'évolution depuis la baseline et la part de la cible atteinte : c'est le bilan d'étape."),
    ("resti", "6-Restitution", "E5:E17", "Vos phrases de restitution", "C'est le texte de la note au comité de direction. Les chiffres de la colonne C sont repris des onglets précédents."),
    ("resti", "6-Restitution", "C17", "Date de la prochaine mesure", "Engagement pris devant le client : une preuve sans date de remesure n'est pas un suivi."),
]


def tracer_usages():
    """Vérifie que chaque cellule à saisir est documentée dans USAGES et renvoie, par étape, le tableau HTML « à quoi servent vos saisies »."""
    from openpyxl import load_workbook
    from openpyxl.utils import range_boundaries
    cor = load_workbook(TP / "classeur-mission-corrige.xlsx")
    app = load_workbook(TP / "classeur-mission-a-completer.xlsx")
    noms = {k: d.attr_text.replace("$", "") for k, d in cor.defined_names.items()}

    def cellules(plage):
        c1, r1, c2, r2 = range_boundaries(plage)
        return {f"{get_column_letter(c)}{r}" for c in range(c1, c2 + 1) for r in range(r1, r2 + 1)}

    utilise = {}
    for ws in cor:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    f = c.value.replace("$", "")
                    for k, t in noms.items():
                        f = re.sub(r"\b" + re.escape(k) + r"\b", t, f)
                    for m in re.finditer(r"(?:'([^']+)'!)?([A-Z]{1,2}\d+(?::[A-Z]{1,2}\d+)?)", f):
                        for ref in cellules(m.group(2)):
                            utilise.setdefault((m.group(1) or ws.title, ref), set()).add(ws.title)
    saisies = {(ws.title, c.coordinate) for ws in cor for row in ws.iter_rows() for c in row
               if c.value is not None and app[ws.title][c.coordinate].value is None}
    couvertes, tables = set(), {}
    for etape, feuille, plage, quoi, pourquoi in USAGES:
        cs = {(feuille, r) for r in cellules(plage)} & saisies
        assert cs, f"USAGES : {feuille}!{plage} ne contient aucune cellule à saisir"
        assert not (cs & couvertes), f"USAGES : {feuille}!{plage} recouvre une autre ligne"
        couvertes |= cs
        onglets = sorted({o for c in cs for o in utilise.get(c, ())})
        repris = ("onglet" + ("s " if len(onglets) > 1 else " ") + ", ".join(f"<code>{o}</code>" for o in onglets)) if onglets \
            else "aucun calcul : donnée de constat ou de traçabilité"
        tables.setdefault(etape, []).append(
            f"<tr><td><code>{plage}</code></td><td>{quoi}</td><td>{pourquoi}</td><td>{repris}</td></tr>")
    oubli = sorted(saisies - couvertes)
    assert not oubli, f"Cellules à saisir sans explication dans USAGES : {oubli}"
    print(f"contrôle : {len(saisies)} cellules à saisir, toutes documentées ({len(USAGES)} lignes d'usage)")
    return {f"usage_{e}": ('<table class="usage"><tr><th>Cellules</th><th>Ce que vous saisissez</th><th>À quoi ça sert</th>'
                           '<th>Repris par le classeur dans</th></tr>' + "".join(l) + "</table>") for e, l in tables.items()}



def rendre_guide():
    b, h = S
    X = classeur_calcule()
    T = P1["types"]
    g = b["g"]
    renouv_avant = sum(T[t]["nb"] / ACHATS[t][0] for t in TYPES)
    renouv_apres = sum(T[t]["nb"] / ACHATS[t][1] for t in TYPES)
    kwh_postes_cible = P1["kwh"] - g["veille"][0] - g["mutual"][0]
    c3_cible = (P3["cout"] - P3["cout_horsprod"] * P3["reduc_h"] - P3["cout_surdim"] * CIBLE3["reduc_surdim"]
                - P3["cout_orph"] - P3["cout_ret"] * CIBLE3["reduc_ret"])
    pt = "Ordinateur portable"
    V = dict(
        p1_total=P1["total"], p1_nb=P1["nb"], nb_pt=T[pt]["nb"], nb_fx=T["Ordinateur fixe"]["nb"], nb_ec=T["Écran"]["nb"],
        nb_sm=T["Smartphone"]["nb"], nb_im=T["Imprimante"]["nb"],
        p1_evit=fr(P1["kwh_evitable"]), p1_nonconf=P1["non_conf"], p1_conf=pct(P1["conformite"]), p1_reco=pct(P1["part_reco"]),
        p1_age=fr(P1["age_moy"], 1), p1_dormants=P1["dormants"], p1_rep=P1["reparables"], p1_kwh=fr(P1["kwh"]),
        renouv_avant=fr(renouv_avant, 1), renouv_apres=fr(renouv_apres, 1), evites_postes=fr(renouv_avant - renouv_apres, 1),
        kwh_postes_cible=fr(kwh_postes_cible),
        rep_batt=sum(T[t]["batt"] for t in TYPES), rep_ssd=sum(T[t]["ssd"] for t in TYPES), rep_ram=sum(T[t]["ram"] for t in TYPES),
        p1b_conf=pct(P1b["conformite"]), p1b_age=fr(P1b["age_moy"], 1), p1b_reco=pct(P1b["part_reco"]),
        p2_hotes=P2["hotes"], p2_dedies=P2["dedies"], p2_zombies=P2["zombies"], p2_w_zombies=fr(P2["w_zombies"]),
        p2_kwh_it=fr(P2["kwh_it_7j"], 1), p2_kwh_tot=fr(P2["kwh_tot_7j"], 1), p2_kw=fr(P2["kw_it"], 2), p2_pue=fr(P2["pue"], 2),
        p2_kwh_an=fr(P2["kwh_an"]), p2_eur=fr(P2["kwh_an"] * 0.20), p2_kw_cible=fr(P2["kw_it_cible"], 2),
        p2_kwh_conso=fr(P2["kwh_conso"]), p2_kwh_pue=fr(P2["kwh_pue"]), p2_kwh_cible=fr(P2["kwh_an_cible"]),
        p2_reduc="−" + pct(1 - P2["kwh_an_cible"] / P2["kwh_an"], 0), p2b_pue=fr(P2b["pue"], 2), p2b_srv=P2b["serveurs"],
        p3_cout=fr(P3["cout"]), p3_kg=fr(P3["kg"]), p3_nb=P3["nb"], p3_c_hp=fr(P3["cout_horsprod"]), p3_k_hp=fr(P3["kg_horsprod"]),
        p3_c_sd=fr(P3["cout_surdim"]), p3_k_sd=fr(P3["kg_surdim"]), p3_c_or=fr(P3["cout_orph"]), p3_k_or=fr(P3["kg_orph"]),
        p3_c_rt=fr(P3["cout_ret"]), p3_k_rt=fr(P3["kg_ret"]), p3_part_or=pct(P3["cout_orph"] / P3["cout"], 0),
        p3_part_hp=pct(P3["kg_horsprod"] / P3["kg"], 0), p3_part_hp_cout=pct(P3["cout_horsprod"] / P3["cout"], 0),
        p3_reduc_h="−" + pct(P3["reduc_h"], 0), p3_cout_cible=fr(c3_cible), p3b_h=fr(P3b["heures_horsprod"], 1),
        go_evites=fr(P4["go_avant"] - P4["go_apres"]),
        b1_b=fr(b["b1"] / 1000, 1), b1_h=fr(h["b1"] / 1000, 1), b2_b=fr(b["b2"] / 1000, 1), b2_h=fr(h["b2"] / 1000, 1),
        b3_b=fr(b["b3"] / 1000, 1), b3_h=fr(h["b3"] / 1000, 1), b4_b=fr(b["b4"] / 1000, 1), b4_h=fr(h["b4"] / 1000, 1),
        base_b=fr(b["base"] / 1000, 1), base_h=fr(h["base"] / 1000, 1), base_b_r=fr(b["base"] / 1000), base_h_r=fr(h["base"] / 1000),
        p12_b=fr((b["b1"] + b["b2"]) / 1000, 1), p12_h=fr((h["b1"] + h["b2"]) / 1000, 1),
        g_veille_kwh=fr(g["veille"][0]), g_veille_eur=fr(g["veille"][1]), g_veille_b=fr(g["veille"][2]), g_veille_h=fr(h["g"]["veille"][2]),
        duree_pt=fr(T[pt]["nb"] * HYP["fab"][pt][0] * (1 / ACHATS[pt][0] - 1 / ACHATS[pt][1])),
        reduc_b="−" + pct(b["gain"] / b["base"], 0), reduc_h="−" + pct(h["gain"] / h["base"], 0),
        gain_b_t=fr(b["gain"] / 1000, 1), gain_h_t=fr(h["gain"] / 1000, 1),
        eur_r=fr(round(b["eur"], -2)), kwh_r=fr(round(b["kwh"], -2)),
        eur_cloud=fr(round(sum(g[k][1] for k in ("extinction", "surdim", "orphelins", "retention")), -2)),
        eur_duree=fr(round(g["duree"][1], -2)),
        reco_ecart=fr((CIBLE1["part_reco"] - P1["part_reco"]) * 100, 1),
        reco_achats_nb=fr(sum(T[t]["nb"] / ACHATS[t][1] for t in TYPES)),
        reco_achats_eur=fr(round(sum(T[t]["nb"] / ACHATS[t][1] * ACHATS[t][2] for t in TYPES), -2)),
        reco_eur=fr(round(g["reco"][1], -2)), reco_b=fr(g["reco"][2] / 1000, 1), reco_h=fr(h["g"]["reco"][2] / 1000, 1),
        reco10_eur=fr(round(g["reco"][1] / (CIBLE1["part_reco"] - P1["part_reco"]) * 0.10, -2)),
        reco10_b=fr(g["reco"][2] / (CIBLE1["part_reco"] - P1["part_reco"]) * 0.10 / 1000, 1),
        reco10_h=fr(h["g"]["reco"][2] / (CIBLE1["part_reco"] - P1["part_reco"]) * 0.10 / 1000, 1),
    )
    t4 = lambda ref: X("4-Traduction", ref)
    V.update(
        renouv_avant=fr(X("1-Baseline", "G11"), 1), renouv_apres=fr(X("3-Projection", "E11"), 1), evites_postes=fr(X("3-Projection", "F11"), 1),
        kwh_postes_cible=fr(X("3-Projection", "C16")), p2_kw=fr(X("1-Baseline", "B28"), 2), p2_pue=fr(X("1-Baseline", "B29"), 2),
        p2_kwh_an=fr(X("1-Baseline", "B30")), p2_eur=fr(X("1-Baseline", "B31")), p2_kw_cible=fr(X("3-Projection", "B24"), 2),
        p2_kwh_conso=fr(X("3-Projection", "B25")), p2_kwh_pue=fr(X("3-Projection", "B26")), p2_kwh_cible=fr(X("3-Projection", "B27")),
        p2_reduc="−" + pct(1 - X("3-Projection", "B27") / X("1-Baseline", "B30"), 0), p3_cout_cible=fr(X("3-Projection", "C36")),
        go_evites=fr(X("3-Projection", "B42")),
        b1_b=fr(t4("E21") / 1000, 1), b1_h=fr(t4("F21") / 1000, 1), b2_b=fr(t4("E22") / 1000, 1), b2_h=fr(t4("F22") / 1000, 1),
        b3_b=fr(t4("E23") / 1000, 1), b3_h=fr(t4("F23") / 1000, 1), b4_b=fr(t4("E24") / 1000, 1), b4_h=fr(t4("F24") / 1000, 1),
        base_b=fr(t4("E25") / 1000, 1), base_h=fr(t4("F25") / 1000, 1), base_b_r=fr(t4("E25") / 1000), base_h_r=fr(t4("F25") / 1000),
        p12_b=fr((t4("E21") + t4("E22")) / 1000, 1), p12_h=fr((t4("F21") + t4("F22")) / 1000, 1),
        g_veille_kwh=fr(t4("C7")), g_veille_eur=fr(t4("D7")), g_veille_b=fr(t4("E7")), g_veille_h=fr(t4("F7")),
        reduc_b="−" + pct(t4("E26"), 0), reduc_h="−" + pct(t4("F26"), 0),
        gain_b_t=fr(t4("E17") / 1000, 1), gain_h_t=fr(t4("F17") / 1000, 1),
        eur_r=fr(round(t4("D17"), -2)), kwh_r=fr(round(t4("C17"), -2)),
        eur_cloud=fr(round(sum(t4(f"D{r}") for r in (11, 12, 13, 14)), -2)), eur_duree=fr(round(t4("D5"), -2)),
        wenr_t=fr(X("0-Cadrage", "B26"), 1),
        p1_kwh_cl=fr(X("1-Baseline", "D11")),
    )
    V["rows_p1"] = "\n    ".join(
        f'<tr><td>{t}</td><td class="n">{T[t]["nb"]}</td><td class="n">{fr(T[t]["age"] / T[t]["nb"], 1)}</td>'
        f'<td class="n">{fr(T[t]["kwh"])}</td><td class="n">{ACHATS[t][0]}</td><td class="n">{fr(ACHATS[t][2])}</td></tr>' for t in TYPES
    ) + (f'\n    <tr class="tot"><td>Total parc</td><td class="n">{P1["nb"]}</td><td class="n">{fr(P1["age_moy"], 1)}</td>'
         f'<td class="n">{fr(P1["kwh"])}</td><td></td><td></td></tr>')
    SOL = [("duree", "P1 Postes", "Allongement de la durée de vie des postes", "DAF, achats"),
           ("reco", "P1 Postes", "Matériel reconditionné", "Achats, RSE"),
           ("veille", "P1 Postes", "Veille et extinction automatiques", "DSI"),
           ("mutual", "P1 Postes", "Mutualisation des imprimantes et des écrans", "DSI, services généraux"),
           ("conso", "P2 Salle", "Virtualisation et consolidation", "DSI, DAF"),
           ("pue", "P2 Salle", "Optimisation de la salle (PUE)", "Services généraux, DAF"),
           ("extinction", "P3 Cloud", "Extinction du hors-production", "DSI, DAF"),
           ("surdim", "P3 Cloud", "Redimensionnement (right-sizing)", "DSI, DAF"),
           ("orphelins", "P3 Cloud", "Suppression des ressources orphelines", "DAF"),
           ("retention", "P3 Cloud", "Politique de rétention des données", "DSI, juridique"),
           ("region", "P3 Cloud", "Hors-production vers une région bas carbone", "RSE"),
           ("web", "P4 Site web", "Écoconception du site", "Marketing, DSI")]
    z = lambda x, d=0: fr(x, d) if x else "—"
    V["rows_trad"] = "\n    ".join(
        f'<tr><td>{per}</td><td>{sol}</td><td class="n">{z(t4(f"C{5 + i}"))}</td><td class="n">{z(t4(f"D{5 + i}"))}</td><td class="n">{fr(t4(f"E{5 + i}"))}</td>'
        f'<td class="n">{fr(t4(f"F{5 + i}"))}</td><td class="n">{z(t4(f"G{5 + i}"), 1)}</td><td>{qui}</td></tr>' for i, (k, per, sol, qui) in enumerate(SOL)
    ) + (f'\n    <tr class="tot"><td colspan="2">Total</td><td class="n">{fr(t4("C17"))}</td><td class="n">{fr(t4("D17"))}</td>'
         f'<td class="n">{fr(t4("E17"))}</td><td class="n">{fr(t4("F17"))}</td><td class="n">{fr(t4("G17"), 1)}</td><td></td></tr>')
    acc0, acc1 = WEB["Accueil"][1], WEB["Accueil"][2]
    ko = lambda o: o / 1024
    PVG = [  # périmètre, indicateur, baseline, cible (None = pas de cible), mesuré, décimales, pourcentage ?
        ("P1 Postes", "Électricité des postes (kWh/an)", P1["kwh"], kwh_postes_cible, P1b["kwh"], 0, False),
        ("P1 Postes", "Conformité à la politique de veille", P1["conformite"], CONF_CIBLE, P1b["conformite"], 1, True),
        ("P1 Postes", "Part de matériel reconditionné", P1["part_reco"], RECO6, P1b["part_reco"], 1, True),
        ("P1 Postes", "Âge moyen du parc (ans)", P1["age_moy"], 2.4, P1b["age_moy"], 1, False),
        ("P1 Postes", "Équipements dormants", P1["dormants"], 0, P1b["dormants"], 0, False),
        ("P1 Postes", "Machines restant à réparer", P1["reparables"], 0, P1b["reparables"], 0, False),
        ("P2 Salle", "Serveurs physiques", P2["hotes"] + P2["dedies"], CIBLE2["hotes"], P2b["serveurs"], 0, False),
        ("P2 Salle", "Puissance informatique (kW)", P2["kw_it"], P2["kw_it_cible"], P2b["kw_it"], 2, False),
        ("P2 Salle", "PUE", P2["pue"], CIBLE2["pue"], P2b["pue"], 2, False),
        ("P2 Salle", "Électricité de la salle (kWh/an)", P2["kwh_an"], P2["kwh_an_cible"], P2b["kwh_an"], 0, False),
        ("P3 Cloud", "Coût mensuel (€)", P3["cout"], c3_cible, P3b["cout"], 0, False),
        ("P3 Cloud", "Heures de hors-production par semaine", 168, 60, P3b["heures_horsprod"], 1, False),
        ("P3 Cloud", "Coût des ressources orphelines (€/mois)", P3["cout_orph"], 0, P3b["cout_orph"], 0, False),
        ("P3 Cloud", "Émissions mensuelles (kgCO2e)", P3["kg"], None, P3b["kg"], 1, False),
        ("P4 Site web", "Poids de la page d'accueil (Ko)", ko(acc0[0]), ko(acc1[0]), ko(acc1[0]), 1, False),
        ("P4 Site web", "Requêtes de la page d'accueil", acc0[1], acc1[1], acc1[1], 0, False),
        ("P4 Site web", "Score EcoIndex de la page d'accueil", acc0[3], acc1[3], acc1[3], 0, False),
    ]
    num = lambda x: isinstance(x, (int, float))
    f = lambda x, d, p: (pct(x, d) if p else fr(x, d)) if num(x) else "—"
    pv = lambda col, i: X("5-Preuve", f"{col}{5 + i}")
    V["rows_preuve"] = "\n    ".join(
        f'<tr><td>{per}</td><td>{ind}</td><td class="n">{f(pv("C", i), d, p)}</td><td class="n">{f(pv("D", i), d, p)}</td>'
        f'<td class="n">{f(pv("E", i), d, p)}</td><td class="n">{pct(pv("G", i), 0) if num(pv("G", i)) else "—"}</td><td>{5 + i}</td></tr>'
        for i, (per, ind, ba, ci, me, d, p) in enumerate(PVG))
    V.update(tracer_usages())
    V.update(OUTILS)
    T_ = P1["types"]
    V["rep_cout"] = fr(sum(sum(T_[t][k] for t in TYPES) * c for k, c in COUT_REP.items()))
    V["nb_srv"] = P2["hotes"] + P2["dedies"]
    V["hotes_cible"], V["w_hote_cible"] = CIBLE2["hotes"], CIBLE2["w_hote"]
    V["hotes_achetes"] = CIBLE2["hotes"] - P2["hotes"]
    V["dedies_utiles"] = P2["dedies_utiles"]
    V["srv_retires"] = P2["hotes"] + P2["dedies"] - CIBLE2["hotes"]
    V["zombies_noms"] = ", ".join(z[0] for z in ZOMBIES)
    V["w_zomb_kw"] = fr(P2["w_zombies"] / 1000, 2)
    V["imp_ind"], V["imp_ret"], V["ecr_ret"] = IMP_INDIVIDUELLES, CIBLE1["imp"], CIBLE1["ecr"]
    V.update(exemptes=EXEMPTES, imp_gard=IMP_GARDEES, dbl_ecr=DOUBLES_ECRANS, dbl_utiles=DOUBLES_UTILES, conf_base=CONF_BASE,
             conf_cible=pct(CONF_CIBLE, 0), capte_calc=pct((P1["non_conf"] - EXEMPTES) / P1["non_conf"]),
             nonconf_capt=P1["non_conf"] - EXEMPTES, reco_nb=RECO_NB, reco_nb6=RECO_NB + 30, reco6=pct(RECO6),
             d_ecr=ACHATS["Écran"][1], d_sm=ACHATS["Smartphone"][1], d_imp=ACHATS["Imprimante"][1])
    V["nb_postes"] = T_["Ordinateur portable"]["nb"] + T_["Ordinateur fixe"]["nb"]
    V["srv6"] = P2b["serveurs"]
    V["eco_autres"] = T_["Smartphone"]["nb"] + T_["Imprimante"]["nb"]
    V["part_it"] = fr(100 / P2["pue"])
    V["p2b_it"], V["p2b_tot"] = fr(P2b["kwh_it_7j"], 1), fr(P2b["kwh_tot_7j"], 1)
    wenr = OUTILS["wenr_kg"] * 450
    V["wenr_ratio_b"] = fr(wenr / (S[0]["b1"] + S[0]["b2"]), 1)
    V["wenr_ratio_h"] = fr(wenr / (S[1]["b1"] + S[1]["b2"]), 1)
    V["zomb_kwh"] = fr(X("1-Baseline", "B25") / 1000 * 8760 * X("1-Baseline", "B29"))
    V["zomb_eur"] = fr(X("1-Baseline", "B25") / 1000 * 8760 * X("1-Baseline", "B29") * X("2-Hypothèses", "B6"))
    html = (ICI / "pas-a-pas.modele.html").read_text(encoding="utf-8")
    manquants = sorted(set(re.findall(r"\{\{(\w+)\}\}", html)) - set(V))
    assert not manquants, f"Champs du modèle sans valeur : {manquants}"
    html = re.sub(r"\{\{(\w+)\}\}", lambda m: str(V[m.group(1)]), html)
    (TP / "pas-a-pas.html").write_text(html, encoding="utf-8")
    print("guide :", TP / "pas-a-pas.html", f"({len(V)} champs)")


rendre_guide()


# ================================================================ dossier correction (formateur)
def dossier_correction():
    """Écrit correction/ : corrigé détaillé (HTML), classeur corrigé, pièces intermédiaires de chaque étape."""
    import html as H
    import shutil
    from openpyxl import load_workbook
    COR = TP / "correction"
    COR.mkdir(exist_ok=True)
    shutil.copyfile(TP / "classeur-mission-corrige.xlsx", COR / "classeur-mission-corrige.xlsx")
    X = classeur_calcule()
    cor = load_workbook(TP / "classeur-mission-corrige.xlsx")
    app = load_workbook(TP / "classeur-mission-a-completer.xlsx")

    def nombre(v):
        try:
            import numpy as np
            if isinstance(v, np.generic):
                v = v.item()
        except Exception:
            pass
        return v

    def affiche(ws, ref):
        v = nombre(X(ws.title, ref))
        if v is None or (isinstance(v, str) and v.startswith("=")):
            return ""
        if isinstance(v, bool) or isinstance(v, str):
            return str(v)
        if not isinstance(v, (int, float)):
            return "" if "Empty" in type(v).__name__ else str(v)
        f = (ws[ref].number_format or "General").split(";")[0]
        if "%" in f:
            d = len(f.split(".")[1].rstrip("%")) if "." in f else 0
            return pct(v, d)
        if "0" in f and f != "General":
            d = len(re.sub(r"[^0]", "", f.split(".")[1])) if "." in f else 0
            return fr(v, d) + (" €" if "€" in f else "")
        if float(v).is_integer():
            return fr(v, 0)
        return fr(v, 3 if abs(v) < 1 else (2 if abs(v) < 100 else 1)).rstrip("0").rstrip(",")

    def saisies(ws):
        wa = app[ws.title]
        return {c.coordinate for row in ws.iter_rows() for c in row
                if c.value is not None and wa[c.coordinate].value is None}

    def entete(ws, cell, S):
        for r in range(cell.row - 1, 0, -1):
            v = ws.cell(r, cell.column).value
            co = ws.cell(r, cell.column).coordinate
            if co in S and (ws.title, cell.coordinate) not in {("1-Baseline", "B40")}:
                continue
            if isinstance(v, str) and not v.startswith("=") and r == cell.row - 1 - sum(1 for k in range(r + 1, cell.row) if ws.cell(k, cell.column).coordinate in S):
                return v
            return ""
            if v is None and ws.cell(r, 1).value is None:
                break
        return ""

    e = H.escape
    ETAPES = [("0-Cadrage", "Étape 0 · Cadrage"), ("1-Baseline", "Étape 1 · Baseline"), ("2-Hypothèses", "Étape 2 · Hypothèses"),
              ("3-Projection", "Étape 3 · Projection"), ("4-Traduction", "Étape 4 · Traduction : les douze solutions chiffrées"),
              ("5-Preuve", "Étape 5 · Preuve"), ("Synthèse", "Synthèse par interlocuteur"), ("6-Restitution", "Restitution")]
    corps, total_saisies = [], 0
    for nom, titre in ETAPES:
        ws = cor[nom]
        S = saisies(ws)
        total_saisies += len(S)
        corps.append(f'<h2 id="{e(nom)}">{e(titre)} <small>onglet {e(nom)}</small></h2>')
        if S:
            corps.append(f"<h3>Cellules à saisir : {len(S)}</h3><table><tr><th>Cellule</th><th>Ligne</th><th>Colonne</th><th>Valeur à saisir</th></tr>")
            for row in ws.iter_rows():
                for c in row:
                    if c.coordinate in S:
                        lig = ws.cell(c.row, 1).value if c.column > 1 else ""
                        if c.column > 2 and isinstance(ws.cell(c.row, 2).value, str) and not ws.cell(c.row, 2).value.startswith("=") and ws.cell(c.row, 2).coordinate not in S:
                            lig = f"{lig} — {ws.cell(c.row, 2).value}"
                        corps.append(f"<tr><td><code>{c.coordinate}</code></td><td>{e(str(lig or ''))}</td>"
                                     f"<td>{e(entete(ws, c, S))}</td><td class='s'>{e(affiche(ws, c.coordinate))}</td></tr>")
            corps.append("</table>")
        else:
            corps.append("<p>Aucune cellule à saisir : tout l'onglet est calculé à partir des précédents.</p>")
        corps.append("<h3>Onglet complet, avec les résultats calculés</h3><div class='f'><table class='o'><tr><th></th>"
                     + "".join(f"<th>{get_column_letter(k)}</th>" for k in range(1, ws.max_column + 1)) + "</tr>")
        for r in range(1, ws.max_row + 1):
            if all(ws.cell(r, k).value is None for k in range(1, ws.max_column + 1)):
                continue
            tds = []
            for k in range(1, ws.max_column + 1):
                c = ws.cell(r, k)
                cl = "s" if c.coordinate in S else ("c" if isinstance(c.value, str) and c.value.startswith("=") else "")
                tds.append(f"<td class='{cl}'>{e(affiche(ws, c.coordinate))}</td>")
            corps.append(f"<tr><th>{r}</th>{''.join(tds)}</tr>")
        corps.append("</table></div>")

    # ---- pièces intermédiaires : ce que chaque filtre du pas à pas doit laisser à l'écran
    def lire_csv(ch):
        with open(ch, encoding="utf-8-sig", newline="") as fh:
            L = list(csv.reader(fh, delimiter=";"))
        return L[0], L[1:]

    def f(x):
        return float(x.replace(",", ".")) if x.strip() else None

    pieces = []

    def piece(nom, entetes, lignes, etape, critere, sommes=()):
        tot = " ; ".join(f"{col} : {fr(sum(f(l[entetes.index(col)]) or 0 for l in lignes), d)}" for col, d in sommes)
        pieces.append((etape, nom, critere, len(lignes), tot, entetes, lignes))

    for etape, inv, srv, cloud, suf in (
            ("1", "03-inventaire-postes-2026-12.csv", "04-serveurs-salle-lyon.csv", "06-cloud-ressources-2026-11.csv", ""),
            ("5", "preuve-6-mois/inventaire-postes-2027-06.csv", "preuve-6-mois/serveurs-salle-lyon-2027-05.csv",
             "preuve-6-mois/cloud-ressources-2027-05.csv", "-a-6-mois")):
        h, L = lire_csv(CLIENT / inv)
        it, ist = h.index("Type"), h.index("Statut")
        prep = [[("PC portable" if v == "Ordinateur portable" else "PC fixe" if v == "Ordinateur fixe" else v) if k == it else v
                 for k, v in enumerate(l)] for l in L if l[ist] == "En service"]
        cpt = {}
        for l in prep:
            cpt[l[it]] = cpt.get(l[it], 0) + 1
        piece(("Inventaire des postes préparé pour EcoDiag" if etape == "1" else "Inventaire des postes à 6 mois, mêmes préparations"),
              ["Type", "Lignes"], [[k, str(v)] for k, v in cpt.items()], f"{etape}A" if etape == "1" else "5",
              "Statut = En service ; « Ordinateur portable » renommé « PC portable », « Ordinateur fixe » renommé « PC fixe »", [("Lignes", 0)])
        h, L = lire_csv(CLIENT / srv)
        icpu, imois = h.index("CPU moyen (%)"), h.index("Mois depuis la dernière connexion applicative")
        z = [l for l in L if f(l[icpu]) is not None and f(l[icpu]) < 3 and f(l[imois]) is not None and f(l[imois]) >= 12]
        piece("Serveurs zombies" + (" à 6 mois" if suf else ""), h, z, f"{etape}B" if etape == "1" else "5",
              "CPU moyen < 3 % et aucune connexion applicative depuis 12 mois ou plus", [("Puissance moyenne (W)", 0)])
        h, L = lire_csv(CLIENT / cloud)
        ienv, icpu, itag = h.index("Environnement"), h.index("CPU moyen (%)"), h.index("Propriétaire (tag)")
        som = [("Coût mensuel (€)", 0), ("Émissions mensuelles (kgCO2e)", 1)]
        et = f"{etape}C" if etape == "1" else "5"
        piece("Cloud : hors production" + (" à 6 mois" if suf else ""), h, [l for l in L if l[ienv] in ("recette", "dev")], et,
              "Environnement = recette ou dev", som + [("Heures facturées", 0)])
        piece("Cloud : production surdimensionnée" + (" à 6 mois" if suf else ""), h,
              [l for l in L if l[ienv] == "prod" and f(l[icpu]) is not None and f(l[icpu]) < 10], et,
              "Environnement = prod et CPU moyen < 10 %", som)
        piece("Cloud : ressources orphelines" + (" à 6 mois" if suf else ""), h, [l for l in L if not l[itag].strip()], et,
              "Propriétaire (tag) vide", som)

    tp = ""
    for a, b, c, d, t, ent, lig in pieces:
        nb = d if ent[0] != "Type" else sum(int(l[1]) for l in lig)
        tp += (f"<h3>Étape {e(a)} · {e(b)}</h3><p>Filtre : {e(c)}.<br><b>{nb} ligne{'s' if nb > 1 else ''}</b>"
               + (f" — {e(t)}" if t and ent[0] != "Type" else "") + "</p>")
        if lig:
            tp += ("<div class='f'><table><tr>" + "".join(f"<th>{e(x)}</th>" for x in ent) + "</tr>"
                   + "".join("<tr>" + "".join(f"<td>{e(x)}</td>" for x in l) + "</tr>" for l in lig) + "</table></div>")
    nav = "".join(f'<a href="#{e(n)}">{e(t.split(" : ")[0])}</a>' for n, t in ETAPES)
    page = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Corrigé détaillé — Mission HexaLog</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {{ font:15px/1.5 -apple-system,"Segoe UI",Roboto,sans-serif; color:#1d2b27; margin:0; background:#f6f4ee; }}
main {{ max-width:1180px; margin:0 auto; padding:24px 28px 80px; }}
h1 {{ font-size:28px; color:#1f5a4a; margin:8px 0 4px; }}
h2 {{ font-size:21px; color:#1f5a4a; border-top:2px solid #1f5a4a; padding-top:14px; margin:42px 0 8px; }}
h2 small {{ font-size:13px; font-weight:400; color:#5c6b66; margin-left:8px; }}
h3 {{ font-size:15px; margin:20px 0 6px; }}
nav {{ display:flex; flex-wrap:wrap; gap:6px; margin:14px 0; }}
nav a {{ background:#1f5a4a; color:#fff; text-decoration:none; padding:4px 10px; border-radius:4px; font-size:13px; }}
table {{ border-collapse:collapse; background:#fff; font-size:13.5px; margin:6px 0 10px; }}
th,td {{ border:1px solid #d5d9d3; padding:4px 8px; text-align:left; vertical-align:top; }}
th {{ background:#e9eee9; font-weight:600; }}
td.s {{ background:#fff3b8; font-weight:600; }}
td.c {{ background:#eaf3ee; }}
td.n {{ text-align:right; }}
.f {{ overflow-x:auto; }}
table.o td {{ max-width:330px; }}
.l span {{ display:inline-block; padding:1px 8px; border:1px solid #d5d9d3; margin-right:8px; }}
.av {{ background:#fdecea; border-left:4px solid #b3412f; padding:8px 12px; margin:12px 0; }}
</style></head><body><main>
<h1>Corrigé détaillé — Mission HexaLog</h1>
<p>Document du formateur. Il reprend, étape par étape, <b>les {total_saisies} cellules que l'apprenant doit saisir</b> dans <code>classeur-mission-a-completer.xlsx</code>, puis chaque onglet tel qu'il doit apparaître une fois rempli, résultats calculés compris. Les valeurs sont relues dans <code>classeur-mission-corrige.xlsx</code>, recalculé : ce document et le classeur ne peuvent pas diverger.</p>
<p class="l"><span style="background:#fff3b8">Cellule à saisir par l'apprenant</span><span style="background:#eaf3ee">Cellule calculée par le classeur</span><span>Texte fourni</span></p>
<div class="av">Ne distribuez pas ce dossier avant la fin du TP.</div>
<nav>{nav}<a href="#pieces">Résultats des filtres</a><a href="#outils">Résultats des outils</a></nav>
<h2>Contenu du dossier <small>correction/</small></h2>
<table><tr><th>Fichier</th><th>Contenu</th></tr>
<tr><td><code>corrige-detaille.html</code></td><td>Ce document</td></tr>
<tr><td><a href="classeur-mission-corrige.xlsx"><code>classeur-mission-corrige.xlsx</code></a></td><td>Le classeur de mission entièrement rempli, formules actives</td></tr>
</table>
{''.join(corps)}
<h2 id="pieces">Résultats des filtres <small>étapes 1 et 5</small></h2>
<p>Les lignes qui doivent rester à l'écran de l'apprenant après chaque filtre du pas à pas. Le nombre de lignes et les sommes sont ceux à saisir dans le classeur.</p>
{tp}
<h2 id="outils">Résultats affichés par les outils</h2>
<table><tr><th>Étape</th><th>Outil</th><th>Résultat attendu</th><th>Vérification du 8 décembre 2026</th></tr>
<tr><td>0</td><td>WeNR Light</td><td>{OUTILS["wenr_kg"]} kgCO2e par employé et par an</td><td>Exécuté</td></tr>
<tr><td>1A</td><td>Interface « Diagnostic de parc »</td><td>Valeurs des cellules B6:D10 et B12:B18 de l'onglet 1-Baseline</td><td>Exécuté</td></tr>
<tr><td>1A</td><td>EcoDiag, import de l'inventaire préparé (voir « Résultats des filtres »), durée de vie des PC fixes passée à 3 et des smartphones à 2, modèle d'imprimante « Laser à poser (&lt;40kg) »</td><td>{P1["nb"]} reconnus, 0 non reconnu ; {OUTILS["eco_total"]} kgCO2e/an = {OUTILS["eco_fab"]} + {OUTILS["eco_elec"]} ; {OUTILS["eco_kwh"]} kWh/an. Fabrication par ligne : PC fixes {OUTILS["eco_l_fix"]}, portables {OUTILS["eco_l_pt"]}, écrans {OUTILS["eco_l_ec"]}, smartphones {OUTILS["eco_l_sm"]}, imprimantes {OUTILS["eco_l_im"]}</td><td>Exécuté</td></tr>
<tr><td>1D</td><td>Rapport de mesure du site (robot)</td><td>Accueil : 15 718 Ko, 42 requêtes, 232 éléments, 66 C, 1,68 g. Suivi : 6 110 Ko, 28 requêtes, 20 102 éléments, 32 E, 2,36 g</td><td>Exécuté</td></tr>
<tr><td>1D</td><td>GreenIT-Analysis, Lighthouse</td><td>Pas de valeur de référence propre : comparer aux valeurs du robot</td><td>Non exécuté</td></tr>
<tr><td>2</td><td>Base Carbone, Datavizta, Impact CO2</td><td>Valeurs des cellules B5:C20 de l'onglet 2-Hypothèses</td><td>Exécuté</td></tr>
</table>
</main></body></html>"""
    (COR / "corrige-detaille.html").write_text(page, encoding="utf-8")
    print("correction :", COR, f"({total_saisies} cellules à saisir, {len(pieces)} résultats de filtres)")


dossier_correction()
