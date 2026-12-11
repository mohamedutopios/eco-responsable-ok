"""Application de quiz par module : inscription, quiz à tentative unique, résultats expliqués,
classements par module et global, administration."""
import csv
import datetime as dt
import glob
import io
import json
import os
import secrets

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from . import db, securite as sec

ICI = os.path.dirname(__file__)
QUIZ_DIR = os.environ.get("QUIZ_DIR", os.path.join(os.path.dirname(ICI), "quizzes"))
DATA_DIR = os.path.dirname(db.DB_PATH) or "."
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")


def cle_secrete():
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    os.makedirs(DATA_DIR, exist_ok=True)
    chemin = os.path.join(DATA_DIR, "secret.key")
    if not os.path.exists(chemin):
        with open(chemin, "w") as f:
            f.write(secrets.token_urlsafe(48))
    return open(chemin).read().strip()


def mdp_admin():
    if os.environ.get("ADMIN_PASSWORD"):
        return os.environ["ADMIN_PASSWORD"]
    chemin = os.path.join(DATA_DIR, "admin_password.txt")
    if not os.path.exists(chemin):
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(chemin, "w") as f:
            f.write(secrets.token_urlsafe(12))
    return open(chemin).read().strip()


def charger_quiz():
    quiz = {}
    for f in sorted(glob.glob(os.path.join(QUIZ_DIR, "*.json"))):
        q = json.load(open(f, encoding="utf-8"))
        quiz[q["code"]] = q
    return quiz


QUIZ = charger_quiz()
db.initialiser(QUIZ.keys())
ADMIN_PASSWORD = mdp_admin()
print(f"[quiz] {len(QUIZ)} quiz chargé(s) : {', '.join(QUIZ)} · administrateur : {ADMIN_USERNAME}", flush=True)

app = FastAPI(title="Quiz des modules", docs_url=None, redoc_url=None)
app.add_middleware(SessionMiddleware, secret_key=cle_secrete(), session_cookie="quiz_session",
                   same_site="lax", https_only=os.environ.get("COOKIE_SECURE") == "1", max_age=12 * 3600)
app.mount("/static", StaticFiles(directory=os.path.join(ICI, "static")), name="static")
tpl = Jinja2Templates(directory=os.path.join(ICI, "templates"))


def maintenant():
    return dt.datetime.now().replace(microsecond=0)


def rendu(request, nom, **ctx):
    ctx.update(request=request, utilisateur=request.session.get("username"),
               admin=request.session.get("admin", False), csrf=sec.jeton_csrf(request.session),
               message=request.session.pop("message", None), erreur=request.session.pop("erreur", None))
    return tpl.TemplateResponse(request, nom, ctx)


def rediriger(url, request=None, message=None, erreur=None):
    if request is not None:
        if message:
            request.session["message"] = message
        if erreur:
            request.session["erreur"] = erreur
    return RedirectResponse(url, status_code=303)


def utilisateur_courant(request):
    uid = request.session.get("uid")
    if not uid:
        return None
    with db.connexion() as c:
        u = c.execute("SELECT * FROM utilisateurs WHERE id = ?", (uid,)).fetchone()
    if not u or not u["actif"]:
        request.session.pop("uid", None)
        request.session.pop("username", None)
        return None
    return u


def fmt_duree(s):
    if s is None:
        return "—"
    return f"{s // 60} min {s % 60:02d} s"


tpl.env.filters["duree"] = fmt_duree


# ------------------------------------------------------------------ comptes
@app.get("/inscription", response_class=HTMLResponse)
def inscription_page(request: Request):
    return rendu(request, "inscription.html", longueur=sec.LONGUEUR_MDP)


@app.post("/inscription")
def inscription(request: Request, username: str = Form(""), mdp: str = Form(""), mdp2: str = Form(""), csrf: str = Form("")):
    if not sec.csrf_ok(request.session, csrf):
        return rediriger("/inscription", request, erreur="Formulaire expiré, veuillez recommencer.")
    u = sec.normaliser_username(username)
    err = sec.verifier_username(u) or sec.verifier_mdp(mdp) or (None if mdp == mdp2 else "Les deux mots de passe ne correspondent pas.")
    if u.lower() == ADMIN_USERNAME.lower():
        err = "Cet identifiant est réservé."
    if err:
        return rediriger("/inscription", request, erreur=err)
    try:
        with db.connexion() as c:
            c.execute("INSERT INTO utilisateurs (username, mdp_hash, actif, cree_le) VALUES (?, ?, 1, ?)",
                      (u, sec.hacher(mdp), maintenant().isoformat()))
    except Exception:
        return rediriger("/inscription", request, erreur=f"L'identifiant {u} existe déjà.")
    return rediriger("/connexion", request, message=f"Compte {u} créé : vous pouvez vous connecter.")


@app.get("/connexion", response_class=HTMLResponse)
def connexion_page(request: Request):
    return rendu(request, "connexion.html")


@app.post("/connexion")
def connexion(request: Request, username: str = Form(""), mdp: str = Form(""), csrf: str = Form("")):
    if not sec.csrf_ok(request.session, csrf):
        return rediriger("/connexion", request, erreur="Formulaire expiré, veuillez recommencer.")
    u = sec.normaliser_username(username)
    with db.connexion() as c:
        row = c.execute("SELECT * FROM utilisateurs WHERE username = ?", (u,)).fetchone()
    if not row or not sec.verifier(mdp, row["mdp_hash"]):
        return rediriger("/connexion", request, erreur="Identifiant ou mot de passe incorrect.")
    if not row["actif"]:
        return rediriger("/connexion", request, erreur="Ce compte est désactivé : contactez le formateur.")
    request.session.clear()
    request.session.update(uid=row["id"], username=row["username"])
    return rediriger("/", request)


@app.get("/deconnexion")
def deconnexion(request: Request):
    request.session.clear()
    return rediriger("/connexion")


# ------------------------------------------------------------------ apprenant
@app.get("/", response_class=HTMLResponse)
def accueil(request: Request):
    u = utilisateur_courant(request)
    if not u:
        return rediriger("/connexion")
    with db.connexion() as c:
        etats = {r["code"]: r["ouvert"] for r in c.execute("SELECT * FROM modules")}
        tent = {r["module"]: r for r in c.execute("SELECT * FROM tentatives WHERE utilisateur_id = ?", (u["id"],))}
    modules = [{"code": k, "titre": q["titre"], "description": q.get("description", ""), "nb": len(q["questions"]),
                "ouvert": etats.get(k, 0), "tentative": tent.get(k)} for k, q in QUIZ.items()]
    return rendu(request, "accueil.html", modules=modules)


@app.get("/quiz/{code}", response_class=HTMLResponse)
def quiz_page(request: Request, code: str):
    u = utilisateur_courant(request)
    if not u:
        return rediriger("/connexion")
    if code not in QUIZ:
        return rediriger("/", request, erreur="Quiz inconnu.")
    with db.connexion() as c:
        t = c.execute("SELECT * FROM tentatives WHERE utilisateur_id = ? AND module = ?", (u["id"], code)).fetchone()
        ouvert = c.execute("SELECT ouvert FROM modules WHERE code = ?", (code,)).fetchone()["ouvert"]
        if t and t["statut"] == "termine":
            return rediriger(f"/resultats/{code}", request, message="Vous avez déjà passé ce quiz : voici vos résultats.")
        if not t:
            if not ouvert:
                return rediriger("/", request, erreur="Ce quiz n'est pas encore ouvert par le formateur.")
            c.execute("INSERT INTO tentatives (utilisateur_id, module, debut, statut) VALUES (?, ?, ?, 'en_cours')",
                      (u["id"], code, maintenant().isoformat()))
    q = QUIZ[code]
    questions = [{k: v for k, v in x.items() if k in ("id", "type", "enonce", "options")} for x in q["questions"]]
    return rendu(request, "quiz.html", quiz=q, questions=questions)


@app.post("/quiz/{code}")
async def quiz_soumettre(request: Request, code: str):
    u = utilisateur_courant(request)
    if not u:
        return rediriger("/connexion")
    form = await request.form()
    if not sec.csrf_ok(request.session, form.get("csrf", "")):
        return rediriger(f"/quiz/{code}", request, erreur="Formulaire expiré, vos réponses n'ont pas été enregistrées.")
    if code not in QUIZ:
        return rediriger("/", request, erreur="Quiz inconnu.")
    q = QUIZ[code]
    reponses = {x["id"]: form.get(x["id"]) for x in q["questions"]}
    manquantes = [k for k, v in reponses.items() if v not in ("A", "B", "C", "D")]
    if manquantes:
        return rediriger(f"/quiz/{code}", request, erreur=f"Répondez à toutes les questions ({len(manquantes)} sans réponse).")
    score = sum(1 for x in q["questions"] if reponses[x["id"]] == x["correcte"])
    fin = maintenant()
    with db.connexion() as c:
        t = c.execute("SELECT * FROM tentatives WHERE utilisateur_id = ? AND module = ?", (u["id"], code)).fetchone()
        if not t:
            return rediriger("/", request, erreur="Aucune tentative en cours pour ce quiz.")
        if t["statut"] == "termine":
            return rediriger(f"/resultats/{code}", request, erreur="Ce quiz a déjà été soumis : une seule tentative est autorisée.")
        duree = int((fin - dt.datetime.fromisoformat(t["debut"])).total_seconds())
        c.execute("UPDATE tentatives SET fin = ?, duree_s = ?, score = ?, total = ?, reponses = ?, statut = 'termine' WHERE id = ?",
                  (fin.isoformat(), duree, score, len(q["questions"]), json.dumps(reponses), t["id"]))
    return rediriger(f"/resultats/{code}", request)


def correction(code, reponses):
    return [{**x, "donnee": reponses.get(x["id"]), "juste": reponses.get(x["id"]) == x["correcte"]} for x in QUIZ[code]["questions"]]


@app.get("/resultats/{code}", response_class=HTMLResponse)
def resultats(request: Request, code: str):
    u = utilisateur_courant(request)
    if not u:
        return rediriger("/connexion")
    with db.connexion() as c:
        t = c.execute("SELECT * FROM tentatives WHERE utilisateur_id = ? AND module = ? AND statut = 'termine'",
                      (u["id"], code)).fetchone()
    if not t or code not in QUIZ:
        return rediriger("/", request, erreur="Pas encore de résultat pour ce quiz.")
    rang = classement_module(code)
    mon_rang = next((i + 1 for i, r in enumerate(rang) if r["username"] == u["username"]), None)
    return rendu(request, "resultats.html", quiz=QUIZ[code], t=t, lignes=correction(code, json.loads(t["reponses"])),
                 rang=mon_rang, participants=len(rang))


def classement_module(code):
    with db.connexion() as c:
        return c.execute("""SELECT u.username, t.score, t.total, t.duree_s FROM tentatives t JOIN utilisateurs u ON u.id = t.utilisateur_id
                            WHERE t.module = ? AND t.statut = 'termine' ORDER BY t.score DESC, t.duree_s ASC, t.fin ASC""", (code,)).fetchall()


def classement_global():
    with db.connexion() as c:
        return c.execute("""SELECT u.username, SUM(t.score) AS score, SUM(t.total) AS total, COUNT(*) AS modules, SUM(t.duree_s) AS duree_s
                            FROM tentatives t JOIN utilisateurs u ON u.id = t.utilisateur_id WHERE t.statut = 'termine'
                            GROUP BY u.id ORDER BY score DESC, duree_s ASC""").fetchall()


@app.get("/classement", response_class=HTMLResponse)
def classement(request: Request):
    if not utilisateur_courant(request) and not request.session.get("admin"):
        return rediriger("/connexion")
    return rendu(request, "classement.html", par_module={k: (QUIZ[k]["titre"], classement_module(k)) for k in QUIZ},
                 global_=classement_global())


# ------------------------------------------------------------------ administration
def exiger_admin(request):
    return bool(request.session.get("admin"))


@app.get("/admin/connexion", response_class=HTMLResponse)
def admin_connexion_page(request: Request):
    return rendu(request, "admin_connexion.html")


@app.post("/admin/connexion")
def admin_connexion(request: Request, username: str = Form(""), mdp: str = Form(""), csrf: str = Form("")):
    if not sec.csrf_ok(request.session, csrf):
        return rediriger("/admin/connexion", request, erreur="Formulaire expiré.")
    if username == ADMIN_USERNAME and secrets.compare_digest(mdp, ADMIN_PASSWORD):
        request.session.clear()
        request.session["admin"] = True
        return rediriger("/admin", request)
    return rediriger("/admin/connexion", request, erreur="Identifiants administrateur incorrects.")


@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request):
    if not exiger_admin(request):
        return rediriger("/admin/connexion")
    with db.connexion() as c:
        etats = {r["code"]: r["ouvert"] for r in c.execute("SELECT * FROM modules")}
        stats = {r["module"]: r for r in c.execute("""SELECT module, COUNT(*) AS n, SUM(statut = 'termine') AS finis,
                   AVG(CASE WHEN statut = 'termine' THEN score END) AS moyenne FROM tentatives GROUP BY module""")}
        users = c.execute("SELECT * FROM utilisateurs ORDER BY username").fetchall()
        tent = {}
        for r in c.execute("SELECT * FROM tentatives"):
            tent.setdefault(r["utilisateur_id"], {})[r["module"]] = r
    modules = [{"code": k, "titre": q["titre"], "nb": len(q["questions"]), "ouvert": etats.get(k, 0), "stats": stats.get(k)} for k, q in QUIZ.items()]
    return rendu(request, "admin.html", modules=modules, users=users, tent=tent, longueur=sec.LONGUEUR_MDP)


def action_admin(request, csrf):
    return exiger_admin(request) and sec.csrf_ok(request.session, csrf)


@app.post("/admin/module/{code}/{action}")
def admin_module(request: Request, code: str, action: str, csrf: str = Form("")):
    if not action_admin(request, csrf):
        return rediriger("/admin/connexion")
    with db.connexion() as c:
        if action == "ouvrir":
            c.execute("UPDATE modules SET ouvert = 1 WHERE code = ?", (code,)); msg = f"{code} : quiz ouvert, les apprenants peuvent démarrer."
        elif action == "fermer":
            c.execute("UPDATE modules SET ouvert = 0 WHERE code = ?", (code,)); msg = f"{code} : quiz fermé aux nouveaux démarrages."
        elif action == "reinitialiser":
            n = c.execute("DELETE FROM tentatives WHERE module = ?", (code,)).rowcount; msg = f"{code} : {n} tentative(s) supprimée(s)."
        else:
            return rediriger("/admin", request, erreur="Action inconnue.")
    return rediriger("/admin", request, message=msg)


@app.post("/admin/utilisateur/{uid}/{action}")
def admin_utilisateur(request: Request, uid: int, action: str, csrf: str = Form(""), module: str = Form(""), mdp: str = Form("")):
    if not action_admin(request, csrf):
        return rediriger("/admin/connexion")
    with db.connexion() as c:
        u = c.execute("SELECT * FROM utilisateurs WHERE id = ?", (uid,)).fetchone()
        if not u:
            return rediriger("/admin", request, erreur="Utilisateur introuvable.")
        if action == "reinitialiser":
            c.execute("DELETE FROM tentatives WHERE utilisateur_id = ? AND module = ?", (uid, module))
            msg = f"{u['username']} peut repasser {module}."
        elif action == "desactiver":
            c.execute("UPDATE utilisateurs SET actif = 0 WHERE id = ?", (uid,)); msg = f"{u['username']} désactivé."
        elif action == "activer":
            c.execute("UPDATE utilisateurs SET actif = 1 WHERE id = ?", (uid,)); msg = f"{u['username']} réactivé."
        elif action == "supprimer":
            c.execute("DELETE FROM utilisateurs WHERE id = ?", (uid,)); msg = f"{u['username']} et ses tentatives supprimés."
        elif action == "motdepasse":
            err = sec.verifier_mdp(mdp)
            if err:
                return rediriger("/admin", request, erreur=err)
            c.execute("UPDATE utilisateurs SET mdp_hash = ? WHERE id = ?", (sec.hacher(mdp), uid)); msg = f"Mot de passe de {u['username']} remplacé."
        else:
            return rediriger("/admin", request, erreur="Action inconnue.")
    return rediriger("/admin", request, message=msg)


@app.get("/admin/reponses/{code}", response_class=HTMLResponse)
def admin_reponses(request: Request, code: str):
    if not exiger_admin(request):
        return rediriger("/admin/connexion")
    if code not in QUIZ:
        return rediriger("/admin", request, erreur="Quiz inconnu.")
    with db.connexion() as c:
        rows = c.execute("SELECT reponses FROM tentatives WHERE module = ? AND statut = 'termine'", (code,)).fetchall()
    rep = [json.loads(r["reponses"]) for r in rows]
    taux = {x["id"]: (sum(1 for r in rep if r.get(x["id"]) == x["correcte"]) / len(rep) if rep else None) for x in QUIZ[code]["questions"]}
    return rendu(request, "admin_reponses.html", quiz=QUIZ[code], taux=taux, n=len(rep))


@app.get("/admin/resultats/{code}", response_class=HTMLResponse)
def admin_resultats(request: Request, code: str):
    if not exiger_admin(request):
        return rediriger("/admin/connexion")
    with db.connexion() as c:
        rows = c.execute("""SELECT u.username, t.* FROM tentatives t JOIN utilisateurs u ON u.id = t.utilisateur_id
                            WHERE t.module = ? ORDER BY t.statut DESC, t.score DESC, t.duree_s ASC""", (code,)).fetchall()
    ids = [x["id"] for x in QUIZ[code]["questions"]]
    detail = [{"r": r, "rep": json.loads(r["reponses"]) if r["reponses"] else {}} for r in rows]
    return rendu(request, "admin_resultats.html", quiz=QUIZ[code], detail=detail, ids=ids,
                 correctes={x["id"]: x["correcte"] for x in QUIZ[code]["questions"]})


@app.get("/admin/export/{code}.csv")
def admin_export(request: Request, code: str):
    if not exiger_admin(request):
        return PlainTextResponse("accès refusé", status_code=403)
    with db.connexion() as c:
        rows = c.execute("""SELECT u.username, t.statut, t.score, t.total, t.duree_s, t.debut, t.fin, t.reponses
                            FROM tentatives t JOIN utilisateurs u ON u.id = t.utilisateur_id WHERE t.module = ?""", (code,)).fetchall()
    ids = [x["id"] for x in QUIZ[code]["questions"]]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["username", "statut", "score", "total", "duree_s", "debut", "fin"] + ids)
    for r in rows:
        rep = json.loads(r["reponses"]) if r["reponses"] else {}
        w.writerow([r["username"], r["statut"], r["score"], r["total"], r["duree_s"], r["debut"], r["fin"]] + [rep.get(i, "") for i in ids])
    return StreamingResponse(iter(["\ufeff" + buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f"attachment; filename=resultats_{code}.csv"})


@app.get("/sante")
def sante():
    return {"statut": "ok", "quiz": list(QUIZ)}
