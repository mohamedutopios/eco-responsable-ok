# Image de mesure : Node.js + Chromium fournis par l'image officielle Playwright (même version que package.json)
FROM mcr.microsoft.com/playwright:v1.63.0-noble
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY *.mjs ./
RUN mkdir -p /app/rapports && chmod 777 /app/rapports
ENTRYPOINT ["node", "mesurer.mjs"]
CMD ["--classique", "http://classique", "--ecoconcu", "http://ecoconcu"]
