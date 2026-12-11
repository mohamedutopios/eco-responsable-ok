"""Interroge BoaviztAPI en local et enregistre ses facteurs dans boavizta-facteurs.json.

Prérequis : docker compose up -d   (API sur http://localhost:5001)
Usage     : python recuperer_boavizta.py [url_api]
Ensuite   : python generer_simulation.py   (ajoute l'onglet BoaviztAPI au classeur)
"""
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

API = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5001").rstrip("/")
# type de l'inventaire Hexalog -> (route BoaviztAPI, archétype)
ROUTES = {
    "Ordinateur portable": ("terminal/laptop", "laptop-pro"),
    "Ordinateur fixe": ("terminal/desktop", "desktop-pro"),
    "Écran": ("peripheral/monitor", "monitor-default"),
    "Smartphone": ("terminal/smartphone", "smartphone-default"),
}


def appel(route, archetype):
    url = f"{API}/v1/{route}?verbose=true&criteria=gwp&archetype={archetype}"
    req = urllib.request.Request(
        url, data=json.dumps({"usage": {"usage_location": "FRA"}}).encode(),
        headers={"content-type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as rep:
        return json.load(rep)


version = json.load(urllib.request.urlopen(f"{API}/v1/utils/version", timeout=20))
sortie = {"api": API, "version": version, "date": date.today().isoformat(), "pays": "FRA", "types": {}}
for type_inv, (route, archetype) in ROUTES.items():
    d = appel(route, archetype)
    gwp, v = d["impacts"]["gwp"], d["verbose"]
    sortie["types"][type_inv] = {
        "route": f"/v1/{route}",
        "archetype": archetype,
        "fabrication_kgco2e": gwp["embedded"]["value"],
        "avertissements": gwp["embedded"].get("warnings", []),
        "duree_vie_ans": round(v["hours_life_time"]["value"] / 8760, 2),
        "puissance_moyenne_w": v["avg_power"]["value"],
        "taux_usage": v["use_time_ratio"]["value"],
        "facteur_elec_kgco2e_kwh": v["gwp_factor"]["value"],
        "source_facteur_elec": v["gwp_factor"].get("source", ""),
    }
    print(f"{type_inv:22s} {archetype:20s} fabrication {gwp['embedded']['value']} kgCO2e")

Path(__file__).with_name("boavizta-facteurs.json").write_text(
    json.dumps(sortie, ensure_ascii=False, indent=2), encoding="utf-8")
print("Écrit : boavizta-facteurs.json (BoaviztAPI", version, ")")
