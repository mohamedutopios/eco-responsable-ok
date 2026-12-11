"""Accès à la base SQLite : schéma, connexions."""
import os
import sqlite3

DB_PATH = os.environ.get("QUIZ_DB", "/data/quiz.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    mdp_hash TEXT NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1,
    cree_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS modules (
    code TEXT PRIMARY KEY,
    ouvert INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tentatives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id INTEGER NOT NULL REFERENCES utilisateurs(id) ON DELETE CASCADE,
    module TEXT NOT NULL,
    debut TEXT NOT NULL,
    fin TEXT,
    duree_s INTEGER,
    score INTEGER,
    total INTEGER,
    reponses TEXT,
    statut TEXT NOT NULL DEFAULT 'en_cours',
    UNIQUE (utilisateur_id, module)
);
"""


def connexion():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def initialiser(codes_modules):
    with connexion() as c:
        c.executescript(SCHEMA)
        for code in codes_modules:
            c.execute("INSERT OR IGNORE INTO modules (code, ouvert) VALUES (?, 0)", (code,))
