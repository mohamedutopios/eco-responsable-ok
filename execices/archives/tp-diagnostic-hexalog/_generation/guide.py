"""Guide de l'apprenant du TP « Diagnostic numérique responsable d'HexaLog ».

Les valeurs et les adresses de cellules viennent de generer.py : rien n'est recopié à la main.
"""

CSS = """
:root{--b:#0b4f5c;--v:#0b6e6e;--g:#56646e;--f:#f4f7f8;--j:#fff4bf}
*{box-sizing:border-box}body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;color:#1d2a33;margin:0;background:#fff}
main{max-width:980px;margin:0 auto;padding:1.5rem 1.2rem 5rem}
header{background:var(--b);color:#fff;padding:2.2rem 1.2rem}header div{max-width:980px;margin:0 auto}
h1{font-size:1.9rem;margin:0 0 .4rem;text-wrap:balance}header p{margin:.2rem 0;opacity:.92}
h2{font-size:1.4rem;color:var(--b);margin:2.8rem 0 .6rem;padding-top:.8rem;border-top:3px solid var(--b)}
h3{font-size:1.08rem;margin:1.6rem 0 .4rem;color:var(--v)}
table{border-collapse:collapse;width:100%;margin:.8rem 0;font-size:.93rem}
th,td{border:1px solid #c9d2d7;padding:.4rem .55rem;vertical-align:top;text-align:left}
th{background:var(--b);color:#fff;font-weight:600}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.scroll{overflow-x:auto}
.pourquoi,.base,.controle,.attention{border-left:5px solid;padding:.6rem .9rem;margin:.9rem 0;background:var(--f);border-radius:0 6px 6px 0}
.pourquoi{border-color:#2a7f62}.base{border-color:#3b6ea5}.controle{border-color:#b7791f;background:#fff9e8}.attention{border-color:#b3261e;background:#fdf1f0}
.pourquoi b:first-child,.base b:first-child,.controle b:first-child,.attention b:first-child{display:block;font-size:.8rem;letter-spacing:.04em;text-transform:uppercase;margin-bottom:.15rem}
code{background:var(--j);padding:.05rem .3rem;border-radius:3px;font-size:.92em;white-space:nowrap}
ol li,ul li{margin:.3rem 0}.duree{float:right;font-size:.85rem;background:var(--v);color:#fff;padding:.15rem .6rem;border-radius:99px;font-weight:600}
nav{background:var(--f);padding:.8rem 1rem;border-radius:6px;font-size:.93rem}nav a{color:var(--b);margin-right:.9rem;white-space:nowrap}
.petit{font-size:.88rem;color:var(--g)}
@media print{header{background:#fff;color:#000}h2{break-before:page}.duree{border:1px solid #000;color:#000;background:#fff}}
"""


def html(g):
    R, fr, REF = g["R"], g["fr"], g["REF"]
    E, PARC, CLOUD, CATS = g["ECODIAG"], g["PARC"], g["CLOUD"], g["CATS"]
    cat = lambda c: sum(l[7] for l in CLOUD if l[10] == c)
    etapes = [("1", "Cadrer la mission et le cadre applicable", 20), ("2", "Collecter les données", 20),
              ("3", "Diagnostiquer les terminaux", 30), ("4", "Diagnostiquer les serveurs et la salle", 20),
              ("5", "Diagnostiquer le cloud", 20), ("6", "Diagnostiquer le site web", 25),
              ("7", "Dégager les axes et les prioriser", 20), ("8", "Bâtir le plan d'actions chiffré", 30),
              ("9", "Rédiger le rapport", 25)]
    assert sum(e[2] for e in etapes) == 210
    h2 = lambda n: f'<h2 id="e{n}"><span class="duree">{etapes[int(n) - 1][2]} min</span>Étape {n} — {etapes[int(n) - 1][1]}</h2>'
    box = lambda cl, titre, t: f'<div class="{cl}"><b>{titre}</b>{t}</div>'
    pq = lambda t: box("pourquoi", "Pourquoi cette étape", t)
    base = lambda t: box("base", "Sur quelle base", t)
    ctl = lambda t: box("controle", "Point de contrôle", t)
    att = lambda t: box("attention", "Attention", t)
    eco_saisie = "".join(
        f"<tr><td>{p[0]}</td><td>{ty}</td><td>{mo}</td><td class='n'>{p[1]}</td><td class='n'>{p[2]}</td><td class='n'>{p[6]}</td></tr>"
        for p, (ty, mo) in zip(PARC, [("PC portable", "Modèle par défaut"), ("PC fixe sans écran", "PC fixe (moy.)"),
                                      ("Écran", "Modèle par défaut"), ("Smartphone", "Modèle par défaut"),
                                      ("Imprimante", "Laser à poser (&lt;40kg)")]))
    cibles = "".join(f"<tr><td>{p[0]}</td><td class='n'>{p[2]} ans</td><td class='n'>{p[6]} ans</td><td>{p[7]}</td><td>{p[8]}</td></tr>" for p in PARC)

    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TP — Diagnostic numérique responsable d'HexaLog</title><style>{CSS}</style></head><body>
<header><div><h1>TP — Diagnostic numérique responsable d'HexaLog</h1>
<p>Durée : 3 h 30 · En binôme · Poste : navigateur web et tableur (Excel ou LibreOffice Calc), traitement de texte</p>
<p>Livrable : un rapport de diagnostic et un plan d'actions de trois pages, appuyé sur un classeur de calcul</p></div></header>
<main>
<nav>{"".join(f'<a href="#e{n}">{n}. {t}</a>' for n, t, _ in etapes)}<a href="#annexes">Annexes : sources et outils</a></nav>

<h2 id="mission">Votre mission</h2>
<p>Vous êtes consultants en numérique responsable. HexaLog, entreprise de logistique de 450 salariés (cas fil rouge de la formation, support page 6),
vous demande un diagnostic de son numérique. Sa direction générale veut <b>une vision claire de la situation</b> et <b>les décisions à prendre en priorité</b>.</p>
<p>Le diagnostic couvre les quatre domaines de solutions de la formation : terminaux et environnement utilisateur (support p. 35),
serveurs, stockage et centre de données (p. 36), cloud et hébergement (p. 37), services numériques écoconçus (p. 38).</p>
<h3>La démarche, la même dans toute mission</h3>
<div class="scroll"><table><tr><th>Temps</th><th>Ce que fait le consultant</th><th>Étapes du TP</th><th>Ce qui est produit</th></tr>
<tr><td>Cadrer</td><td>Comprendre la demande, établir quels textes et référentiels s'appliquent au client</td><td>1</td><td>Onglet Cadre</td></tr>
<tr><td>Collecter</td><td>Récupérer les données et interroger les responsables</td><td>2</td><td>Données saisies, avec leur origine</td></tr>
<tr><td>Diagnostiquer</td><td>Calculer des indicateurs reconnus, les comparer à un repère, formuler un constat</td><td>3 à 6</td><td>Onglets Postes, Serveurs, Cloud, SiteWeb</td></tr>
<tr><td>Prioriser</td><td>Dégager les axes d'amélioration avec le client et les classer</td><td>7</td><td>Onglet Synthese</td></tr>
<tr><td>Planifier</td><td>Fixer des cibles sourcées, chiffrer les gains, désigner pilotes et indicateurs</td><td>8</td><td>Onglets Plan et KPI</td></tr>
<tr><td>Restituer</td><td>Remettre un rapport court, lisible par une direction générale</td><td>9</td><td>Rapport</td></tr></table></div>
<p>Cette démarche reprend celle du support, page 42 : situation actuelle, hypothèses, projection, traduction, preuve.</p>

<h3>Trois règles de métier, appliquées à chaque ligne</h3>
<ol>
<li><b>Tout chiffre a une origine et une date.</b> Fichier, entretien ou outil : vous devez pouvoir le montrer au client.</li>
<li><b>Mesuré, déclaré, estimé : ce n'est pas la même chose.</b> Une puissance relevée sur une prise est mesurée. Une durée de renouvellement dite en entretien est déclarée. Un PUE « d'après le mainteneur » est estimé. Le rapport le précise.</li>
<li><b>Une cible sans origine n'entre pas dans le plan</b> (support p. 43). Les origines possibles : repère réglementaire, référentiel, étude de cas, données du client, mesure.</li>
</ol>

<h3>Ce qui vous est remis</h3>
<div class="scroll"><table><tr><th>Fichier</th><th>Contenu</th></tr>
<tr><td><code>dossier-client/entretiens.html</code></td><td>Comptes rendus de cinq entretiens : direction générale, achats, juridique, DSI, responsable du site web</td></tr>
<tr><td><code>dossier-client/1-parc-equipements.csv</code></td><td>Inventaire résumé par type d'équipement : 5 lignes</td></tr>
<tr><td><code>dossier-client/2-serveurs.csv</code></td><td>Serveurs de la salle, par famille : 7 lignes</td></tr>
<tr><td><code>dossier-client/3-cloud-facture-2026-11.csv</code></td><td>Facture cloud de novembre 2026 : 12 lignes</td></tr>
<tr><td><code>dossier-client/4-site-web-mesures.csv</code></td><td>Résumé du rapport de mesure du site : 17 contrôles sur 2 pages, site actuel et maquette écoconçue</td></tr>
<tr><td><code>classeur-diagnostic.xlsx</code></td><td>Classeur de calcul à compléter. Cellules jaunes : à saisir. Cellules grises : formules déjà écrites</td></tr>
<tr><td><code>modele-rapport-diagnostic.docx</code></td><td>Modèle du rapport à remettre</td></tr>
<tr><td><code>grille-rgesn-officielle-arcep.xlsx</code></td><td>Grille officielle du RGESN (outil de déclaration d'écoconception de l'Arcep), non modifiée : à consulter à l'étape 6</td></tr></table></div>
<p class="petit">Les fichiers .csv s'ouvrent dans le tableur ; le séparateur est le point-virgule et la virgule sert de séparateur décimal.
Si une colonne de nombres arrive en texte, vérifiez les paramètres régionaux du tableur.</p>

<h3>Les outils du TP, tous gratuits et en ligne</h3>
<div class="scroll"><table><tr><th>Outil</th><th>Éditeur</th><th>Usage dans le TP</th><th>Présenté dans le support</th></tr>
<tr><td>EcoDiag</td><td>CNRS, groupement EcoInfo</td><td>Empreinte carbone du parc de terminaux, avant et après</td><td>p. 40</td></tr>
<tr><td>Impact CO2</td><td>ADEME</td><td>Recoupement de l'empreinte d'un équipement</td><td>p. 15</td></tr>
<tr><td>ecoindex.fr</td><td>Collectif EcoIndex</td><td>Lecture d'un résultat de mesure de page web</td><td>p. 39</td></tr>
<tr><td>Base Empreinte</td><td>ADEME</td><td>Facteur d'émission de l'électricité (valeur déjà relevée dans l'onglet Hypotheses)</td><td>p. 15</td></tr>
<tr><td>Datavizta</td><td>Boavizta</td><td>Second facteur pour l'électricité (valeur déjà relevée)</td><td>p. 39</td></tr></table></div>
<p>Deux référentiels servent de grille : le <b>Guide de bonnes pratiques numérique responsable pour les organisations</b> (MiNumEco, 2023 ; support p. 40),
noté « MiNumEco » dans ce guide, avec le numéro de fiche et la page du document ; et le <b>RGESN</b> (support p. 27) pour le site web.</p>

{h2("1")}
{pq("Un diagnostic ne se fait pas « dans l'absolu ». Avant de mesurer, vous devez savoir ce que le client vous demande, et quels textes "
    "s'imposent réellement à lui. Un consultant qui annonce une obligation qui n'existe pas perd sa crédibilité ; celui qui en oublie une met son client en risque.")}
{base("Support p. 24 (vue d'ensemble) et p. 25 à 32 : une fiche par texte, avec sa ligne « Concernés », « Portée » ou « Champ ». "
      "Support p. 24 : « savoir citer le texte et orienter vers la direction juridique du client ».")}
<ol>
<li>Lisez <code>entretiens.html</code> en entier (8 minutes). Notez pour chaque interlocuteur ce qu'il attend : c'est dans sa langue que vous présenterez les résultats (support p. 42).</li>
<li>Ouvrez <code>classeur-diagnostic.xlsx</code>, onglet <b>Hypotheses</b>. Lisez chaque valeur et sa source : vous n'avez rien à saisir ici, mais vous devrez défendre ces valeurs devant le client.</li>
<li>Onglet <b>Cadre</b>, lignes 4 à 11. Pour chaque texte, choisissez en colonne D l'une des quatre réponses, puis écrivez en colonne E le fait du dossier qui la justifie. La colonne F, déjà remplie, dit ce que vous en ferez dans la mission.
<ul><li><b>Obligation directe</b> : le texte impose à HexaLog elle-même de faire, de déclarer ou de publier quelque chose.</li>
<li><b>Effet indirect</b> : l'obligation pèse sur quelqu'un d'autre (un fabricant, un acheteur public, un grand groupe), mais HexaLog en ressent les effets parce qu'elle achète ses produits, répond à ses marchés ou reçoit ses questionnaires.</li>
<li><b>Repère volontaire</b> : le document n'oblige personne ; HexaLog peut choisir de s'y référer.</li>
<li><b>Non concernée</b> : ni obligation, ni effet sur HexaLog.</li></ul>
Exemple : la loi Climat et Résilience oblige l'acheteur public à noter l'environnement. L'entreprise candidate n'a pas d'obligation propre, mais sa note en dépend : c'est un effet indirect.</li>
</ol>
<p>Les faits utiles sont dans les entretiens : statut d'entreprise privée, effectif et chiffre d'affaires, marchés publics, clientèle d'entreprises, puissance de la salle (18 kW).</p>
{ctl("Vous devez trouver deux textes « Non concernée », un « Repère volontaire » et aucune « Obligation directe ». Si vous trouvez une obligation directe, demandez-vous sur qui pèse réellement l'obligation.")}
{att("Précision hors support : la directive (UE) 2024/825 modifie les règles de protection des consommateurs (directives 2005/29/CE et 2011/83/UE). "
     "HexaLog vend à des entreprises : notez l'effet indirect et renvoyez la plaquette « logistique verte » à la direction juridique, qui tranchera. Vous n'êtes pas juristes.")}

{h2("2")}
{pq("Toute la suite repose sur ces données. Vous les recopiez vous-mêmes pour savoir d'où vient chaque nombre et pour repérer ce qui manque. "
    "Dans une mission réelle, ces fichiers sortent d'un outil d'inventaire, d'un relevé de prises électriques, de la console du fournisseur cloud et d'un outil de mesure de pages.")}
{base("Support p. 62 : checklist de questions de diagnostic, par domaine. MiNumEco f.1, p. 59 : une gestion de parc tenue à jour est la condition de tout pilotage.")}
<ol>
<li><b>Postes.</b> Ouvrez <code>1-parc-equipements.csv</code>. Copiez les cinq lignes de nombres dans l'onglet <b>Postes</b>, cellules <code>B4:F8</code>.
Saisissez ensuite, d'après l'entretien avec la DSI, les cellules <code>B22</code> à <code>B25</code> (équipements sans veille, postes à laisser allumés, imprimantes individuelles, imprimantes à conserver).</li>
<li><b>Serveurs.</b> Ouvrez <code>2-serveurs.csv</code>. Copiez les sept lignes dans l'onglet <b>Serveurs</b>, cellules <code>A4:F10</code>.
D'après l'entretien avec la DSI, saisissez <code>B13</code> (machines virtuelles), <code>B14</code> (PUE), <code>B15</code> (mesuré ou estimé ?), <code>B29</code> (investissement annoncé) et <code>C39</code> (température de consigne et part des baies confinées).</li>
<li><b>Cloud.</b> Ouvrez <code>3-cloud-facture-2026-11.csv</code>. Copiez les douze lignes dans l'onglet <b>Cloud</b>, cellules <code>A4:J15</code>.</li>
<li><b>Site web.</b> Ouvrez <code>4-site-web-mesures.csv</code>. Dans l'onglet <b>SiteWeb</b>, saisissez les lignes 26 à 31 (poids, requêtes, éléments, score, note, gCO2e par visite),
colonnes C, D pour le site actuel et F, G pour la maquette. Saisissez les nombres seuls, sans unité. Ligne 32, colonnes C et D : les pages vues par mois, données par le responsable du site.</li>
<li>Reprenez la checklist du support, page 62. Cochez les questions auxquelles le dossier répond. Notez celles qui restent sans réponse : elles iront dans le paragraphe « Limites » du rapport.</li>
</ol>
{ctl(f"Onglet Postes, <code>B9</code> = {fr(R['parc_total'])} équipements. Onglet Serveurs, <code>C11</code> = {R['nb_srv']} serveurs et <code>{REF['srv_w']}</code> = {fr(R['w_total'])} W, "
     f"soit les 18,0 kW relevés par la DSI. Onglet Cloud, <code>{REF['cl_total']}</code> = {fr(R['cloud_total'])} €.")}
{att("La puissance totale calculée doit retomber sur la mesure des prises électriques (18,0 kW). Ce recoupement entre deux sources indépendantes "
     "est un réflexe de diagnostic : s'il échoue, le fichier ou le relevé est faux, et il faut le dire avant d'aller plus loin.")}

{h2("3")}
{pq("Les terminaux sont le premier poste de l'empreinte carbone du numérique, principalement à cause de leur fabrication (support p. 9). La première question d'un diagnostic de parc est donc : "
    "combien d'équipements, renouvelés à quel rythme ? Vous allez mesurer l'empreinte actuelle, fixer des durées cibles sourcées, puis mesurer l'écart.")}
{base("Support p. 35 (leviers : durée de vie, réemploi, gestion d'énergie, mutualisation) et p. 34 (hiérarchie des leviers : éviter avant d'optimiser). "
      "Indicateurs du guide MiNumEco : c.2 p. 40 (empreinte par collaborateur), d.1 p. 45 (écrans et imprimantes par utilisateur), d.3 p. 47 et f.1 p. 59 "
      "(durée de vie par type, taux d'équipements en stock), e.1 p. 52 (part de reconditionné), f.2 p. 60 (postes éteints ou en veille).")}
<h3>3.1 Mesurer la situation actuelle avec EcoDiag</h3>
<ol>
<li>Ouvrez <b>ecoinfo.cnrs.fr/ecodiag-calcul</b>. Dans la fenêtre « Choisissez une méthode de calcul », cliquez sur <b>Par liste d'inventaire (stock)</b> :
cette méthode divise la fabrication de chaque équipement par sa durée de vie, ce qui correspond à un inventaire avec des durées de renouvellement.</li>
<li>Le tableau propose quatre lignes. Renseignez les colonnes <b>Quantité</b> et <b>Durée de vie</b> selon le tableau ci-dessous, colonne « Durée actuelle ».
Laissez à 0 la ligne « Station de travail (moy.) ». Ajoutez deux lignes avec la liste <b>ajouter un élément</b> : Smartphone, puis Imprimante.
Pour l'imprimante, remplacez le modèle proposé par <b>Laser à poser (&lt;40kg)</b> : les imprimantes d'HexaLog sont des modèles de bureau.</li>
</ol>
<div class="scroll"><table><tr><th>Équipement (fichier 1)</th><th>Type dans EcoDiag</th><th>Modèle dans EcoDiag</th><th class="n">Quantité</th><th class="n">Durée actuelle</th><th class="n">Durée cible (étape 3.2)</th></tr>{eco_saisie}</table></div>
<ol start="3">
<li>Lisez sous le tableau la ligne « Total CO2e annuel : … = … (fabrication et transport) + … (consommation électrique) » et la ligne « Bilan consommation électrique ».
Reportez dans l'onglet <b>Postes</b> : fabrication et transport en <code>{REF['eco1']}</code>, consommation électrique en <code>{REF['eco2']}</code> (kgCO2e) et en <code>{REF['eco3']}</code> (kWh).</li>
</ol>
<p class="petit">EcoDiag convertit la consommation électrique avec son propre facteur, 0,084 kgCO2e par kWh (onglet Options de l'outil) : une troisième valeur, à côté de celles de l'onglet Hypotheses. Dans ce TP, seule la fabrication calculée par EcoDiag entre dans les gains ; la consommation électrique des postes ne change pas entre l'avant et l'après.</p>
{ctl(f"EcoDiag (version 2025-09-01, relevé du 8 décembre 2026) affiche {fr(E['total_actuel'])} kgCO2e par an, dont {fr(E['fab_actuel'])} de fabrication et transport "
     f"et {fr(E['elec'])} de consommation électrique ({fr(E['kwh'])} kWh). Si l'outil a été mis à jour depuis, vos valeurs peuvent différer : gardez les vôtres et notez la date.")}
<p>Lecture : la fabrication pèse {fr(E['fab_actuel'] / E['total_actuel'] * 100)} % de l'empreinte du parc. C'est sur elle qu'il faut agir, donc sur le nombre d'équipements achetés chaque année.</p>

<h3>3.2 Fixer les durées cibles, avec leur origine</h3>
<p>Une cible se décide avec le client, à partir d'un repère que vous pouvez citer (support p. 43). Saisissez les durées cibles en <code>G4:G8</code> et leur origine en <code>H4:H8</code>.</p>
<div class="scroll"><table><tr><th>Équipement</th><th class="n">Aujourd'hui</th><th class="n">Cible</th><th>Origine</th><th>D'où vient le chiffre</th></tr>{cibles}</table></div>
{att("Aucun de ces repères n'est une obligation pour HexaLog. Le règlement (UE) 2023/1670 s'impose aux fabricants, pour les modèles mis sur le marché depuis le 20 juin 2025 ; "
     "le guide MiNumEco est un recueil de bonnes pratiques, sans valeur d'obligation. Dites-le au client : la cible est la sienne, vous lui apportez la justification.")}
<p>Dès la saisie, les colonnes I à N se calculent : achats par an aujourd'hui (nombre ÷ durée actuelle), achats par an avec la durée cible, achats évités, dépense évitée, émissions évitées selon deux sources.</p>

<h3>3.3 Mesurer la situation cible et recouper</h3>
<ol>
<li>Dans EcoDiag, remplacez les durées de vie par les durées cibles, sans toucher aux quantités. Reportez la nouvelle valeur « fabrication et transport » en <code>{REF['eco4']}</code>.</li>
<li>Lisez <code>{REF['eco_ecart']}</code> : c'est l'écart entre le gain donné par EcoDiag et celui que calcule votre tableur (colonne M). Il doit être proche de zéro.</li>
<li>Ouvrez <b>impactco2.fr</b>, rubrique numérique. Relevez l'empreinte d'un ordinateur portable et celle d'un écran. Comparez aux valeurs de l'onglet <b>Hypotheses</b>, lignes 14 et 16.</li>
</ol>
{ctl(f"Avec les durées cibles, EcoDiag affiche {fr(E['fab_cible'])} kgCO2e par an de fabrication et transport. Achats évités : <code>{REF['postes_k']}</code> = {fr(R['evites_total'], 1)} équipements par an. "
     f"Dépense évitée : <code>{REF['postes_tot']}</code> = {fr(R['eur_postes'])} € par an. Émissions évitées : {fr(R['kg_ecodiag'])} kgCO2e par an avec les facteurs d'EcoDiag (<code>{REF['postes_m']}</code>), "
     f"{fr(R['kg_impact'])} avec ceux d'Impact CO2 (<code>{REF['postes_n']}</code>).")}
<p><b>Pourquoi deux résultats ?</b> Les deux outils ne décrivent pas le même équipement moyen : pour un écran, Impact CO2 donne 92,6 kgCO2e, EcoDiag 430.
Aucun n'est « faux ». Le support demande de présenter une fourchette plutôt qu'un chiffre unique (p. 42) et, pour la fabrication, de comparer deux sources (p. 15) :
vous annoncerez donc « entre {fr(R['kg_impact'] / 1000, 1)} et {fr(R['kg_ecodiag'] / 1000, 1)} tCO2e par an ».
Les valeurs d'Impact CO2 couvrent tout le cycle de vie, usage compris ; celles d'EcoDiag la fabrication et le transport. Cette différence de périmètre se note dans le rapport.</p>
<p class="petit">Le support, page 72, chiffre le même levier à 62 000 € et 17,3 tCO2e : il compte les 520 postes au prix d'un portable (900 €) et à 250 kgCO2e.
Ici, les 180 ordinateurs fixes sont à 700 € et les écrans, smartphones et imprimantes s'ajoutent. Les deux calculs suivent la même méthode.</p>

<h3>3.4 Lire les indicateurs et écrire les constats</h3>
<p>Lignes 29 à 35 : sept indicateurs du guide MiNumEco sont calculés à partir de vos saisies. Pour chacun, écrivez en colonne I un constat d'une phrase, compréhensible par la direction générale.</p>
<ul>
<li>Un bon constat donne le fait et sa conséquence : « Un équipement sur deux reste allumé sans mise en veille. »</li>
<li>Signalez aussi ce qui va bien : moins d'un écran par personne, ce n'est pas un problème. Un diagnostic qui ne trouve que des défauts n'est pas cru.</li>
<li>La part de reconditionné est calculée sur le parc, seule donnée disponible. Le repère de 30 % (décret n° 2024-134, support p. 43) porte sur la dépense annuelle d'achat des acheteurs publics : écrivez cette nuance.</li>
</ul>
{att("La veille automatique n'est pas chiffrée en kWh dans ce TP : il faudrait la puissance réelle d'un poste allumé et inactif, relevée au wattmètre sur quelques postes. "
     "Un consultant écrit « non chiffré, mesure à faire » plutôt que d'inventer une puissance.")}

{h2("4")}
{pq("Une salle serveurs consomme toute l'année, que les machines travaillent ou non. Deux questions suffisent à situer le client : "
    "quelle part de la puissance sert à quelque chose, et combien d'énergie la salle ajoute-t-elle autour des serveurs ?")}
{base("Support p. 36 (virtualisation, retrait des serveurs sans activité, confinement, consignes de température, PUE) et p. 29 (directive EED : seuil de 500 kW). "
      "Indicateurs du guide MiNumEco : h.4 p. 85 (part des serveurs virtualisés), h.3 p. 84 (baies confinées, température de consigne), h.7 p. 88 (PUE). "
      "Calcul du support : indicateur « Σ kWh IT × PUE » p. 70, détail kW × 8 760 heures × PUE dans le corrigé p. 72.")}
<ol>
<li>Vérifiez la situation actuelle : <code>{REF['srv_kwh']}</code> donne l'énergie annuelle de la salle, <code>B17</code> son coût. Le PUE de 2,0 signifie que chaque kWh consommé par les serveurs en entraîne un second pour la climatisation et les pertes (support p. 6).</li>
<li>Saisissez la cible en <code>B19</code>, <code>B20</code> et <code>B21</code> : c'est le projet de l'intégrateur, décrit par la DSI (6 hôtes de 600 W, PUE de 1,6). Ces valeurs sont aussi celles du corrigé de l'atelier du support, p. 72.
Origine de la cible : étude de cas, à confirmer avec les équipes du client (support p. 43).</li>
<li>Lisez les gains : énergie en <code>{REF['srv_gain']}</code>, euros en <code>{REF['srv_eur']}</code>, émissions en <code>{REF['srv_bas']}</code> (facteur de la Base Carbone) et <code>{REF['srv_haut']}</code> (facteur de Datavizta).
La part des huit serveurs sans activité est isolée en <code>{REF['srv_z']}</code> et <code>{REF['srv_ze']}</code> : elle s'obtient sans investissement.</li>
<li>Lisez le temps de retour en <code>{REF['srv_retour']}</code> : investissement annoncé ÷ gain annuel total, comme au support p. 72. La ligne suivante refait le calcul sans les serveurs retirés, qui ne demandent aucun investissement : c'est le chiffre le plus prudent.</li>
<li>Lignes 34 à 39 : écrivez un constat par indicateur, colonne F.</li>
</ol>
{ctl(f"Énergie actuelle : {fr(R['kwh_actuel'])} kWh par an. Cible : {fr(R['kwh_cible'])} kWh. Gain : {fr(R['kwh_gain'])} kWh, {fr(R['eur_srv'])} € et entre "
     f"{fr(R['kwh_gain'] * g['FE_BAS'] / 1000, 1)} et {fr(R['kwh_gain'] * g['FE_HAUT'] / 1000, 1)} tCO2e par an. Serveurs sans activité : {fr(R['kwh_zombies'])} kWh, {fr(R['eur_zombies'])} € par an. "
     f"Temps de retour : {fr(R['retour'], 1)} an, ou {fr(g['INVEST'] / (R['eur_srv'] - R['eur_zombies']), 1)} an sans les serveurs retirés. "
     f"L'énergie actuelle et cible, le gain en kWh et en euros, la valeur basse des émissions et le temps de retour de 1,5 an sont ceux du support, p. 72.")}
{att("Trois limites à écrire dans le rapport. Le PUE est estimé : sans compteur sur la climatisation, la cible de 1,6 ne pourra pas être vérifiée. "
     "La fabrication des deux hôtes supplémentaires n'est pas déduite du gain. La puissance de 18 kW est très inférieure au seuil de 500 kW : la directive EED n'impose rien à HexaLog, "
     "le PUE reste simplement le bon indicateur.")}

{h2("5")}
{pq("Dans le cloud, la facture est l'inventaire. Chaque ligne payée correspond à des machines et de l'énergie mobilisées chez le fournisseur (support p. 37). "
    "Le diagnostic consiste à classer chaque ligne : utile, allumée pour rien, trop grande, abandonnée, ou conservée trop longtemps.")}
{base("Support p. 37 : extinction automatique du hors-production, ajustement de la taille des instances, propriétaire par ressource, revue mensuelle des ressources orphelines. "
      "RGESN, critère 3.7 : optimiser la sollicitation des environnements de développement, de préproduction ou de test. Support p. 36 : politique de rétention et purge.")}
<ol>
<li>Onglet <b>Cloud</b>, colonne K : choisissez un constat pour chacune des douze lignes.
<ul><li><b>Hors-production en continu</b> : environnement « recette » ou « dev » facturé 720 heures, soit tout le mois.</li>
<li><b>Surdimensionnée</b> : machine de production dont le processeur reste sous 10 % en moyenne. Ce seuil est celui de la DSI (entretien).</li>
<li><b>Orpheline</b> : aucune étiquette de propriétaire, et une remarque qui montre que la ressource ne sert plus (non attachée, volume supprimé, projet arrêté).</li>
<li><b>Rétention non maîtrisée</b> : stockage utile, avec un propriétaire, mais sans règle de suppression.</li>
<li><b>Production correcte</b> : le reste.</li></ul></li>
<li>Lignes 19 à 22 : le tableur additionne le coût de chaque constat. Saisissez les taux de réduction en <code>D20</code>, <code>D21</code> et <code>D22</code>, chacun déduit des données du client :
<ul><li>surdimensionnement : la remarque de la facture donne le prix de la taille inférieure (152 € contre 304 €) ;</li>
<li>ressources orphelines : suppression complète, après vérification auprès des équipes ;</li>
<li>sauvegardes : 12 mois utiles sur 30 conservés (entretien DSI), soit 1 − 12 ÷ 30.</li></ul>
Le taux du hors-production est déjà calculé en <code>D19</code> : 1 − 60 ÷ 168, soit 60 heures utiles par semaine sur 168 (entretien DSI ; même valeur que le support p. 43 et 72).</li>
<li>Lisez le gain mensuel en <code>{REF['cl_gain']}</code>, le gain annuel en <code>{REF['cl_an']}</code> et la part de la facture en <code>{REF['cl_part']}</code>.</li>
</ol>
{ctl(f"Hors-production : {fr(cat(CATS[1]))} € par mois ({fr(cat(CATS[1]) / R['cloud_total'] * 100)} % de la facture). Orphelines : {fr(cat(CATS[3]))} €. "
     f"Gain total : {fr(R['g_cloud_mois'], 1)} € par mois, soit {fr(R['g_cloud_mois'] * 12)} € par an et {fr(R['g_cloud_mois'] / R['cloud_total'] * 100)} % de la facture. "
     f"{R['sans_tag']} lignes n'ont pas de propriétaire.")}
{att("Trois limites. Une base de données arrêtée continue de facturer son stockage : le gain du hors-production est un maximum. "
     "Les émissions ne sont pas chiffrées : il faudrait l'export du rapport carbone du fournisseur (support p. 37), que le dossier ne contient pas. "
     "Tout le hors-production est à Francfort : pour une même machine m5.xlarge, Datavizta (relevé du 8 décembre 2026) donne des émissions d'usage 4,3 fois plus élevées en Allemagne qu'en France (40,0 contre 9,3). Le changement de région est une piste, à instruire avec la DSI. "
     "Hors support : le seuil de 10 % est aussi celui du contrôle « Low utilization Amazon EC2 instances » d'AWS Trusted Advisor (processeur à 10 % ou moins au moins 4 jours sur 14).")}

{h2("6")}
{pq("Un site lourd consomme chez l'hébergeur, sur le réseau et surtout sur le terminal du visiteur, qu'il pousse au renouvellement (support p. 38). "
    "Le RGESN fournit la grille commune au client, à son agence et à ses développeurs : vous allez l'appliquer à partir de mesures, pas d'impressions.")}
{base("RGESN, version de mai 2024 (Arcep et Arcom ; support p. 27) : 78 critères, application volontaire. Les libellés de l'onglet SiteWeb sont les libellés officiels. "
      "Support p. 39 : EcoIndex. MiNumEco g.3, p. 71 : s'appuyer sur les référentiels d'écoconception.")}
<h3>6.1 Apprendre à lire une mesure (5 minutes)</h3>
<ol>
<li>Ouvrez <b>ecoindex.fr</b>. Saisissez l'adresse d'une page publique de votre choix, par exemple <b>https://ecoresponsable.numerique.gouv.fr/</b>, et lancez l'analyse.</li>
<li>Repérez la note de A à G, le score sur 100, puis les trois grandeurs mesurées et la cible affichée pour chacune : poids de la page (cible 1,024 Mo), complexité du DOM (cible 600 éléments), nombre de requêtes (cible 40).</li>
</ol>
<p class="petit">Relevé du 8 décembre 2026 sur cette page : note B, 73 sur 100, 0,77 Mo, 342 éléments, 39 requêtes. La page a pu changer depuis.</p>
<p>Le site d'HexaLog n'est pas en ligne : ses mesures vous sont remises dans le fichier 4. Elles ont été produites le 8 décembre 2026 sur le site de démonstration de la formation,
avec un navigateur Chromium piloté par script, qui applique le calcul EcoIndex et 17 contrôles. Les colonnes « maquette » mesurent la version écoconçue livrée par l'agence.</p>
<h3>6.2 Remplir la grille RGESN</h3>
<ol>
<li>Onglet <b>SiteWeb</b>, lignes 4 à 17. La colonne C indique où trouver la preuve : un contrôle du fichier 4, la facture cloud ou un entretien.</li>
<li>Les constats des six premiers critères sont déjà reportés, à titre d'exemple. Pour les huit suivants, reportez le constat de chaque page (colonnes D et E). Pour les quatorze, choisissez le statut en colonne F (la colonne G reçoit un commentaire si besoin) :
<b>Validé</b>, <b>Non validé</b>, <b>Non applicable</b> (le critère est sans objet pour ce service), <b>À évaluer</b> (la preuve manque : vous dites laquelle demander) ou <b>En cours</b>. Ce sont les cinq valeurs de la grille officielle.</li>
<li>Un critère est validé seulement si toutes les pages examinées le respectent.</li>
<li>Les colonnes H et I reprennent le niveau de priorité et le niveau de difficulté que la grille officielle attribue à chaque critère. Servez-vous-en à l'étape 7 : un critère « Prioritaire » non validé pèse plus qu'un critère « Modéré ».</li>
<li>Lisez le décompte en <code>C19:C23</code>, le nombre de critères prioritaires non validés en <code>F19</code> et le score d'avancement en <code>F20</code>, puis les gains attendus de la maquette en <code>{REF['web_go']}</code> (données non transférées) et <code>{REF['web_kg']}</code> (émissions selon EcoIndex).</li>
</ol>
{ctl(f"Sur 14 critères : 12 non validés, dont 2 prioritaires (1.5 et 4.1), 1 non applicable, 1 à évaluer. Score d'avancement : 0 %. Avec la maquette : {fr(R['web_go'])} Go de moins par mois et {fr(R['web_kg'])} kgCO2e de moins par an.")}
<h3>6.3 Situer ce travail dans la grille officielle (3 minutes)</h3>
<ol>
<li>Ouvrez <code>grille-rgesn-officielle-arcep.xlsx</code> : c'est l'outil de déclaration d'écoconception publié par l'Arcep, le fichier que l'on remplit avec le client pour un audit complet. Il compte un onglet par famille de critères.</li>
<li>Onglet <b>6 Frontend</b>, critère 6.1. Repérez les colonnes « Niveau de priorité », « Évaluation » (la liste que vous venez d'utiliser), « Cible » (dans quel cas le critère est non applicable) et « Synthèse du moyen de test ou de contrôle ».</li>
<li>Onglet <b>Score d'avancement</b> : le score est la somme des critères validés divisée par la somme des critères applicables, avec un poids de 1,5 pour un critère prioritaire, 1,25 pour un critère recommandé et 1 pour un critère modéré. C'est le calcul de la cellule <code>F20</code> de votre classeur, limité à 14 critères.</li>
</ol>
{att("Vous avez examiné 14 critères sur 78 et deux pages : c'est un pré-diagnostic, pas une déclaration d'écoconception. Un audit complet remplit toute la grille officielle. Les émissions calculées par EcoIndex sont un ordre de grandeur issu d'un modèle : donnez-les comme telles. "
     "Enfin, l'agence annonçait « environ 5 Mo par page » : la mesure donne 15 718 Ko sur l'accueil. Une valeur déclarée se vérifie.")}

{h2("7")}
{pq("Le client ne peut pas tout faire : la DSI vous a dit ne pas pouvoir mener plus de deux projets lourds à la fois. "
    "Votre valeur est de lui dire par quoi commencer, et ce qu'il ne faut pas faire.")}
{base("Support p. 63 : matrice impact / effort (actions rapides, projets structurants, à faire si temps, à éviter). Support p. 34 : hiérarchie des leviers.")}
<ol>
<li>Onglet <b>Synthese</b>. Listez en colonne A les axes d'amélioration que vos constats font apparaître : visez dix à douze lignes, tous domaines confondus.</li>
<li>Pour chacun, choisissez l'impact (Fort ou Faible) et l'effort (Faible ou Fort). Le quadrant s'affiche en colonne E, avec les termes du support : « Quick win » (action rapide), « Projet structurant », « À faire si temps », « À éviter ».
<ul><li><b>Impact fort</b> : un gain chiffré de plus de 5 000 € par an, ou une action qui change les achats à l'échelle du parc, ou qui corrige un défaut touchant plus de la moitié d'un périmètre (un équipement sur deux, douze critères sur quatorze).</li>
<li><b>Effort fort</b> : un investissement, un appel d'offres ou un projet de plusieurs mois. Un réglage ou une suppression est un effort faible.</li></ul></li>
<li>Justifiez chaque ligne en une phrase, colonne F.</li>
<li>Traitez la proposition du fournisseur rapportée par la DSI : remplacer dès 2027 tous les ordinateurs par des modèles neufs « basse consommation ». Dans quel quadrant la placez-vous, et pourquoi ?</li>
</ol>
{ctl("Vous devez obtenir au moins trois lignes « Quick win » et au moins une ligne « À éviter ». Comparez votre matrice à celle du support, p. 63 : les positions y sont indicatives, "
     "« à recalculer sur les données du client ». C'est ce que vous venez de faire.")}

{h2("8")}
{pq("Un diagnostic sans plan d'actions reste un constat. Le plan dit qui fait quoi, pour quand, vers quelle cible, pour quel gain, et comment on vérifiera. "
    "C'est le document sur lequel la direction générale décide.")}
{base("Support p. 42 (traduire les gains dans la langue de chaque interlocuteur, donner une fourchette), p. 43 (origine de chaque cible), "
      "p. 70 (fiche d'indicateur : nom, formule, baseline, cible, source, fréquence, responsable ; 5 à 7 indicateurs au plus), p. 96 (feuille de route).")}
<ol>
<li>Onglet <b>Plan</b>. Reportez vos axes, sauf ceux classés « À éviter » : six actions au moins, dans l'ordre des priorités. Ajoutez une action de gouvernance, qui ne sort pas de la matrice mais des entretiens : désigner un référent numérique responsable (checklist du support p. 62 ; RGESN, critère 1.3).</li>
<li>Pour chaque action, renseignez la référence qui la justifie (page du support, fiche MiNumEco, critère du RGESN, texte), l'indicateur de suivi, sa valeur actuelle, la cible et l'origine de la cible.</li>
<li>Reportez les gains depuis les autres onglets, par une formule de lien (par exemple <code>=Postes!{REF['postes_tot']}</code>). En euros : colonne I. En tCO2e : colonnes J (valeur basse) et K (valeur haute) ; les kilogrammes se divisent par 1 000.</li>
<li>Ne comptez pas deux fois le même gain : le retrait des serveurs sans activité est compris dans le gain total de la salle. Si vous en faites une action séparée, retranchez-le de l'action de regroupement.</li>
<li>Écrivez « non chiffré » quand la donnée manque (veille, reconditionné, imprimantes, émissions du cloud), et notez ce qu'il faudrait mesurer.</li>
<li>Désignez un pilote parmi vos interlocuteurs et une échéance. L'appel d'offres de 2027 est le véhicule des actions d'achat.</li>
<li>Onglet <b>KPI</b> : rédigez au moins deux fiches d'indicateur sur le modèle du support, p. 70. Le corrigé en propose quatre, une par domaine.</li>
</ol>
{ctl(f"Si vous retenez les mêmes actions que le corrigé : total <code>{REF['plan_eur']}</code> = {fr(R['plan_eur'])} € par an, et entre {fr(R['plan_bas'], 1)} (<code>{REF['plan_bas']}</code>) "
     f"et {fr(R['plan_haut'], 1)} tCO2e par an (<code>{REF['plan_haut']}</code>). Vérifiez que chaque cible a une origine et qu'aucune action n'est comptée deux fois.")}

{h2("9")}
{pq("Le rapport est ce que le client garde. La direction générale lira la première page ; la DSI et les achats liront leurs lignes du plan ; le juridique cherchera les chiffres qu'il peut citer. "
    "Trois pages suffisent si chaque chiffre est juste et sourcé.")}
{base("Support p. 42 : afficher les bénéfices dans la langue de l'interlocuteur (euros pour la direction financière, tCO2e pour la RSE, conformité pour le juridique). "
      "Support p. 31 : des réductions mesurées, avec périmètre, méthode et date, plutôt que des qualificatifs.")}
<ol>
<li>Ouvrez <code>modele-rapport-diagnostic.docx</code>. Chaque rubrique porte une consigne en italique, à supprimer une fois la rubrique écrite.</li>
<li>En séance, rédigez trois rubriques. D'abord la 6, « Plan d'actions » : six lignes reprises de l'onglet Plan.</li>
<li>Puis la 8, « Limites et hypothèses », avec ce que vous avez noté en route : PUE estimé, gains non chiffrés, 14 critères sur 78, données déclarées, périmètres différents des deux sources de fabrication.</li>
<li>Enfin la 1, « L'essentiel pour décider » : cinq lignes, trois décisions, un total en euros et une fourchette en tCO2e.</li>
<li>Les rubriques 2, 3, 4, 5, 7 et 9 se remplissent par reprise du classeur (onglets Cadre, Postes à SiteWeb, Synthese, Plan et KPI) : terminez-les après la séance si le temps manque.</li>
<li>Relisez avec cette grille : chaque chiffre figure-t-il dans le classeur ? Chaque cible a-t-elle son origine ? Ai-je écrit quelque part « vert », « écoresponsable » ou « neutre » sans mesure derrière ?</li>
</ol>
<p>Restitution, dans les cinq dernières minutes : deux ou trois binômes lisent leur rubrique 1, comme devant la direction générale d'HexaLog.</p>

<h2 id="annexes">Annexes — sources et outils</h2>
<h3>A. Sources des valeurs et des repères, avec leur vérification</h3>
<div class="scroll"><table><tr><th>Valeur ou repère</th><th>Source</th><th>Vérification</th></tr>
<tr><td>Cas HexaLog : 450 salariés, 520 postes renouvelés tous les 3 ans, 60 serveurs, CPU 12 %, PUE 2,0, recette cloud allumée en continu</td><td>Support p. 6</td><td>Relu ; les totaux des fichiers sont contrôlés par le générateur du TP</td></tr>
<tr><td>Détail du parc, des serveurs, de la facture cloud, entretiens</td><td>Données fictives du TP, cohérentes avec la page 6</td><td>Sommes contrôlées : 1 140 équipements, 18 000 W, 12 % de CPU moyen</td></tr>
<tr><td>Serveurs : 315 360 → 50 458 kWh, 6 hôtes de 600 W, PUE 1,6, 80 000 €, retour en 1,5 an</td><td>Support p. 72, corrigé de l'atelier</td><td>Recalculé par le tableur : valeurs identiques</td></tr>
<tr><td>Électricité : 0,20 €/kWh ; 0,052 kgCO2e/kWh</td><td>Support p. 72 ; Base Carbone (ADEME), mix moyen France continentale 2024 : 0,0519</td><td>Valeur relue le 8 décembre 2026 dans les données ouvertes de l'ADEME</td></tr>
<tr><td>Électricité : 0,098 kgCO2e/kWh</td><td>Datavizta (Boavizta), France</td><td>Relevé dans l'outil le 8 décembre 2026</td></tr>
<tr><td>Fabrication : portable 260, fixe 300, écran 430, smartphone 63, imprimante 430 kgCO2e</td><td>EcoDiag, version 2025-09-01</td><td>Outil exécuté le 8 décembre 2026 avec les données du TP, situation actuelle et cible</td></tr>
<tr><td>Empreinte : portable 193, fixe 259, écran 92,6, smartphone 80,2 kgCO2e</td><td>Impact CO2 (ADEME)</td><td>Relevé le 8 décembre 2026 ; cycle de vie, usage compris</td></tr>
<tr><td>Écrans et imprimantes : 7 ans</td><td>Guide MiNumEco, fiche e.2, p. 53</td><td>Fiche relue dans le document</td></tr>
<tr><td>Smartphones : 5 ans</td><td>Règlement (UE) 2023/1670 ; support p. 30</td><td>Repris du support</td></tr>
<tr><td>Reconditionné : 30 %</td><td>Décret n° 2024-134, annexe, « Matériel informatique et téléphonie » : 20 % en 2024, 25 % en 2027, 30 % en 2030</td><td>Texte relu ; obligation des seuls acheteurs publics</td></tr>
<tr><td>Indicateurs MiNumEco : c.2, d.1, d.3, e.1, f.1, f.2, f.4, g.3, h.3, h.4, h.7</td><td>Guide de bonnes pratiques numérique responsable pour les organisations, version 1, 2023</td><td>Titres, pages et indicateurs relus fiche par fiche le 8 décembre 2026</td></tr>
<tr><td>Libellés, priorités et difficultés des 14 critères du RGESN</td><td>ecoresponsable.numerique.gouv.fr, RGESN 2024 ; grille officielle de l'Arcep</td><td>Libellés relus sur la page officielle, puis comparés à la grille officielle par le générateur du TP</td></tr>
<tr><td>Cibles EcoIndex : 1,024 Mo, 600 éléments, 40 requêtes</td><td>ecoindex.fr</td><td>Lues dans l'outil le 8 décembre 2026</td></tr>
<tr><td>Mesures du site : 15 718 Ko, 42 requêtes, C 66 ; 6 109,9 Ko, 20 102 éléments, E 32 ; maquette A 89 et A 85</td><td>Rapport de mesure du site de démonstration de la formation, 8 décembre 2026</td><td>Mesures réelles, recopiées du rapport</td></tr>
<tr><td>Hors-production : 60 heures par semaine</td><td>Support p. 43 et 72</td><td>Repris du support</td></tr>
<tr><td>Seuil de 10 % de processeur</td><td>Entretien DSI ; hors support : AWS Trusted Advisor</td><td>Documentation d'AWS lue ; outil non exécuté</td></tr></table></div>

<h3>B. Outils : ce qui a été exécuté pour préparer ce TP</h3>
<div class="scroll"><table><tr><th>Outil</th><th>État</th></tr>
<tr><td>EcoDiag</td><td>Exécuté le 8 décembre 2026 avec les quantités et les durées du TP ; libellés d'écran relevés le même jour</td></tr>
<tr><td>Impact CO2, Datavizta</td><td>Valeurs relevées le 8 décembre 2026</td></tr>
<tr><td>ecoindex.fr</td><td>Exécuté le 8 décembre 2026 sur ecoresponsable.numerique.gouv.fr</td></tr>
<tr><td>Classeur de calcul</td><td>Formules recalculées par un moteur de calcul indépendant du tableur et comparées aux valeurs attendues ; classeur non ouvert dans Excel ni dans LibreOffice</td></tr>
<tr><td>Base Empreinte</td><td>Valeur de la Base Carbone relue dans les données ouvertes ; le site lui-même demande un compte, non utilisé</td></tr>
<tr><td>Grille officielle du RGESN (outil de déclaration d'écoconception, Arcep, fichier du 6 mai 2024)</td><td>Téléchargée sur arcep.fr et lue le 8 décembre 2026 : libellés, priorités et difficultés des 14 critères comparés automatiquement à ceux du TP ; liste des évaluations et règle de score reprises. Fichier non ouvert dans Excel</td></tr>
<tr><td>Consoles carbone des fournisseurs cloud, AWS Trusted Advisor</td><td>Non exécutés : ils demandent un compte client</td></tr></table></div>

<h3>C. Pour aller plus loin</h3>
<ul>
<li><b>WeNR Light</b> (Institut du Numérique Responsable ; support p. 40) : questionnaire en ligne qui situe l'empreinte du système d'information par collaborateur par rapport à d'autres organisations. Utile au cadrage, avant le diagnostic détaillé.</li>
<li><b>NumEcoEval</b> (MiNumEco ; support p. 40) : calcul multicritère complet, au-delà du carbone.</li>
<li><b>Grille officielle du RGESN</b>, jointe au TP : à remplir en entier avec le client pour un audit complet des 78 critères ; elle produit le texte de la déclaration d'écoconception.</li>
</ul>
<p class="petit">Tous les numéros de page renvoient au support de formation, version 1.3. HexaLog est une entreprise fictive.</p>
</main></body></html>"""
