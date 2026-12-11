"""Tests de bout en bout : inscription, ouverture, quiz, tentative unique, classements, administration.

Lancement : docker compose exec quiz pytest -q   (ou, hors conteneur : pytest -q)
"""
import json
import os
import re
import tempfile

TMP = tempfile.mkdtemp()
os.environ["QUIZ_DB"] = os.path.join(TMP, "quiz.db")
os.environ["ADMIN_PASSWORD"] = "Admin-Test-2026"
os.environ["SECRET_KEY"] = "cle-de-test"

from fastapi.testclient import TestClient  # noqa: E402
from app import main  # noqa: E402

QUIZ = main.QUIZ["module02"]
BONNES = {q["id"]: q["correcte"] for q in QUIZ["questions"]}


def csrf(client, url):
    return re.search(r'name="csrf" value="([^"]+)"', client.get(url).text).group(1)


def inscrire(client, u, mdp="motdepasse1"):
    return client.post("/inscription", data={"username": u, "mdp": mdp, "mdp2": mdp, "csrf": csrf(client, "/inscription")})


def connecter(client, u, mdp="motdepasse1"):
    return client.post("/connexion", data={"username": u, "mdp": mdp, "csrf": csrf(client, "/connexion")})


def admin_client():
    a = TestClient(main.app)
    a.post("/admin/connexion", data={"username": "admin", "mdp": "Admin-Test-2026", "csrf": csrf(a, "/admin/connexion")})
    return a


def admin_post(a, url, **data):
    return a.post(url, data={"csrf": csrf(a, "/admin"), **data})


def test_quiz_bien_formes():
    assert {"module02", "module03", "module04", "module05", "module06", "module09", "module10", "module11"} <= set(main.QUIZ)
    for code, quiz in main.QUIZ.items():
        qs = quiz["questions"]
        assert len(qs) == 10, code
        assert sum(q["type"] == "théorie" for q in qs) == 5, code
        assert sum(q["type"] == "mise en situation" for q in qs) == 5, code
        lettres = [q["correcte"] for q in qs]
        assert {lettres.count(x) for x in "ABCD"} <= {2, 3} and all(a != b for a, b in zip(lettres, lettres[1:])), f"{code} : bonnes réponses réparties sur A, B, C, D"
        assert all(set(q["options"]) == set("ABCD") and q["explication"] for q in qs), code
        assert len({q["id"] for q in qs}) == 10, code
        # la bonne réponse ne doit pas se repérer à sa longueur
        longues = sum(len(q["options"][q["correcte"]]) > max(len(v) for k, v in q["options"].items() if k != q["correcte"]) for q in qs)
        courtes = sum(len(q["options"][q["correcte"]]) < min(len(v) for k, v in q["options"].items() if k != q["correcte"]) for q in qs)
        assert longues <= 3 and courtes <= 3, f"{code} : longueurs trop révélatrices ({longues} longues, {courtes} courtes)"


def test_regles_inscription():
    c = TestClient(main.app)
    assert "Identifiant attendu" in inscrire(c, "Mohamed").text
    assert "Identifiant attendu" in inscrire(c, "mohamed.aijjou").text
    assert "au moins 8" in inscrire(c, "mohamed.A", "court").text
    r = inscrire(c, "Mohamed.a")
    assert "Compte mohamed.A créé" in r.text
    assert "existe déjà" in inscrire(c, "mohamed.A").text


def test_parcours_complet():
    c = TestClient(main.app)
    inscrire(c, "alice.D")
    assert "Bonjour alice.D" in connecter(c, "alice.D").text
    # quiz fermé : démarrage refusé
    assert "pas encore ouvert" in c.get("/quiz/module02").text
    a = admin_client()
    assert "Autoriser le démarrage" in a.get("/admin").text
    admin_post(a, "/admin/module/module02/ouvrir")
    page = c.get("/quiz/module02").text
    assert "Question 10 / 10" in page and "Mises en situation" in page
    assert 'class="explication"' not in page and "Bonne réponse" not in page, "les réponses ne doivent pas fuiter dans la page"
    for q in QUIZ["questions"]:
        assert q["explication"] not in page
    # réponse incomplète refusée
    r = c.post("/quiz/module02", data={"csrf": csrf(c, "/quiz/module02"), "T1": "A"})
    assert "Répondez à toutes les questions" in r.text
    # 8 bonnes réponses sur 10
    rep = dict(BONNES)
    for qid in ["T1", "S3"]:
        rep[qid] = "A" if BONNES[qid] != "A" else "B"
    jeton = csrf(c, "/quiz/module02")
    r = c.post("/quiz/module02", data={"csrf": jeton, **rep})
    assert "8 / 10" in r.text and "Bonne réponse :" in r.text and "(votre réponse)" in r.text
    # tentative unique : pas de nouvelle soumission ni de nouveau démarrage
    r = c.post("/quiz/module02", data={"csrf": jeton, **BONNES})
    assert "8 / 10" in r.text and "une seule tentative" in r.text
    assert "déjà passé ce quiz" in c.get("/quiz/module02").text


def test_classements_et_admin():
    b = TestClient(main.app)
    inscrire(b, "bob.M"); connecter(b, "bob.M")
    b.post("/quiz/module02", data={"csrf": csrf(b, "/quiz/module02"), **BONNES})
    cl = b.get("/classement").text
    assert cl.index("bob.M") < cl.index("alice.D"), "10/10 devant le score partiel"
    a = admin_client()
    assert "Suite des bonnes réponses : " + "".join(BONNES.values()) in a.get("/admin/reponses/module02").text
    assert "bob.M" in a.get("/admin/resultats/module02").text
    csvt = a.get("/admin/export/module02.csv").text
    assert "bob.M;termine;10;10" in csvt
    # remise à zéro individuelle : bob peut repasser
    with main.db.connexion() as con:
        bob = con.execute("SELECT id FROM utilisateurs WHERE username = 'bob.M'").fetchone()["id"]
    admin_post(a, f"/admin/utilisateur/{bob}/reinitialiser", module="module02")
    assert "Question 1 / 10" in b.get("/quiz/module02").text
    # désactivation : connexion refusée
    admin_post(a, f"/admin/utilisateur/{bob}/desactiver")
    assert "désactivé" in connecter(TestClient(main.app), "bob.M").text
    # mot de passe changé par l'administrateur
    admin_post(a, f"/admin/utilisateur/{bob}/activer")
    admin_post(a, f"/admin/utilisateur/{bob}/motdepasse", mdp="nouveau-mdp")
    assert "Bonjour bob.M" in connecter(TestClient(main.app), "bob.M", "nouveau-mdp").text
    # remise à zéro du module et fermeture
    admin_post(a, "/admin/module/module02/reinitialiser")
    admin_post(a, "/admin/module/module02/fermer")
    assert "Aucun résultat" in a.get("/classement").text


def test_acces_proteges():
    c = TestClient(main.app)
    assert "Connexion" in c.get("/").text
    assert "Identifiant administrateur" in c.get("/admin").text
    assert c.get("/admin/export/module02.csv").status_code == 403
    r = c.post("/admin/module/module02/ouvrir", data={"csrf": "x"})
    assert "Identifiant administrateur" in r.text


def test_deux_modules_et_classement_global():
    a = admin_client()
    admin_post(a, "/admin/module/module02/ouvrir")
    c = TestClient(main.app)
    inscrire(c, "david.L"); page = connecter(c, "david.L").text
    assert "Module 2" in page and "Module 3" in page and "pas encore ouvert" in page
    assert "pas encore ouvert" in c.get("/quiz/module03").text
    admin_post(a, "/admin/module/module03/ouvrir")
    b2 = {q["id"]: q["correcte"] for q in main.QUIZ["module03"]["questions"]}
    t = csrf(c, "/quiz/module02")
    assert "8 / 10" in c.post("/quiz/module02", data={"csrf": t, **{**BONNES, "T1": "A", "S1": "A"}}).text
    t = csrf(c, "/quiz/module03")
    assert "Module 3" in c.get("/quiz/module03").text
    r = c.post("/quiz/module03", data={"csrf": t, **b2})
    assert "10 / 10" in r.text and "Module 3" in r.text
    cl = c.get("/classement").text
    assert "18 / 20" in cl, "classement global = somme des modules"
    ada = a.get("/admin").text
    assert "8 / 10" in ada and "10 / 10" in ada
    assert "Suite des bonnes réponses : " + "".join(b2.values()) in a.get("/admin/reponses/module03").text
