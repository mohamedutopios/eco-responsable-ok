import pathlib
D = pathlib.Path("/Users/mohamedaijjou/Documents/formation/eco-conception/execices/tp-04-adapter-son-discours")
def n(x, d=0): return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
FAB, AV, AP = 260, 3, 5
# A — PME industrielle
a_p, a_prix, a_gar, a_bat, a_presta = 180, 950, 90, 70, 8000
a_av, a_ap = a_p // AV, a_p // AP; a_ev = a_av - a_ap
a_brut = a_ev * a_prix; a_c1 = a_ap * a_gar; a_c2 = a_ap * a_bat; a_net = a_brut - a_c1 - a_c2
a_retour = a_presta / a_net * 12; a_cum = 5 * a_net - a_presta
a_co_av, a_co_ap = a_p * FAB / AV, a_p * FAB / AP; a_co = a_co_av - a_co_ap
# B — groupe de services
b_p = 1200; b_av, b_ap = b_p * FAB / AV, b_p * FAB / AP; b_ev = b_av - b_ap; pct = round((1 - AV / AP) * 100)
# C — agglomération
c_p = 1500; c_av, c_ap = c_p // AV, c_p // AP
assert (a_av, a_ap, a_net, pct) == (60, 36, 17040, 40)
CSS = """<style>:root{--b:#0b4f5c;--t:#1d2a33;--g:#56646e;--l:#b8c2c8;--f:#eef1f3;--j:#fff4bf}
*{box-sizing:border-box}body{font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--t);max-width:960px;margin:0 auto;padding:1.5rem 1rem 4rem}
h1{font-size:1.7rem;margin:.2rem 0}h2{font-size:1.25rem;color:var(--b);border-bottom:2px solid var(--b);padding-bottom:.2rem;margin-top:2.2rem}
h3{font-size:1rem;margin:1.2rem 0 .3rem}p.s{color:var(--g);margin-top:0}
table{border-collapse:collapse;width:100%;margin:.6rem 0;font-size:.93rem}th,td{border:1px solid var(--l);padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:var(--f)}.c{background:var(--f);border-left:4px solid var(--b);padding:.6rem .8rem;margin:.8rem 0}
.a{background:var(--j);border-left:4px solid #c9a400;padding:.6rem .8rem;margin:.8rem 0}ol li,ul li{margin:.25rem 0}
.p{break-before:page}@media print{body{max-width:none;font-size:11pt}h2{break-after:avoid}table,.c,.a{break-inside:avoid}}</style>"""
def page(titre, sous, corps): return f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{titre}</title>{CSS}</head><body><h1>{titre}</h1><p class="s">{sous}</p>{corps}</body></html>'
def tab(e, L): return "<table><tr>" + "".join(f"<th>{x}</th>" for x in e) + "</tr>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in l) + "</tr>" for l in L) + "</table>"
REP = tab(["N°", "Repère", "Source"], [
 ["P1", f"Fabrication d'un ordinateur portable : {FAB} kgCO2e", "Outil EcoDiag (CNRS, EcoInfo), version 2025-09-01, modèle par défaut ; valeur affichée le 9 décembre 2026. ecodiag : guenneba.gitlabpages.inria.fr/ecodiag"],
 ["P2", "Garantie à exiger à l'achat : 5 ans au minimum, 7 ans dans l'idéal", "Guide de bonnes pratiques numérique responsable pour les organisations (MiNumEco, version 1, 2023), fiche e.2, p. 53"],
 ["P3", "Allégations génériques (« vert », « éco-responsable ») et allégations de neutralité fondées sur la compensation : proscrites dans les pratiques envers les consommateurs", "Directive (UE) 2024/825 du 28 février 2024 (EUR-Lex)"],
 ["P4", "« Neutre en carbone » dans une publicité : bilan des émissions, trajectoire de réduction et compensation à publier", "Loi n° 2021-1104 du 22 août 2021 ; décret n° 2022-539"],
 ["P5", "Marchés publics : au moins un critère d'attribution environnemental, obligatoire depuis août 2026", "Loi n° 2021-1104, article 35"],
 ["P6", "Exiger un label dans un marché public : lié à l'objet du marché, labels équivalents acceptés, autre preuve acceptée si le label n'a pas pu être obtenu", "Code de la commande publique, art. R. 2111-12 à R. 2111-17, d'après les fiches de la DAJ"],
 ["P7", "Achats publics de matériel informatique : 20 % de la dépense annuelle issue du réemploi ou de la réutilisation (25 % en 2027, 30 % en 2030)", "Loi AGEC, art. 58 ; décret n° 2024-134"],
 ["P8", "Indice de réparabilité : note sur 10, affichée pour les ordinateurs portables depuis le 1er janvier 2021", "Ministère de la Transition écologique, page « Indice de réparabilité » (ecologie.gouv.fr)"],
 ["P9", "Labels de matériel vérifiés par un tiers : TCO Certified, EPEAT ; registres publics des modèles", "tcocertified.com, epeat.net"],
 ["P10", "Avant un marché, l'acheteur peut consulter des entreprises (« sourçage »), sans avantager l'une d'elles", "Code de la commande publique, art. R. 2111-1 et R. 2111-2 ; DAJ, fiche « La définition du besoin »"]])
SOL = f"""<div class="c"><b>La solution, la même dans les trois scénarios :</b> garder les ordinateurs portables {AP} ans au lieu de {AV}. Pour cela : garantie de {AP} ans exigée à l'achat (repère P2), batterie remplacée en cours de vie, matériel labellisé.</div>
<p><b>Vous n'avez rien à calculer.</b> Les chiffres de chaque scénario vous sont donnés, avec la façon de les obtenir. Votre travail porte sur le discours : quoi dire, dans quel ordre, avec quels mots.</p>
<p>D'où viennent les chiffres : garder un portable {AP} ans au lieu de {AV}, c'est en acheter {pct} % de moins chaque année (1 − {AV} ÷ {AP}). Les émissions de fabrication baissent d'autant ({FAB} kgCO2e par portable, repère P1).</p>
<div class="a"><b>Limite à dire au client :</b> ces chiffres sont des estimations calculées avant le projet, en régime établi (une fois le nouveau rythme d'achat atteint). Ce levier ne réduit pas la facture d'électricité.</div>"""
GRILLE = tab(["Critère", "−", "=", "+", "Exemple observé"], [[x, "", "", "", ""] for x in [
 "Découverte : questions posées avant d'argumenter", "Message adapté au profil (vocabulaire, niveau de détail)", "Bénéfice exprimé dans la langue du client (€, risque, critère)",
 "Preuve sourcée, aucune allégation générique", "Écoute active, reformulation", "Conclusion avec une prochaine étape claire"]])
# ───────── guide
guide = f"""<h2>1. Ce que vous allez faire</h2>
<p>Vous présentez <b>la même solution</b> à trois clients différents : un dirigeant, une juriste, un acheteur public. Ce qui change, c'est votre discours.</p>
{tab(["Rôle", "Ce que vous faites"], [["Commercial", "Vous menez l'entretien : vous questionnez, vous présentez la solution, vous concluez par une prochaine étape."],
 ["Client", "Vous jouez le client à partir de votre fiche. Vous ne la montrez à personne."], ["Observateur", "Vous remplissez la grille d'observation, sans intervenir. Vous ouvrez le débrief."]])}
<h3>Déroulé</h3>
{tab(["Temps", "Durée indicative", "Contenu"], [["Préparation", "10 min", "Chacun lit ce guide. Le commercial du premier tour prépare ses questions et son message. Aucun calcul à faire : les chiffres sont donnés."],
 ["Tour 1 — scénario A", "7 min + 5 min", "Entretien, puis débrief « + / Δ » : ce qui a fonctionné, ce que je changerais."], ["Tour 2 — scénario B", "7 min + 5 min", "Les rôles tournent."],
 ["Tour 3 — scénario C", "7 min + 5 min", "Les rôles tournent : chacun a tenu les trois rôles."], ["Mise en commun", "10 min", "Une phrase par trio : ce qui change le plus d'un client à l'autre."]])}
<h2>2. La solution et ses chiffres</h2>{SOL}
<h2>3. Ce que le commercial sait avant chaque entretien</h2>
<h3>Scénario A — le dirigeant</h3>
<p>Directeur général d'une PME industrielle de 200 salariés. La facture d'énergie augmente. La banque lui demande une trajectoire climat. Il vous accorde 10 minutes (7 dans l'exercice).</p>
{tab(["Donnée du client", "Valeur", "Pièce"], [["Ordinateurs portables", a_p, "Inventaire du parc"], ["Durée d'usage actuelle", f"{AV} ans", "Inventaire du parc"], ["Prix d'achat d'un portable", f"{a_prix} € HT", "Dernière facture du fournisseur"],
 ["Extension de garantie de {0} à {1} ans".format(AV, AP), f"{a_gar} € HT par portable", "Devis du fournisseur"], ["Remplacement d'une batterie, une fois par portable", f"{a_bat} € HT", "Devis du fournisseur"],
 ["Votre prestation (inventaire, règles de renouvellement, suivi)", f"{n(a_presta)} € HT, une fois", "Votre proposition commerciale"]])}
<p><b>Chiffres à utiliser</b> (déjà calculés) :</p>
{tab(["Résultat", "Valeur", "Comment on l'obtient"], [["Portables achetés en moins chaque année", f"{a_ev}", f"{a_p} ÷ {AV} = {a_av} par an aujourd'hui ; {a_p} ÷ {AP} = {a_ap} par an avec la solution"],
 ["Dépense évitée par an", f"{n(a_brut)} €", f"{a_ev} portables × {a_prix} €"], ["Coûts ajoutés par an", f"{n(a_c1 + a_c2)} €", f"{a_ap} portables × ({a_gar} € de garantie + {a_bat} € de batterie)"],
 ["<b>Gain net par an</b>", f"<b>{n(a_net)} €</b>, soit environ {n(round(a_net, -3))} €", f"{n(a_brut)} − {n(a_c1 + a_c2)}"],
 ["<b>Temps de retour</b>", "<b>environ 6 mois</b>", f"{n(a_presta)} € de prestation ÷ {n(a_net)} € par an × 12 = {n(a_retour, 1)} mois"],
 ["<b>Émissions de fabrication évitées par an</b>", f"<b>{n(a_co/1000, 1)} tCO2e (−{pct} %)</b>", f"{a_p} × {FAB} kgCO2e ÷ {AV} = {n(a_co_av)} kg ; ÷ {AP} = {n(a_co_ap)} kg ; écart {n(a_co)} kg"]])}
<p><b>À préparer :</b> trois questions de découverte ; votre message en trois points, la conclusion en premier ; ce que vous répondez s'il parle de sa facture d'électricité ; la prochaine étape que vous proposez.</p>
<h3>Scénario B — la juriste</h3>
<p>Directrice juridique d'un groupe de services. Le groupe applique la solution à ses {n(b_p)} ordinateurs portables. Le service commercial veut l'écrire dans ses réponses aux appels d'offres. Elle doit valider la phrase.</p>
<div class="c">Phrase proposée par le service commercial du groupe : « Grâce à notre informatique verte, notre parc d'ordinateurs est neutre en carbone. »</div>
<p><b>Chiffres à utiliser</b> (déjà calculés) :</p>
{tab(["Résultat", "Valeur", "Comment on l'obtient"], [["Émissions de fabrication par an, avant", f"{n(b_av/1000, 1)} tCO2e", f"{n(b_p)} portables × {FAB} kgCO2e ÷ {AV} ans"], ["Émissions de fabrication par an, après", f"{n(b_ap/1000, 1)} tCO2e", f"{n(b_p)} portables × {FAB} kgCO2e ÷ {AP} ans"],
 ["<b>Baisse</b>", f"<b>{n(b_ev/1000, 1)} tCO2e par an (−{pct} %)</b>", f"{n(b_av/1000, 1)} − {n(b_ap/1000, 1)}"]])}
<p><b>À préparer :</b> une phrase de remplacement qu'elle peut valider, avec son périmètre, sa méthode et sa date ; ce que vous répondez si elle demande une preuve.</p>
<h3>Scénario C — l'acheteur public</h3>
<p>Acheteur d'une agglomération. Il prépare le marché de renouvellement de {n(c_p)} postes. Il doit rédiger le critère environnemental (repère P5). Il vous reçoit avant de publier le marché.</p>
<p>Aucun chiffre à présenter dans ce scénario.</p><p><b>À préparer :</b> un critère qu'il peut noter, avec la preuve à demander pour chaque point.</p>
<h2>4. Repères publiés</h2>{REP}
<h2>5. Grille d'observation</h2>{GRILLE}"""
(D / "guide-participant.html").write_text(page("TP — Présenter la même solution à trois interlocuteurs", "Jeu de rôles en trios — environ 1 heure — votre guide", guide), encoding="utf-8")
# ───────── fiches clients
def fiche(t, qui, sit, att, rep, fin): return f'<div class="p"><h2>{t}</h2><p><b>Qui vous êtes.</b> {qui}</p><p><b>Votre situation.</b> {sit}</p><h3>Votre attitude</h3><ul>{"".join(f"<li>{x}</li>" for x in att)}</ul><h3>Vos répliques, dans cet ordre</h3><ol>{"".join(f"<li>{x}</li>" for x in rep)}</ol><div class="c"><b>Vous dites oui si :</b> {fin}</div></div>'
fiches = "<div class='a'>À imprimer : une page par client. Ne montrez pas votre fiche au commercial ni à l'observateur.</div>" + fiche(
 "Scénario A — vous êtes le dirigeant", "Directeur général d'une PME industrielle de 200 salariés.",
 f"Votre facture d'énergie augmente. Votre banque vous demande une trajectoire climat avant de renouveler un prêt. Vous avez {a_p} ordinateurs portables, changés tous les {AV} ans. Vous n'avez que quelques minutes.",
 ["Vous êtes pressé. Vous coupez la parole dès que le discours devient technique.", "Vous ne donnez une information que si on vous pose la question."],
 ["« Je n'ai pas le temps, donnez-moi un chiffre. »", "« Combien ça me coûte, et en combien de temps je récupère ma mise ? »", "« Très bien, mais ma facture d'électricité, elle baisse de combien ? »", "« Et pour ma banque, je dis quoi ? »", "« Mes salariés vont se plaindre d'avoir de vieux ordinateurs. »"],
 "vous avez obtenu un gain en euros par an, un temps de retour, une réponse honnête sur l'électricité, et une prochaine étape précise.") + fiche(
 "Scénario B — vous êtes la directrice juridique", "Directrice juridique d'un groupe de services.",
 f"Le groupe garde désormais ses {n(b_p)} ordinateurs portables {AP} ans au lieu de {AV}. Le service commercial veut écrire dans les réponses aux appels d'offres : « Grâce à notre informatique verte, notre parc d'ordinateurs est neutre en carbone. » Vous craignez une allégation trompeuse.",
 ["Vous êtes précise. Vous voulez de l'écrit, des sources, des mots exacts.", "Vous n'acceptez pas que l'on vous explique le droit : c'est votre métier."],
 ["« Sur quelle méthode repose votre chiffre ? »", "« Je refuse le mot neutre. Et le mot vert. Que proposez-vous à la place ? »", "« Ce chiffre, il est mesuré ou il est calculé ? »", "« Si un client nous demande la preuve, que lui donne-t-on ? »", "« Cette directive européenne, elle s'applique à nos appels d'offres ? »"],
 "vous avez une phrase écrite, sans adjectif vague, avec un périmètre, une méthode, une date, et une preuve à fournir sur demande.") + fiche(
 "Scénario C — vous êtes l'acheteur public", "Acheteur d'une agglomération.",
 f"Vous préparez le marché de renouvellement de {n(c_p)} postes. Vous devez y mettre un critère environnemental. Vous recevez cette entreprise avant de publier le marché, comme vous en recevez d'autres.",
 ["Vous êtes méthodique. Tout ce que vous écrivez peut être attaqué par un candidat écarté.", "Vous refusez tout ce qui ne se note pas ou ne se vérifie pas."],
 ["« Il me faut un critère que je peux noter. Comment je donne les points ? »", "« Comment je vérifie ce que le candidat déclare ? »", "« Je ne peux pas écrire un critère taillé pour un seul fabricant : je dois traiter tous les candidats de la même façon. »", "« Pourquoi ne pas simplement exiger le label TCO Certified ? »", "« Vous allez répondre à ce marché, vous ? »"],
 "vous repartez avec des sous-critères notés sur une échelle, une preuve pour chacun, et aucune mention qui avantage un fabricant.")
(D / "fiches-clients.html").write_text(page("TP — Fiches des clients", "Une fiche par client, à remettre à la personne qui joue le rôle", fiches), encoding="utf-8")
# ───────── corrigé
def rep(L): return tab(["Le client dit", "Réponse attendue", "À éviter"], L)
cor = f"""<div class="a">Document du formateur. Les durées du guide sont indicatives : elles n'ont pas été éprouvées en salle. Les trois entreprises sont fictives ; leurs données sont celles des fiches.</div>
<h2>La solution et ses chiffres</h2>{SOL}
<h2>Scénario A — le dirigeant</h2>
<h3>Les chiffres (donnés dans le guide)</h3>
{tab(["Ligne", "Calcul", "Résultat"], [["Achats par an aujourd'hui", f"{a_p} ÷ {AV}", f"{a_av} portables"], ["Achats par an avec la solution", f"{a_p} ÷ {AP}", f"{a_ap} portables"],
 ["Achats évités par an", f"{a_av} − {a_ap}", f"{a_ev} portables"], ["Dépense évitée par an", f"{a_ev} × {a_prix} €", f"{n(a_brut)} €"],
 ["Garanties étendues par an", f"{a_ap} × {a_gar} €", f"{n(a_c1)} €"], ["Batteries par an", f"{a_ap} × {a_bat} €", f"{n(a_c2)} €"],
 ["<b>Gain net par an</b>", f"{n(a_brut)} − {n(a_c1)} − {n(a_c2)}", f"<b>{n(a_net)} €</b>"], ["Temps de retour", f"{n(a_presta)} ÷ {n(a_net)} × 12", f"{n(a_retour, 1)} mois, soit environ 6 mois"],
 ["Gain net cumulé sur 5 ans", f"5 × {n(a_net)} − {n(a_presta)}", f"{n(a_cum)} €"],
 ["Émissions de fabrication par an", f"{a_p} × {FAB} ÷ {AV}, puis ÷ {AP}", f"de {n(a_co_av)} à {n(a_co_ap)} kgCO2e"], ["<b>Émissions évitées par an</b>", f"{n(a_co_av)} − {n(a_co_ap)}", f"<b>{n(a_co)} kgCO2e, soit {n(a_co/1000, 1)} tCO2e (−{pct} %)</b>"]])}
<h3>Le message attendu (conclusion d'abord, trois messages)</h3>
<div class="c">« En gardant vos portables {AP} ans au lieu de {AV}, vous économisez environ {n(round(a_net, -3))} € par an. La prestation est remboursée en six mois. Et vous apportez à votre banque une baisse chiffrée de {pct} % des émissions de fabrication de votre parc. Je vous propose de valider ces chiffres sur votre inventaire la semaine prochaine. »</div>
<h3>Questions de découverte attendues</h3>
<ul><li>« Combien de portables avez-vous, et tous les combien les changez-vous ? »</li><li>« Que vous demande précisément votre banque, et pour quand ? »</li><li>« Qui décide du renouvellement chez vous ? »</li></ul>
<h3>Réponses aux répliques</h3>
{rep([["« Donnez-moi un chiffre. »", f"Un seul chiffre, tout de suite : « environ {n(round(a_net, -3))} € par an ». Le détail vient ensuite, s'il le demande.", "Commencer par le contexte, l'analyse du cycle de vie, la réglementation."],
 ["« Combien ça coûte, quel retour ? »", f"{n(a_presta)} € une fois ; {n(a_c1 + a_c2)} € par an de garanties et de batteries, déjà déduits. Retour en six mois environ.", "Annoncer la dépense évitée ({0} €) comme si c'était le gain net.".format(n(a_brut))],
 ["« Et ma facture d'électricité ? »", "« Ce levier ne la réduit pas. Il réduit vos achats et vos émissions. Pour l'électricité, il faut regarder d'autres postes : je peux le chiffrer si vous me donnez vos consommations. »", "Promettre une baisse d'électricité, ou donner un chiffre sans donnée du client."],
 ["« Et pour ma banque ? »", f"« Une baisse de {n(a_co/1000, 1)} tCO2e par an sur la fabrication de vos portables, calculée avec l'outil EcoDiag du CNRS. C'est une partie de votre trajectoire, pas toute la trajectoire. »", "Dire que l'entreprise devient « verte » ou « neutre ». Présenter ce chiffre comme le bilan de toute l'entreprise."],
 ["« Mes salariés vont se plaindre. »", "Accueillir, puis creuser : « De quoi se plaignent-ils aujourd'hui ? » Répondre ensuite : batterie remplacée, garantie de 5 ans, et suivi de la satisfaction pendant un an.", "Minimiser (« ce n'est rien »), ou répondre « oui, mais… »."]])}
<h2>Scénario B — la juriste</h2>
<h3>Les chiffres (donnés dans le guide)</h3>
{tab(["Ligne", "Calcul", "Résultat"], [["Émissions de fabrication par an, avant", f"{n(b_p)} × {FAB} ÷ {AV}", f"{n(b_av)} kgCO2e, soit {n(b_av/1000, 1)} tCO2e"], ["Après", f"{n(b_p)} × {FAB} ÷ {AP}", f"{n(b_ap)} kgCO2e, soit {n(b_ap/1000, 1)} tCO2e"], ["Écart", f"{n(b_av)} − {n(b_ap)}", f"{n(b_ev)} kgCO2e, soit −{pct} %"]])}
<h3>La phrase attendue</h3>
<div class="c">« Nous gardons nos {n(b_p)} ordinateurs portables {AP} ans au lieu de {AV}. Les émissions annuelles liées à leur fabrication passent ainsi de {n(b_av/1000, 1)} à {n(b_ap/1000, 1)} tCO2e, soit une baisse de {pct} %. Périmètre : fabrication des ordinateurs portables du groupe. Méthode : outil EcoDiag (CNRS, EcoInfo), version 2025-09-01, {FAB} kgCO2e par portable. Estimation calculée le [date]. »</div>
<p>Ce qui la rend acceptable : un fait (ce que le groupe fait), un chiffre, un périmètre, une méthode publiée, une date. Aucun adjectif vague.</p>
<h3>Questions de découverte attendues</h3>
<ul><li>« Dans quels documents cette phrase sera-t-elle écrite ? »</li><li>« Qu'est-ce qui vous gêne le plus dans la phrase actuelle ? »</li><li>« Vos clients vous demandent-ils des preuves aujourd'hui ? »</li></ul>
<h3>Réponses aux répliques</h3>
{rep([["« Sur quelle méthode repose le chiffre ? »", f"L'outil EcoDiag du CNRS : nombre d'équipements × {FAB} kgCO2e ÷ durée d'usage. Version et date à écrire dans la phrase.", "« C'est un chiffre reconnu », sans nommer l'outil ni la version."],
 ["« Je refuse neutre et vert. »", "Lui donner raison et proposer la phrase ci-dessus. Le parc n'est pas neutre : il émet encore {0} tCO2e par an pour sa fabrication.".format(n(b_ap/1000, 1)), "Défendre le mot « neutre », ou le remplacer par « éco-responsable »."],
 ["« Mesuré ou calculé ? »", "« Calculé. C'est une estimation à partir d'un facteur moyen par portable. La phrase doit le dire : estimation. »", "Dire « mesuré » : le support recommande des réductions mesurées, mais ici rien n'a été mesuré."],
 ["« Quelle preuve pour un client ? »", "L'inventaire daté du parc, la règle de renouvellement signée par la direction, la feuille de calcul avec la version de l'outil.", "« Faites-nous confiance. »"],
 ["« La directive s'applique-t-elle à nos appels d'offres ? »", "« La directive 2024/825 vise les pratiques envers les consommateurs. Savoir si elle s'applique à vos réponses, c'est votre analyse. Je vous apporte les textes et une phrase qui respecte leurs exigences. » (repères P3 et P4)", "Affirmer que la directive s'applique, ou qu'elle ne s'applique pas : ce n'est pas le rôle du consultant."]])}
<h2>Scénario C — l'acheteur public</h2>
<h3>Le critère attendu (exemple)</h3>
<p>La pondération et les barèmes sont des exemples : c'est l'acheteur qui les décide. Ce qui est attendu, c'est la forme : une échelle de points et une preuve par ligne.</p>
{tab(["Sous-critère", "Comment donner les points (exemple)", "Preuve à demander", "Repère"], [
 ["Durée de garantie du fabricant", "5 ans : exigence minimale du cahier des charges, 0 point. 6 ans : la moitié des points. 7 ans : tous les points.", "Engagement de garantie joint à l'offre", "P2"],
 ["Indice de réparabilité du modèle proposé", "Points proportionnels à la note sur 10", "Fiche de l'indice publiée par le fabricant pour ce modèle", "P8"],
 ["Label environnemental du modèle", "Points si le modèle porte un label vérifié par un tiers (TCO Certified, EPEAT ou équivalent)", "Présence du modèle dans le registre du label à la date de l'offre ; ou autre preuve équivalente", "P6, P9"],
 ["Durée de disponibilité des batteries et des pièces", "Points proportionnels au nombre d'années, avec un plafond", "Engagement écrit du fabricant", "P2"]])}
<p>À signaler à l'acheteur en plus : la part de matériel issu du réemploi qu'il doit atteindre dans sa dépense annuelle (repère P7) ; elle se traite par un lot ou une part de matériel reconditionné, pas par ce critère.</p>
<p>L'argument chiffré : garder {n(c_p)} postes {AP} ans au lieu de {AV}, c'est en acheter {c_ap} par an au lieu de {c_av}.</p>
<h3>Questions de découverte attendues</h3>
<ul><li>« Quelle part de la note voulez-vous donner à l'environnement ? »</li><li>« Combien de temps gardez-vous vos postes aujourd'hui ? »</li><li>« Qui vérifiera les preuves à la réception des offres ? »</li></ul>
<h3>Réponses aux répliques</h3>
{rep([["« Comment je donne les points ? »", "Une échelle par sous-critère, écrite dans le règlement de la consultation : voir le tableau.", "« Vous noterez l'engagement environnemental du candidat » : cela ne se note pas."],
 ["« Comment je vérifie ? »", "Une preuve par ligne, que tout candidat peut fournir : garantie, indice publié, registre du label.", "Une déclaration sur l'honneur sans pièce."],
 ["« Je dois traiter tous les candidats de la même façon. »", "Lui donner raison. Les sous-critères portent sur le matériel proposé, pas sur l'entreprise ; aucune marque n'est citée ; les équivalents sont acceptés.", "Proposer « fabricant local », « entreprise engagée », ou une caractéristique propre à un seul modèle."],
 ["« Pourquoi ne pas exiger TCO Certified ? »", "« Vous pouvez demander un label, à trois conditions : il est lié à l'objet du marché, vous acceptez les labels équivalents, et vous acceptez une autre preuve si le candidat n'a pas pu l'obtenir. » (repère P6)", "« Exigez-le, c'est le meilleur. »"],
 ["« Vous allez répondre à ce marché ? »", "Répondre franchement. « Si oui : vous avez le droit de consulter des entreprises avant le marché, à condition de n'en avantager aucune. Donnez aux autres candidats les mêmes informations qu'à moi. » (repère P10)", "Éluder, ou proposer de rédiger le cahier des charges à sa place."]])}
<h2>Ce qui doit ressortir de la mise en commun</h2>
{tab(["", "Dirigeant", "Juriste", "Acheteur"], [["Ce qu'il veut", "Un chiffre et une décision", "Une phrase qu'elle peut signer", "Un critère qu'il peut noter"], ["La preuve qui compte", "Le gain net et le temps de retour", "La méthode, le périmètre, la date", "La pièce que tout candidat peut fournir"],
 ["Le mot à ne pas dire", "Le jargon technique", "« neutre », « vert »", "Une marque, « engagé »"], ["La prochaine étape", "Valider les chiffres sur l'inventaire", "Envoyer la phrase et les sources par écrit", "Envoyer la grille de critères, la même pour tous"]])}
<h2>Repères publiés</h2>{REP}
<h2>Ce qui n'a pas été vérifié</h2>
<ul><li>Les articles du code de la commande publique et les lois n'ont pas été relus sur Légifrance (site inaccessible) : ils sont cités d'après les fiches de la DAJ, les sites des ministères et le support.</li>
<li>Les durées n'ont pas été éprouvées en salle.</li></ul>"""
(D / "corrige-formateur.html").write_text(page("TP — Présenter la même solution à trois interlocuteurs : corrigé", "Document du formateur", cor), encoding="utf-8")
print(a_av, a_ap, a_ev, a_brut, a_c1, a_c2, a_net, round(a_retour, 2), a_cum, a_co_av, a_co_ap, a_co, b_av, b_ap, b_ev, c_av, c_ap)
