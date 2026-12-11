"""Génère le guide et le corrigé du TP 06, en HTML et en Word, à partir de contenu.py.
Lancement : /chemin/vers/python generer.py   (python-docx nécessaire pour les fichiers Word)"""
import re, html, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from contenu import CLIENTS, CATALOGUE, REPERES, MOTS
D = pathlib.Path(__file__).parent.parent
TITRE = "TP — Identifier les opportunités chez dix clients"
def nb(s): return re.sub(r"(?<=\d) (?=\d{3}\b|€|%|h\b|ans?\b|mois\b|heures\b|salariés|habitants|agents|adhérents|serveurs|portables|postes|smartphones)", " ", s)
MISSION = "Nous sommes en décembre 2026. Dix clients vous exposent chacun un problème, avec leur dossier. <b>Choisissez-en trois</b> (deux si le temps manque). Pour chacun, trouvez les opportunités de numérique responsable les plus utiles, et dites en quoi chacune résout <b>son</b> problème. Attention : ce que le client demande n'est pas toujours ce dont il a besoin."
SOUS = "Travail individuel, à deux, puis en groupe — environ 1 h 20 — votre guide"
DEROULE = [["Choisir", "10 min", "Parcourez les dix dossiers. Choisissez trois clients dont les problèmes ne se ressemblent pas."],
 ["Analyser", "45 min", "Lisez chaque dossier en entier, pièces comprises, puis remplissez une fiche d'analyse par client. Aucun calcul compliqué : comparez les chiffres des pièces entre eux."],
 ["Confronter", "10 min", "Avec votre voisin : comparez vos analyses sur un client que vous avez tous les deux choisi. Si vous n'en avez aucun en commun, présentez-vous chacun un client."],
 ["Restituer", "15 min", "En groupe, une minute par personne (par binôme au-delà de douze participants) : un client, l'indice qui change le plus la réponse, votre première opportunité, votre phrase d'accroche."]]
AVERT = ["<b>Le client se trompe parfois de problème.</b> Ce qu'il désigne n'est pas toujours la cause principale : les pièces le montrent.",
 "<b>Un détail change la réponse évidente.</b> Chaque dossier contient au moins deux indices peu visibles : une contrainte, un chiffre, une date, une clause.",
 "<b>Plusieurs pièges par dossier.</b> Des solutions tentantes sont déjà sur la table, proposées par un fournisseur, par la direction ou par le client lui-même. Un repère cité trop vite peut aussi en être un.",
 "<b>Tout n'est pas utile.</b> Certaines informations ne servent à rien pour votre analyse.",
 "<b>Il manque des informations.</b> Notez les questions que vous poseriez avant de proposer."]
REGLES = ["<b>Partez du problème du client</b>, pas de votre catalogue. Une opportunité qui ne répond pas à son problème n'est pas retenue.",
 "<b>Classez vos opportunités</b> : la première est celle qui répond le plus directement au problème. Quand deux opportunités y répondent aussi bien, préférez dans l'ordre : éviter un besoin, faire durer, rendre plus efficace, choisir une énergie qui émet peu. Une mesure ou une règle d'achat peut être votre première opportunité, si c'est elle qui répond au problème.",
 "<b>Vérifiez chaque opportunité contre le dossier</b> : une contrainte la rend-elle impossible, partielle, ou à adapter ?",
 "<b>Chaque opportunité a sa preuve</b> : ce que vous mesurez avant et après, ou le document que vous demandez.",
 "<b>N'inventez aucun chiffre.</b> Servez-vous des pièces et des repères publiés. Lisez un repère jusqu'au bout avant de l'appliquer : à qui s'applique-t-il, et depuis quand ?",
 "<b>Dites ce que vous ne réglez pas.</b> Si une partie du problème sort du numérique responsable, écrivez-le.",
 "<b>Terminez par une phrase d'accroche</b> : une ou deux phrases que vous diriez à votre interlocuteur pour ouvrir l'entretien. Elle contient son problème, ce que vous avez vu dans son dossier, et ce qu'il y gagne."]
FICHE = ["Client n°", "Ce que le client demande", "Le vrai problème, en une phrase", "Les indices peu visibles du dossier, et ce qu'ils changent", "Opportunité 1 — en quoi elle résout le problème — preuve ou mesure",
 "Opportunité 2 — en quoi elle résout le problème — preuve ou mesure", "Opportunité 3 (facultative) — en quoi elle résout le problème — preuve ou mesure", "Les pièges à écarter (au moins deux), et pourquoi", "Ce que vous ne réglez pas", "Les questions à poser avant de proposer", "Votre phrase d'accroche pour cet interlocuteur"]
GRILLE = ["Le vrai problème est nommé, et distingué de ce que le client demande", "Au moins deux indices peu visibles sont relevés, avec ce qu'ils changent", "La première opportunité répond à la cause principale, pas seulement à la demande",
 "Les opportunités tiennent compte des contraintes du dossier (ce qui est impossible, partiel, à adapter)", "Chaque opportunité a une preuve ou une mesure", "Au moins deux pièges sont écartés, avec une raison tirée du dossier",
 "Les repères sont appliqués à bon escient : bon public, bonne date", "Ce qui sort du numérique responsable est dit", "Aucun chiffre inventé, aucun adjectif vague (« vert », « éco-responsable »)", "La phrase d'accroche s'appuie sur un fait du dossier"]
ORIGINE = ["<b>Les dix clients</b> sont fictifs. Leurs noms, leurs chiffres, leurs pièces et leurs propos sont inventés pour l'exercice.",
 "<b>Les chiffres du corrigé</b> viennent des pièces des dossiers. Les seuls calculs : 45 ÷ 3 = 15 et 45 ÷ 5 = 9 portables par an, 20 520 − 16 500 = 4 020 € (client 1) ; 3 800 ÷ 21 000 = 18 %, 21 000 − 15 550 = 5 450 € de hausse, dont (4 900 + 2 700) − (2 100 + 500) = 5 000 € (client 2) ; 40 − 6 − 4 = 30 serveurs (client 6) ; 9,5 ÷ 12 = 79 % (client 8) ; 47 ÷ 64 = 73 % (client 10).",
 "<b>Les repères</b> viennent des textes et études cités dans le tableau des repères. Les textes de loi n'ont pas été relus sur Légifrance (accès refusé) : R14, R15 et R16 ont été contrôlés le 11 décembre 2026 sur les pages officielles citées dans le tableau, les autres repères sont ceux du support.",
 "<b>La méthode</b> (ordre des leviers, catalogue d'opportunités, preuve avant et après) est celle du support de la formation. Les définitions des « mots utiles » viennent des sites des outils et du référentiel cités.",
 "<b>Les réponses du corrigé</b> sont les plus directes ; une autre opportunité s'accepte si elle répond au problème, respecte les contraintes du dossier et vient avec sa preuve. Les durées sont indicatives et n'ont pas été éprouvées en salle."]
# ───────── HTML
CSS = """<style>:root{--b:#0b4f5c;--t:#1d2a33;--g:#56646e;--l:#b8c2c8;--f:#eef1f3;--j:#fff4bf}
*{box-sizing:border-box}body{font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--t);max-width:960px;margin:0 auto;padding:1.5rem 1rem 4rem}
h1{font-size:1.7rem;margin:.2rem 0}h2{font-size:1.25rem;color:var(--b);border-bottom:2px solid var(--b);padding-bottom:.2rem;margin-top:2.2rem}
h3{font-size:1.05rem;margin:1.4rem 0 .3rem}p.s{color:var(--g);margin-top:0}
table{border-collapse:collapse;width:100%;margin:.6rem 0;font-size:.93rem}th,td{border:1px solid var(--l);padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:var(--f)}.c{background:var(--f);border-left:4px solid var(--b);padding:.6rem .8rem;margin:.8rem 0}
.a{background:var(--j);border-left:4px solid #c9a400;padding:.6rem .8rem;margin:.8rem 0}ol li,ul li{margin:.25rem 0}
.k{border:1px solid var(--l);border-radius:6px;padding:.2rem .9rem .6rem;margin:1rem 0;break-inside:avoid}.k h3{margin-top:.8rem;color:var(--b)}
.fi td:first-child{width:38%}.fi td{height:3.9rem}@media print{body{max-width:none;font-size:12px}.p{break-before:page}}</style>"""
def page(titre, sous, corps): return nb(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{re.sub("<[^>]+>", "", titre)}</title>{CSS}</head><body><h1>{titre}</h1><p class="s">{sous}</p>{corps}</body></html>')
def tab(e, L, cl=""): return f'<table class="{cl}"><tr>' + "".join(f"<th>{x}</th>" for x in e) + "</tr>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in l) + "</tr>" for l in L) + "</table>"
def ul(L): return "<ul>" + "".join(f"<li>{x}</li>" for x in L) + "</ul>"
REP = tab(["N°", "Repère", "Source"], [list(r) for r in REPERES])
def inter(c): return c[3][0].lower() + c[3][1:]
def dossier(c): return f'<div class="k"><h3>Client {c[0]} — {c[1]}</h3><p>{c[2]}. <b>Votre interlocuteur :</b> {inter(c)}.</p><div class="c">{c[4]}</div><p><b>Contexte.</b> {c[5]}</p>{tab(["Pièce du dossier", "Ce qu\'elle contient"], [[f"<b>{a}</b>", b] for a, b in c[6]])}</div>'
guide = f"""<div class="c"><b>Votre mission.</b> {MISSION}</div>
<h2>1. Déroulé</h2>{tab(["Étape", "Durée indicative", "Ce que vous faites"], DEROULE)}
<h2>2. Ce qui vous attend dans les dossiers</h2><div class="a">{ul(AVERT)}</div>
<h2>3. Sept règles</h2>{ul(REGLES)}
<h2>4. Le catalogue des opportunités</h2><p>Les quatre premiers leviers sont classés par ordre de préférence. Les deux derniers accompagnent tous les autres : une mesure pour prouver, une règle pour durer.</p>{tab(["Levier", "Opportunités"], [[f"<b>{a}</b>", b] for a, b in CATALOGUE])}
<h2>5. Les dix dossiers</h2>{"".join(dossier(c) for c in CLIENTS)}
<h2>6. Repères publiés</h2>{REP}<h3>Mots utiles</h3>{tab(["Mot", "Ce que c'est"], [[f"<b>{a}</b>", b] for a, b in MOTS])}
{"".join(f'<div class="p"><h2>{t}</h2>{tab(["Rubrique", "Votre réponse"], [[x, ""] for x in FICHE], "fi")}</div>' for t in ("7. Fiche d'analyse — premier client", "Fiche d'analyse — deuxième client", "Fiche d'analyse — troisième client"))}"""
(D / "guide-participant.html").write_text(page(TITRE, SOUS, guide), encoding="utf-8")
VUE = [[c[0], c[1], c[7], c[8][0][0], c[9][0][0]] for c in CLIENTS]
def corrige(c): return f'<div class="k"><h3>Client {c[0]} — {c[1]} ({inter(c)})</h3><p><b>Le vrai problème.</b> {c[7]}</p>{tab(["Indice peu visible", "Ce qu\'il change"], [list(x) for x in c[8]])}{tab(["Opportunité", "En quoi elle résout le problème", "Preuve ou mesure à proposer"], [[f"<b>{i}. {o[0]}</b>", o[1], o[2]] for i, o in enumerate(c[9], 1)])}{tab(["Piège", "Pourquoi l\'écarter"], [list(x) for x in c[10]])}<p><b>Questions à poser.</b> {" ".join(c[11])}</p><div class="c"><b>Phrase d\'accroche possible.</b> {c[12]}</div></div>'
cor = f"""<div class="a">Document du formateur. {ORIGINE[4].replace("<b>Les réponses du corrigé</b>", "Les réponses")}</div>
<h2>Vue d'ensemble</h2>{tab(["N°", "Client", "Le vrai problème", "L'indice qui change le plus la réponse", "Première opportunité"], VUE)}
<h2>Corrigé par client</h2>{"".join(corrige(c) for c in CLIENTS)}
<h2>Grille de correction d'une fiche</h2>{tab(["Critère", "Oui / Non"], [[x, ""] for x in GRILLE])}
<h2>Repères publiés</h2>{REP}
<h2>D'où viennent les contenus</h2>{ul(ORIGINE[:4])}"""
(D / "corrige-formateur.html").write_text(page(TITRE + " : corrigé", "Document du formateur", cor), encoding="utf-8")
# ───────── Word
try:
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("HTML générés ; python-docx absent : fichiers Word non générés"); sys.exit(0)
def runs(par, texte, gras=False, taille=None):
    for i, seg in enumerate(re.split(r"</?b>", nb(html.unescape(str(texte))))):
        if seg:
            r = par.add_run(seg); r.bold = gras or i % 2 == 1
            if taille: r.font.size = Pt(taille)
def doc(titre, sous):
    d = Document(); st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
    lg = OxmlElement("w:lang"); lg.set(qn("w:val"), "fr-FR"); st.element.get_or_add_rPr().append(lg)
    s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(1.8); s.top_margin = s.bottom_margin = Cm(1.6)
    for n_, t, c in (("Heading 1", 13, RGBColor(0x0B, 0x4F, 0x5C)), ("Heading 2", 11.5, RGBColor(0x1D, 0x2A, 0x33))):
        h = d.styles[n_]; h.font.name = "Calibri"; h.font.size = Pt(t); h.font.color.rgb = c; h.font.bold = True
    runs(d.add_paragraph(), titre, True, 18); r = d.add_paragraph().add_run(sous); r.italic = True; r.font.color.rgb = RGBColor(0x56, 0x64, 0x6E); return d
def fond(cell, couleur):
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), couleur); cell._tc.get_or_add_tcPr().append(sh)
def encadre(d, texte, couleur="EEF1F3"):
    t = d.add_table(rows=1, cols=1); t.style = "Table Grid"; c = t.rows[0].cells[0]; fond(c, couleur); runs(c.paragraphs[0], texte); d.add_paragraph()
def wtab(d, entetes, lignes, larg, haut=None):
    t = d.add_table(rows=1, cols=len(entetes)); t.style = "Table Grid"; t.autofit = False
    for i, e in enumerate(entetes): fond(t.rows[0].cells[i], "EEF1F3"); runs(t.rows[0].cells[i].paragraphs[0], e, True)
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(h)
    for l in lignes:
        row = t.add_row(); row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        if haut: row.height = Cm(haut)
        for i, x in enumerate(l): runs(row.cells[i].paragraphs[0], x)
    for row in t.rows:
        for i, w in enumerate(larg): row.cells[i].width = Cm(w)
    d.add_paragraph()
def liste(d, items):
    for x in items: runs(d.add_paragraph(style="List Bullet"), x)
d = doc(TITRE, SOUS)
encadre(d, "<b>Votre mission.</b> " + MISSION)
d.add_heading("1. Déroulé", 1); wtab(d, ["Étape", "Durée indicative", "Ce que vous faites"], DEROULE, [2.5, 3, 11.9])
d.add_heading("2. Ce qui vous attend dans les dossiers", 1); liste(d, AVERT)
d.add_heading("3. Sept règles", 1); liste(d, REGLES)
d.add_heading("4. Le catalogue des opportunités", 1); d.add_paragraph("Les quatre premiers leviers sont classés par ordre de préférence. Les deux derniers accompagnent tous les autres : une mesure pour prouver, une règle pour durer.")
wtab(d, ["Levier", "Opportunités"], [[f"<b>{a}</b>", b] for a, b in CATALOGUE], [3.6, 13.8])
d.add_heading("5. Les dix dossiers", 1)
for c in CLIENTS:
    d.add_page_break(); d.add_heading(nb(f"Client {c[0]} — {c[1]}"), 2); runs(d.add_paragraph(), f"{c[2]}. <b>Votre interlocuteur :</b> {inter(c)}."); encadre(d, c[4])
    runs(d.add_paragraph(), f"<b>Contexte.</b> {c[5]}"); wtab(d, ["Pièce du dossier", "Ce qu'elle contient"], [[f"<b>{a}</b>", b] for a, b in c[6]], [5, 12.4])
d.add_page_break(); d.add_heading("6. Repères publiés", 1); wtab(d, ["N°", "Repère", "Source"], [list(r) for r in REPERES], [1.1, 8.6, 7.7])
d.add_heading("Mots utiles", 2); wtab(d, ["Mot", "Ce que c'est"], [[f"<b>{a}</b>", b] for a, b in MOTS], [4.6, 12.8])
for t in ("7. Fiche d'analyse — premier client", "Fiche d'analyse — deuxième client", "Fiche d'analyse — troisième client"):
    d.add_page_break(); d.add_heading(t, 1); wtab(d, ["Rubrique", "Votre réponse"], [[x, ""] for x in FICHE], [6.4, 11], 2.2)
d.save(D / "guide-participant.docx")
d = doc(TITRE + " : corrigé", "Document du formateur")
encadre(d, re.sub("</?b>", "", ORIGINE[4]), "FFF4BF")
d.add_heading("Vue d'ensemble", 1); wtab(d, ["N°", "Client", "Le vrai problème", "L'indice qui change le plus la réponse", "Première opportunité"], VUE, [0.9, 2.6, 5.3, 4.5, 4.1])
d.add_heading("Corrigé par client", 1)
for c in CLIENTS:
    d.add_page_break(); d.add_heading(nb(f"Client {c[0]} — {c[1]} ({inter(c)})"), 2); runs(d.add_paragraph(), f"<b>Le vrai problème.</b> {c[7]}")
    wtab(d, ["Indice peu visible", "Ce qu'il change"], [list(x) for x in c[8]], [7, 10.4])
    wtab(d, ["Opportunité", "En quoi elle résout le problème", "Preuve ou mesure à proposer"], [[f"<b>{i}. {o[0]}</b>", o[1], o[2]] for i, o in enumerate(c[9], 1)], [4.4, 7, 6])
    wtab(d, ["Piège", "Pourquoi l'écarter"], [list(x) for x in c[10]], [7, 10.4])
    runs(d.add_paragraph(), "<b>Questions à poser.</b> " + " ".join(c[11])); encadre(d, f"<b>Phrase d'accroche possible.</b> {c[12]}")
d.add_page_break(); d.add_heading("Grille de correction d'une fiche", 1); wtab(d, ["Critère", "Oui / Non"], [[x, ""] for x in GRILLE], [14.4, 3])
d.add_heading("Repères publiés", 1); wtab(d, ["N°", "Repère", "Source"], [list(r) for r in REPERES], [1.1, 8.6, 7.7])
d.add_heading("D'où viennent les contenus", 1); liste(d, ORIGINE[:4]); d.save(D / "corrige-formateur.docx"); print("HTML et Word générés")
