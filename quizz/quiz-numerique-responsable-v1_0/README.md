# Quiz des modules — formation « Numérique responsable »

Quiz de fin de module pour la formation « Numérique responsable : conseiller, argumenter et accompagner ses clients ». Les questions viennent du support v1.17.

| Quiz | Sujet |
|---|---|
| Module 2 | Les enjeux du numérique responsable |
| Module 3 | Panorama des solutions numériques économes |
| Module 4 | Adapter son discours selon les interlocuteurs |
| Module 5 | Cas d'usage et retours sur investissement |
| Module 6 | Répondre aux questions et objections des clients |
| Module 9 | Accompagner le client dans le choix de la solution |
| Module 10 | Analyse des besoins en supports et formations |
| Module 11 | Mise en situation et négociation |

Chaque quiz compte **10 questions** : 5 de théorie, puis 5 mises en situation. Une seule bonne réponse sur quatre.

Les modules 1 et 7 (ouvertures de journée), 8 (consolidation) et 12 (plan d'action individuel) n'ont pas de quiz : ils n'apportent pas de contenu nouveau à évaluer.

## Fonctions

| Fonction | Détail |
|---|---|
| Comptes | chaque participant crée son compte : identifiant **prénom.N** (exemple : `camille.D`), mot de passe d'au moins 8 caractères |
| Démarrage | un quiz ne démarre que lorsque vous l'avez **ouvert** dans l'administration |
| Tentative unique | un participant passe chaque quiz une seule fois ; vous seul pouvez le remettre à zéro |
| Correction | à la fin : score, rang, puis chaque question avec la bonne réponse et son explication |
| Classements | par module et global (à score égal, la durée la plus courte l'emporte) |
| Administration | ouvrir ou fermer un quiz, bonnes réponses, taux de réussite par question, résultats détaillés, export CSV, remise à zéro, gestion des comptes |

## Mettre en ligne sur un serveur (VPS)

**Prérequis :** un serveur Linux avec Docker Engine et Compose v2 (`docker compose version`), et le port 8085 ouvert dans le pare-feu (ou les ports 80 et 443 avec un nom de domaine).

**1. Copier le projet sur le serveur.** Depuis le poste, dans le dossier `quizz` :

```bash
rsync -av --exclude .env --exclude __pycache__ quiz-numerique-responsable-v1_0 UTILISATEUR@ADRESSE-DU-SERVEUR:~/
```

**2. Sur le serveur, créer le fichier de configuration.**

```bash
cd ~/quiz-numerique-responsable-v1_0 && cp .env.exemple .env
```

Ouvrez `.env` et remplacez `A-CHANGER` par votre mot de passe administrateur. Sans cela, le quiz démarre avec un mot de passe connu de tous.

**3. Démarrer.**

Sans nom de domaine :

```bash
docker compose up -d --build
```

Le quiz répond sur `http://ADRESSE-DU-SERVEUR:8085`.

Avec un nom de domaine (enregistrement DNS de type A vers le serveur, à créer avant) : indiquez le nom dans `QUIZ_DOMAINE`, mettez `COOKIE_SECURE=1` dans `.env`, puis :

```bash
docker compose --profile https up -d --build
```

Le quiz répond sur `https://` suivi du nom. Le certificat est obtenu au premier démarrage (environ une minute).

**4. Vérifier.**

```bash
docker compose ps
```

Attendu : `quiz` à l'état **Up (healthy)**.

```bash
docker compose exec quiz pytest -q
```

Attendu : `6 passed`.

**À savoir :** sans nom de domaine, la connexion se fait en HTTP : les mots de passe circulent sans chiffrement. Demandez aux participants de ne pas réutiliser un mot de passe personnel, ou utilisez le mode avec nom de domaine.

## Déroulé en séance

1. Donnez l'adresse du quiz. Chaque participant crée son compte (lien « Créer un compte »).
2. Dans **Administration** (`/admin`), cliquez sur **Autoriser le démarrage** pour le module du moment.
3. Les participants répondent aux 10 questions, puis valident. La validation est définitive.
4. Chacun voit son score, son rang et la correction commentée.
5. Cliquez sur **Fermer** après la séance. Les participants gardent l'accès à leur correction.

Un participant qui ferme son navigateur en cours de quiz peut reprendre sa tentative.

## Modifier une question

Les questions sont dans `_generation/questions.py`, une ligne par élément : énoncé, bonne réponse, trois mauvaises réponses, explication. La suite de lettres en tête de chaque module fixe la place de la bonne réponse.

```bash
python3 _generation/generer.py
```

Le script récrit les fichiers `quizzes/moduleNN.json` et contrôle : 10 questions par module, bonnes réponses réparties sur A, B, C et D, jamais deux fois de suite la même lettre, bonne réponse non repérable à sa longueur.

```bash
docker compose restart quiz
```

Le dossier `quizzes/` est monté dans le conteneur : il n'est pas nécessaire de reconstruire l'image.

## Données et sécurité

| Besoin | Commande |
|---|---|
| Sauvegarder la base | `docker compose cp quiz:/data/quiz.db ./sauvegarde-quiz.db` |
| Tout effacer (comptes, résultats) | `docker compose down -v` |

- Les mots de passe sont hachés avec scrypt.
- Les formulaires sont protégés contre la falsification de requêtes (CSRF).
- Les bonnes réponses ne sont jamais envoyées au navigateur avant la validation.

## Origine

Application reprise du quiz « quiz-modules v1.7 » (FastAPI, SQLite). Seuls changent les questions, les titres, le nombre de questions par quiz et la configuration de mise en ligne.
