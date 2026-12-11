"""Mots de passe (scrypt, bibliothèque standard), jeton CSRF, règles d'identifiant."""
import hashlib
import hmac
import os
import re
import secrets

LONGUEUR_MDP = int(os.environ.get("MDP_LONGUEUR_MIN", "8"))
# Identifiant : prénom en lettres (tirets autorisés), un point, l'initiale du nom. Exemple : mohamed.A
MOTIF_USERNAME = re.compile(r"^[a-z]+(?:-[a-z]+)*\.[A-Z]$")


def normaliser_username(brut: str) -> str:
    """« Mohamed.a » → « mohamed.A » : prénom en minuscules, initiale en majuscule."""
    brut = (brut or "").strip()
    if "." not in brut:
        return brut
    prenom, _, initiale = brut.rpartition(".")
    return f"{prenom.lower()}.{initiale.upper()}"


def verifier_username(u: str):
    if not MOTIF_USERNAME.match(u):
        return ("Identifiant attendu : prénom.N — le prénom sans accent (tiret autorisé), un point, "
                "puis l'initiale du nom. Exemple : mohamed.A")
    return None


def verifier_mdp(m: str):
    if len(m or "") < LONGUEUR_MDP:
        return f"Le mot de passe doit contenir au moins {LONGUEUR_MDP} caractères."
    return None


def hacher(mdp: str) -> str:
    sel = os.urandom(16)
    h = hashlib.scrypt(mdp.encode(), salt=sel, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${sel.hex()}${h.hex()}"


def verifier(mdp: str, stocke: str) -> bool:
    try:
        _, sel, h = stocke.split("$")
        calc = hashlib.scrypt(mdp.encode(), salt=bytes.fromhex(sel), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(calc.hex(), h)
    except Exception:
        return False


def jeton_csrf(session) -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def csrf_ok(session, recu: str) -> bool:
    return bool(recu) and hmac.compare_digest(session.get("csrf", ""), recu)
