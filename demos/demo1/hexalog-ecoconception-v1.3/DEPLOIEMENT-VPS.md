# Déployer les deux versions du site HexaLog sur un serveur (VPS)

But : mettre en ligne la version classique et la version écoconçue du même site, chacune dans son conteneur, pour les mesurer avec un outil public (ecoindex.fr) et montrer l'écart.

Ce document complète `README.md` (usage sur un poste) et `GUIDE-DEMO.md` (déroulé de la démonstration).

## 1. Ce qui est déployé

| Conteneur | Contenu | Image construite |
|---|---|---|
| `classique` | Site non écoconçu : aucune compression, aucun cache, images lourdes, vidéo en lecture automatique, 2 000 lignes rechargées toutes les 10 s | `hexalog-site-classique:1.3` (72 Mo) |
| `ecoconcu` | Même site, mêmes pages, mêmes données, écoconçu | `hexalog-site-ecoconcu:1.3` (50 Mo) |
| `https` (facultatif) | Frontal Caddy : certificats HTTPS automatiques, transmet les requêtes sans les modifier | `caddy:2-alpine` |

Chaque image contient son site et sa configuration nginx : rien d'autre à installer sur le serveur.
Les deux sites affichent une entreprise fictive. Un fichier `robots.txt` et, en HTTPS, l'en-tête `X-Robots-Tag: noindex` demandent aux moteurs de recherche de ne pas les indexer.

## 2. Prérequis

| Élément | Vérification |
|---|---|
| Un VPS sous Linux, 1 processeur et 1 Go de mémoire suffisent | `ssh UTILISATEUR@ADRESSE-DU-SERVEUR` |
| Docker Engine avec Compose v2 sur le serveur (installation : https://docs.docker.com/engine/install/) | `docker compose version` |
| Ports ouverts dans le pare-feu du serveur : 8081 et 8082 (mode A) ou 80 et 443 (mode B) | selon l'hébergeur |
| Mode B seulement : deux noms de domaine dont l'enregistrement DNS de type A pointe vers l'adresse du serveur | `dig +short classique.exemple.fr` renvoie l'adresse du serveur |

## 3. Copier le projet sur le serveur

Depuis le poste, dans le dossier qui contient `hexalog-ecoconception-v1.3` :

```bash
rsync -av --exclude rapports --exclude node_modules hexalog-ecoconception-v1.3 UTILISATEUR@ADRESSE-DU-SERVEUR:~/
```

Environ 22 Mo sont copiés. Se connecter ensuite au serveur :

```bash
ssh UTILISATEUR@ADRESSE-DU-SERVEUR
```

```bash
cd ~/hexalog-ecoconception-v1.3
```

## 4. Démarrer

Deux modes existent. À choisir avant de commencer :

| | Mode A | Mode B |
|---|---|---|
| Noms de domaine à créer avant | Aucun | **Deux** (deux sous-domaines d'un même domaine suffisent) |
| Adresse des sites | `http://ADRESSE-DU-SERVEUR:8081` et `:8082` | `https://` suivi de chaque nom |
| Mesure avec le robot du projet (17 contrôles, note EcoIndex) | Oui | Oui |
| Mesure avec le site ecoindex.fr | Oui : vérifié le 9 décembre 2026 sur `http://ADRESSE:8081` et `:8082` | Cas normal d'un site public ; non essayé |

Sans nom de domaine, le mode A suffit : ecoindex.fr et le robot du projet mesurent tous deux les adresses du type `http://ADRESSE:8081`.

### Mode A — sans nom de domaine (le plus rapide)

```bash
docker compose -f compose.vps.yaml up -d --build
```

- Version classique : `http://ADRESSE-DU-SERVEUR:8081`
- Version écoconçue : `http://ADRESSE-DU-SERVEUR:8082`

Pour changer les ports : copier `.env.exemple` sous le nom `.env` et modifier `PORT_CLASSIQUE` et `PORT_ECOCONCU`.

### Mode B — avec deux noms de domaine et HTTPS (facultatif)

Les deux noms de domaine doivent exister **avant** de démarrer les conteneurs. Sans eux, le certificat HTTPS ne peut pas être obtenu et les sites ne répondent pas.

**Étape B1 — Créer les deux noms (à faire en premier, chez le gestionnaire du domaine).**

Il n'est pas nécessaire d'acheter deux domaines : deux sous-domaines d'un domaine que vous possédez déjà suffisent. Exemple avec le domaine `exemple.fr` et un serveur d'adresse `203.0.113.10` : dans la zone DNS du domaine (espace client du bureau d'enregistrement ou de l'hébergeur), ajouter deux enregistrements.

| Type | Nom (sous-domaine) | Valeur (cible) |
|---|---|---|
| A | `classique` | `203.0.113.10` (adresse IPv4 du serveur) |
| A | `ecoconcu` | `203.0.113.10` (la même adresse) |

Les deux noms pointent vers le même serveur : c'est le frontal qui envoie chaque nom vers le bon conteneur.

**Étape B2 — Vérifier que les noms sont actifs.** Depuis le poste, pour chacun des deux noms :

```bash
dig +short classique.exemple.fr
```

Attendu : l'adresse du serveur. Si la commande ne renvoie rien, l'enregistrement n'est pas encore diffusé : attendre et recommencer. Le délai dépend du gestionnaire du domaine (de quelques minutes à plusieurs heures). Ne pas passer à l'étape B4 avant.

**Étape B3 — Indiquer les deux noms au projet.** Sur le serveur, dans le dossier du projet :

```bash
cp .env.exemple .env
```

Dans `.env`, remplacer `classique.exemple.fr` et `ecoconcu.exemple.fr` par vos deux noms.

**Étape B4 — Démarrer.**

```bash
docker compose -f compose.vps.yaml --profile https up -d --build
```

- Version classique : `https://` suivi du premier nom (exemple : `https://classique.exemple.fr`)
- Version écoconçue : `https://` suivi du second nom (exemple : `https://ecoconcu.exemple.fr`)

Le certificat est obtenu au premier démarrage ; comptez une minute. Les ports 80 et 443 du serveur doivent être ouverts : l'autorité de certification (Let's Encrypt) s'en sert pour vérifier que le nom pointe bien vers ce serveur. Le frontal traite les deux sites de la même façon et n'ajoute ni compression ni cache : la compression reste absente sur le classique et active (gzip) sur l'écoconçu.

## 5. Vérifier

```bash
docker compose -f compose.vps.yaml ps
```

Résultat attendu : `classique` et `ecoconcu` à l'état **Up** (et `https` en mode B).

Depuis le poste, contrôler que chaque version se comporte comme prévu (remplacer les adresses) :

```bash
curl -sI -H "Accept-Encoding: gzip" http://ADRESSE-DU-SERVEUR:8081/css/style.css
```

Attendu : `Cache-Control: no-store, no-cache, must-revalidate`, et aucune ligne `Content-Encoding`.

```bash
curl -sI -H "Accept-Encoding: gzip" http://ADRESSE-DU-SERVEUR:8082/css/style.v1.css
```

Attendu : `Content-Encoding: gzip` et `Cache-Control: public, max-age=31536000, immutable`.

## 6. Mesurer l'écart

Pages à mesurer dans chaque version : `/` (accueil) et `/suivi.html` (suivi des expéditions).

### Avec ecoindex.fr

1. Ouvrir https://www.ecoindex.fr.
2. Saisir l'adresse de la page d'accueil de la version classique, lancer l'analyse, noter la note, le poids, le nombre de requêtes et le nombre d'éléments.
3. Refaire l'analyse pour la version écoconçue, puis pour les deux pages `/suivi.html`.

ecoindex.fr analyse la page depuis ses propres serveurs : le site doit être joignable depuis Internet. L'analyse d'une adresse du type `http://ADRESSE:8081` fonctionne (mode A, vérifié le 9 décembre 2026).

Résultats obtenus ce jour-là sur les pages d'accueil : version classique, note C (66 sur 100), 11,523 Mo, 42 requêtes, 232 éléments ; version écoconçue, note A (89 sur 100), 0,038 Mo, 13 requêtes, 148 éléments. ecoindex.fr affiche un poids plus faible que le robot pour la version classique (11,5 Mo contre 15,7 Mo) : il compte 914 octets pour la vidéo, le robot la compte en entier.

### Avec le robot de mesure du projet (17 contrôles)

Depuis le poste, le robot mesure les deux sites en ligne comme il le fait en local :

```bash
cd mesure
```

```bash
npm ci
```

```bash
npx playwright install chromium
```

```bash
node mesurer.mjs --classique http://ADRESSE-DU-SERVEUR:8081 --ecoconcu http://ADRESSE-DU-SERVEUR:8082 --sortie ../rapports
```

En mode B, remplacer les deux adresses par `https://DOMAINE_CLASSIQUE` et `https://DOMAINE_ECOCONCU`. Durée : environ 5 minutes. Le rapport à projeter est `rapports/comparatif-<date>.html`.

### Valeurs de référence

Mesure du 9 décembre 2026, faite par le robot du projet sur les deux images de ce déploiement, lancées sur un poste (rapport : `rapports/comparatif-2026-12-09_13h38m05s.html`). Sur un serveur distant, le poids, les requêtes, les éléments et la note doivent être identiques ; les temps dépendent du réseau.

| Page | Indicateur | Classique | Écoconçue |
|---|---|---|---|
| Accueil | Poids transféré | 15 718,8 Ko | 35,8 Ko |
| Accueil | Requêtes | 43 | 11 |
| Accueil | Éléments de la page | 232 | 148 |
| Accueil | Note EcoIndex | C (66/100) | A (89/100) |
| Accueil | Poids d'une visite répétée | 15 718 Ko | 0,2 Ko |
| Accueil | Page prête en 3G simulée | 62,4 s | 0,4 s |
| Accueil | Contrôles validés sur 17 | 1 | 17 |
| Suivi | Poids transféré | 6 109,9 Ko | 6,4 Ko |
| Suivi | Requêtes | 28 | 5 |
| Suivi | Éléments de la page | 20 102 | 286 |
| Suivi | Note EcoIndex | E (32/100) | A (85/100) |
| Suivi | Trafic en 30 s sans rien faire | 13 701 Ko | 0 Ko |
| Suivi | Page prête en 3G simulée | 62,1 s | 0,6 s |
| Suivi | Contrôles validés sur 17 | 3 | 17 |

À savoir pour la démonstration : la page d'accueil classique pèse 15,7 Mo et n'obtient pourtant que la note C. La note EcoIndex dépend surtout du nombre d'éléments de la page (232 ici), peu du poids. La page de suivi, avec 20 102 éléments, obtient E. L'écart le plus parlant se lit dans le poids, la visite répétée et le temps en 3G.

## 7. Mettre à jour, arrêter, supprimer

Après une modification des sites, recopier le projet (étape 3) puis reconstruire :

```bash
docker compose -f compose.vps.yaml up -d --build
```

Arrêter (ajouter `--profile https` en mode B) :

```bash
docker compose -f compose.vps.yaml down
```

Supprimer aussi les images :

```bash
docker compose -f compose.vps.yaml down --rmi local
```

## 8. Limites et précautions

- La version classique envoie beaucoup de données : la page de suivi recharge 4,5 Mo toutes les 10 secondes tant qu'elle reste ouverte. Sur un VPS au trafic limité ou facturé, arrêter les conteneurs après la session.
- Le déploiement a été testé sur un poste (Docker 27, macOS), en mode A et en mode B avec des domaines de test locaux. Le mode A a ensuite été déployé sur un VPS et analysé par ecoindex.fr le 9 décembre 2026. Le mode B n'a pas été exécuté sur un VPS réel : l'obtention du certificat Let's Encrypt reste à vérifier.
- La note calculée par ecoindex.fr peut différer légèrement de celle du robot : la taille de fenêtre et le défilement de page ne sont pas forcément les mêmes.
