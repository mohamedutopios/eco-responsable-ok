# HexaLog — un même site, version classique et version écoconçue

Projet de démonstration pour la formation « Numérique responsable ».
HexaLog est une **entreprise fictive** de logistique. Son site existe en deux versions **fonctionnellement équivalentes** :

| Version | URL | Description |
|---|---|---|
| Classique | http://localhost:8081 | Pratiques courantes : bibliothèques complètes, polices web, images JPEG/PNG pleine résolution, vidéo en lecture automatique, API qui renvoie tout, actualisation automatique, pas de compression ni de cache |
| Écoconçue | http://localhost:8082 | Mêmes pages, mêmes données : WebP redimensionnés et lazy loading, polices système, vidéo à la demande, API paginée limitée aux champs affichés, compression gzip, cache HTTP |

Un outil de mesure (`mesure/`) fait visiter les deux versions par un navigateur Chromium automatisé (le « robot »), de la même façon, et leur applique **la même grille de 17 contrôles** (checks C01 à C17). Il produit un rapport comparatif HTML et JSON.

**Comprendre la démarche** (ce qui est contrôlé, comment et à quel moment) : `GUIDE-DEMO.md`, partie A.

---

## 0. Prérequis

Choisir **une** des deux façons de lancer la mesure. Les sites tournent toujours dans Docker.

| Élément | Obligatoire | Vérification |
|---|---|---|
| Docker Engine ou Docker Desktop avec Compose v2 ou plus récent | Oui | `docker compose version` |
| Ports 8081 et 8082 libres | Oui | `lsof -i :8081 -i :8082` (aucune ligne attendue) |
| Accès à Docker Hub et à `mcr.microsoft.com` (téléchargement des images) | Oui pour l'option A | `docker pull nginx:1.27-alpine` |
| Node.js 20 ou plus | Option B uniquement | `node -v` |
| Python 3.10+, Pillow, numpy, ffmpeg | Seulement pour régénérer médias et données | `python3 -c "import PIL, numpy"` et `ffmpeg -version` |

Fonctionne sur macOS (Apple Silicon et Intel), Linux (dont Fedora avec SELinux, grâce aux options `:z` des volumes) et Windows avec Docker Desktop.

## 1. Démarrer les deux sites

Le pas à pas détaillé, avec les résultats attendus et les problèmes courants, se trouve dans `GUIDE-DEMO.md`, partie B (étape 0).

Dans un terminal, depuis le dossier décompressé :

```bash
cd hexalog-ecoconception-v1.3
docker compose up -d classique ecoconcu
docker compose ps
```

- `docker compose up -d classique ecoconcu` démarre deux serveurs nginx en arrière-plan : la version classique sur le port 8081, la version écoconçue sur le port 8082.
- `docker compose ps` doit afficher `classique` et `ecoconcu` à l'état **Up**.

Ouvrir http://localhost:8081 (classique) et http://localhost:8082 (écoconçue).
Pages disponibles dans chaque version : `/` (accueil) et `/suivi.html` (suivi des expéditions).

## 2. Lancer la mesure (les 17 contrôles)

### Option A — tout dans Docker (recommandé)

Installer le robot de mesure, une seule fois. Comptez environ 2 Go à télécharger : Node.js, Chromium et les scripts. **Rien n'est contrôlé à cette étape.**

```bash
docker compose --profile mesure build mesure
```

Faire passer le robot sur les deux sites. **C'est ici que les 17 contrôles ont lieu** :

```bash
docker compose --profile mesure run --rm mesure
```

Pour l'accueil et le suivi de chaque version, le robot enchaîne 4 temps : visite cache vide, pause de 30 s, visite avec cache, visite en 3G simulée. Il applique ensuite les 17 contrôles, puis écrit `rapports/comparatif-<date>.html` et `rapports/mesures-<date>.json` dans le dossier du projet.
Durée : environ 5 minutes (deux pages × deux versions, 30 s d'observation en inactivité, chargement en 3G simulée).
`--profile mesure` est obligatoire : le service de mesure est exclu du démarrage normal.

Mesure rapide sans la 3G et avec 10 s d'inactivité (environ 1 minute) :

```bash
docker compose --profile mesure run --rm mesure --classique http://classique --ecoconcu http://ecoconcu --sans-3g --inactivite 10
```

Dans ces commandes, `http://classique` et `http://ecoconcu` désignent les sites vus depuis Docker : ce sont les mêmes que http://localhost:8081 et http://localhost:8082.

### Option B — Node.js sur le poste

```bash
cd mesure
npm ci
npx playwright install chromium
node mesurer.mjs --sortie ../rapports
cd ..
```

Sous Linux, si Chromium signale des bibliothèques manquantes : `npx playwright install --with-deps chromium`.

### Options de `mesurer.mjs`

| Option | Défaut | Rôle |
|---|---|---|
| `--classique URL` | `http://localhost:8081` | URL de la version classique |
| `--ecoconcu URL` | `http://localhost:8082` | URL de la version écoconçue |
| `--inactivite S` | `30` | Durée d'observation sans interaction (trafic et CPU) |
| `--visites N` | `100000` | Visites mensuelles par page, pour la projection annuelle |
| `--sans-3g` | — | Ne mesure pas le chargement en 3G simulée |
| `--strict` | — | Code de sortie 1 si un check échoue sur la version écoconçue (usage en CI) |
| `--sortie DOSSIER` | `rapports` | Dossier des rapports |
| `--chromium CHEMIN` | — | Exécutable Chromium/Chrome à utiliser (aussi via la variable `CHROMIUM_PATH`) |

## 3. Lire les résultats

- **Console** : tableau des indicateurs et des 17 contrôles pour chaque page.
- **`rapports/comparatif-<date>.html`** : rapport à projeter (synthèse, indicateurs, contrôles, ressources en défaut, projection annuelle, limites).
- **`rapports/mesures-<date>.json`** : toutes les mesures brutes.
- **`rapports/exemple-comparatif.html`** : rapport d'une mesure de référence, pour présenter sans lancer la mesure.

### Les 17 contrôles

Le détail de chaque contrôle (question posée, méthode de vérification, moment de la mesure, seuil, résultats de référence) se trouve dans `GUIDE-DEMO.md`, partie A.5. Le rapport HTML reprend ces informations ligne par ligne.

| Moment de la mesure | Contrôles |
|---|---|
| Visite 1 — cache vide | C01 poids · C02 requêtes · C03 éléments HTML · C04 EcoIndex · C05 compression · C06 cache · C08 formats d'image · C09 images surdimensionnées · C10 lazy loading · C11 vidéo · C12 polices · C13 code inutilisé · C14 données API |
| Pause sans interaction (30 s) | C15 trafic · C16 processeur |
| Visite 2 — avec cache | C07 visite répétée |
| Visite 3 — 3G simulée | C17 temps d'attente |

Les seuils sont pédagogiques et modifiables dans `mesure/checks.mjs` (objet `SEUILS`).

## 4. Arrêter

```bash
docker compose down
```

## 5. Régénérer médias et données (facultatif)

Les médias et les données sont fournis. Pour les régénérer (mêmes résultats, générateurs déterministes) :

```bash
python3 -m pip install pillow numpy
python3 sources/generer_medias.py
python3 sources/generer_donnees.py
```

`generer_donnees.py` réinjecte aussi les 6 actualités dans `site-ecoconcu/public/index.html` (rendu au build, entre les marqueurs `ACTUS:DEBUT` et `ACTUS:FIN`).

## Arborescence

```
hexalog-ecoconception-v1.3/
├── compose.yaml                  # 2 sites nginx + service de mesure (profil « mesure »)
├── README.md
├── GUIDE-DEMO.md                 # préparation (étape 0) et déroulé de démonstration pas à pas
├── site-classique/
│   ├── nginx.conf                # sans compression, sans cache
│   └── public/                   # index.html, suivi.html, vendor/, img/ (JPEG/PNG), video/ (1080p), api/expeditions.json
├── site-ecoconcu/
│   ├── nginx.conf                # gzip, cache immuable des ressources versionnées, ETag
│   └── public/                   # index.html, suivi.html, css/style.v1.css, js/, img/ (WebP), video/ (720p), api/ paginée
├── mesure/
│   ├── mesurer.mjs               # pilote Chromium et collecte les mesures
│   ├── checks.mjs                # les 17 contrôles et leurs seuils
│   ├── ecoindex.mjs              # calcul EcoIndex
│   ├── rapport.mjs               # rapport HTML autonome
│   ├── package.json, package-lock.json, Dockerfile
├── sources/                      # générateurs des médias et des données
└── rapports/                     # rapports générés (+ exemple)
```

## Différences entre les deux versions

| Sujet | Classique | Écoconçue |
|---|---|---|
| CSS / JS | Bootstrap complet, jQuery, lodash, moment (toutes langues), Chart.js sur toutes les pages | 1 feuille CSS de 5 Ko, 1 script de 1 à 3 Ko par page, API natives (`Intl`, `fetch`) |
| Polices | Roboto (6 graisses) + Montserrat (3) + Font Awesome | Polices système, icônes SVG inline |
| Images | JPEG qualité 95 en 1 920 px, avatars PNG de 800 px affichés en 64 px, logo PNG | WebP 480/960 px avec `srcset`, `width`/`height`, `loading="lazy"`, logo en texte |
| Vidéo | 1080p, 3 Mbit/s, lecture automatique en boucle | 720p, chargée uniquement au clic |
| Actualités | 12 articles complets téléchargés en JSON, 6 affichés + bandeau interrogé toutes les 10 s | 6 résumés générés dans le HTML au build, sans vignette |
| Suivi | 2 000 expéditions × tous les champs (≈ 4,5 Mo), 2 000 lignes affichées, rechargement toutes les 10 s | Pages de 20 expéditions × 8 champs affichés, indicateurs pré-calculés, bouton « Actualiser » |
| Hébergement | Ni compression, ni cache, ni ETag | gzip, `Cache-Control: immutable` sur les ressources versionnées, revalidation (304) du HTML et des données |
