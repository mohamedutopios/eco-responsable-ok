"""Génère la simulation « parc de terminaux Hexalog » (données 100 % fictives).

Usage : python generer_simulation.py [chemin_sortie.xlsx]
Dépendance : openpyxl
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

random.seed(2026)
REF = date(2026, 12, 7)
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("simulation-parc-hexalog.xlsx")

# ---------- styles ----------
F = "Arial"
f_base = Font(name=F, size=10)
f_bold = Font(name=F, size=10, bold=True)
f_title = Font(name=F, size=16, bold=True, color="1F4E3D")
f_h2 = Font(name=F, size=12, bold=True, color="1F4E3D")
f_head = Font(name=F, size=10, bold=True, color="FFFFFF")
f_input = Font(name=F, size=10, color="0000FF")
f_note = Font(name=F, size=9, italic=True, color="555555")
fill_head = PatternFill("solid", fgColor="1F4E3D")
fill_calc = PatternFill("solid", fgColor="5B7F71")
fill_total = PatternFill("solid", fgColor="E3EFE9")
fill_input = PatternFill("solid", fgColor="FFF9D6")
thin = Side(style="thin", color="BBBBBB")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical="top")
center = Alignment(horizontal="center", vertical="center", wrap_text=True)


def put(ws, ref, value, font=f_base, fmt=None, fill=None, align=None, b=False):
    c = ws[ref]
    c.value = value
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if align:
        c.alignment = align
    if b:
        c.border = border
    return c


def header(ws, row, labels, col=1, fill=fill_head):
    for i, lab in enumerate(labels):
        put(ws, f"{get_column_letter(col + i)}{row}", lab, f_head, fill=fill, align=center, b=True)
    ws.row_dimensions[row].height = 42


def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def style_chart(ch):
    ch.roundedCorners = False
    ch.legend.overlay = False
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False


TYPES = ["Ordinateur portable", "Ordinateur fixe", "Écran", "Smartphone", "Imprimante"]
wb = Workbook()
BOA = Path(__file__).with_name("boavizta-facteurs.json")
AVEC_BOA = BOA.exists()  # facteurs BoaviztAPI disponibles (voir recuperer_boavizta.py)
SRC = "$B$21"  # cellule « Source des facteurs » de l'onglet Hypothèses

# =====================================================================
# Hypothèses
# =====================================================================
hy = wb.active
hy.title = "Hypothèses"
put(hy, "A1", "Hypothèses de calcul", f_title)
put(hy, "A2", "Cellules en bleu sur fond jaune = paramètres modifiables. Tout le classeur se recalcule.", f_note)
header(hy, 4, ["Type d'équipement", "Fabrication neuf retenue (kgCO2e)", "Prix neuf (€ HT)",
               "Durée de renouvellement actuelle (ans)", "Durée cible (ans)",
               "Puissance en usage (W)", "Puissance allumé inactif (W)",
               "Puissance veille / éteint (W)", "Heures d'usage par jour ouvré"])
HYP = {  # fab, prix, durée act, durée cible, P actif, P inactif, P veille, h/j
    "Ordinateur portable": (250, 1100, 3, 5, 30, 12, 1, 7),
    "Ordinateur fixe": (280, 800, 4, 6, 70, 45, 2, 7),
    "Écran": (250, 220, 5, 8, 25, 20, 0.5, 7),
    "Smartphone": (70, 550, 2, 4, 3, 1, 0.5, 4),
    "Imprimante": (150, 400, 5, 7, 400, 30, 3, 0.5),
}
for i, t in enumerate(TYPES):
    r = 5 + i
    put(hy, f"A{r}", t, f_bold, b=True)
    for j, v in enumerate(HYP[t]):
        if j == 0:  # fabrication : ordre de grandeur en K, valeur retenue (selon la source) en B
            put(hy, f"K{r}", v, f_input, "#,##0", fill_input, b=True)
            put(hy, f"B{r}", f'=IF({SRC}="BoaviztAPI",BoaviztAPI!C{r},K{r})' if AVEC_BOA else f"=K{r}",
                fmt="#,##0.0", b=True)
            continue
        put(hy, f"{get_column_letter(2 + j)}{r}", v, f_input, fill=fill_input, b=True,
            fmt="#,##0.0" if isinstance(v, float) else "#,##0")
put(hy, "A10", "Ordres de grandeur pédagogiques (fabrication, distribution et fin de vie confondues). "
    "Pour une étude réelle : remplacer par les valeurs de la Base Empreinte ADEME, de Boavizta "
    "ou des fiches PCF des constructeurs.", f_note)

header(hy, 12, ["Paramètre global", "Valeur", "Commentaire"])
GLOB = [
    ("Date de référence de l'inventaire", REF, "DD/MM/YYYY", "Date d'extraction fictive de l'inventaire GLPI."),
    ("Facteur d'émission électricité (kgCO2e/kWh)", 0.052, "0.000",
     "Ordre de grandeur du mix France. À vérifier dans la Base Empreinte ADEME."),
    ("Prix de l'électricité (€/kWh)", 0.20, "0.00", "Hypothèse tarif professionnel."),
    ("Jours ouvrés par an", 220, "0", "Hypothèse."),
    ("Fabrication imputée à un reconditionné (part du neuf)", 0.20, "0%",
     "Hypothèse : seuls le reconditionnement et la logistique sont imputés au second utilisateur."),
    ("Décote de prix d'un reconditionné", 0.35, "0%", "Hypothèse de marché."),
    ("Seuil de santé batterie (%)", 70, "0", "En dessous : remplacement de batterie recommandé."),
    ("RAM minimale (Go)", 8, "0", "En dessous : ajout de RAM recommandé."),
]
for i, (lab, v, fmt, com) in enumerate(GLOB):
    r = 13 + i
    put(hy, f"A{r}", lab, f_bold, b=True)
    put(hy, f"B{r}", v, f_input, fmt=fmt, fill=fill_input, b=True)
    put(hy, f"C{r}", com, f_note)
header(hy, 4, ["Fabrication neuf — ordre de grandeur (kgCO2e)"], col=11)
put(hy, "A21", "Source des facteurs", f_bold, b=True)
put(hy, "B21", "BoaviztAPI" if AVEC_BOA else "Ordres de grandeur", f_input, fill=fill_input, b=True)
put(hy, "C21", "Choisir « BoaviztAPI » ou « Ordres de grandeur » : fabrication et facteur électricité "
    "de tout le classeur suivent ce choix." if AVEC_BOA else
    "Onglet BoaviztAPI absent : lancer recuperer_boavizta.py puis régénérer pour activer ce choix.", f_note)
put(hy, "A22", "Facteur électricité — ordre de grandeur (kgCO2e/kWh)", f_bold, b=True)
put(hy, "B22", 0.052, f_input, "0.000", fill_input, b=True)
put(hy, "C22", "Ordre de grandeur du mix France. À vérifier dans la Base Empreinte ADEME.", f_note)
put(hy, "B14", f'=IF({SRC}="BoaviztAPI",BoaviztAPI!$G$5,$B$22)' if AVEC_BOA else "=$B$22", f_base, "0.000", b=True)
hy["B14"].fill = PatternFill(fill_type=None)
put(hy, "C14", "Valeur retenue, selon la source des facteurs choisie ligne 21.", f_note)
if AVEC_BOA:
    dv = DataValidation(type="list", formula1='"BoaviztAPI,Ordres de grandeur"', allow_blank=False)
    hy.add_data_validation(dv)
    dv.add("B21")
widths(hy, [46, 16, 14, 18, 14, 14, 16, 16, 16, 3, 20])
G_REF, G_FE, G_KWH, G_JOURS, G_RECO, G_DECOTE, G_BATT, G_RAM = (f"'Hypothèses'!$B${13 + i}" for i in range(8))
H_TYPES = "'Hypothèses'!$A$5:$A$9"


def hyp(col, cell):
    """Valeur d'hypothèse (colonne col) pour le type situé dans `cell`."""
    return f"INDEX('Hypothèses'!${col}$5:${col}$9,MATCH({cell},{H_TYPES},0))"


# =====================================================================
# Inventaire (export fictif de type GLPI)
# =====================================================================
inv = wb.create_sheet("Inventaire")
COLS = ["ID", "Nom", "Type", "Marque", "Modèle", "N° de série", "Site", "Service", "Affectation",
        "Date d'achat", "État à l'achat", "RAM (Go)", "Stockage", "Santé batterie (%)",
        "Veille conforme", "Statut"]
CALC = ["Âge (ans)", "Fabrication (kgCO2e)", "Fabrication annualisée (kgCO2e/an)",
        "Conso actuelle (kWh/an)", "Conso si veille conforme (kWh/an)", "Usage (kgCO2e/an)",
        "Empreinte annuelle (kgCO2e/an)", "Recommandation"]
header(inv, 1, COLS)
header(inv, 1, CALC, col=len(COLS) + 1, fill=fill_calc)

SITES = [("Lyon", "LYO", 0.6), ("Nantes", "NAN", 0.25), ("Lille", "LIL", 0.15)]
SERVICES = ["Direction", "Commercial", "Exploitation logistique", "Comptabilité", "RH", "DSI", "Service client"]
CATALOG = {
    "Ordinateur portable": ("PRT", 62, (0, 4.8, 1.2),
                            [("Novatek", "Novabook 14"), ("Orion", "Trailbook 13"), ("Kestrel", "K-Lite 15")]),
    "Ordinateur fixe": ("FIX", 26, (0.2, 7, 2.2),
                        [("Novatek", "Novastation Mini"), ("Orion", "Deskline 500")]),
    "Écran": ("ECR", 96, (0, 7.5, 2.2),
              [("Lumio", "View 24"), ("Lumio", "View 27"), ("Orion", "Panel 22")]),
    "Smartphone": ("TEL", 42, (0, 3.2, 1),
                   [("Kestrel", "K-Phone"), ("Novatek", "Pocket S")]),
    "Imprimante": ("IMP", 12, (0.5, 8, 3.5),
                   [("Printavia", "L310 (individuelle)"), ("Printavia", "MFP 5500 (partagée)")]),
}
VEILLE_OK = {"Ordinateur portable": 0.6, "Ordinateur fixe": 0.4, "Écran": 0.45, "Imprimante": 0.5}

rows = []
n = 0
for t in TYPES:
    code, count, (lo, hi, mode), models = CATALOG[t]
    for k in range(1, count + 1):
        n += 1
        site, scode, _ = random.choices(SITES, weights=[s[2] for s in SITES])[0]
        age = random.triangular(lo, hi, mode)
        achat = REF - timedelta(days=int(age * 365.25))
        marque, modele = random.choice(models)
        if t != "Imprimante":
            modele = f"{modele} G{max(1, 6 - int(age // 1.5))}"
        ram = stock = batt = None
        if t in ("Ordinateur portable", "Ordinateur fixe"):
            ram = random.choices([4, 8, 16, 32], weights=[30, 40, 25, 5] if age > 2.5 else [3, 42, 45, 10])[0]
            p_hdd = (0.5 if age > 3 else 0.1) if t == "Ordinateur fixe" else (0.25 if age > 3.5 else 0)
            stock = "HDD" if random.random() < p_hdd else "SSD"
        if t in ("Ordinateur portable", "Smartphone"):
            batt = max(48, min(100, round(100 - age * (9 if t == "Ordinateur portable" else 12) + random.uniform(-8, 6))))
        veille = "N/A" if t == "Smartphone" else ("Oui" if random.random() < VEILLE_OK[t] else "Non")
        x = random.random()
        statut = "En service" if x < 0.92 else ("En stock" if x < 0.97 else "À réformer")
        if t in ("Imprimante", "Écran") or statut != "En service":
            affect = "Partagé" if statut == "En service" else "Non affecté"
        else:
            affect = f"U-{random.randint(1, 120):04d}"
        rows.append([
            f"HXL-{n:04d}", f"{scode}-{code}-{k:03d}", t, marque, modele,
            f"{marque[:2].upper()}{random.randint(10**7, 10**8 - 1)}", site,
            "DSI" if statut != "En service" else random.choice(SERVICES), affect, achat,
            "Reconditionné" if random.random() < 0.07 else "Neuf", ram, stock, batt, veille, statut,
        ])

for i, row in enumerate(rows):
    r = i + 2
    for j, v in enumerate(row):
        c = put(inv, f"{get_column_letter(j + 1)}{r}", v)
        if j == 9:
            c.number_format = "DD/MM/YYYY"
    hors = f"IF($O{r}=\"Non\",{hyp('G', f'$C{r}')},{hyp('H', f'$C{r}')})"
    h_an = f"{G_JOURS}*{hyp('I', f'$C{r}')}"
    conso = "IF($P{r}<>\"En service\",0,({h}*{pa}+(8760-{h})*{ph})/1000)"
    put(inv, f"Q{r}", f"=ROUND(({G_REF}-J{r})/365.25,1)", fmt="0.0")
    put(inv, f"R{r}", f"={hyp('B', f'$C{r}')}*IF(K{r}=\"Reconditionné\",{G_RECO},1)", fmt="#,##0")
    put(inv, f"S{r}", f"=IF(P{r}=\"En service\",R{r}/{hyp('D', f'$C{r}')},0)", fmt="#,##0.0")
    put(inv, f"T{r}", "=" + conso.format(r=r, h=h_an, pa=hyp('F', f'$C{r}'), ph=hors), fmt="#,##0.0")
    put(inv, f"U{r}", "=" + conso.format(r=r, h=h_an, pa=hyp('F', f'$C{r}'), ph=hyp('H', f'$C{r}')), fmt="#,##0.0")
    put(inv, f"V{r}", f"=T{r}*{G_FE}", fmt="#,##0.0")
    put(inv, f"W{r}", f"=S{r}+V{r}", fmt="#,##0.0")
    put(inv, f"X{r}",
        f"=IF(P{r}<>\"En service\",\"Sortir du stock : réaffecter, donner ou recycler\","
        f"IF(AND(OR(C{r}=\"Ordinateur portable\",C{r}=\"Smartphone\"),N{r}<>\"\",N{r}<{G_BATT}),\"Remplacer la batterie\","
        f"IF(M{r}=\"HDD\",\"Passer en SSD\","
        f"IF(AND(L{r}<>\"\",L{r}<{G_RAM}),\"Ajouter de la RAM\","
        f"IF(Q{r}>={hyp('E', f'$C{r}')},\"En fin de cycle : réemploi interne ou don\",\"Conserver\")))))")
LAST = len(rows) + 1
inv.freeze_panes = "C2"
inv.auto_filter.ref = f"A1:X{LAST}"
widths(inv, [10, 13, 19, 10, 22, 13, 8, 21, 12, 12, 14, 8, 9, 10, 9, 11, 8, 12, 13, 12, 13, 11, 13, 44])


def rng(col):
    return f"Inventaire!${col}$2:${col}${LAST}"


# =====================================================================
# Diagnostic (logique EcoDiag : inventaire x facteurs)
# =====================================================================
dg = wb.create_sheet("Diagnostic")
put(dg, "A1", "Étape 2 — Diagnostic d'empreinte du parc", f_title)
put(dg, "A2", "Même logique qu'EcoDiag ou WeNR : quantités de l'inventaire × facteurs d'impact. "
    "Périmètre : équipements en service.", f_note)
header(dg, 4, ["Type d'équipement", "Nb en service", "Âge moyen (ans)", "Fabrication totale (kgCO2e)",
               "Fabrication annualisée (kgCO2e/an)", "Consommation (kWh/an)", "Usage (kgCO2e/an)",
               "Empreinte annuelle (kgCO2e/an)", "Part de l'empreinte", "Part de la fabrication"])
for i, t in enumerate(TYPES):
    r = 5 + i
    crit = f"{rng('C')},$A{r},{rng('P')},\"En service\""
    put(dg, f"A{r}", t, f_bold, b=True)
    put(dg, f"B{r}", f"=COUNTIFS({crit})", fmt="#,##0", b=True)
    put(dg, f"C{r}", f"=AVERAGEIFS({rng('Q')},{crit})", fmt="0.0", b=True)
    put(dg, f"D{r}", f"=SUMIFS({rng('R')},{crit})", fmt="#,##0", b=True)
    put(dg, f"E{r}", f"=SUMIFS({rng('S')},{crit})", fmt="#,##0", b=True)
    put(dg, f"F{r}", f"=SUMIFS({rng('T')},{crit})", fmt="#,##0", b=True)
    put(dg, f"G{r}", f"=SUMIFS({rng('V')},{crit})", fmt="#,##0", b=True)
    put(dg, f"H{r}", f"=E{r}+G{r}", fmt="#,##0", b=True)
    put(dg, f"I{r}", f"=H{r}/$H$10", fmt="0.0%", b=True)
    put(dg, f"J{r}", f"=E{r}/H{r}", fmt="0.0%", b=True)
put(dg, "A10", "Total parc", f_bold, fill=fill_total, b=True)
for col in "BDEFGH":
    put(dg, f"{col}10", f"=SUM({col}5:{col}9)", f_bold, "#,##0", fill_total, b=True)
put(dg, "C10", f"=AVERAGEIFS({rng('Q')},{rng('P')},\"En service\")", f_bold, "0.0", fill_total, b=True)
put(dg, "I10", "=SUM(I5:I9)", f_bold, "0.0%", fill_total, b=True)
put(dg, "J10", "=E10/H10", f_bold, "0.0%", fill_total, b=True)

put(dg, "A13", "Constats clés", f_h2)
header(dg, 14, ["Constat", "Valeur", "Lecture"])
CONSTATS = [
    ("Part de la fabrication dans l'empreinte annuelle", "=J10", "0.0%",
     "Le levier principal est la durée de vie, pas l'énergie."),
    ("Équipements dormants (en stock ou à réformer)",
     f"=COUNTIF({rng('P')},\"En stock\")+COUNTIF({rng('P')},\"À réformer\")", "0",
     "À réaffecter, donner ou orienter vers une filière DEEE."),
    ("Équipements en service ayant dépassé la durée cible",
     f"=COUNTIF({rng('X')},\"En fin de cycle*\")", "0", "Candidats au réemploi interne ou au don."),
    ("Machines prolongeables par une réparation simple",
     f"=COUNTIF({rng('X')},\"Remplacer la batterie\")+COUNTIF({rng('X')},\"Passer en SSD\")"
     f"+COUNTIF({rng('X')},\"Ajouter de la RAM\")", "0", "Batterie, SSD ou RAM : voir l'action A3."),
    ("Équipements non conformes à la politique de veille",
     f"=COUNTIFS({rng('O')},\"Non\",{rng('P')},\"En service\")", "0", "Cible de l'action A4 (GPO / MDM)."),
    ("Électricité évitable par la mise en veille (kWh/an)",
     f"=SUM({rng('T')})-SUM({rng('U')})", "#,##0", "Consommation des appareils laissés allumés nuits et week-ends."),
]
for i, (lab, f, fmt, lec) in enumerate(CONSTATS):
    r = 15 + i
    put(dg, f"A{r}", lab, f_bold, b=True)
    put(dg, f"B{r}", f, fmt=fmt, b=True)
    put(dg, f"C{r}", lec, f_note)

put(dg, "A23", "Répartition par site", f_h2)
header(dg, 24, ["Site", "Nb en service", "Empreinte annuelle (kgCO2e/an)", "kgCO2e/an par équipement"])
for i, (s, _, _) in enumerate(SITES):
    r = 25 + i
    crit = f"{rng('G')},$A{r},{rng('P')},\"En service\""
    put(dg, f"A{r}", s, f_bold, b=True)
    put(dg, f"B{r}", f"=COUNTIFS({crit})", fmt="#,##0", b=True)
    put(dg, f"C{r}", f"=SUMIFS({rng('W')},{crit})", fmt="#,##0", b=True)
    put(dg, f"D{r}", f"=IF(B{r}=0,0,C{r}/B{r})", fmt="0.0", b=True)
widths(dg, [48, 14, 14, 17, 18, 16, 14, 17, 13, 13])

ch = BarChart()
ch.type, ch.grouping, ch.overlap = "col", "stacked", 100
ch.title = "Empreinte annuelle par type : fabrication et usage (kgCO2e/an)"
ch.add_data(Reference(dg, min_col=5, min_row=4, max_row=9), titles_from_data=True)
ch.add_data(Reference(dg, min_col=7, min_row=4, max_row=9), titles_from_data=True)
ch.set_categories(Reference(dg, min_col=1, min_row=5, max_row=9))
ch.series[0].graphicalProperties.solidFill = "1F4E3D"
ch.series[1].graphicalProperties.solidFill = "E0A030"
ch.legend.position = "b"
ch.height, ch.width = 9, 20
style_chart(ch)
dg.add_chart(ch, "A30")

# =====================================================================
# Actions (choisies avec le guide MiNumEco)
# =====================================================================
ac = wb.create_sheet("Actions")
put(ac, "A1", "Étape 3 — Plan d'actions chiffré", f_title)
put(ac, "A2", "Actions tirées des thèmes du guide de bonnes pratiques numérique responsable (MiNumEco / DINUM). "
    "Synthèse en haut, détail des calculs en dessous.", f_note)
header(ac, 4, ["N°", "Action", "Levier", "Gain (kgCO2e/an)", "Gain (€/an)", "Coût de mise en œuvre (€)",
               "Effort", "Rang (gain CO2)", "Thème du guide MiNumEco"])
# lignes de détail (fixées ici, utilisées par la synthèse)
A1, A2, A3, A4, A5 = 15, 26, 39, 53, 64
SYN = [
    ("A1", "Allonger la durée de renouvellement jusqu'à la durée cible", "Durée de vie",
     f"=G{A1 + 7}", f"=H{A1 + 7}", 0, "Moyen", "Stratégie et gouvernance / Achats"),
    ("A2", "Acheter une part de matériel reconditionné", "Réemploi",
     f"=C{A2 + 11}", f"=D{A2 + 11}", 0, "Faible", "Achats responsables"),
    ("A3", "Réparer : batteries, SSD, RAM (moyen de réaliser A1)", "Durée de vie",
     f"=E{A3 + 9}", f"=E{A3 + 10}", f"=F{A3 + 5}", "Faible", "Durée de vie des équipements"),
    ("A4", "Déployer la politique de veille et d'extinction (GPO / MDM)", "Gestion d'énergie",
     f"=B{A4 + 6}", f"=B{A4 + 7}", f"=B{A4 + 8}", "Faible", "Usages et poste de travail"),
    ("A5", "Mutualiser imprimantes et écrans secondaires", "Gestion d'énergie",
     f"=C{A5 + 6}", f"=D{A5 + 6}", 0, "Moyen", "Usages et poste de travail"),
]
for i, (num, act, lev, g, e, cout, eff, theme) in enumerate(SYN):
    r = 5 + i
    put(ac, f"A{r}", num, f_bold, b=True)
    put(ac, f"B{r}", act, b=True, align=wrap)
    put(ac, f"C{r}", lev, b=True)
    put(ac, f"D{r}", g, fmt="#,##0", b=True)
    put(ac, f"E{r}", e, fmt="#,##0", b=True)
    if isinstance(cout, str):
        put(ac, f"F{r}", cout, fmt="#,##0", b=True)
    else:
        put(ac, f"F{r}", cout, f_input, "#,##0", fill_input, b=True)
    put(ac, f"G{r}", eff, f_input, fill=fill_input, b=True)
    put(ac, f"H{r}", f"=RANK(D{r},$D$5:$D$9)", fmt="0", b=True)
    put(ac, f"I{r}", theme, b=True, align=wrap)
put(ac, "B10", "Total cumulable (A1 + A2 + A4 + A5)", f_bold, fill=fill_total, b=True)
for col in "DEF":
    put(ac, f"{col}10", f"={col}5+{col}6+{col}8+{col}9", f_bold, "#,##0", fill_total, b=True)
put(ac, "B11", "Réduction de l'empreinte annuelle du parc", f_bold, fill=fill_total, b=True)
put(ac, "D11", "=D10/Diagnostic!H10", f_bold, "0.0%", fill_total, b=True)
put(ac, "B12", "A3 est exclue du total : ses gains sont déjà comptés dans A1, dont elle est le moyen pratique. "
    "Les gains de A1 sont atteints en régime stable, une fois la nouvelle durée appliquée à tout le parc.", f_note)

# --- A1
put(ac, f"A{A1}", "A1 — Allonger la durée de renouvellement", f_h2)
header(ac, A1 + 1, ["Type", "Nb en service", "Fabrication totale (kgCO2e)", "Valeur à neuf (€)",
                    "Durée actuelle (ans)", "Durée cible (ans)", "Gain (kgCO2e/an)", "Gain budget (€/an)"])
for i, t in enumerate(TYPES):
    r = A1 + 2 + i
    put(ac, f"A{r}", t, f_bold, b=True)
    put(ac, f"B{r}", f"=Diagnostic!B{5 + i}", fmt="#,##0", b=True)
    put(ac, f"C{r}", f"=Diagnostic!D{5 + i}", fmt="#,##0", b=True)
    put(ac, f"D{r}", f"=B{r}*{hyp('C', f'$A{r}')}", fmt="#,##0", b=True)
    put(ac, f"E{r}", f"={hyp('D', f'$A{r}')}", fmt="0.0", b=True)
    put(ac, f"F{r}", f"={hyp('E', f'$A{r}')}", fmt="0.0", b=True)
    put(ac, f"G{r}", f"=C{r}*(1/E{r}-1/F{r})", fmt="#,##0", b=True)
    put(ac, f"H{r}", f"=D{r}*(1/E{r}-1/F{r})", fmt="#,##0", b=True)
rt = A1 + 7
put(ac, f"A{rt}", "Total", f_bold, fill=fill_total, b=True)
for col in "BCDGH":
    put(ac, f"{col}{rt}", f"=SUM({col}{A1 + 2}:{col}{A1 + 6})", f_bold, "#,##0", fill_total, b=True)
put(ac, f"A{rt + 1}", "Les durées se modifient dans l'onglet Hypothèses.", f_note)

# --- A2
put(ac, f"A{A2}", "A2 — Acheter du reconditionné", f_h2)
put(ac, f"A{A2 + 1}", "Part de reconditionné visée dans les achats", f_bold, b=True)
put(ac, f"B{A2 + 1}", 0.30, f_input, "0%", fill_input, b=True)
put(ac, f"A{A2 + 2}", "Part de reconditionné actuelle dans le parc", f_bold, b=True)
put(ac, f"B{A2 + 2}", "=Indicateurs!B6", fmt="0.0%", b=True)
put(ac, f"A{A2 + 3}", "Progression retenue", f_bold, b=True)
put(ac, f"B{A2 + 3}", f"=MAX(0,B{A2 + 1}-B{A2 + 2})", fmt="0.0%", b=True)
header(ac, A2 + 5, ["Type", "Achats annuels à la durée cible (unités)", "Gain (kgCO2e/an)", "Gain budget (€/an)"])
for i, t in enumerate(TYPES):
    r = A2 + 6 + i
    put(ac, f"A{r}", t, f_bold, b=True)
    put(ac, f"B{r}", f"=Diagnostic!B{5 + i}/{hyp('E', f'$A{r}')}", fmt="0.0", b=True)
    put(ac, f"C{r}", f"=B{r}*{hyp('B', f'$A{r}')}*$B${A2 + 3}*(1-{G_RECO})", fmt="#,##0", b=True)
    put(ac, f"D{r}", f"=B{r}*{hyp('C', f'$A{r}')}*$B${A2 + 3}*{G_DECOTE}", fmt="#,##0", b=True)
rt = A2 + 11
put(ac, f"A{rt}", "Total", f_bold, fill=fill_total, b=True)
put(ac, f"B{rt}", f"=SUM(B{A2 + 6}:B{A2 + 10})", f_bold, "0.0", fill_total, b=True)
for col in "CD":
    put(ac, f"{col}{rt}", f"=SUM({col}{A2 + 6}:{col}{A2 + 10})", f_bold, "#,##0", fill_total, b=True)

# --- A3
put(ac, f"A{A3}", "A3 — Réparer plutôt que remplacer", f_h2)
header(ac, A3 + 1, ["Opération", "Portables", "Fixes", "Smartphones", "Coût unitaire (€)", "Coût total (€)"])
OPS = [("Remplacer la batterie", 90), ("Passer en SSD", 70), ("Ajouter de la RAM", 45)]
T3 = ["Ordinateur portable", "Ordinateur fixe", "Smartphone"]
for i, (op, cu) in enumerate(OPS):
    r = A3 + 2 + i
    put(ac, f"A{r}", op, f_bold, b=True)
    for j, t in enumerate(T3):
        put(ac, f"{'BCD'[j]}{r}", f"=COUNTIFS({rng('X')},$A{r},{rng('C')},\"{t}\")", fmt="0", b=True)
    put(ac, f"E{r}", cu, f_input, "#,##0", fill_input, b=True)
    put(ac, f"F{r}", f"=SUM(B{r}:D{r})*E{r}", fmt="#,##0", b=True)
put(ac, f"A{A3 + 5}", "Total", f_bold, fill=fill_total, b=True)
for col in "BCD":
    put(ac, f"{col}{A3 + 5}", f"=SUM({col}{A3 + 2}:{col}{A3 + 4})", f_bold, "0", fill_total, b=True)
put(ac, f"F{A3 + 5}", f"=SUM(F{A3 + 2}:F{A3 + 4})", f_bold, "#,##0", fill_total, b=True)
header(ac, A3 + 7, ["Effet de la prolongation", "Portables", "Fixes", "Smartphones", "Total"])
put(ac, f"A{A3 + 8}", "Machines prolongées", f_bold, b=True)
put(ac, f"A{A3 + 9}", "Fabrication évitée (kgCO2e/an)", f_bold, b=True)
put(ac, f"A{A3 + 10}", "Renouvellement évité (€/an)", f_bold, b=True)
for j, t in enumerate(T3):
    col = "BCD"[j]
    tq = f'"{t}"'
    put(ac, f"{col}{A3 + 8}", f"={col}{A3 + 5}", fmt="0", b=True)
    put(ac, f"{col}{A3 + 9}", f"={col}{A3 + 8}*{hyp('B', tq)}/{hyp('D', tq)}", fmt="#,##0", b=True)
    put(ac, f"{col}{A3 + 10}", f"={col}{A3 + 8}*{hyp('C', tq)}/{hyp('D', tq)}", fmt="#,##0", b=True)
for k in (8, 9, 10):
    put(ac, f"E{A3 + k}", f"=SUM(B{A3 + k}:D{A3 + k})", f_bold, "#,##0", fill_total, b=True)
put(ac, f"A{A3 + 11}", "Hypothèse : chaque réparation évite un remplacement anticipé ; le gain annuel vaut "
    "fabrication (ou prix) du neuf ÷ durée de renouvellement actuelle, pendant la prolongation.", f_note)

# --- A4
put(ac, f"A{A4}", "A4 — Politique de veille et d'extinction", f_h2)
header(ac, A4 + 1, ["Grandeur", "Valeur"])
L4 = [
    ("Équipements non conformes", "=Diagnostic!B19", "0", False),
    ("Consommation actuelle (kWh/an)", f"=SUM({rng('T')})", "#,##0", False),
    ("Consommation si 100 % conformes (kWh/an)", f"=SUM({rng('U')})", "#,##0", False),
    ("Gain (kWh/an)", f"=B{A4 + 3}-B{A4 + 4}", "#,##0", False),
    ("Gain (kgCO2e/an)", f"=B{A4 + 5}*{G_FE}", "#,##0", False),
    ("Gain (€/an)", f"=B{A4 + 5}*{G_KWH}", "#,##0", False),
    ("Coût de mise en œuvre (€) — 2 jours de paramétrage", 1200, "#,##0", True),
]
for i, (lab, v, fmt, is_in) in enumerate(L4):
    r = A4 + 2 + i
    put(ac, f"A{r}", lab, f_bold, b=True)
    put(ac, f"B{r}", v, f_input if is_in else f_base, fmt, fill_input if is_in else None, b=True)

# --- A5
put(ac, f"A{A5}", "A5 — Mutualisation", f_h2)
header(ac, A5 + 1, ["Équipement retiré sans remplacement", "Unités", "Gain (kgCO2e/an)", "Gain (€/an)"])
for i, (lab, t, q, drow) in enumerate([("Imprimantes individuelles", "Imprimante", 5, 9),
                                       ("Écrans secondaires", "Écran", 15, 7)]):
    r = A5 + 2 + i
    tq = f'"{t}"'
    kwh = f"Diagnostic!F{drow}/Diagnostic!B{drow}"
    put(ac, f"A{r}", lab, f_bold, b=True)
    put(ac, f"B{r}", q, f_input, "0", fill_input, b=True)
    put(ac, f"C{r}", f"=B{r}*({hyp('B', tq)}/{hyp('D', tq)}+{kwh}*{G_FE})", fmt="#,##0", b=True)
    put(ac, f"D{r}", f"=B{r}*({hyp('C', tq)}/{hyp('D', tq)}+{kwh}*{G_KWH})", fmt="#,##0", b=True)
put(ac, f"A{A5 + 6}", "Total", f_bold, fill=fill_total, b=True)
for col in "BCD":
    put(ac, f"{col}{A5 + 6}", f"=SUM({col}{A5 + 2}:{col}{A5 + 3})", f_bold, "#,##0", fill_total, b=True)
put(ac, f"A{A5 + 7}", "Gain par unité = fabrication et prix annualisés + consommation moyenne du type.", f_note)
widths(ac, [44, 44, 22, 18, 16, 20, 14, 14, 34])
ac.column_dimensions["A"].width = 44

ch = BarChart()
ch.type = "bar"
ch.title = "Gain annuel par action (kgCO2e/an)"
ch.add_data(Reference(ac, min_col=4, min_row=4, max_row=9), titles_from_data=True)
ch.set_categories(Reference(ac, min_col=1, min_row=5, max_row=9))
ch.series[0].graphicalProperties.solidFill = "1F4E3D"
ch.legend.position = "b"
ch.height, ch.width = 8, 16
style_chart(ch)
ac.add_chart(ch, "K4")

# =====================================================================
# Indicateurs
# =====================================================================
ki = wb.create_sheet("Indicateurs")
put(ki, "A1", "Étape 4 — Indicateurs de suivi", f_title)
put(ki, "A2", "Trois indicateurs calculés depuis l'inventaire, à relever tous les six mois.", f_note)
header(ki, 4, ["Indicateur", "Valeur actuelle (T0)", "Cible", "Statut", "Mode de calcul"])
es = f"{rng('P')},\"En service\""
KPI = [
    ("Âge moyen du parc en service (ans)", f"=AVERAGEIFS({rng('Q')},{es})", 3.0, "0.0",
     "Moyenne des âges. En régime stable, vaut environ la moitié de la durée de vie : une cible de 3 ans "
     "correspond à des équipements gardés 6 ans en moyenne."),
    ("Part de matériel reconditionné", f"=COUNTIFS({rng('K')},\"Reconditionné\",{es})/COUNTIFS({es})", 0.20, "0.0%",
     "Équipements achetés reconditionnés ÷ équipements en service. Repère : 20 % visés par la loi AGEC "
     "pour les acheteurs publics."),
    ("Taux de conformité à la politique de veille",
     f"=COUNTIFS({rng('O')},\"Oui\",{es})/(COUNTIFS({rng('O')},\"Oui\",{es})+COUNTIFS({rng('O')},\"Non\",{es}))",
     0.95, "0.0%", "Équipements conformes ÷ équipements concernés (hors smartphones), d'après les rapports MDM."),
]
for i, (lab, f, cible, fmt, mode) in enumerate(KPI):
    r = 5 + i
    put(ki, f"A{r}", lab, f_bold, b=True, align=wrap)
    put(ki, f"B{r}", f, f_bold, fmt, b=True)
    put(ki, f"C{r}", cible, f_input, fmt, fill_input, b=True)
    put(ki, f"D{r}", f"=IF(B{r}>=C{r},\"Atteint\",\"À améliorer\")", b=True)
    put(ki, f"E{r}", mode, f_note, align=wrap)
    ki.row_dimensions[r].height = 44

put(ki, "A10", "Trajectoire simulée sur 24 mois", f_h2)
header(ki, 11, ["Indicateur", "T0", "T+6 mois", "T+12 mois", "T+18 mois", "T+24 mois", "Cible"])
TRAJ = [(0.15, 0.35, 0.6, 0.85), (0.03, 0.07, 0.11, 0.15), (0.2, 0.35, 0.44, 0.48)]
for i, (lab, _, _, fmt, _) in enumerate(KPI):
    r = 12 + i
    put(ki, f"A{r}", lab, f_bold, b=True)
    put(ki, f"B{r}", f"=B{5 + i}", fmt=fmt, b=True)
    for j, d in enumerate(TRAJ[i]):
        # relevés fictifs : valeur T0 + progression simulée, plafonnée à 98 % pour les taux
        f = f"=$B{r}+{d}" if i == 0 else f"=MIN(0.98,$B{r}+{d})"
        put(ki, f"{'CDEF'[j]}{r}", f, f_input, fmt, fill_input, b=True)
    put(ki, f"G{r}", f"=C{5 + i}", fmt=fmt, b=True)
put(ki, "A15", "Les relevés T+6 à T+24 sont fictifs (T0 + progression simulée) : ils illustrent l'effet "
    "attendu des actions A1 à A5. En situation réelle, saisir les valeurs mesurées.", f_note)
widths(ki, [44, 18, 13, 13, 60, 13, 10])

lc = LineChart()
lc.title = "Part de reconditionné et conformité veille"
for r in (13, 14):
    lc.add_data(Reference(ki, min_col=1, max_col=6, min_row=r), titles_from_data=True, from_rows=True)
lc.set_categories(Reference(ki, min_col=2, max_col=6, min_row=11))
lc.y_axis.number_format = "0%"
lc.legend.position = "b"
lc.height, lc.width = 8, 16
style_chart(lc)
ki.add_chart(lc, "A18")
lc2 = LineChart()
lc2.title = "Âge moyen du parc (ans)"
lc2.add_data(Reference(ki, min_col=1, max_col=6, min_row=12), titles_from_data=True, from_rows=True)
lc2.set_categories(Reference(ki, min_col=2, max_col=6, min_row=11))
lc2.legend.position = "b"
lc2.height, lc2.width = 8, 14
style_chart(lc2)
ki.add_chart(lc2, "E18")

# =====================================================================
# BoaviztAPI (si boavizta-facteurs.json existe : voir recuperer_boavizta.py)
# =====================================================================
if AVEC_BOA:
    boa = json.loads(BOA.read_text(encoding="utf-8"))
    bz = wb.create_sheet("BoaviztAPI")
    put(bz, "A1", "Étape 2 bis — Diagnostic avec les facteurs de BoaviztAPI", f_title)
    put(bz, "A2", f"Facteurs obtenus de BoaviztAPI {boa['version']} exécutée en local ({boa['api']}) le "
        f"{boa['date']}, pays d'usage {boa['pays']}. L'API signale des données génériques par type "
        "d'équipement, en carbone seul pour la fabrication.", f_note)
    header(bz, 4, ["Type d'équipement", "Archétype BoaviztAPI", "Fabrication unitaire BoaviztAPI (kgCO2e)",
                   "Fabrication unitaire — ordre de grandeur (kgCO2e)", "Écart", "Durée de vie par défaut BoaviztAPI (ans)",
                   "Facteur électricité France BoaviztAPI (kgCO2e/kWh)"])
    fe_api = next(iter(boa["types"].values()))["facteur_elec_kgco2e_kwh"]
    for i, t in enumerate(TYPES):
        r = 5 + i
        b = boa["types"].get(t)
        put(bz, f"A{r}", t, f_bold, b=True)
        put(bz, f"B{r}", b["archetype"] if b else "Non couvert : hypothèse conservée", b=True)
        put(bz, f"C{r}", b["fabrication_kgco2e"] if b else f"=D{r}", fmt="#,##0.0", b=True)
        put(bz, f"D{r}", f"='Hypothèses'!K{r}", fmt="#,##0.0", b=True)
        put(bz, f"E{r}", f"=C{r}/D{r}-1", fmt="+0%;-0%;0%", b=True)
        put(bz, f"F{r}", b["duree_vie_ans"] if b else "—", fmt="0.0", b=True)
        put(bz, f"G{r}", b["facteur_elec_kgco2e_kwh"] if b else fe_api, fmt="0.000", b=True)
    header(bz, 12, ["Type d'équipement", "Fabrication annualisée — ordres de grandeur", "Fabrication annualisée — BoaviztAPI",
                    "Usage — ordres de grandeur", "Usage — BoaviztAPI", "Empreinte annuelle — ordres de grandeur",
                    "Empreinte annuelle — BoaviztAPI", "Écart"])
    for i, t in enumerate(TYPES):
        r, d, f = 13 + i, 5 + i, 5 + i
        put(bz, f"A{r}", t, f_bold, b=True)
        put(bz, f"B{r}", f"=Diagnostic!E{d}*D{f}/'Hypothèses'!B{f}", fmt="#,##0", b=True)
        put(bz, f"C{r}", f"=Diagnostic!E{d}*C{f}/'Hypothèses'!B{f}", fmt="#,##0", b=True)
        put(bz, f"D{r}", f"=Diagnostic!F{d}*'Hypothèses'!$B$22", fmt="#,##0", b=True)
        put(bz, f"E{r}", f"=Diagnostic!F{d}*G{f}", fmt="#,##0", b=True)
        put(bz, f"F{r}", f"=B{r}+D{r}", fmt="#,##0", b=True)
        put(bz, f"G{r}", f"=C{r}+E{r}", fmt="#,##0", b=True)
        put(bz, f"H{r}", f"=G{r}/F{r}-1", fmt="+0%;-0%;0%", b=True)
    put(bz, "A18", "Total parc (kgCO2e/an)", f_bold, fill=fill_total, b=True)
    for col in "BCDEFG":
        put(bz, f"{col}18", f"=SUM({col}13:{col}17)", f_bold, "#,##0", fill_total, b=True)
    put(bz, "H18", "=G18/F18-1", f_bold, "+0%;-0%;0%", fill_total, b=True)
    put(bz, "A19", "Part de la fabrication", f_bold, fill=fill_total, b=True)
    put(bz, "F19", "=B18/F18", f_bold, "0.0%", fill_total, b=True)
    put(bz, "G19", "=C18/G18", f_bold, "0.0%", fill_total, b=True)
    NOTES = [
        "Même inventaire, mêmes consommations (kWh) et mêmes durées de renouvellement : seuls les facteurs changent.",
        "Chaque variante = fabrication annualisée de l'onglet Diagnostic × (facteur de la variante ÷ facteur retenu).",
        "Le reste du classeur (Diagnostic, Actions) suit la source choisie dans l'onglet Hypothèses, ligne 21.",
        "Usage = consommation de l'onglet Diagnostic × facteur électricité de la variante.",
        "BoaviztAPI ne couvre pas les imprimantes : l'ordre de grandeur est conservé pour ce type.",
        "Pour mettre à jour : docker compose up -d, puis python recuperer_boavizta.py, puis python generer_simulation.py.",
    ]
    for i, txt in enumerate(NOTES):
        put(bz, f"A{21 + i}", txt, f_note)
    widths(bz, [26, 30, 20, 20, 16, 20, 20, 12])
    ch = BarChart()
    ch.type = "col"
    ch.title = "Empreinte annuelle par type : ordres de grandeur et BoaviztAPI (kgCO2e/an)"
    ch.add_data(Reference(bz, min_col=6, max_col=7, min_row=12, max_row=17), titles_from_data=True)
    ch.set_categories(Reference(bz, min_col=1, min_row=13, max_row=17))
    ch.series[0].graphicalProperties.solidFill = "9AA7A1"
    ch.series[1].graphicalProperties.solidFill = "1F4E3D"
    ch.legend.position = "b"
    ch.height, ch.width = 9, 20
    style_chart(ch)
    bz.add_chart(ch, "A27")
    bz.sheet_view.showGridLines = False

# =====================================================================
# Lisez-moi
# =====================================================================
lm = wb.create_sheet("Lisez-moi", 0)
put(lm, "A1", "Simulation — Parc de terminaux Hexalog", f_title)
TXT = [
    ("", "Hexalog est une PME de logistique fictive : 120 collaborateurs, trois sites (Lyon, Nantes, Lille). "
         "Toutes les données de ce classeur sont inventées : marques, modèles, numéros de série, utilisateurs."),
    ("", ""),
    ("La démarche en 4 étapes", ""),
    ("1. Inventaire", "Onglet Inventaire : export fictif de type GLPI / MDM. Colonnes vertes foncées = données "
                      "saisies, colonnes gris-vert = calculées."),
    ("2. Diagnostic", "Onglet Diagnostic : empreinte carbone annuelle du parc, par type et par site, "
                      "selon la logique d'EcoDiag ou de WeNR."),
    ("3. Actions", "Onglet Actions : cinq actions chiffrées en kgCO2e et en euros, rattachées aux thèmes "
                   "du guide MiNumEco."),
    ("4. Indicateurs", "Onglet Indicateurs : âge moyen du parc, part de reconditionné, conformité à la "
                       "politique de veille, avec une trajectoire sur 24 mois."),
    ("", ""),
    ("Comment l'utiliser", ""),
    ("Paramètres", "Les cellules en bleu sur fond jaune sont modifiables (onglet Hypothèses et quelques "
                   "cellules des onglets Actions et Indicateurs). Tout le reste est calculé par formule."),
    ("Exercice type", "Passer la durée cible des portables de 5 à 6 ans, ou la part de reconditionné de "
                      "30 % à 50 %, et observer l'effet sur la synthèse de l'onglet Actions."),
    ("Filtrer", "L'inventaire a des filtres : colonne Recommandation pour lister les machines à réparer, "
                "colonne Veille conforme pour cibler le déploiement GPO / MDM."),
    ("", ""),
    ("Limites", "Les facteurs d'impact sont des ordres de grandeur pédagogiques, en carbone seul. Une étude "
                "réelle utilise des facteurs sourcés (Base Empreinte ADEME, Boavizta, fiches constructeurs) "
                "et une analyse multicritère (NumEcoEval)."),
    ("2 bis. BoaviztAPI", "Onglet BoaviztAPI (présent si boavizta-facteurs.json existe) : le même diagnostic "
                         "avec les facteurs de BoaviztAPI exécutée en local, comparé aux ordres de grandeur."),
    ("Source des facteurs", "Onglet Hypothèses, ligne 21 : choisir BoaviztAPI ou Ordres de grandeur. "
                            "Diagnostic et Actions se recalculent avec la source choisie."),
    ("Régénérer", "docker compose up -d, puis python recuperer_boavizta.py, puis python generer_simulation.py."),
]
for i, (a, b) in enumerate(TXT):
    r = 3 + i
    put(lm, f"A{r}", a, f_h2 if (a and not b) else f_bold, align=wrap)
    put(lm, f"B{r}", b, align=wrap)
widths(lm, [24, 100])
for ws in wb.worksheets:
    ws.sheet_view.showGridLines = False
inv.sheet_view.showGridLines = True

wb.save(OUT)
print(OUT, len(rows), "équipements")
