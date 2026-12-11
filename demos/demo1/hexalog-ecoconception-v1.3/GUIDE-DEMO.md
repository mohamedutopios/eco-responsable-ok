# Guide de démonstration — classique vs écoconçu

Durée de la démonstration : 60 à 75 minutes, plus la préparation (partie B).

| Partie | Contenu | Pour qui, quand |
|---|---|---|
| **A** | Comprendre la démarche : ce qui est contrôlé, comment et quand | Le formateur, avant tout le reste |
| **B** | Préparer l'environnement (étape 0) | Le formateur, la veille ou avant la session |
| **C** | Démontrer à la main avec le navigateur (étapes 1 à 8) | En séance, devant les stagiaires |
| **D** | Mesure automatique et exercice (étapes 9 et 10) | En séance |

---

# Partie A — Comprendre la démarche

## A.1 Le principe en trois phrases

1. On a **un seul site** (HexaLog, entreprise fictive) **construit de deux façons** : une version classique et une version écoconçue. Les pages, les textes et les données sont identiques ; seule la façon de construire et d'héberger le site change.
2. On fait visiter les deux versions par **le même visiteur automatique** (un navigateur Chrome piloté par un script, appelé ici « le robot »), **exactement de la même manière**.
3. On applique aux deux versions **la même grille de 17 contrôles** (les « checks » C01 à C17). L'écart entre les deux résultats mesure ce que rapporte l'écoconception.

C'est le principe d'un banc d'essai : deux voitures sur le même parcours, avec les mêmes instruments de mesure.

## A.2 Ce qui tourne sur votre poste

```
Votre poste
┌───────────────────────────────────────────────────────────────────────────────┐
│                                                                               │
│  Serveur « classique »  ── sert la version NON écoconçue ──► localhost:8081   │
│  (tourne en permanence)                                                       │
│                                                                               │
│  Serveur « ecoconcu »   ── sert la version écoconçue     ──► localhost:8082   │
│  (tourne en permanence)                                                       │
│                                                                               │
│  Robot « mesure »       ── visite 8081 puis 8082,                             │
│  (ne tourne que pendant    applique les 17 contrôles,                         │
│   une mesure, ≈ 5 min)     écrit le rapport ──► rapports/comparatif-….html    │
│                                                                               │
└───────────────────────────────────────────────────────────────────────────────┘
```

- Les deux **serveurs** sont de simples serveurs web (nginx). Ils ne mesurent rien : ils servent chacun leur version du site, comme un hébergeur.
- Le **robot** est le seul élément qui contrôle. Il n'existe que le temps d'une mesure.

## A.3 Ce que vous faites concrètement

| Quand | Commande | En clair | Est-ce que ça contrôle quelque chose ? |
|---|---|---|---|
| Une fois, au début | `docker compose up -d classique ecoconcu` | Allumer les deux sites | Non |
| Une seule fois (installation) | `docker compose --profile mesure build mesure` | **Installer le robot** : télécharger Chrome et les scripts de contrôle dans une image Docker | **Non**, on prépare l'outil |
| À chaque mesure | `docker compose --profile mesure run --rm mesure` | **Faire passer le robot** sur les deux sites | **Oui, c'est ici que les 17 contrôles ont lieu** |
| Après la mesure | ouvrir `rapports/comparatif-<date>.html` | Lire les résultats | Non, on lit |

`build` = monter le banc d'essai. `run` = faire passer les deux versions sur le banc.

## A.4 Ce que fait le robot pendant une mesure, dans l'ordre

Le robot mesure **4 pages** : l'accueil classique, l'accueil écoconçu, le suivi classique et le suivi écoconçu.
Pour chacune, il enchaîne **4 temps**, toujours dans le même ordre. Le terminal les affiche au fur et à mesure (`1/4`, `2/4`…).

```
  Temps 1                 Temps 2                  Temps 3                 Temps 4
  VISITE 1                PAUSE                    VISITE 2                VISITE 3
  cache vide              30 s sans rien toucher   avec cache              en 3G simulée
  ───────────────────►    ───────────────────►     ───────────────────►    ───────────────────►
  « un nouveau visiteur   « il lit la page »       « il revient »          « un visiteur sur
    arrive »                                                                 réseau mobile lent »
  Contrôles               Contrôles                Contrôle                Contrôle
  C01→C06, C08→C14        C15, C16                 C07                     C17
```

| Temps | Ce que simule le robot | Ce qu'il enregistre | Contrôles |
|---|---|---|---|
| **1. Visite 1 — cache vide** | Un nouveau visiteur ouvre la page | Chaque fichier reçu (nom, type, taille, en-têtes envoyés par le serveur), puis l'analyse de la page affichée : nombre d'éléments HTML, chaque image (taille réelle, taille affichée, position, lazy loading), les vidéos, le code réellement exécuté | C01 à C06, C08 à C14 |
| **2. Pause** | Le visiteur lit sans toucher à rien pendant 30 s | Les octets et requêtes encore échangés, le temps de processeur consommé | C15, C16 |
| **3. Visite 2 — avec cache** | Le même visiteur recharge la page | Les octets retéléchargés | C07 |
| **4. Visite 3 — 3G** | Un nouveau visiteur sur une connexion lente (1,6 Mbit/s, 150 ms) | Le temps jusqu'à ce que la page soit utilisable | C17 |

## A.5 Les 17 contrôles : la question posée, comment c'est vérifié, ce qu'on obtient

Résultats indiqués : mesure de référence livrée dans `rapports/exemple-comparatif.html` (page d'accueil, sauf mention contraire).
La colonne « À la main » renvoie à l'étape de la partie C où l'on montre le même phénomène dans le navigateur.

### Ce que pèse la page (temps 1)

| # | Question posée | Comment le robot le vérifie | Seuil | Classique → Écoconçue | À la main |
|---|---|---|---|---|---|
| C01 | Combien d'octets le visiteur télécharge-t-il pour afficher la page ? | Somme des octets reçus (fichiers et en-têtes, après compression) jusqu'à 3 s après la fin du chargement | ≤ 1 024 Ko | 15 718 Ko → 37 Ko | Étape 3 |
| C02 | Combien de fichiers le navigateur doit-il demander ? | Nombre de requêtes HTTP | ≤ 40 | 42 → 13 | Étape 3 |
| C03 | La page est-elle lourde à construire pour le terminal ? | Nombre d'éléments HTML de la page affichée | ≤ 600 | Suivi : 20 102 → 286 | Étape 5 |
| C04 | Quelle note globale selon EcoIndex ? | Note calculée à partir de C01, C02 et C03 (méthode publique EcoIndex) | A ou B | C → A | Étape 9 |

### Ce que fait le serveur (temps 1 et 3)

| # | Question posée | Comment le robot le vérifie | Seuil | Classique → Écoconçue | À la main |
|---|---|---|---|---|---|
| C05 | Le serveur compresse-t-il les fichiers texte ? | Pour chaque HTML, CSS, JS, JSON, SVG de plus de 1 Ko : en-tête `Content-Encoding` présent | 100 % | 0/21 → 2/2 | Étape 2 |
| C06 | Le navigateur peut-il garder les fichiers pour la prochaine visite ? | Pour chaque CSS, JS, image, police, vidéo : en-tête `Cache-Control` avec une durée (`max-age`) et sans `no-store` | 100 % | 0/39 → 12/12 | Étape 2 |
| C07 | Que retélécharge un visiteur qui revient ? | Octets de la visite 2 comparés à ceux de la visite 1 | ≤ 10 % | 100 % → 0,5 % | Étape 7 |

### Images et vidéo (temps 1)

| # | Question posée | Comment le robot le vérifie | Seuil | Classique → Écoconçue | À la main |
|---|---|---|---|---|---|
| C08 | Les images sont-elles dans un format moderne ? | Type de chaque image reçue : tout JPEG, PNG ou GIF de plus de 10 Ko est signalé | 0 | 11 → 0 | Étape 3 |
| C09 | Les images sont-elles envoyées à la taille d'affichage ? | Largeur du fichier comparée à la largeur à l'écran | ratio ≤ 1,5 | 14 images trop grandes → 0 | Étape 3 |
| C10 | Les images hors du premier écran attendent-elles d'être utiles ? | Images sous le premier écran ou masquées, déjà téléchargées sans `loading="lazy"` | 0 | 15 → 0 | Étape 3 |
| C11 | Une vidéo se télécharge-t-elle sans être demandée ? | Vidéos en lecture automatique et octets de vidéo reçus | 0 | 1 vidéo, 4 466 Ko → 0 | Étape 4 |

### Code, polices et données (temps 1)

| # | Question posée | Comment le robot le vérifie | Seuil | Classique → Écoconçue | À la main |
|---|---|---|---|---|---|
| C12 | Combien de fichiers de polices sont téléchargés ? | Nombre de fichiers de type police | ≤ 2 | 9 → 0 | Étape 3 |
| C13 | Quelle part du code JS et CSS téléchargé sert vraiment ? | Chrome trace le code exécuté et les règles CSS appliquées ; part jamais utilisée | ≤ 50 % | 65 % de 1 138 Ko → 40 % de 5 Ko | — |
| C14 | Combien de données l'application va-t-elle chercher ? | Octets reçus par les appels de données du JavaScript (`fetch`, XHR) | ≤ 50 Ko | Suivi : 4 567 Ko → 1,5 Ko | Étape 5 |

### Quand personne ne touche à la page (temps 2)

| # | Question posée | Comment le robot le vérifie | Seuil | Classique → Écoconçue | À la main |
|---|---|---|---|---|---|
| C15 | La page télécharge-t-elle encore quand personne ne s'en sert ? | Octets et requêtes reçus pendant la pause | ≤ 1 Ko | Suivi : 13 701 Ko → 0 | Étape 6 |
| C16 | La page fait-elle travailler le processeur pendant ce temps ? | Temps de calcul consommé pendant la pause, ramené à 30 s | ≤ 1 s | Suivi : 29 s → 0,01 s | Étape 6 |

### Réseau lent (temps 4)

| # | Question posée | Comment le robot le vérifie | Seuil | Classique → Écoconçue | À la main |
|---|---|---|---|---|---|
| C17 | Combien de temps attend un visiteur en 3G ? | Chronomètre jusqu'à la fin du chargement (accueil) ou jusqu'à la 1re ligne du tableau (suivi) | ≤ 5 s | 71 s → 0,4 s (varie d'une mesure à l'autre) | Étape 8 |

## A.6 Comment lire le résultat

- Pour chaque page et chaque version, chaque contrôle donne **OK** (seuil respecté) ou **KO** (seuil dépassé), avec la valeur mesurée.
- **Gain** = (classique − écoconçue) / classique. Exemple : 15 718 Ko → 37 Ko = −99,8 %.
- Résultat de référence : la version écoconçue valide **17/17** contrôles sur les deux pages ; la version classique **1/17** sur l'accueil et **3/17** sur le suivi.
- **Mesuré** : octets, requêtes, éléments HTML, temps processeur, temps de chargement.
- **Estimé** : gaz à effet de serre et eau. Ces chiffres viennent du modèle EcoIndex : c'est un ordre de grandeur pour comparer deux versions, pas un bilan carbone.

## A.7 Deux façons de montrer la même chose

| | À la main (partie C) | Automatique (partie D) |
|---|---|---|
| Outil | Le navigateur du formateur (onglet Network) et quelques commandes `curl` | Le robot de mesure |
| Intérêt | Les stagiaires **voient** chaque phénomène se produire | **Chiffrer** les 17 contrôles de façon reproductible et identique pour les deux versions |
| Limite | Lent, un phénomène à la fois, chiffres approximatifs | Résultat sous forme de tableau, moins parlant sans la démonstration manuelle |

Déroulé conseillé : montrer d'abord à la main (étapes 1 à 8), puis faire tourner le robot et projeter le rapport (étape 9) pour tout chiffrer d'un coup.

---

# Partie B — Préparer l'environnement


## Étape 0 — Préparer l'environnement (la veille ou 30 minutes avant la session)

Objectif : avant l'arrivée des stagiaires, avoir **les deux sites en ligne sur votre poste** et **un rapport de mesure tout juste généré**, prêt à projeter à l'étape 9.

L'étape se fait une fois, dans cet ordre : 0.1 → 0.7. Chaque commande est suivie de ce qu'elle fait, du résultat attendu et de la marche à suivre en cas de problème.

### 0.1 Vérifier que Docker est installé et démarré

- **macOS / Windows** : lancer l'application **Docker Desktop** et attendre que l'icône de la baleine (barre de menus sur macOS, zone de notification sur Windows) indique *Docker Desktop is running*.
- **Linux** : le service Docker doit être actif (`sudo systemctl start docker` si besoin).

Ouvrir un terminal (macOS : application **Terminal** ; Windows : **PowerShell** ; Linux : votre terminal habituel) et taper :

```bash
docker compose version
```

- **Ce que fait la commande** : affiche la version de Docker Compose, l'outil qui démarre plusieurs conteneurs décrits dans un même fichier (`compose.yaml`).
- **Résultat attendu** : une ligne du type `Docker Compose version v2.29.7` (version 2 ou plus récente).
- **Si ça ne marche pas** : `command not found` → Docker n'est pas installé. `Cannot connect to the Docker daemon` → Docker Desktop (ou le service Docker) n'est pas démarré.

### 0.2 Se placer dans le dossier du projet

1. Décompresser l'archive `hexalog-ecoconception-v1.3.zip`. On obtient un dossier `hexalog-ecoconception-v1.3`.
2. Dans le terminal, se placer dans ce dossier. Exemple si l'archive a été décompressée dans *Téléchargements* :

```bash
cd ~/Downloads/hexalog-ecoconception-v1.3
```

(Sous Windows PowerShell : `cd $HOME\Downloads\hexalog-ecoconception-v1.3`.)

- **Vérification** : `ls` (ou `dir` sous Windows) doit afficher `compose.yaml`, `README.md`, `GUIDE-DEMO.md`, `site-classique`, `site-ecoconcu`, `mesure`, `rapports`, `sources`.
- **Toutes les commandes suivantes se lancent depuis ce dossier.**

### 0.3 Démarrer les deux sites

```bash
docker compose up -d classique ecoconcu
```

- **Ce que fait la commande** : démarre deux serveurs web nginx, un par version du site, décrits dans `compose.yaml` :
  - `classique` sert le dossier `site-classique/public` sur le port **8081** ;
  - `ecoconcu` sert le dossier `site-ecoconcu/public` sur le port **8082**.
  L'option `-d` les lance en arrière-plan : le terminal est rendu tout de suite.
- **Résultat attendu** : la première fois, Docker télécharge l'image `nginx:1.27-alpine` (quelques secondes), puis affiche des lignes indiquant que le réseau et les deux conteneurs sont créés et démarrés (`Started`).
- **Si ça ne marche pas** :
  - `port is already allocated` → un autre programme utilise le port 8081 ou 8082. L'identifier (macOS/Linux : `lsof -i :8081` ; Windows : `netstat -ano | findstr 8081`), l'arrêter, puis relancer la commande.
  - Erreur de téléchargement (`pull`, `timeout`, `denied`) → le poste n'accède pas à Docker Hub (réseau, proxy d'entreprise).

### 0.4 Vérifier que les deux sites répondent

```bash
docker compose ps
```

- **Ce que fait la commande** : liste les conteneurs du projet et leur état.
- **Résultat attendu** : deux lignes, `classique` et `ecoconcu`, avec un état **Up** (ou *running*) et les ports `0.0.0.0:8081->80/tcp` et `0.0.0.0:8082->80/tcp`. Le service `mesure` n'apparaît pas : il ne tourne que pendant une mesure.

Ouvrir ensuite dans le navigateur :

- http://localhost:8081 → version **classique** (bandeau orange, vidéo animée en fond) ;
- http://localhost:8082 → version **écoconçue** (pas de bandeau, bouton « Voir la vidéo »).

Si une page ne s'affiche pas : `docker compose logs classique` (ou `ecoconcu`) affiche les messages d'erreur du serveur.

### 0.5 Installer le robot de mesure (une seule fois — rien n'est contrôlé à ce moment)

```bash
docker compose --profile mesure build mesure
```

- **Ce que fait la commande** : fabrique l'image Docker de l'outil de mesure à partir de `mesure/Dockerfile`. Cette image contient Node.js, le navigateur Chromium (piloté sans interface graphique) et les scripts de mesure du dossier `mesure/`.
  `--profile mesure` est nécessaire, car ce service est volontairement exclu du démarrage normal (il ne doit pas tourner en permanence).
- **Résultat attendu** : la première fois, téléchargement de l'image Playwright de Microsoft (environ 2 Go, plusieurs minutes selon la connexion), puis installation des dépendances. La commande se termine sans message `ERROR`.
- **Si ça ne marche pas** : erreur sur `mcr.microsoft.com` → le poste n'accède pas au registre de Microsoft. Utiliser alors l'option B du README (mesure avec Node.js installé sur le poste).

À refaire seulement si les fichiers du dossier `mesure/` sont modifiés.

### 0.6 Faire passer le robot sur les deux sites (c'est ici que les 17 contrôles ont lieu)

```bash
docker compose --profile mesure run --rm mesure
```

- **Ce que fait la commande** : démarre un conteneur temporaire de l'outil de mesure. Il visite automatiquement l'accueil et la page de suivi de chaque version avec Chromium, exécute les 17 contrôles, écrit les rapports, puis s'arrête. `--rm` supprime le conteneur à la fin.
  Chaque page passe par les 4 temps décrits en A.4 : visite 1 (cache vide), pause de 30 s, visite 2 (avec cache), visite 3 (3G).
- **Durée** : environ 5 minutes, dont plus de 2 minutes pour les chargements 3G de la version classique. Le temps `4/4` de la version classique peut durer plus d'une minute sans nouvel affichage : c'est normal.
- **Résultat attendu** : le terminal affiche la progression, page par page et temps par temps (voir A.4) :

```
→ Mesure Classique  · Accueil (http://classique/)…
    1/4 Visite 1 — cache vide : enregistrement des fichiers reçus et analyse de la page
    2/4 Pause de 30 s sans interaction : trafic et processeur
    3/4 Visite 2 — avec cache : ce qui est retéléchargé
    4/4 Visite 3 — 3G simulée : chronométrage (peut durer plus d'une minute)
→ Mesure Écoconçue  · Accueil (http://ecoconcu/)…
    1/4 …
→ Mesure Classique  · Suivi des expéditions (http://classique/suivi.html)…
    1/4 …
→ Mesure Écoconçue  · Suivi des expéditions (http://ecoconcu/suivi.html)…
    1/4 …
```

  Viennent ensuite, pour chaque page, un tableau d'indicateurs et un tableau des 17 contrôles (OK / KO), puis :

```
Rapport JSON : rapports/mesures-<date>.json
Rapport HTML : rapports/comparatif-<date>.html

Version écoconçue : tous les contrôles mesurés sont validés.
```

  Les adresses `http://classique` et `http://ecoconcu` sont les noms des sites vus depuis l'intérieur de Docker. Elles correspondent à http://localhost:8081 et http://localhost:8082 sur votre poste.
  Les rapports sont écrits dans le dossier `rapports/` du projet, sur votre poste.
- **Si ça ne marche pas** :
  - `net::ERR_CONNECTION_REFUSED` ou `ERR_NAME_NOT_RESOLVED` → un site ne répond pas. La commande démarre normalement les deux sites s'ils sont arrêtés ; vérifier leur état avec `docker compose ps` (0.4) et leurs messages avec `docker compose logs classique` ou `docker compose logs ecoconcu`.
  - Sous Linux, `EACCES: permission denied` sur `rapports` → votre identifiant utilisateur n'est pas 1000. Lancer `export UID; export GID=$(id -g)`, puis relancer la commande.

### 0.7 Ouvrir le rapport et le garder prêt pour l'étape 9

Ouvrir le rapport le plus récent :

macOS :

```bash
open "$(ls -t rapports/comparatif-*.html | head -1)"
```

Linux :

```bash
xdg-open "$(ls -t rapports/comparatif-*.html | head -1)"
```

Windows (PowerShell) :

```powershell
Invoke-Item (Get-ChildItem rapports\comparatif-*.html | Sort-Object LastWriteTime | Select-Object -Last 1)
```

On peut aussi double-cliquer sur le fichier `comparatif-<date>.html` dans le dossier `rapports`.

Laisser cet onglet ouvert : il sera projeté à l'étape 9.

**Plan B** : si Docker ne fonctionne pas le jour J, ouvrir `rapports/exemple-comparatif.html`, livré avec le projet. C'est le rapport d'une mesure complète réalisée lors de la mise au point du projet.

### Récapitulatif de l'étape 0

| # | Commande | Rôle | Durée |
|---|---|---|---|
| 0.1 | `docker compose version` | Vérifier que Docker fonctionne | immédiat |
| 0.2 | `cd …/hexalog-ecoconception-v1.3` | Se placer dans le projet | immédiat |
| 0.3 | `docker compose up -d classique ecoconcu` | Démarrer les deux sites | < 1 min |
| 0.4 | `docker compose ps` puis navigateur | Vérifier les sites | immédiat |
| 0.5 | `docker compose --profile mesure build mesure` | Préparer l'outil de mesure (une fois) | 2 à 10 min |
| 0.6 | `docker compose --profile mesure run --rm mesure` | Mesurer et produire le rapport | ≈ 5 min |
| 0.7 | `open …` / `xdg-open …` / double-clic | Ouvrir le rapport | immédiat |

Arrêter les sites après la session : `docker compose down`.

---

# Partie C — Démontrer à la main avec le navigateur

Chaque étape montre, dans le navigateur ou le terminal, un phénomène que le robot contrôle automatiquement (voir A.5). Pour chaque étape : **ce qu'on montre**, la **manipulation pas à pas**, le **résultat attendu**, **pourquoi**, les **contrôles correspondants** et les **limites**.

## Étape 0 bis — Prise en main des outils de développement du navigateur

Les étapes 3, 4, 6, 7 et 8 utilisent l'onglet **Network** des outils de développement. Navigateur : **Google Chrome** ou **Microsoft Edge** (mêmes outils). Firefox possède un équivalent, mais les libellés diffèrent.

### Ouvrir les outils de développement

| Système | Raccourci | Par le menu |
|---|---|---|
| Windows / Linux | `F12` ou `Ctrl` + `Maj` + `I` | Menu `⋮` (en haut à droite) → **Plus d'outils** → **Outils de développement** |
| macOS | `Cmd` + `Option` + `I` | Menu `⋮` → **Plus d'outils** → **Outils de développement** |

Un panneau s'ouvre sur le côté ou en bas de la page.

### Afficher l'onglet Network

En haut du panneau : **Elements, Console, Sources, Network, Performance…**
Cliquer sur **Network** (libellé **Réseau** si les outils sont en français). S'il n'est pas visible, cliquer sur `»` pour afficher les onglets masqués.

### Les zones de l'onglet Network utilisées dans ce guide

```
┌───────────────────────────────────────────────────────────────────────────────┐
│ ● ⊘ │ 🔍 │ ☐ Preserve log  ☑ Disable cache │ No throttling ▾ │               │ ← ① barre d'outils
├───────────────────────────────────────────────────────────────────────────────┤
│ Filter…   All  Fetch/XHR  Doc  CSS  JS  Font  Img  Media  Manifest  WS  Other │ ← ② filtres par type
├───────────────────────────────────────────────────────────────────────────────┤
│ Name                      Status   Type     Size      Time                   │ ← ③ liste des requêtes
│ presentation-1080p.mp4    206      media    4.5 MB    1.2 s                  │
│ …                                                                             │
├───────────────────────────────────────────────────────────────────────────────┤
│ 42 requests │ 15.7 MB transferred │ 16.1 MB resources │ Load: 1.4 s           │ ← ④ barre de synthèse
└───────────────────────────────────────────────────────────────────────────────┘
```

1. **Barre d'outils**
   - Case **Disable cache** (*Désactiver le cache*) : cochée, le navigateur ignore son cache, comme un premier visiteur.
   - Liste **No throttling** (*Pas de limitation*) : permet de simuler un réseau lent.
   - Bouton **⊘** : vide la liste des requêtes.
2. **Filtres par type** : n'afficher que les vidéos (**Media**), les images (**Img**), les polices (**Font**), les appels de données (**Fetch/XHR**)…
3. **Liste des requêtes** : un fichier par ligne. La colonne **Size** indique ce qui a réellement transité sur le réseau. *(disk cache)* ou *(memory cache)* signifie que rien n'a été téléchargé.
4. **Barre de synthèse**, en bas : nombre de requêtes et volume **transferred**. Avec un filtre actif, elle compte seulement les lignes affichées (`3 / 42 requests`).

### Deux règles à respecter pendant toute la démonstration

- **Ouvrir les outils de développement AVANT de charger la page** : le navigateur n'enregistre les requêtes que lorsque le panneau est ouvert. Si la liste est vide, recharger la page (`F5`, ou `Cmd` + `R` sur macOS) avec le panneau ouvert.
- **Un onglet par version** : un onglet pour http://localhost:8081, un autre pour http://localhost:8082, chacun avec ses propres outils de développement. Ainsi, on passe de l'un à l'autre sans tout refaire.

---

## Étape 1 — Deux sites, un même service (5 min)

**Ce qu'on montre** : les deux versions côte à côte. Même accueil, mêmes services, mêmes sites, mêmes témoignages, même tableau de suivi des 2 000 expéditions.

**Manipulation pas à pas**
1. Ouvrir deux fenêtres côte à côte : http://localhost:8081 à gauche, http://localhost:8082 à droite.
2. Dans chaque fenêtre, faire défiler l'accueil jusqu'en bas.
3. Cliquer sur **Suivi des expéditions** dans chaque menu.
4. Dans la version écoconçue, cliquer sur **Suivant →** sous les indicateurs : la page 2 du tableau s'affiche.
5. Revenir à l'accueil de la version écoconçue et cliquer sur **Voir la vidéo (12 s)**.

**Résultat attendu** : mêmes textes, mêmes données, mêmes fonctions. Le rendu visuel diffère légèrement (polices, icônes).

**Pourquoi** : l'écoconception ne consiste pas à supprimer le service. On compare deux réponses au **même besoin utilisateur**.

**Contrôles correspondants** : aucun. On vérifie l'équivalence fonctionnelle des deux versions, condition d'une comparaison honnête.

**Limites** : certains choix de sobriété changent l'expérience et doivent être validés avec le métier : vidéo à la demande, actualités sans vignette, suppression du bandeau d'informations, tableau paginé, actualisation manuelle.

---

## Étape 2 — L'hébergement : compression et cache (10 min)

**Ce qu'on montre** : les en-têtes HTTP renvoyés par chaque serveur, dans un terminal.

**Manipulation pas à pas**
1. Ouvrir un terminal dans le dossier du projet.
2. Afficher les en-têtes d'une feuille de styles de chaque version :

```bash
curl -sI -H "Accept-Encoding: gzip" http://localhost:8081/vendor/bootstrap/bootstrap.min.css | grep -iE "HTTP|content-encoding|cache-control|etag"
curl -sI -H "Accept-Encoding: gzip" http://localhost:8082/css/style.v1.css | grep -iE "HTTP|content-encoding|cache-control|etag"
```

3. Montrer la revalidation conditionnelle : on renvoie au serveur l'identifiant de version (ETag) du fichier déjà reçu.

```bash
ETAG=$(curl -sI http://localhost:8082/api/expeditions/page-1.json | awk 'tolower($1)=="etag:"{print $2}' | tr -d '\r')
echo "$ETAG"
curl -sI -H "If-None-Match: $ETAG" http://localhost:8082/api/expeditions/page-1.json | head -1
```

4. Ouvrir côte à côte `site-classique/nginx.conf` et `site-ecoconcu/nginx.conf`.

**Résultat attendu**
- Classique : `Cache-Control: no-store, no-cache, must-revalidate`, aucun `Content-Encoding`, aucun `ETag`.
- Écoconçue : `Content-Encoding: gzip`, `Cache-Control: public, max-age=31536000, immutable`, un `ETag`.
- Revalidation : `HTTP/1.1 304 Not Modified` (le serveur confirme que le fichier n'a pas changé, sans le renvoyer).

**Pourquoi** : ce sont les gains les moins coûteux à obtenir (quelques lignes de configuration) et ils profitent à toutes les pages.

**Contrôles correspondants** (voir A.5) : C05 (compression), C06 (cache), C07 (visite répétée).

**Limites** : un cache d'un an n'est sûr que si chaque modification de fichier change son nom (`style.v1.css` → `style.v2.css`). La compression consomme un peu de CPU serveur, négligeable face au transfert évité.

---

## Étape 3 — Le poids de la page et les images (10 min)

**Ce qu'on montre** : le volume total téléchargé par chaque accueil, puis le détail des images et des polices.

**Manipulation pas à pas** (à faire dans l'onglet classique, puis dans l'onglet écoconçu)
1. Ouvrir les outils de développement (étape 0 bis) et cliquer sur l'onglet **Network**.
2. Cocher **Disable cache**.
3. Vérifier que le filtre **All** est sélectionné.
4. Recharger la page (`F5`, ou `Cmd` + `R` sur macOS).
5. Attendre quelques secondes, puis lire la **barre de synthèse** en bas : nombre de *requests* et volume *transferred*.
6. Cliquer sur le filtre **Img**, puis sur la colonne **Size** pour trier les images de la plus lourde à la plus légère.
7. Cliquer sur le filtre **Font** : compter les fichiers de polices.
8. Inspecter un avatar de témoignage de la version classique : clic droit sur la photo ronde → **Inspecter**. Dans le code qui s'affiche, survoler la balise `<img>` : l'infobulle indique la taille d'affichage et la taille réelle du fichier.
9. Faire de même sur une image de la galerie « Nos sites » de la version écoconçue et lire ses attributs `srcset`, `sizes`, `width`, `height` et `loading="lazy"`.

**Résultat attendu**

| | Classique | Écoconçue |
|---|---|---|
| Barre de synthèse (filtre All) | ≈ 40 requêtes, ≈ 15,7 MB transferred | ≈ 13 requêtes, ≈ 37 kB transferred |
| Filtre Img | JPEG de ≈ 900 kB à 1,35 MB, PNG de ≈ 980 kB | WebP de quelques kB |
| Filtre Font | 9 fichiers | aucun |
| Avatar inspecté | fichier 800 × 800 px affiché en 64 × 64 px | fichier 64 px (128 px sur écran haute densité) |

**Pourquoi** : images et médias représentent souvent l'essentiel du poids d'une page. Les envoyer à la bonne taille, au bon format et seulement quand ils deviennent visibles est le levier le plus visible.

**Contrôles correspondants** (voir A.5) : C01 (poids), C02 (requêtes), C08 (formats), C09 (surdimensionnement), C10 (lazy loading), C12 (polices).

**Limites** : la qualité WebP choisie (60) est un compromis visuel à valider avec la communication. Si l'on fait défiler la version écoconçue, la galerie se télécharge aussi (quelques dizaines de kB) : c'est normal, le lazy loading retarde le chargement, il ne le supprime pas.

---

## Étape 4 — La vidéo en lecture automatique (5 min)

**Ce qu'on montre** : la version classique télécharge une vidéo de 4,5 Mo dès l'arrivée sur la page, même si le visiteur ne la regarde pas. La version écoconçue ne télécharge rien tant qu'on ne le demande pas.

**Manipulation pas à pas**

*Onglet classique (http://localhost:8081)*
1. Ouvrir les outils de développement et cliquer sur l'onglet **Network**.
2. Cocher **Disable cache**.
3. Cliquer sur **⊘** pour vider la liste.
4. Cliquer sur le filtre **Media** : seules les vidéos et les sons seront listés.
5. Recharger la page (`F5`, ou `Cmd` + `R` sur macOS) **sans rien toucher ensuite**.
6. Lire la ligne `presentation-1080p.mp4` et sa colonne **Size**. Elle peut apparaître sur plusieurs lignes avec le statut **206** (le navigateur télécharge la vidéo par morceaux) : additionner leurs tailles, ou lire le total dans la barre de synthèse.

*Onglet écoconçu (http://localhost:8082)*

7. Refaire les étapes 1 à 5.
8. Constater que la liste est **vide**.
9. Cliquer sur le bouton **Voir la vidéo (12 s)** de la page.
10. La ligne `presentation-720p.mp4` apparaît alors dans la liste, seulement à ce moment-là.

**Résultat attendu**

| | Classique | Écoconçue |
|---|---|---|
| Au chargement, sans interaction | `presentation-1080p.mp4`, ≈ 4,5 MB, lecture automatique en boucle | aucune ligne |
| Après clic sur « Voir la vidéo » | — | `presentation-720p.mp4`, quelques dizaines de kB |

**Pourquoi** : une vidéo d'ambiance en lecture automatique est **téléchargée par tous les visiteurs**, y compris ceux qui ne la regardent pas, ceux qui quittent la page aussitôt et ceux qui sont sur mobile avec un forfait limité. Ici, la vidéo représente à elle seule près d'un tiers du poids de l'accueil classique.

**Contrôles correspondants** (voir A.5) : C11 (pas de vidéo en lecture automatique ni préchargée).

**Limites** : la vidéo écoconçue est très légère parce que l'image animée de la démonstration est simple. Une vraie vidéo filmée en 720p pèserait plutôt quelques Mo. Le principe reste valable : pas de lecture automatique, et une définition adaptée à l'affichage.

---

## Étape 5 — Les données : n'envoyer que ce qui est affiché (10 min)

**Ce qu'on montre** : la page de suivi classique reçoit toutes les expéditions avec tous leurs champs, la version écoconçue seulement ce que le tableau affiche.

**Manipulation pas à pas**
1. Dans un terminal, comparer la taille des deux réponses :

```bash
curl -s -o /dev/null -H "Accept-Encoding: gzip" -w "%{size_download} octets\n" http://localhost:8081/api/expeditions.json
curl -s -o /dev/null -H "Accept-Encoding: gzip" -w "%{size_download} octets\n" http://localhost:8082/api/expeditions/page-1.json
```

2. Ouvrir http://localhost:8081/api/expeditions.json dans le navigateur. Chrome propose une case **Impression élégante** (*Pretty-print*) en haut : la cocher, puis lire un élément (SIRET, contacts, historique, tarifs, notes internes…).
3. Ouvrir http://localhost:8082/api/expeditions/page-1.json : 20 éléments de 8 champs.
4. Ouvrir `suivi.html` dans les deux onglets. Dans les outils de développement, onglet **Network**, filtre **Fetch/XHR**, recharger : comparer la colonne **Size**.
5. Faire défiler les deux tableaux jusqu'en bas : 2 000 lignes d'un côté, 20 de l'autre.

**Résultat attendu** : ≈ 4,7 millions d'octets contre ≈ 850 octets. Le tableau classique crée plus de 20 000 éléments HTML, le tableau écoconçu moins de 300.

**Pourquoi** : transférer et traiter des données inutiles coûte sur le réseau, sur le serveur et sur le terminal.

**Contrôles correspondants** (voir A.5) : C03 (DOM), C14 (données API).

**Limites** : la pagination suppose une API capable de paginer et de filtrer côté serveur ; ici, elle est simulée par des fichiers statiques. Point sécurité et RGPD : la version classique expose des données (contacts, tarifs) qui ne devraient pas quitter le serveur. Sobriété et minimisation des données vont dans le même sens.

---

## Étape 6 — Quand l'utilisateur ne fait rien (5 min)

**Ce qu'on montre** : la page de suivi classique continue de télécharger des données et de faire travailler le processeur alors que personne ne l'utilise.

**Manipulation pas à pas**
1. Dans chaque onglet, ouvrir `suivi.html`, puis les outils de développement → onglet **Network** → filtre **All**.
2. Cliquer sur **⊘** pour vider la liste.
3. Ne plus toucher la page pendant 30 secondes.
4. Lire la liste et la barre de synthèse.
5. Ouvrir le gestionnaire de tâches du navigateur :
   - Windows et Linux : `Maj` + `Échap` ;
   - macOS : menu `⋮` → **Plus d'outils** → **Gestionnaire de tâches**.
6. Comparer la colonne **Processeur** (*CPU*) des deux onglets.

**Résultat attendu**
- Classique : une nouvelle ligne `expeditions.json?t=…` d'environ 4,5 MB toutes les 10 secondes, et un processeur sollicité en permanence.
- Écoconçue : aucune ligne, et un processeur proche de 0.

**Pourquoi** : ce trafic « de fond » est invisible pour l'utilisateur mais se multiplie par le nombre d'onglets ouverts et la durée de consultation. Un processeur sollicité en continu vide la batterie et use le terminal.

**Contrôles correspondants** (voir A.5) : C15 (trafic en inactivité), C16 (CPU en inactivité).

**Limites** : certains métiers ont un vrai besoin de temps réel. Dans ce cas, utiliser des notifications côté serveur (Server-Sent Events, WebSocket) qui n'envoient que les changements, et suspendre l'actualisation quand l'onglet n'est pas visible (`document.visibilityState`).

---

## Étape 7 — La visite répétée (5 min)

**Ce qu'on montre** : ce que télécharge un visiteur qui revient sur une page déjà consultée.

**Manipulation pas à pas** (dans chaque onglet, sur l'accueil)
1. Outils de développement → onglet **Network** → filtre **All**.
2. **Décocher** **Disable cache** : on se met dans la peau d'un visiteur habitué.
3. Recharger une première fois (pour remplir le cache), cliquer sur **⊘**, puis recharger une seconde fois.
4. Lire la barre de synthèse et la colonne **Size** : les mentions *(memory cache)* ou *(disk cache)* indiquent des fichiers non retéléchargés ; un statut **304** indique une revalidation sans contenu.

**Résultat attendu** : la version classique retélécharge tout (≈ 15,7 MB) ; la version écoconçue transfère moins de 1 kB.

**Pourquoi** : les utilisateurs réguliers (clients, collaborateurs) représentent l'essentiel des visites d'un portail métier.

**Contrôles correspondants** (voir A.5) : C07.

**Limites** : le cache dépend du navigateur de chaque utilisateur (navigation privée, cache vidé). Il ne profite pas aux nouveaux visiteurs.

**Après l'étape** : recocher **Disable cache** pour l'étape suivante.

---

## Étape 8 — L'expérience sur réseau lent (5 min)

**Ce qu'on montre** : le temps d'affichage de chaque accueil sur une connexion 3G.

**Manipulation pas à pas** (dans chaque onglet, sur l'accueil)
1. Outils de développement → onglet **Network** → **Disable cache** coché.
2. Cliquer sur la liste **No throttling** (*Pas de limitation*) dans la barre d'outils et choisir **3G**. Une icône d'avertissement apparaît sur l'onglet Network pour rappeler que la limitation est active.
3. Recharger la page et chronométrer jusqu'à l'affichage complet. Lire aussi **Load** dans la barre de synthèse.
4. **Remettre** la liste sur **No throttling** à la fin de l'étape, sinon la suite de la démonstration sera ralentie.

Variante plus fidèle à la mesure automatisée : dans la liste, choisir **Add…** (*Ajouter*), créer un profil « 3G formation » à 1600 kbit/s en téléchargement, 750 kbit/s en envoi et 150 ms de latence, puis le sélectionner.

**Résultat attendu** : plus d'une minute pour la version classique, moins d'une seconde pour la version écoconçue.

**Pourquoi** : l'écoconception améliore aussi l'accès au service (zones mal couvertes, forfaits limités, terminaux anciens). C'est un argument fort pour un dirigeant ou un service client.

**Contrôles correspondants** (voir A.5) : C17.

**Limites** : seuls le débit et la latence sont simulés ; un vrai réseau mobile ajoute des pertes de paquets et des variations.

---

# Partie D — Mesure automatique et exercice

## Étape 9 — Faire passer le robot et projeter le rapport (10 min)

**Ce qu'on montre** : le robot applique les 17 contrôles aux deux versions (déroulé en A.4), puis on projette le rapport comparatif.

**Manipulation pas à pas**
1. Dans un terminal, à la racine du projet, lancer la mesure rapide (environ 1 minute, sans la 3G) :

```bash
docker compose --profile mesure run --rm mesure --classique http://classique --ecoconcu http://ecoconcu --sans-3g --inactivite 10
```

2. Commenter les tableaux affichés dans le terminal (indicateurs, puis contrôles OK/KO).
3. Ouvrir le rapport complet préparé à l'étape 0 (`rapports/comparatif-<date>.html`) : cartes de synthèse, barre de poids, indicateurs, 17 contrôles, ressources en défaut (sections dépliables), projection annuelle, encadré des limites.

**Résultat attendu** : la version écoconçue valide les 17 contrôles sur les deux pages ; la version classique en valide 1 sur l'accueil et 3 sur le suivi.

**Pourquoi** : objectiver les gains avec une méthode reproductible, rejouable à chaque livraison (option `--strict` pour une intégration continue).

**Contrôles correspondants** (voir A.5) : les 17 contrôles sur les deux pages et les deux versions.

**Limites à dire explicitement**
- Octets, requêtes, DOM, CPU et temps sont **mesurés** ; GES et eau sont des **estimations** du modèle EcoIndex.
- Le poids baisse de plus de 99 %, mais les GES EcoIndex d'environ 25 à 45 % seulement : EcoIndex pondère fortement le DOM et les requêtes et ne voit pas le trafic en inactivité. Ne jamais présenter un chiffre EcoIndex comme un bilan carbone.
- La projection annuelle suppose que chaque visite est une première visite.
- Mesure en laboratoire (Chromium sans interface, réseau local) : à compléter par des mesures sur terminaux réels.
- La version classique est volontairement défavorable (aucun cache, aucune compression) : un site réel se situe souvent entre les deux.

---

## Étape 10 — Exercice : corriger la version classique pas à pas (15 min)

**Ce qu'on montre** : l'effet d'une seule correction (la configuration du serveur) sur les contrôles.

**Manipulation pas à pas**
1. Sauvegarder la configuration d'origine :

```bash
cp site-classique/nginx.conf site-classique/nginx.conf.orig
```

2. Ouvrir `site-classique/nginx.conf` et remplacer les 5 lignes situées entre `charset utf-8;` et `location / {` par :

```nginx
    gzip on;
    gzip_vary on;
    gzip_types text/css application/javascript application/json image/svg+xml text/plain;
    etag on;
    add_header Cache-Control "no-cache" always;
```

3. Recréer le conteneur (un simple `restart` peut conserver l'ancien fichier si l'éditeur a remplacé le fichier sur le disque), puis relancer la mesure rapide :

```bash
docker compose up -d --force-recreate classique
docker compose --profile mesure run --rm mesure --classique http://classique --ecoconcu http://ecoconcu --sans-3g --inactivite 10
```

4. Remettre la configuration d'origine pour la session suivante :

```bash
mv site-classique/nginx.conf.orig site-classique/nginx.conf
docker compose up -d --force-recreate classique
```

**Résultat attendu** (observé lors de la mise au point)
- C05 (compression) passe au vert sur les deux pages.
- Le poids du suivi passe d'environ 6,1 Mo à 1,4 Mo : le JSON se compresse très bien.
- C07 (visite répétée) passe au vert sur l'accueil grâce aux réponses 304, mais reste rouge sur le suivi : le paramètre anti-cache `?t=` du script empêche toute réutilisation.
- C06 reste rouge : `no-cache` impose une revalidation à chaque visite, ce n'est pas un cache.
- C01, C08, C09 et C11 restent rouges sur l'accueil : les gros postes sont les images et la vidéo, que la configuration du serveur ne corrige pas.

**Pourquoi** : montrer que l'écoconception est une somme de leviers, à prioriser selon le poids de chacun (matrice impact / effort).

**Contrôles correspondants** (voir A.5) : C05, C06, C07 avant et après la correction.

**Limites** : pour atteindre le niveau de la version écoconçue sur le cache, il faut versionner les noms de fichiers, puis appliquer un cache long aux ressources statiques.

---

## Pour aller plus loin

- Mesurer avec l'extension **GreenIT-Analysis** (Chrome, Firefox) sur les deux URL et comparer avec l'EcoIndex calculé ici.
- Passer la version écoconçue au crible du **RGESN** (78 critères) : ce projet couvre surtout les familles Contenus, Frontend, Backend et Hébergement, pas la Stratégie ni les Spécifications.
- Intégrer `node mesurer.mjs --strict --sans-3g` dans un pipeline d'intégration continue pour bloquer une régression.
