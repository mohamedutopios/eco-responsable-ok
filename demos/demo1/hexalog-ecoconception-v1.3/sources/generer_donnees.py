#!/usr/bin/env python3
"""Génère les données des deux versions du site HexaLog (entreprise fictive).

Mêmes données métier, deux façons de les servir :
  - site-classique : un seul fichier api/expeditions.json (2 000 expéditions, tous les champs)
                     + api/actualites.json (textes complets) chargés et rendus côté navigateur
  - site-ecoconcu  : pages de 20 expéditions limitées aux champs affichés, statistiques pré-calculées,
                     actualités générées directement dans le HTML (rendu au build)

Usage (depuis la racine du projet) :
    python3 sources/generer_donnees.py
"""
import json
import os
import random
import re
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CL = os.path.join(ROOT, "site-classique", "public")
EC = os.path.join(ROOT, "site-ecoconcu", "public")

N_EXPEDITIONS = 2000
TAILLE_PAGE = 20
REF_DATE = datetime(2026, 12, 1, 8, 0, 0)

SITES = [
    ("Lille-Lesquin", "Rue de l'Épinette", "59810", 50.57, 3.10),
    ("Lyon-Saint-Exupéry", "Rue des Frères Lumière", "69125", 45.72, 5.08),
    ("Marseille-Fos", "Route du Port", "13270", 43.43, 4.94),
    ("Nantes-Atlantique", "Boulevard de l'Aéroport", "44340", 47.15, -1.60),
    ("Strasbourg-Port", "Rue du Rhin", "67100", 48.57, 7.79),
]
VILLES = ["Paris", "Bordeaux", "Toulouse", "Rennes", "Dijon", "Reims", "Rouen", "Grenoble", "Metz", "Amiens",
          "Tours", "Clermont-Ferrand", "Montpellier", "Nice", "Brest", "Limoges", "Caen", "Orléans", "Pau", "Annecy"]
CLIENTS = ["Atelier Durand", "BioMarché Nord", "Cycles Lambert", "Distrib'Ouest", "Électro Plus", "Ferme des Saules",
           "Garnier Industrie", "Horizon Pharma", "Imprimerie Moreau", "Jouets & Cie", "Kiosque Vert", "Librairie Martin",
           "Menuiserie Petit", "Nord Textile", "Optique Leroy", "Papeterie Blanc", "Quincaillerie Roux", "Restau Pro",
           "Sport Évasion", "Textiles Fontaine"]
STATUTS = [("en_preparation", "En préparation"), ("en_transit", "En transit"), ("en_livraison", "En cours de livraison"),
           ("livre", "Livré"), ("incident", "Incident")]
POIDS_STATUTS = [15, 30, 20, 30, 5]
TRANSPORTEURS = ["HexaLog Route", "HexaLog Express", "Partenaire Fret Sud", "Partenaire Nord Logistique"]
ENERGIES = ["Diesel", "Bio-GNV", "Électrique", "HVO"]
EVENEMENTS = ["Prise en charge", "Arrivée au hub", "Départ du hub", "Tri effectué", "En cours de livraison", "Livré"]

ACTUALITES = [
    ("2026-11-28", "Ouverture du hub de Strasbourg-Port", "Notre cinquième plateforme régionale accueille ses premiers flux vers l'Allemagne et la Suisse."),
    ("2026-11-21", "40 % de la flotte urbaine passe à l'électrique", "Les livraisons du dernier kilomètre à Lille et Lyon sont désormais assurées par des véhicules électriques."),
    ("2026-11-14", "Nouveau portail de suivi pour les clients", "Suivez vos expéditions en temps réel, exportez vos bons de livraison et vos indicateurs."),
    ("2026-11-07", "Mutualisation des tournées avec nos partenaires", "Un taux de remplissage des camions en hausse grâce au partage des tournées régionales."),
    ("2026-10-31", "Certification ISO 50001 du site de Lille", "Le système de management de l'énergie du site de Lille-Lesquin est désormais certifié."),
    ("2026-10-24", "Recrutement : 35 postes ouverts", "Préparateurs, caristes, exploitants transport : rejoignez nos équipes dans toute la France."),
    ("2026-10-17", "Bilan carbone 2025 publié", "Notre bilan des émissions couvre désormais les scopes 1, 2 et 3, numérique inclus."),
    ("2026-10-10", "Emballages réutilisables pour la pharmacie", "Des caisses isothermes consignées remplacent les emballages à usage unique."),
    ("2026-10-03", "Partenariat ferroviaire Lyon–Marseille", "Trois navettes hebdomadaires transfèrent une partie des flux de la route vers le rail."),
    ("2026-09-26", "Journée portes ouvertes à Nantes", "Découvrez notre plateforme logistique et nos métiers le 15 octobre."),
    ("2026-09-19", "Nouvelle offre de stockage saisonnier", "Des cellules modulables pour absorber les pics d'activité de fin d'année."),
    ("2026-09-12", "Formation des conducteurs à l'écoconduite", "Tous nos conducteurs suivent un module d'écoconduite avant fin 2026."),
]

LOREM = ("La logistique évolue rapidement et nos équipes s'adaptent chaque jour aux attentes de nos clients. "
         "Cette évolution s'appuie sur des outils de pilotage, sur la formation des collaborateurs et sur un dialogue "
         "permanent avec nos partenaires transporteurs. ")


def iso(d):
    return d.strftime("%Y-%m-%dT%H:%M:%S+01:00")


def generer_expeditions(rng):
    exps = []
    for i in range(1, N_EXPEDITIONS + 1):
        st_code, st_lib = rng.choices(STATUTS, weights=POIDS_STATUTS)[0]
        o = rng.choice(SITES)
        dest_ville = rng.choice(VILLES)
        client = rng.choice(CLIENTS)
        creation = REF_DATE - timedelta(days=rng.randint(0, 20), hours=rng.randint(0, 23))
        enl = creation + timedelta(hours=rng.randint(2, 30))
        prev = enl + timedelta(days=rng.randint(1, 4))
        colis = [{
            "reference": f"COL-{i:05d}-{k + 1}",
            "poids_kg": round(rng.uniform(0.5, 120), 1),
            "dimensions_cm": {"longueur": rng.randint(20, 120), "largeur": rng.randint(20, 80), "hauteur": rng.randint(10, 100)},
            "description": rng.choice(["Cartons", "Palette filmée", "Caisse bois", "Fûts", "Colis isotherme"]),
            "fragile": rng.random() < 0.2,
        } for k in range(rng.randint(1, 4))]
        n_ev = {"en_preparation": 1, "en_transit": 3, "en_livraison": 5, "livre": 6, "incident": 4}[st_code]
        hist = [{
            "date": iso(enl + timedelta(hours=6 * k)),
            "lieu": o[0] if k < 2 else dest_ville,
            "evenement": EVENEMENTS[min(k, len(EVENEMENTS) - 1)],
            "commentaire": "RAS" if rng.random() < 0.7 else "Retard léger lié au trafic",
            "operateur": f"OP-{rng.randint(100, 999)}",
        } for k in range(n_ev)]
        ht = round(rng.uniform(45, 1800), 2)
        exps.append({
            "id": i,
            "reference": f"HXL-2026-{i:06d}",
            "statut": st_code,
            "statut_libelle": st_lib,
            "client": {
                "raison_sociale": client,
                "siret": f"{rng.randint(100, 999)} {rng.randint(100, 999)} {rng.randint(100, 999)} {rng.randint(10000, 99999)}",
                "adresse": {"rue": f"{rng.randint(1, 180)} rue du Commerce", "code_postal": f"{rng.randint(10, 95)}000",
                            "ville": dest_ville, "pays": "France"},
                "contact": {"nom": rng.choice(["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Richard"]),
                            "email": f"logistique@{re.sub('[^a-z]', '', client.lower())}.example",
                            "telephone": f"03 {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)}"},
            },
            "origine": {"site": o[0], "adresse": f"{o[1]}, {o[2]} {o[0].split('-')[0]}", "latitude": o[3], "longitude": o[4]},
            "destination": {"ville": dest_ville, "adresse": f"{rng.randint(1, 200)} avenue de la République, {dest_ville}",
                            "latitude": round(rng.uniform(43, 51), 4), "longitude": round(rng.uniform(-4, 7.5), 4)},
            "colis": colis,
            "transporteur": {"nom": rng.choice(TRANSPORTEURS),
                             "vehicule": {"immatriculation": f"{rng.choice('ABCDEFGH')}{rng.choice('ABCDEFGH')}-{rng.randint(100, 999)}-{rng.choice('KLMNPQRS')}{rng.choice('KLMNPQRS')}",
                                          "type": rng.choice(["Porteur 19 t", "Semi-remorque", "VUL 3,5 t"]),
                                          "energie": rng.choice(ENERGIES)},
                             "chauffeur": f"CH-{rng.randint(1000, 9999)}"},
            "dates": {"creation": iso(creation), "enlevement": iso(enl), "livraison_prevue": iso(prev),
                      "livraison_reelle": iso(prev + timedelta(hours=rng.randint(-12, 12))) if st_code == "livre" else None},
            "historique": hist,
            "tarif": {"ht": ht, "tva": round(ht * 0.2, 2), "ttc": round(ht * 1.2, 2), "devise": "EUR"},
            "co2_estime_kg": round(rng.uniform(2, 180), 1),
            "notes_internes": LOREM if rng.random() < 0.5 else "",
            "documents": [f"/documents/{i:06d}/bon-livraison.pdf", f"/documents/{i:06d}/lettre-voiture.pdf"],
        })
    return exps


def vue_liste(e):
    """Uniquement les champs affichés dans le tableau de suivi."""
    return {
        "reference": e["reference"],
        "client": e["client"]["raison_sociale"],
        "origine": e["origine"]["site"],
        "destination": e["destination"]["ville"],
        "statut": e["statut"],
        "livraison_prevue": e["dates"]["livraison_prevue"][:10],
        "poids_kg": round(sum(c["poids_kg"] for c in e["colis"]), 1),
        "transporteur": e["transporteur"]["nom"],
    }


def main():
    rng = random.Random(42)
    exps = generer_expeditions(rng)
    # Tri identique pour les deux versions : livraison prévue la plus proche d'abord
    exps.sort(key=lambda e: (e["dates"]["livraison_prevue"], e["id"]))

    # ---------- Version classique ----------
    os.makedirs(f"{CL}/api", exist_ok=True)
    with open(f"{CL}/api/expeditions.json", "w", encoding="utf-8") as f:
        json.dump(exps, f, ensure_ascii=False)
    actus_full = [{
        "id": k + 1, "date": d, "titre": t, "resume": r,
        "contenu": (r + " ") + LOREM * 12,
        "auteur": {"nom": "Service communication", "bio": LOREM * 2, "photo": "/img/logo.png"},
        "image": "/img/" + ["entrepot-lille", "flotte-electrique", "hub-marseille", "plateforme-lyon",
                            "preparation-commandes", "quai-chargement"][k % 6] + ".jpg",
        "tags": ["logistique", "actualité", "HexaLog"],
    } for k, (d, t, r) in enumerate(ACTUALITES)]
    with open(f"{CL}/api/actualites.json", "w", encoding="utf-8") as f:
        json.dump(actus_full, f, ensure_ascii=False, indent=2)

    # ---------- Version écoconçue ----------
    os.makedirs(f"{EC}/api/expeditions", exist_ok=True)
    pages = (len(exps) + TAILLE_PAGE - 1) // TAILLE_PAGE
    for p in range(pages):
        items = [vue_liste(e) for e in exps[p * TAILLE_PAGE:(p + 1) * TAILLE_PAGE]]
        with open(f"{EC}/api/expeditions/page-{p + 1}.json", "w", encoding="utf-8") as f:
            json.dump({"page": p + 1, "pages": pages, "total": len(exps), "items": items}, f,
                      ensure_ascii=False, separators=(",", ":"))
    par_statut = {code: 0 for code, _ in STATUTS}
    for e in exps:
        par_statut[e["statut"]] += 1
    with open(f"{EC}/api/stats.json", "w", encoding="utf-8") as f:
        json.dump({"total": len(exps), "par_statut": par_statut}, f, ensure_ascii=False, separators=(",", ":"))

    # Actualités injectées dans le HTML (6 plus récentes), entre deux marqueurs
    idx = f"{EC}/index.html"
    if os.path.exists(idx):
        mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
                "novembre", "décembre"]
        cartes = []
        for d, t, r in ACTUALITES[:6]:
            dt = datetime.strptime(d, "%Y-%m-%d")
            cartes.append(
                f'        <article class="actu"><time datetime="{d}">{dt.day} {mois[dt.month - 1]} {dt.year}</time>'
                f'<h3>{t}</h3><p>{r}</p></article>')
        html = open(idx, encoding="utf-8").read()
        html = re.sub(r"(<!-- ACTUS:DEBUT -->).*?(\n\s*<!-- ACTUS:FIN -->)",
                      lambda m: m.group(1) + "\n" + "\n".join(cartes) + m.group(2), html, flags=re.S)
        open(idx, "w", encoding="utf-8").write(html)
    print(f"{len(exps)} expéditions, {pages} pages de {TAILLE_PAGE}, {len(ACTUALITES)} actualités générées.")


if __name__ == "__main__":
    main()
