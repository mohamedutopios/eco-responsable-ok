"""Guide de l'apprenant et corrigé chiffré, construits à partir des données de generer.py."""

CSS = """
:root{--b:#0b4f5c;--t:#1d2a33;--g:#56646e;--l:#b8c2c8;--f:#eef1f3;--j:#fff4bf}
*{box-sizing:border-box}body{font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--t);max-width:960px;margin:0 auto;padding:1.5rem 1rem 4rem}
h1{font-size:1.7rem;margin:.2rem 0}h2{font-size:1.25rem;color:var(--b);border-bottom:2px solid var(--b);padding-bottom:.2rem;margin-top:2.4rem}
h3{font-size:1rem;margin:1.2rem 0 .3rem}p.s{color:var(--g);margin-top:0}
table{border-collapse:collapse;width:100%;margin:.6rem 0;font-size:.93rem}th,td{border:1px solid var(--l);padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:var(--f)}.tw{overflow-x:auto}
.d{display:inline-block;background:var(--b);color:#fff;border-radius:1rem;padding:.05rem .6rem;font-size:.8rem;margin-left:.5rem;vertical-align:middle}
.c{background:var(--f);border-left:4px solid var(--b);padding:.6rem .8rem;margin:.8rem 0}
.a{background:var(--j);border-left:4px solid #c9a400;padding:.6rem .8rem;margin:.8rem 0}
code{background:var(--f);padding:0 .25rem;border-radius:3px;font-size:.9em}ol li,ul li{margin:.25rem 0}
@media print{body{max-width:none;font-size:11pt}h2{break-after:avoid}table,.c,.a{break-inside:avoid}}
"""


def tab(entetes, lignes):
    return ('<div class="tw"><table><thead><tr>' + "".join(f"<th>{e}</th>" for e in entetes) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes) + "</tbody></table></div>")


def etape(n, titre, duree, pieces, outil, reperes, actions, controle, attention=""):
    return (f'<h2>Étape {n}. {titre}<span class="d">{duree} min</span></h2>'
            + tab(["Pièces de l'entreprise", "Outil", "Repères"], [(pieces, outil, reperes)])
            + "<ol>" + "".join(f"<li>{a}</li>" for a in actions) + "</ol>"
            + f'<div class="c"><strong>Point de contrôle.</strong> {controle}</div>'
            + (f'<div class="a"><strong>Attention.</strong> {attention}</div>' if attention else ""))


def html(g):
    R, fr = g["R"], g["fr"]
    reperes = tab(["N°", "Domaine", "Repère", "Source exacte", "Où le vérifier"],
                  [(r[0], r[1], r[2], f'{r[5]} — <a href="{r[7]}">lien</a>', g["OU"][r[0]]) for r in g["REPERES"]])
    corps = f"""
<h1>Diagnostic numérique responsable d'HexaLog</h1>
<p class="s">Travaux pratiques — 3 h 30 — votre guide de travail</p>

<h2>Votre mission</h2>
<p>HexaLog, entreprise de logistique de {g['EFFECTIF']} salariés, vous confie le diagnostic de son numérique. La direction générale attend
deux choses : <strong>une vision claire de la situation</strong> et <strong>les décisions à prendre en priorité</strong>.</p>
<p>Vous rendez un <strong>rapport de diagnostic</strong> (modèle fourni), appuyé sur un <strong>classeur de calcul</strong>.</p>

<h2>La démarche : quatre questions, toujours les mêmes</h2>
<p>Pour chaque domaine (postes, serveurs, cloud, site web), vous répondez à quatre questions, dans cet ordre.</p>
{tab(["", "Question", "Où trouver la réponse", "Dans le classeur"], [
    ("A", "Quelles sont les <strong>données</strong> de l'entreprise ?", "Dossier <code>1-dossier-entreprise</code> : inventaire, factures, relevés, devis, entretiens", "Cellules jaunes à recopier depuis les pièces"),
    ("B", "Quel est l'<strong>état actuel</strong>, comparé à quoi ?", "Indicateurs calculés, comparés aux repères publiés (onglet « Reperes »)", "Colonnes de repère et de constat"),
    ("C", "Quelle <strong>action</strong> proposer, et <strong>sur quelle base</strong> ?", "Le repère qui fixe la cible : un règlement, un référentiel public, un outil du métier", "Colonne « Repère n° »"),
    ("D", "Quel <strong>gain</strong> attendre ?", "Calcul à partir des données de l'entreprise : €, kWh, kgCO2e par an", "Colonnes de gain (formules grises), puis onglet « Plan »")])}
<div class="a"><strong>Règle de la mission.</strong> Aucune valeur ne vient de nulle part. Une donnée vient d'une pièce de l'entreprise.
Une cible vient d'un repère publié. Un gain vient d'un calcul que le client peut refaire. Si vous ne pouvez pas citer l'origine d'un chiffre, vous ne l'écrivez pas.</div>

<h2>Ce qui vous est fourni</h2>
{tab(["Dossier ou fichier", "Contenu"], [
    ("<code>1-dossier-entreprise/</code>", "Les documents remis par HexaLog : 00 fiche et entretiens, 01 inventaire du parc, 02 facture d'électricité, 03 relevé de la salle serveurs, 04 devis de l'intégrateur, 05 facture cloud, 06 rapport de mesure du site web, 07 proposition du fournisseur de matériel"),
    ("<code>2-referentiels/</code>", "Les repères et leurs sources, le guide de bonnes pratiques de la MiNumEco (PDF), le RGESN complet (PDF), la grille de déclaration du RGESN (Arcep, tableur)"),
    ("<code>classeur-diagnostic.xlsx</code>", "Le classeur à compléter. Jaune : à saisir. Gris : formules. Blanc : libellés et repères. Chaque onglet se termine par une notice : pour chaque chiffre, d'où il vient, comment il est calculé, à quoi il sert"),
    ("<code>modele-rapport-diagnostic.docx</code>", "Le modèle du rapport à remettre")])}
<h3>Outils utilisés</h3>
{tab(["Outil", "Usage dans le TP", "Accès"], [
    ("Tableur (Excel ou LibreOffice Calc)", "Calculs du diagnostic", "Installé sur votre poste"),
    ("EcoDiag (CNRS, GDS EcoInfo)", "Empreinte carbone de fabrication d'un parc d'équipements", f'<a href="{g["URL_ECODIAG"]}">{g["URL_ECODIAG"]}</a>'),
    ("RGESN (PDF) et sa grille de déclaration (Arcep)", "Critères d'écoconception du site web et du cloud. La grille est un tableur à remplir à la main : aucun outil ne juge les critères à votre place", "Fournis dans <code>2-referentiels</code>"),
    ("Guide de bonnes pratiques de la MiNumEco", "Repères pour les postes et la salle serveurs", "Fourni dans <code>2-referentiels</code>"),
    ("EcoIndex", "Outil en ligne : on saisit l'adresse d'une page, il mesure son poids, ses requêtes, son nombre d'éléments et calcule sa note. "
     "Les mesures de la pièce 06 suivent cette méthode ; vous les contrôlez en ligne à l'étape 4 si le site est accessible", '<a href="https://www.ecoindex.fr">ecoindex.fr</a>'),
    ("Outils de développement du navigateur, onglet « Réseau »", "Voir chaque fichier chargé par une page : poids, compression, cache", "Touche F12 dans Firefox, Chrome ou Edge")])}

<h2>Déroulé</h2>
{tab(["Étape", "Objet", "Durée"], [("0", "Cadrage : lire le dossier et les repères", "15 min"), ("1", "Postes de travail et smartphones", "40 min"),
    ("2", "Salle serveurs", "45 min"), ("3", "Cloud", "30 min"), ("4", "Site web", "30 min"), ("5", "Plan d'actions", "30 min"),
    ("6", "Rapport", "20 min"), ("", "<strong>Total, hors pause</strong>", "<strong>3 h 30</strong>")])}
<p>Ces durées sont indicatives.</p>

<h2>Comment lire les consignes</h2>
<p>Vous travaillez toujours avec <strong>deux fichiers ouverts</strong> : une pièce du dossier, où vous <strong>lisez</strong> ; le classeur <code>classeur-diagnostic.xlsx</code>, où vous <strong>écrivez</strong>.</p>
<ul><li>Une « pièce » est un fichier du dossier <code>1-dossier-entreprise</code>. Son numéro est le début de son nom : la pièce 01 est <code>01-inventaire-parc.csv</code>.</li>
<li>Un « onglet » et une référence de cellule (<code>B4:D7</code>) désignent toujours le classeur <code>classeur-diagnostic.xlsx</code>, jamais une pièce.</li>
<li>Dans le classeur, vous ne saisissez que dans les cellules jaunes.</li>
<li>« Reportez » et « copiez » veulent dire : recopiez la valeur de la pièce telle quelle, sans calcul.</li>
<li>La pièce 03 a deux fichiers : <code>03-releve-salle-serveurs.html</code> (le relevé complet) et <code>03-releve-salle-serveurs.csv</code> (le tableau des serveurs seul, pour le copier).</li>
<li>Les pièces <code>.csv</code> s'ouvrent avec le tableur. Si une fenêtre d'import s'affiche, choisissez le séparateur point-virgule et le jeu de caractères UTF-8.</li>
<li>Un repère se saisit sous la forme <code>R1</code>. Si une action s'appuie sur deux repères, saisissez les deux, séparés par une virgule : <code>R6, R7</code>.</li>
<li>Chaque « point de contrôle » donne la cellule du classeur où lire la valeur annoncée. Si votre valeur diffère, reprenez l'étape avant de continuer.</li></ul>

<h2>Lexique</h2>
{tab(["Terme", "Signification"], [
    ("kgCO2e, tCO2e", "Kilogramme, tonne d'équivalent CO2 : unité qui additionne tous les gaz à effet de serre"),
    ("kWh, MWh", "Kilowattheure, mégawattheure : unités d'énergie électrique. 1 MWh = 1 000 kWh"),
    ("DSI", "Direction des systèmes d'information"),
    ("Serveur dédié", "Serveur physique qui ne fait tourner qu'une application"),
    ("Hôte de virtualisation, machine virtuelle", "Un hôte est un serveur physique qui fait tourner plusieurs serveurs logiciels, les machines virtuelles"),
    ("Baie, confinement", "Une baie est l'armoire qui contient les serveurs. Confiner, c'est séparer par des cloisons l'air froid qui entre dans les baies de l'air chaud qui en sort"),
    ("PDU", "Power Distribution Unit : bloc de prises électriques d'une baie. Une prise « pilotée » mesure la consommation"),
    ("PUE", "Power Usage Effectiveness : énergie totale de la salle ÷ énergie des serveurs. À 2,0, la salle consomme deux fois ce que consomment les serveurs"),
    ("DOM", "Document Object Model : l'ensemble des éléments d'une page web. Plus ils sont nombreux, plus la page est lourde à afficher"),
    ("EcoIndex", "Méthode publique qui note une page web de A à G à partir de son poids, de ses requêtes et de son nombre d'éléments"),
    ("RGESN", "Référentiel général d'écoconception de services numériques : 78 critères publiés par l'État en mai 2024"),
    ("Arcep", "Autorité de régulation des communications électroniques, des postes et de la distribution de la presse. Elle publie la grille de déclaration du RGESN"),
    ("MiNumEco", "Mission interministérielle numérique écoresponsable. Elle publie le guide de bonnes pratiques fourni"),
    ("Facteur d'émission", "Quantité de CO2e émise par unité : ici, par kWh d'électricité consommé"),
    ("Compteur divisionnaire", "Compteur électrique placé sur une partie du bâtiment, ici la salle serveurs seule"),
    ("Production, recette, développement", "Trois environnements d'une application : la production sert les utilisateurs ; la recette sert aux tests avant mise en service ; le développement (« dev ») sert aux développeurs. Recette et développement forment le « hors-production »"),
    ("3G simulée", "Test de chargement d'une page avec un débit volontairement limité à celui d'un réseau mobile 3G"),
    ("ADEME", "Agence de la transition écologique. Elle publie la Base Carbone, d'où vient le facteur d'émission de l'électricité"),
    ("SDES", "Service des données et études statistiques du ministère chargé de l'énergie. Il publie le prix moyen de l'électricité")])}
"""
    corps += etape(0, "Cadrage", 15, "00 fiche et entretiens", "—", "Onglet « Reperes » ; <code>reperes-et-sources.html</code>", [
        "Lisez la pièce 00 : la fiche de l'entreprise, la liste des pièces, les quatre entretiens.",
        "Notez ce que demande la direction générale et par quoi elle veut commencer.",
        "Ouvrez <code>classeur-diagnostic.xlsx</code>, onglet « Reperes ». Lisez les seize repères, numérotés R1 à R16 : ce sont les seules cibles que vous utiliserez. La colonne « Où le vérifier » indique le fichier et la page.",
        "Relevez dans la pièce 00 ce que la direction générale dit du pilotage du sujet. Comparez-le au repère R16 : ce sera la première action de votre plan.",
        "Vérifiez-en un vous-même : ouvrez le PDF de la MiNumEco à la page 53 et retrouvez la phrase du repère R1.",
        "Ouvrez <code>2-referentiels/reperes-et-sources.html</code> et lisez les cinq règles de lecture en bas de page."],
        "Vous savez dire, pour chaque domaine, quelle pièce contient les données et quels repères s'appliquent.")
    ex = g["PARC"][0]; exc, exf, exs = g["CIBLES"][ex[0]][0], g["FAB"][ex[0]], g["SURCOUT"][ex[0]]
    ea, eb = ex[1] / ex[2], ex[1] / exc
    SV, M = g["SERVEURS"], g["MESURES"]
    w_zombie, w_hotes = SV[-1][2] * SV[-1][3], g["HOTES_CIBLE"] * g["W_HOTE"]
    dedies = sum(s[2] for s in SV if s[1] == "Dédié")
    corps += etape(1, "Postes de travail et smartphones", 40, "01 inventaire du parc ; 07 proposition du fournisseur ; entretien Achats", "EcoDiag", "R1, R2, R3", [
        "<strong>A. Données.</strong> Ouvrez la pièce 01, <code>1-dossier-entreprise/01-inventaire-parc.csv</code>. Elle contient quatre lignes (portables, fixes, écrans, smartphones) et trois colonnes de chiffres. "
        "Ouvrez ensuite le classeur <code>classeur-diagnostic.xlsx</code>, onglet « Postes ». Recopiez les chiffres de la pièce dans les cellules jaunes <code>B4:D7</code>, ligne par ligne.",
        "Les trois colonnes portent le même titre dans la pièce et dans le classeur : « Nombre » en B, « Durée de renouvellement (ans) » en C, « Prix d'achat moyen (€ HT) » en D.",
        "Lisez l'entretien « Achats » de la pièce 00. Il donne la garantie achetée aujourd'hui (3 ans pour les ordinateurs, 2 ans pour les smartphones) "
        "et la date du prochain appel d'offres. Vous citerez ces deux informations dans le rapport.",
        "<strong>B. État actuel.</strong> Comparez chaque durée au repère : R1 pour les ordinateurs et les écrans, R2 pour les smartphones. "
        "Saisissez la durée cible en <code>E4:E7</code> et le numéro du repère en <code>F4:F7</code>. La colonne « Constat » indique l'écart.",
        "Une durée déjà égale au repère reste inchangée : c'est un point conforme, à citer dans le rapport.",
        f'<strong>Outil.</strong> Ouvrez <a href="{g["URL_ECODIAG"]}">EcoDiag</a>. À l\'ouverture, choisissez la méthode « Par liste d\'inventaire (stock) ». '
        "L'outil propose quatre lignes : « PC fixe sans écran – PC fixe (moy.) », « PC fixe sans écran – Station de travail (moy.) », "
        "« PC portable – Modèle par défaut », « Écran – Modèle par défaut ». Laissez la quantité de la ligne « Station de travail » à 0. "
        "Avec la liste « ajouter un élément », ajoutez une ligne « Smartphone ».",
        "Saisissez pour chaque ligne la quantité et la durée de vie <strong>actuelle</strong>. L'outil affiche sa règle de calcul : quantité × facteur ÷ durée de vie.",
        "Relevez pour chaque ligne la valeur de la colonne « kgCO2e/an » (fabrication, transport et fin de vie). Saisissez-la dans le classeur, onglet « Postes », colonne P, sur la ligne du même équipement (<code>P4:P7</code>). Le total se calcule en <code>B11</code>.",
        "Divisez la fabrication annuelle de chaque ligne par (quantité ÷ durée) : vous obtenez l'empreinte d'un équipement. Saisissez en <code>K4:K7</code> la valeur obtenue, arrondie à l'unité. "
        "Elle doit être égale à celle du repère R3 (onglet « Reperes », ligne R3, colonne « Repère »). Si elle diffère, reprenez la saisie dans EcoDiag.",
        "Remplacez dans EcoDiag les durées actuelles par les durées cibles. Relevez de la même façon la valeur de chaque ligne et saisissez-la en colonne Q (<code>Q4:Q7</code>). Le total se calcule en <code>B12</code>.",
        "<strong>C et D. Gains.</strong> Lisez les achats évités (colonne I), l'économie brute (colonne J) et les kgCO2e évités (colonne L). Le gain en CO2e est calculé deux fois : par le tableau (<code>L8</code>) et par EcoDiag (<code>B13</code>). La cellule <code>B14</code> donne la différence entre les deux, et <code>B15</code> dit si les deux calculs donnent le même gain. Si ce n'est pas le cas, une valeur est mal saisie en K, P ou Q.",
        "<strong>Comment le classeur calcule ces colonnes (cellules grises), et comment les lire.</strong> Chaque ligne du tableau suit le même calcul :"
        + tab(["Colonne", "Calcul", "Ce que cela veut dire"], [
            ("G. Achats par an, actuels", "Nombre ÷ Durée de renouvellement", "Ce que l'entreprise achète aujourd'hui, en moyenne par an, pour renouveler son parc"),
            ("H. Achats par an, cible", "Nombre ÷ Durée cible", "Ce qu'elle achètera chaque année quand les équipements seront gardés jusqu'à la durée cible"),
            ("I. Achats évités par an", "G − H", "Équipements qu'on n'achète plus chaque année. 0 si la durée est déjà à la cible"),
            ("J. Économie brute (€ par an)", "I × Prix d'achat moyen", "Dépense d'achat évitée chaque année, avant le surcoût des garanties longues"),
            ("L. kgCO2e évités par an", "I × Fabrication par unité (colonne K)", "Émissions de fabrication évitées chaque année"),
            ("O. Économie nette (€ par an)", "J − H × Surcoût par achat (colonne N)", "Le surcoût de la pièce 07 se paie sur chaque équipement encore acheté. C'est ce gain qui va dans le plan")])
        + "Le classeur affiche une décimale mais calcule avec la valeur exacte. La ligne 8 est la somme des quatre lignes.",
        "Garder un équipement 5 ans a un coût. Ouvrez la pièce 07, <code>07-proposition-fournisseur-materiel.html</code>, et saisissez dans le classeur, onglet « Postes », cellules <code>N4:N7</code>, le surcoût par équipement acheté (0 pour les écrans, qui ne changent pas). "
        "La colonne O donne l'économie <strong>nette</strong> : économie brute, moins le surcoût payé sur chaque achat. C'est elle qui va dans le plan."],
        f"Total des achats évités (<code>I8</code>) : {fr(sum(R['evites']), 1)} équipements par an. Économie nette (<code>O8</code>) : {fr(R['net_postes'])} € par an. Gain en CO2e : {fr(R['kg_postes'], 1)} kgCO2e par an selon le tableau (<code>L8</code>), {fr(R['eco_actuel'] - R['eco_cible'])} selon EcoDiag (<code>B13</code>). Différence (<code>B14</code>) : {fr(R['eco_actuel'] - R['eco_cible'] - R['kg_postes'], 1)} kgCO2e, due aux arrondis d'EcoDiag. <code>B15</code> affiche « Les deux calculs donnent le même gain ».",
        "Le repère R1 parle de <strong>garantie</strong>, pas de durée d'usage. Votre préconisation doit donc dire les deux : garder les ordinateurs 5 ans "
        "<em>et</em> exiger 5 ans de garantie dans l'appel d'offres de 2027. Même logique pour R2 : le règlement impose des mises à jour pendant 5 ans après la fin de commercialisation du modèle, "
        "mais seulement celles que le fabricant produit ; l'appel d'offres doit donc exiger des mises à jour jusqu'à 5 ans après la livraison. "
        "Le surcoût de ces clauses est celui de la pièce 07 : un gain annoncé sans lui serait surestimé.")
    corps += etape(2, "Salle serveurs", 45, "02 facture d'électricité ; 03 relevé de la salle ; 04 devis ; entretien DSI", "Tableur, EcoDiag",
                   "R3, R4, R5, R6, R7, R14, R15", [
        "<strong>A. Données.</strong> Ouvrez <code>1-dossier-entreprise/03-releve-salle-serveurs.csv</code> (le tableau des serveurs de la pièce 03). Copiez ses sept lignes, sans la ligne de titres, dans le classeur, onglet « Serveurs », cellules <code>A4:F10</code>. Les colonnes sont dans le même ordre.",
        "Ouvrez la pièce 02, <code>02-facture-electricite-2026-10.html</code>. Dans le même onglet « Serveurs », saisissez la « Consommation de la période » en <code>B14</code> et le « Total hors TVA » en <code>B15</code> (pas le total TTC). Le prix du kWh se calcule en <code>B16</code>.",
        "Comparez le prix obtenu en <code>B16</code> au repère R15. Le repère donne deux valeurs ; HexaLog consomme environ 856 MWh par an (71 300 kWh × 12 mois), "
        "donc la tranche « 500 à 1 999 MWh » s'applique : 0,1567 € par kWh (onglet « Reperes », ligne R15, colonne « Valeur »). "
        "Notez l'écart sur votre brouillon : vous le citerez dans le rapport, rubrique 3. Le calcul garde le prix de la facture.",
        "Ouvrez <code>03-releve-salle-serveurs.html</code>, tableau « Compteurs du mois (744 heures) ». Saisissez l'énergie des prises pilotées (PDU) en <code>B17</code> et celle du compteur divisionnaire de la salle en <code>B18</code>. "
        "Le PUE se calcule en <code>B19</code> : énergie totale de la salle ÷ énergie des serveurs.",
        "Toujours dans la pièce 03 : saisissez en <code>B21</code> le nombre de machines virtuelles (colonne « Observation » de la ligne « Hôtes de virtualisation ») "
        "et en <code>B22</code> la consigne de climatisation (rubrique « Refroidissement » de <code>03-releve-salle-serveurs.html</code>).",
        "<strong>B. État actuel.</strong> Lisez les huit indicateurs (lignes 26 à 33). Pour les quatre qui ont un repère (cellules jaunes), rédigez le constat en colonne F : la valeur et le repère.",
        "<strong>C. Préconisations.</strong> C'est vous, consultant, qui préconisez. Une préconisation est une action que vous recommandez à HexaLog, justifiée par un repère et par un gain calculé. "
        "Pour la salle serveurs, trois actions sont étudiées (lignes 43 à 45) :"
        + tab(["Action", "Ce qu'il faut pour la chiffrer", "D'où vient l'information"], [
            ("S1. Arrêter les serveurs sans activité", "Leur puissance", "Relevé, pièce 03 : rien à acheter"),
            ("S2. Regrouper les serveurs utiles sur moins de machines", "Le nombre de serveurs neufs, leur puissance, leur prix", "Devis, pièce 04"),
            ("S3. Confiner les baies", "Le PUE après travaux, le prix des travaux", "Devis, pièce 04")]),
        "<strong>Pourquoi un devis ?</strong> S2 et S3 demandent un achat et des travaux : sans prix ni engagement technique, on ne peut calculer ni le gain ni le temps de retour. "
        "HexaLog a déjà demandé ce devis à son intégrateur, l'entreprise qui installe et maintient ses serveurs (entretien « DSI », pièce 00). "
        "Le devis n'est pas une préconisation : c'est l'offre commerciale d'un fournisseur. Votre travail est de dire, lot par lot, si elle se justifie.",
        "Ouvrez le devis, pièce 04, <code>04-devis-integrateur.html</code>. Saisissez ses engagements (nombre de serveurs hôtes, puissance, PUE) et ses prix en <code>B36:B40</code>.",
        "Acheter des serveurs neufs a une empreinte de fabrication. Dans EcoDiag, ajoutez une ligne « Serveur – Modèle par défaut » : quantité du devis, durée de vie égale à la garantie du devis. "
        "Relevez la valeur en kgCO2e par an et saisissez-la en <code>B41</code>. Le gain en CO2e du regroupement (ligne 44) en est diminué.",
        "Saisissez en <code>B43:B45</code> le repère qui justifie chaque action, sous la forme <code>R4</code>. Cherchez-le dans l'onglet « Reperes », domaine « Serveurs ». "
        "Le confinement s'appuie sur deux repères : celui qui recommande de confiner et celui qui fixe la cible de PUE.",
        "<strong>D. Gains.</strong> Lisez pour chaque action les kWh évités, l'économie, les kgCO2e évités et le temps de retour (lignes 43 à 46).",
        "<strong>Comment le classeur calcule (cellules grises), et comment lire le résultat.</strong> Une puissance en watts devient une énergie annuelle ainsi : W ÷ 1 000 × 8 760 heures × PUE."
        + tab(["Cellule", "Calcul", "Ce que cela veut dire"], [
            ("<code>G4:G10</code> Puissance totale d'une famille", "Nombre × Puissance par serveur", "Ce que consomment, à chaque instant, tous les serveurs de la famille"),
            ("<code>B26</code> Consommation annuelle de la salle", "Puissance totale (<code>G11</code>) ÷ 1 000 × 8 760 × PUE (<code>B19</code>)", "Électricité des serveurs et de leur refroidissement sur un an"),
            ("<code>B27</code> Coût annuel", "<code>B26</code> × prix du kWh (<code>B16</code>)", "Ce que la salle coûte en électricité aujourd'hui"),
            ("<code>B28</code> Émissions annuelles", "<code>B26</code> × facteur d'émission (<code>B20</code>)", "Émissions dues à l'électricité de la salle"),
            ("<code>B30</code> Part des serveurs virtualisés", "Machines virtuelles ÷ (machines virtuelles + serveurs dédiés)", "Plus elle est haute, plus les serveurs physiques sont partagés. Aucune cible chiffrée publiée : à faire progresser"),
            ("<code>C43</code> kWh évités, S1", "Puissance des serveurs sans activité (<code>G10</code>) ÷ 1 000 × 8 760 × PUE", "Électricité qui disparaît quand on les éteint"),
            ("<code>C44</code> kWh évités, S2", "(Puissance totale − serveurs sans activité − hôtes du devis) ÷ 1 000 × 8 760 × PUE", "Écart entre les serveurs utiles d'aujourd'hui et les hôtes neufs qui les remplacent"),
            ("<code>C45</code> kWh évités, S3", "Puissance des hôtes ÷ 1 000 × 8 760 × (PUE mesuré − PUE du devis)", "Électricité de refroidissement économisée une fois les baies confinées"),
            ("Colonne D, Économie", "kWh évités × prix du kWh (<code>B16</code>)", "Gain annuel en euros de l'action"),
            ("Colonne E, kgCO2e évités", "kWh évités × facteur d'émission (<code>B20</code>) ; pour S2, moins la fabrication des hôtes neufs (<code>B41</code>)", "Gain annuel en CO2e, net de la fabrication du matériel acheté"),
            ("Colonne H, Retour", "Investissement (colonne G) ÷ Économie (colonne D)", "Nombre d'années pour que l'économie rembourse l'investissement. Plus il est court, plus l'action est facile à défendre")]),
        "Lisez la ligne 49 : le relèvement de la consigne est une quatrième action, sans investissement, dont le gain ne peut pas être chiffré avec les pièces fournies."],
        f"PUE mesuré (<code>B19</code>) : {fr(R['pue'], 1)}. Consommation annuelle de la salle (<code>B26</code>) : {fr(R['kwh_actuel'])} kWh.",
        "Les trois gains se calculent dans l'ordre : on arrête d'abord les serveurs sans activité, on regroupe ensuite, on confine enfin. "
        "Regardez le temps de retour de chaque lot séparément : le devis les additionne, votre rôle est de les distinguer. "
        "Comparez aussi le PUE promis par le devis au repère R6. Hypothèse du calcul, à écrire dans le rapport : le PUE reste à 2,0 tant que les baies ne sont pas confinées.")
    corps += etape(3, "Cloud", 30, "05 facture cloud ; entretien DSI", "Tableur", "R8, R9, R10, R11", [
        "<strong>A. Données.</strong> Ouvrez la pièce 05, <code>1-dossier-entreprise/05-facture-cloud-2026-11.csv</code>. Copiez ses douze lignes, sans la ligne de titres, dans le classeur, onglet « Cloud », cellules <code>A4:J15</code>. Les colonnes sont dans le même ordre.",
        "<strong>B. État actuel.</strong> Vous cherchez sur la facture les quatre situations que le RGESN demande d'éviter (repères R8 à R11). "
        "Chaque situation se reconnaît à un signe visible dans une pièce du dossier. Classez chaque ligne en colonne K avec la liste déroulante, en appliquant ce tableau dans l'ordre :"
        + tab(["Constat", "Ce que demande le repère", "Signe à chercher", "Pièce où il se trouve"], [
            ("Hors-production en continu", "R8, critère 3.7 : environnements de développement et de test désactivés quand ils sont inutilisés",
             "Environnement « recette » ou « dev » facturé 720 heures, soit tout le mois, alors qu'il sert 60 heures par semaine",
             "Facture, colonnes « Environnement » et « Heures facturées » ; entretien DSI"),
            ("Surdimensionnée", "R10, critère 3.2 : ressources adaptées au besoin",
             f"Machine de production dont le processeur reste sous {g['SEUIL_CPU']} % en moyenne. Ce seuil est la règle interne d'HexaLog, pas une valeur publiée",
             "Facture, colonne « Processeur, moyenne (%) » ; entretien DSI"),
            ("Orpheline", "R9, critère 2.7 : lister les composants actifs et traiter ceux qui ne sont plus utilisés",
             "Aucun propriétaire, et une remarque qui indique l'absence d'usage (non attaché, volume supprimé, projet arrêté)",
             "Facture, colonnes « Propriétaire (étiquette) » et « Remarque »"),
            ("Rétention non maîtrisée", "R11, critère 7.2 : durée de conservation définie, suppression au-delà",
             "Stockage de sauvegardes sans règle de suppression ; 30 mois conservés pour 12 nécessaires",
             "Facture, colonne « Remarque » ; entretien DSI"),
            ("Production correcte", "—", "Aucun des quatre signes", "—")])
        + "Les cinq noms de constat sont ceux de ce TP : ils ne viennent pas d'un référentiel. Ce qui est publié, ce sont les quatre critères du RGESN.",
        "<strong>C. Préconisations.</strong> Saisissez en <code>B20:B23</code> le repère qui justifie chaque action, sous la forme <code>R8</code> : c'est celui de la deuxième colonne du tableau ci-dessus.",
        "<strong>D. Gains.</strong> Saisissez la part évitable de chaque constat en <code>D20:D23</code>, <strong>sous forme de formule</strong> pour ne pas arrondir :"
        "<ul><li>hors-production : <code>=1-60/168</code> (heures utiles ÷ heures de la semaine, entretien DSI) ;</li>"
        "<li>surdimensionnée : <code>=1-152/304</code> (tarif de la machine inférieure ÷ tarif actuel, remarque de la facture) ;</li>"
        "<li>orpheline : <code>=1</code> ;</li><li>rétention : <code>=1-12/30</code> (mois nécessaires ÷ mois conservés, entretien DSI).</li></ul>",
        "<strong>Comment le classeur calcule (cellules grises).</strong>"
        + tab(["Cellule", "Calcul"], [
            ("<code>C20:C23</code> Coût mensuel concerné", "Somme des coûts mensuels (colonne H) des lignes 4 à 15 qui portent ce constat en colonne K"),
            ("<code>E20:E23</code> Gain mensuel", "Coût mensuel concerné × Part évitable"),
            ("<code>F20:F23</code> Gain annuel", "Gain mensuel × 12"),
            ("<code>E25</code> Part de la facture évitable", "Total des gains mensuels (<code>E24</code>) ÷ total de la facture (<code>H16</code>)")])],
        f"Facture mensuelle (<code>H16</code>) : {fr(R['cloud_total'])} €. Part évitable (<code>E25</code>) : {fr(R['g_cloud_mois'] / R['cloud_total'] * 100)} %.",
        "Hypothèse à écrire dans le rapport : le coût des sauvegardes est proportionnel au nombre de mois conservés. Le gain en CO2e du cloud n'est pas calculé : le fournisseur n'a communiqué aucune donnée d'empreinte. On l'écrit dans les limites du rapport ; on n'invente pas un facteur.")
    ua, um = g.get("URL_SITE_ACTUEL", ""), g.get("URL_SITE_MAQUETTE", "")
    adresses = (f'site actuel : <a href="{ua}">{ua}</a> ; maquette : <a href="{um}">{um}</a>' if ua and um
                else "le formateur vous donne les deux adresses si le site est en ligne ; sinon, passez cette consigne")
    corps += etape(4, "Site web", 30, "06 rapport de mesure ; entretien « Responsable du site web » (pièce 00)",
                   'EcoIndex (<a href="https://www.ecoindex.fr">ecoindex.fr</a>) ; outils de développement du navigateur ; RGESN (PDF) et grille de l\'Arcep', "R12, R13", [
        "Cette étape contient quatre travaux. Un outil en ligne fait le premier ; le navigateur vous aide pour le deuxième ; aucun outil ne fait le troisième ; le quatrième est une saisie :"
        + tab(["Travail", "Outil", "Ce que l'outil fait seul", "Ce qui reste à votre charge"], [
            ("Mesurer une page : poids, requêtes, nombre d'éléments, note", "EcoIndex, en ligne", "Tout : il charge la page et calcule", "Comparer aux cibles (repère R12)"),
            ("Contrôler la compression, le cache, la vidéo (critères 4.1, 6.2, 6.3)", "Outils de développement du navigateur, onglet « Réseau »",
             "Il liste chaque fichier chargé, avec son poids et ses en-têtes", "Compter les fichiers en défaut"),
            ("Juger les critères d'organisation (1.5, 6.1, 8.1)", "Aucun", "—", "Lire les entretiens ; demander le document manquant"),
            ("Enregistrer le résultat", "Grille de l'Arcep (tableur)", "Elle additionne les statuts", "Choisir chaque statut et écrire la preuve")]),
        "<strong>A. Données.</strong> Ouvrez la pièce 06, <code>1-dossier-entreprise/06-rapport-mesure-site-web.html</code>. C'est le rapport de mesure remis par HexaLog : "
        "les mesures ont été faites le 8 décembre 2026 avec un navigateur automatisé, selon la méthode EcoIndex. "
        "Recopiez les six lignes du tableau « Mesures principales » dans le classeur, onglet « SiteWeb », cellules <code>B4:C9</code> (site actuel) et <code>E4:F9</code> (maquette).",
        f"<strong>Contrôle avec l'outil en ligne</strong> ({adresses}). Ouvrez <a href=\"https://www.ecoindex.fr\">ecoindex.fr</a>, saisissez l'adresse de la page d'accueil du site actuel et lancez l'analyse. "
        "Comparez le poids, le nombre de requêtes, le nombre d'éléments et la note à ceux de la pièce 06 (<code>B4:B7</code>). Refaites-le pour la maquette. "
        "Le nombre de requêtes, le nombre d'éléments et la note doivent être les mêmes que dans la pièce 06. Le poids du site actuel est plus faible en ligne : dans le résultat, rubrique « Détail des requêtes », la ligne « Vidéo » pèse moins de 1 Ko, alors que la pièce 06 compte la vidéo entière (« Mesures de détail » : 4 465,5 Ko). Notez les écarts sur votre brouillon. Le calcul garde les valeurs de la pièce 06.",
        "<strong>B. État actuel.</strong> Comparez le poids, les requêtes et le nombre d'éléments aux cibles du repère R12 (lignes 4 à 6, colonne D « Repère (R12) »). "
        "Ces cibles sont celles qu'ecoindex.fr affiche dans chaque résultat d'analyse.",
        "Ouvrez <code>2-referentiels/rgesn-2024-referentiel-officiel.pdf</code>. Pour chacun des sept critères du classeur (lignes 13 à 19), allez aux pages indiquées en colonne B "
        "et lisez la rubrique « Moyen de test ou de contrôle » : elle dit ce qu'il faut vérifier.",
        "Cherchez la preuve de chaque critère à l'endroit indiqué :"
        + tab(["Critère", "Ce qu'il faut vérifier", "Où est la preuve dans le dossier", "Outil pour le contrôler soi-même sur le site"], [
            ("1.5", "Des objectifs de réduction sont-ils fixés ?", "Pièce 00, entretien « Responsable du site web », question « Comment l'écoconception est-elle organisée ? »", "Aucun : c'est une question à poser"),
            ("2.3", "Le site reste-t-il utilisable en bas débit ?", "Pièce 06, « Mesures de détail », ligne « Page prête en 3G simulée (s) »", "Navigateur, onglet « Réseau », limitation du débit"),
            ("4.1", "Une vidéo ou un son démarre-t-il seul ?", "Pièce 06, « Mesures de détail », ligne « Vidéo en lecture automatique »", "Ouvrir la page et regarder"),
            ("6.1", "Un poids maximal et une limite de requêtes sont-ils fixés par page ?", "Pièce 00, même question que pour 1.5 ; pièce 06 pour le poids et les requêtes constatés", "Aucun pour la limite ; EcoIndex pour le poids"),
            ("6.2", "Les fichiers sont-ils mis en cache ?", "Pièce 06, « Mesures de détail », ligne « Ressources statiques mises en cache »", "Navigateur, onglet « Réseau », en-tête « Cache-Control » de chaque fichier"),
            ("6.3", "Les fichiers texte sont-ils compressés ?", "Pièce 06, « Mesures de détail », ligne « Ressources texte compressées »", "Navigateur, onglet « Réseau », en-tête « Content-Encoding » de chaque fichier"),
            ("8.1", "L'hébergeur a-t-il une démarche environnementale ?", "Pièce 00, entretien « Responsable du site web », question « Quel hébergement ? »", "Aucun : document à demander à l'hébergeur")]),
        "La grille de l'Arcep (<code>2-referentiels/grille-rgesn-officielle-arcep.xlsx</code>) est le tableur que le client remplira pour sa déclaration. Vous n'y saisissez rien. "
        "Elle sert à vérifier la colonne « Priorité » du classeur (colonne « Niveau de priorité » de la grille) : critère 1.5, onglet « 1 Stratégie (1) » ; 2.3, « 2 Spécifications (1) » ; "
        "4.1, « 4 UX UI (1) » ; 6.1 à 6.3, « 6 Frontend » ; 8.1, « 8 Hébergement (1) ».",
        "Pour chaque critère, choisissez le statut du <strong>site actuel</strong> dans la colonne D « Statut (liste) » et écrivez la preuve dans la colonne E « Preuve : pièce et valeur ». Appliquez cette règle :"
        + tab(["Statut", "Quand le choisir"], [
            ("Validé", "Une pièce montre que l'exigence est remplie : sur les deux pages pour un critère technique, pour le service entier pour un critère d'organisation ou d'hébergement"),
            ("Non validé", "Une pièce montre que l'exigence n'est pas remplie : une seule des deux pages en défaut suffit. Une déclaration en entretien compte comme pièce"),
            ("À évaluer", "Aucune pièce ne permet de le dire : la preuve doit venir d'un tiers qui n'a rien fourni. Elle est à demander"),
            ("En cours, Non applicable", "Statuts de la grille de l'Arcep. Ils ne servent pas dans ce TP : la maquette n'est pas en ligne, on juge le site actuel")]),
        "Le critère 2.3 demande un jugement : le RGESN ne fixe pas de durée de chargement maximale. Décidez si le site reste utilisable avec le temps relevé et écrivez votre raison dans la preuve.",
        "<strong>C et D.</strong> La préconisation est la mise en ligne de la maquette. Lisez son gain en <code>B27</code> et <code>B28</code>.",
        "<strong>Comment le classeur calcule ces deux gains.</strong> Pour chaque page : écart entre le site actuel et la maquette, multiplié par les pages vues par mois (ligne 9)."
        + tab(["Cellule", "Calcul", "Ce que cela veut dire"], [
            ("<code>B27</code> Données non transférées (Go par mois)", "(écart de poids de l'accueil × pages vues + écart de poids du suivi × pages vues) ÷ 1 024 ÷ 1 024, pour passer des Ko aux Go",
             "Volume de données que le site n'enverrait plus chaque mois avec la maquette"),
            ("<code>B28</code> Émissions évitées (kgCO2e par an)", "(écart d'émissions par page de l'accueil × pages vues + écart du suivi × pages vues) × 12 mois ÷ 1 000, pour passer des grammes aux kilogrammes",
             "Gain annuel en CO2e de la refonte, selon la méthode EcoIndex")])],
        f"Critères non validés (<code>B22</code>) : 6, dont 2 prioritaires (<code>B23</code>) ; à évaluer (<code>B24</code>) : 1. Données non transférées (<code>B27</code>) : {fr(R['web_go'])} Go par mois.",
        "Le TP n'examine que sept des 78 critères du RGESN. Le rapport doit le dire : « 6 critères non validés sur 7 examinés », jamais « sur 78 ».")
    corps += etape(5, "Plan d'actions", 30, "Entretiens : direction générale, DSI", "Tableur", "Tous", [
        "Dans le classeur, ouvrez l'onglet « Plan ». Les douze actions et leur constat sont déjà rédigés ; les gains sont repris de vos onglets par formule. Vérifiez que chaque constat correspond à ce que vous avez trouvé dans l'onglet du domaine. « non chiffré » signifie qu'aucune pièce ne permet le calcul.",
        "Colonne E : le repère qui justifie l'action, sous la forme <code>R1</code>. Reprenez celui que vous avez saisi dans l'onglet du domaine. "
        "Pour G1, c'est le repère du domaine « Pilotage ». Pour S4, celui qui fixe la température. Pour W1, les deux repères du domaine « Site web ».",
        "Colonne I, effort. <strong>Faible</strong> : l'action se fait par un réglage, une suppression ou une décision interne, sans achat, sans devis et sans appel d'offres. "
        "<strong>Fort</strong> : l'action passe par un achat, un devis, un appel d'offres ou un prestataire, <em>même si la colonne H « Investissement (€ HT) » affiche 0</em>. "
        "Les actions P1 et P2 passent par l'appel d'offres de 2027 (entretien Achats) : elles sont « Fort ». W1 passe par l'agence : « Fort ».",
        "Colonne J, échéance. Appliquez ces trois règles <strong>dans l'ordre</strong> et arrêtez-vous à la première qui s'applique :"
        + tab(["Ordre", "Si…", "Échéance", "D'où vient la règle"], [
            ("1", "l'effort est « Faible »", "3 mois", "Entretien, direction générale : commencer par ce qui ne demande ni budget ni projet"),
            ("2", "le gain de l'action se calcule sur le résultat d'une autre action à effort « Fort », ou son investissement est « non chiffré »", "24 mois",
             "On ne décide pas avant d'avoir le résultat de l'autre action, ou le prix"),
            ("3", "aucun des deux cas précédents", "12 mois", "Entretiens, direction générale et Achats : budget 2027 et appel d'offres de 2027")])
        + "Pour la règle 2 : dans l'onglet « Serveurs », le gain du confinement (ligne 45) se calcule sur les hôtes du regroupement (ligne 44) ; il dépend donc de lui. Le regroupement vient après l'arrêt des serveurs sans activité, mais celui-ci est à effort « Faible » : la règle 2 ne s'applique pas.",
        "Vérifiez ensuite la capacité de la DSI (entretien) : pas plus de deux projets lourds à la fois. Comptez les actions « Fort » du domaine « Serveurs » ou « Site web » qui ont la même échéance. S'il y en a plus de deux, repoussez à l'échéance suivante celle dont le gain est le plus faible. Écrivez le résultat dans le rapport, rubrique 4.",
        "Colonne K : un indicateur de suivi et sa cible. L'indicateur est la grandeur mesurée dans le constat (colonne D). "
        "La cible est la valeur du repère quand il en a une ; sinon, la valeur après l'action, lue dans votre onglet. "
        "Si le constat contient deux grandeurs, prenez celle que l'action fait changer et qui n'est pas en euros.",
        "Quatre exemples. G1, sans grandeur mesurée : « Référent nommé ; indicateurs du plan suivis ». S1 : « Serveurs sans activité : 0 ». "
        "S2 : « Serveurs physiques : 6 », le nombre d'hôtes du devis. "
        "S3, quand l'action n'atteint pas le repère, écrivez les deux : « PUE mesuré : 1,6 après confinement (devis) ; repère : moins de 1,5 »."],
        f"Gain total (<code>F16</code>) : {fr(sum(a[5] or 0 for a in g['plan']()))} € par an. Gain des actions à effort faible (<code>F18</code>) : {fr(sum(a[5] or 0 for a in g['plan']() if a[8] == 'Faible'))} € par an. "
        f"Efforts : {sum(1 for a in g['plan']() if a[8] == 'Faible')} « Faible », {sum(1 for a in g['plan']() if a[8] == 'Fort')} « Fort ». "
        f"Échéances : {sum(1 for a in g['plan']() if a[9] == '3 mois')} actions à 3 mois, {sum(1 for a in g['plan']() if a[9] == '12 mois')} à 12 mois, {sum(1 for a in g['plan']() if a[9] == '24 mois')} à 24 mois. "
        "Projets lourds de la DSI : un à 12 mois (S2), deux à 24 mois (S3, W1). Sa capacité est respectée, sans marge à 24 mois.")
    corps += etape(6, "Rapport", 20, "—", "Traitement de texte", "Ceux que vous avez utilisés", [
        "Ouvrez <code>modele-rapport-diagnostic.docx</code>.",
        "En séance, rédigez deux rubriques : 4 « Préconisations et plan d'actions », à partir de l'onglet « Plan », puis 1 « Synthèse pour la direction ».",
        "Les rubriques 2, 3 et 5 se terminent après la séance."],
        "Chaque chiffre du rapport a sa pièce d'origine ; chaque préconisation cite son repère et son gain.")
    corps += f"""
<h2>Annexe. Les repères, leurs sources et où les vérifier</h2>
<p>« R1 » à « R16 » sont les numéros des repères. Un repère est une valeur ou une règle publiée à laquelle on compare l'entreprise.
Chacun se vérifie soit dans un fichier fourni dans <code>2-referentiels</code>, soit dans l'outil, soit en ligne.</p>{reperes}
<h2>Annexe. Ce qui a été vérifié pour construire ce TP</h2>
{tab(["Élément", "Vérification", "Date"], [
    ("Guide MiNumEco, fiches a.1, a.3, e.2, h.3, h.4, h.6", "Texte relu dans le PDF fourni, aux pages citées", "9 décembre 2026"),
    ("RGESN : libellés, priorités, moyens de test", "Comparés automatiquement à la grille officielle de l'Arcep fournie ; pages des 12 critères cités relevées dans le PDF officiel fourni", "9 décembre 2026"),
    ("Règlement (UE) 2023/1670", "Annexe II et article 10 relus sur EUR-Lex (version française)", "9 décembre 2026"),
    ("EcoDiag (version 2025-09-01)", "Outil exécuté avec le parc de la pièce 01, durées actuelles puis cibles, et avec les 6 serveurs du devis ; valeurs par ligne relevées", "9 décembre 2026"),
    ("Facteur d'émission de l'électricité", "Lu dans le jeu de données ouvert de la Base Carbone de l'ADEME", "9 décembre 2026"),
    ("Prix de l'électricité des entreprises", "Lu sur le site du SDES et dans la table Eurostat nrg_pc_205", "9 décembre 2026"),
    ("Repères ecoindex.fr", "Relevés sur un résultat d'analyse du site", "8 décembre 2026"),
    ("Calculs du classeur", "Recalculés par un moteur indépendant et comparés aux valeurs attendues", "à chaque génération")])}
<p class="s">HexaLog, ses documents et l'intégrateur sont fictifs. Les repères, les outils et les textes sont réels.</p>
"""
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>TP — Diagnostic numérique responsable d'HexaLog</title><style>{CSS}</style></head><body>{corps}</body></html>")


def corrige(g):
    R, fr, A = g["R"], g["fr"], g["plan"]()
    p = R["prix_kwh"]
    postes = [(eq[0], eq[2], g["CIBLES"][eq[0]][0], g["CIBLES"][eq[0]][1], g["CIBLES"][eq[0]][2], fr(R["evites"][i], 1),
               fr(R["eur_ligne"][i]), g["SURCOUT"][eq[0]], fr(R["net_ligne"][i]), fr(R["kg_ligne"][i])) for i, eq in enumerate(g["PARC"])]
    corps = f"""
<h1>Corrigé chiffré — diagnostic d'HexaLog</h1>
<p class="s">Réservé au formateur. Valeurs calculées par le générateur et identiques à celles du classeur corrigé.</p>
<p>Les durées par étape du guide n'ont pas encore été éprouvées avec un groupe : à ajuster en séance.</p>
<h2>1. Postes</h2>
{tab(["Type", "Durée actuelle", "Durée cible", "Repère", "Justification", "Achats évités par an", "€ bruts par an", "Surcoût par achat (pièce 07)", "€ nets par an", "kgCO2e par an"], postes)}
<p>Total : {fr(sum(R['evites']), 1)} achats évités, {fr(R['eur_postes'])} € bruts, {fr(R['net_postes'])} € nets et {fr(R['kg_postes'])} kgCO2e par an.
Le gain net d'une ligne = économie brute − achats par an à la durée cible × surcoût.
EcoDiag : {fr(R['eco_actuel'])} puis {fr(R['eco_cible'])} kgCO2e par an de fabrication, soit {fr(R['eco_actuel'] - R['eco_cible'])} de gain.</p>
<h2>2. Serveurs</h2>
<p>Prix du kWh : {fr(g['FACT_HT'], 2)} € ÷ {fr(g['FACT_KWH'])} kWh = {fr(p, 3)} € (repère R15 : 0,157 €). PUE : {fr(g['KWH_SALLE'])} ÷ {fr(g['KWH_PDU'])} = {fr(R['pue'], 1)}.
Consommation : {fr(R['w_total'])} W × 8 760 h × {fr(R['pue'], 1)} = {fr(R['kwh_actuel'])} kWh, soit {fr(R['kwh_actuel'] * p)} € et {fr(R['kwh_actuel'] * g['FE_ELEC'])} kgCO2e par an.
Virtualisation : {fr(R['virtu'] * 100, 1)} %. Processeurs : {fr(R['cpu'], 1)} %.</p>
{tab(["Action", "kWh par an", "€ par an", "kgCO2e par an", "Investissement", "Retour"], [
    ("S1", fr(R["kwh_s1"]), fr(R["kwh_s1"] * p), fr(R["kwh_s1"] * g["FE_ELEC"]), "0 €", "0"),
    ("S2", fr(R["kwh_s2"]), fr(R["kwh_s2"] * p), fr(R["kwh_s2"] * g["FE_ELEC"] - g["ECODIAG_HOTES"]), fr(g["INV_REGROUP"]) + " €", g["ans"](g["INV_REGROUP"] / (R["kwh_s2"] * p))),
    ("S3", fr(R["kwh_s3"]), fr(R["kwh_s3"] * p), fr(R["kwh_s3"] * g["FE_ELEC"]), fr(g["INV_CONFIN"]) + " €", g["ans"](g["INV_CONFIN"] / (R["kwh_s3"] * p))),
    ("Total", fr(R["kwh_srv"]), fr(R["kwh_srv"] * p), fr(R["kwh_srv"] * g["FE_ELEC"] - g["ECODIAG_HOTES"]), fr(g["INV_REGROUP"] + g["INV_CONFIN"]) + " €",
     g["ans"]((g["INV_REGROUP"] + g["INV_CONFIN"]) / (R["kwh_srv"] * p)))])}
<p>S2, CO2e : électricité évitée ({fr(R['kwh_s2'] * g['FE_ELEC'])} kgCO2e), moins la fabrication des 6 hôtes neufs
(EcoDiag : 6 × 1 300 ÷ 5 ans = {fr(g['ECODIAG_HOTES'])} kgCO2e par an).</p>
<p>À faire dire aux apprenants : le lot 2 du devis se rembourse lentement et laisse le PUE à 1,6, au-dessus du repère R6 (1,5).
La consigne à 19 °C peut être relevée sans investissement (R7) : c'est l'action S4, à effort faible ; son gain n'est pas chiffrable avec les pièces du dossier.
Hypothèse des calculs : le PUE reste à 2,0 tant que les baies ne sont pas confinées.</p>
<h2>3. Cloud</h2>
{tab(["Ressource", "€ par mois", "Constat"], [(l[0], l[7], l[10]) for l in g["CLOUD"]])}
{tab(["Constat", "Repère", "Part évitable", "Gain mensuel", "Gain annuel"], [
    (c, n, fr(t * 100, 1) + " %", fr(x, 1) + " €", fr(x * 12) + " €") for c, n, t, x in zip(g["CATS"][1:], ["R8", "R10", "R9", "R11"], g["TAUX"], R["g_cloud"])])}
<p>Total : {fr(R['g_cloud_mois'], 1)} € par mois, {fr(R['g_cloud_mois'] * 12)} € par an, {fr(R['g_cloud_mois'] / R['cloud_total'] * 100, 1)} % de la facture.</p>
<h2>4. Site web</h2>
{tab(["Critère", "Priorité", "Statut", "Preuve"], [(c[0], c[2], c[4], c[3]) for c in g["RGESN"]])}
<p>Gain de la maquette : {fr(R['web_go'])} Go par mois non transférés, {fr(R['web_kg'])} kgCO2e par an (calcul EcoIndex).</p>
<p>Contrôle avec l'outil en ligne. Analyses faites sur ecoindex.fr le 9 décembre 2026, pages d'accueil du site déployé (<a href="https://www.ecoindex.fr/resultat/?id=7d580c2f-d7e8-46e1-a2bb-cc8ed0e18bae">site actuel</a>, <a href="https://www.ecoindex.fr/resultat/?id=98073b7e-1f46-4e9f-a524-e33e48e5fb1b">maquette</a>) :</p>
{tab(["Mesure", "Site actuel, pièce 06", "Site actuel, ecoindex.fr", "Maquette, pièce 06", "Maquette, ecoindex.fr"], [("Poids", "15 718 Ko", "11 523 Ko (11,523 Mo)", "36,8 Ko", "37,7 Ko"), ("Requêtes", "42", "42", "13", "13"), ("Éléments de la page", "232", "232", "148", "148"), ("Note EcoIndex", "C", "C (66 sur 100)", "A", "A (89 sur 100)"), ("Émissions par page vue", "1,68 gCO2e", "1,68 gCO2e", "1,22 gCO2e", "1,22 gCO2e")])}
<p>Seul écart notable : le poids du site actuel. ecoindex.fr compte 914 octets pour la vidéo ; la pièce 06 en compte 4 465,5 Ko. La note ne change pas. Avant la séance, vérifier que les deux adresses répondent : la consigne en dépend.</p>
<h2>5. Plan d'actions</h2>
{tab(["N°", "Action", "Repère", "€ par an", "kgCO2e par an", "Investissement", "Effort", "Échéance", "Indicateur et cible"], [
    (a[0], a[1], a[4], fr(a[5]) if a[5] is not None else "non chiffré", fr(a[6]) if a[6] is not None else "non chiffré", fr(a[7]) if a[7] is not None else "non chiffré", a[8], a[9], a[10]) for a in A])}
<p>Total des gains chiffrés : {fr(sum(a[5] or 0 for a in A))} € et {fr(sum(a[6] or 0 for a in A))} kgCO2e par an, pour {fr(sum(a[7] or 0 for a in A))} € d'investissement chiffré.
Efforts : « Faible » pour un réglage, une suppression ou une décision interne ; « Fort » dès que l'action passe par un achat, un devis, un appel d'offres ou un prestataire (P1, P2, S2, S3, W1).
Échéances, règles appliquées dans l'ordre : 1. effort faible, 3 mois ; 2. gain calculé sur le résultat d'une autre action (S3, qui dépend de S2) ou investissement non chiffré (W1), 24 mois ; 3. sinon 12 mois (P1, P2, S2).
Capacité de la DSI : un seul projet lourd à 12 mois (S2), deux à 24 mois (S3, W1).
À faire dire aux apprenants : la refonte du site est l'action la moins rentable pour HexaLog ; elle ne passe pas avant le regroupement des serveurs.
Actions à effort faible : {fr(sum(a[5] or 0 for a in A if a[8] == 'Faible'))} € par an.</p>
"""
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Corrigé — diagnostic d\'HexaLog</title><style>{CSS}</style></head>'
            f"<body>{corps}</body></html>")
