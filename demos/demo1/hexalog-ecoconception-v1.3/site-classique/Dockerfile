# Image autonome de la version CLASSIQUE (non écoconçue), pour un déploiement sur un serveur.
# Le site et sa configuration sont copiés dans l'image : aucun dossier à monter sur le serveur.
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/
# Site de démonstration d'une entreprise fictive : on demande aux moteurs de recherche de ne pas l'indexer.
RUN printf 'User-agent: *\nDisallow: /\n' > /usr/share/nginx/html/robots.txt
