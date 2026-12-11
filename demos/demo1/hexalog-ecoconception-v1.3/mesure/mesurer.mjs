#!/usr/bin/env node
// Mesure comparative des deux versions du site HexaLog (classique vs écoconçue).
// Pour chaque version et chaque page : poids, requêtes, DOM, EcoIndex, compression, cache, images,
// vidéo, polices, code inutilisé, données API, trafic et CPU en inactivité, visite répétée, chargement 3G.
// Produit : un tableau en console, rapports/mesures-<horodatage>.json et rapports/comparatif-<horodatage>.html
//
// Usage : node mesurer.mjs [--classique URL] [--ecoconcu URL] [--inactivite 30] [--visites 100000]
//                          [--sans-3g] [--strict] [--sortie rapports] [--chromium /chemin/vers/chrome]
import { chromium } from 'playwright';
import { parseArgs } from 'node:util';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { ecoindex } from './ecoindex.mjs';
import { evaluer, SEUILS } from './checks.mjs';
import { genererRapport } from './rapport.mjs';

const { values: opt } = parseArgs({
  options: {
    classique: { type: 'string', default: 'http://localhost:8081' },
    ecoconcu: { type: 'string', default: 'http://localhost:8082' },
    inactivite: { type: 'string', default: '30' },
    visites: { type: 'string', default: '100000' },
    sortie: { type: 'string', default: 'rapports' },
    chromium: { type: 'string', default: process.env.CHROMIUM_PATH || '' },
    'sans-3g': { type: 'boolean', default: false },
    strict: { type: 'boolean', default: false },
  },
});

const PAGES = [
  { id: 'accueil', titre: 'Accueil', chemin: '/', pret: null },
  { id: 'suivi', titre: 'Suivi des expéditions', chemin: '/suivi.html', pret: '#corps-tableau tr' },
];
const VERSIONS = [
  { id: 'classique', titre: 'Classique', url: opt.classique.replace(/\/$/, '') },
  { id: 'ecoconcu', titre: 'Écoconçue', url: opt.ecoconcu.replace(/\/$/, '') },
];
const VIEWPORT = { width: 1366, height: 768 };
const STABILISATION_MS = 3000;
const RESEAU_3G = { latence_ms: 150, descendant_kbps: 1600, montant_kbps: 750 };
const INACTIVITE_S = Number(opt.inactivite);
const TYPES_STATIQUES = new Set(['Stylesheet', 'Script', 'Image', 'Font', 'Media']);
const MIME_TEXTE = /(text\/|javascript|json|xml|svg)/i;
const MIME_IMAGE_ANCIEN = /image\/(jpeg|jpg|png|gif|bmp)/i;

const log = (...a) => console.log(...a);
const fr = (v, d) => v.toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d });
const ko = (o) => fr(o / 1024, 1);
const pctGain = (g) => (g === null ? '' : `${g >= 0 ? '−' : '+'}${fr(Math.abs(g), Math.abs(g) >= 99 ? 1 : 0)} %`);

// ---------------------------------------------------------------------------------------------
// Suivi réseau via le protocole DevTools : octets réellement transférés (en-têtes inclus, après compression)
// ---------------------------------------------------------------------------------------------
function suiviReseau(cdp) {
  const req = new Map();
  const phases = {};
  let phase = 'chargement';
  const ph = (p) => (phases[p] ||= { octets: 0, requetes: 0 });
  cdp.on('Network.requestWillBeSent', (e) => {
    if (/^(data|blob):/.test(e.request.url)) return;
    if (!req.has(e.requestId)) ph(phase).requetes += 1;
    req.set(e.requestId, { url: e.request.url, type: e.type || 'Other', phase, recu: 0, total: 0, mime: '', statut: 0, entetes: {} });
  });
  cdp.on('Network.responseReceived', (e) => {
    const r = req.get(e.requestId);
    if (!r) return;
    r.mime = e.response.mimeType || '';
    r.statut = e.response.status;
    r.entetes = Object.fromEntries(Object.entries(e.response.headers || {}).map(([k, v]) => [k.toLowerCase(), String(v)]));
  });
  cdp.on('Network.dataReceived', (e) => {
    const r = req.get(e.requestId);
    if (!r) return;
    r.recu += e.encodedDataLength;
    r.total += e.encodedDataLength;
    ph(phase).octets += e.encodedDataLength;
  });
  cdp.on('Network.loadingFinished', (e) => {
    const r = req.get(e.requestId);
    if (!r) return;
    const delta = e.encodedDataLength - r.recu;
    if (delta > 0) { ph(phase).octets += delta; r.total += delta; }
    r.recu = e.encodedDataLength;
  });
  return {
    changerPhase(p) { phase = p; ph(p); },
    phase(p) { return ph(p); },
    requetes(p) { return [...req.values()].filter((r) => r.phase === p); },
  };
}

// Proportion de code exécuté / appliqué (couverture V8 et CSS)
function couverture(js, css) {
  let total = 0;
  let utilise = 0;
  for (const e of js) {
    const len = (e.source || '').length;
    if (!len) continue;
    const marque = new Uint8Array(len);
    for (const f of e.functions) for (const r of f.ranges) marque.fill(r.count > 0 ? 1 : 0, r.startOffset, r.endOffset);
    total += len;
    for (let i = 0; i < len; i++) utilise += marque[i];
  }
  for (const e of css) {
    const len = (e.text || '').length;
    if (!len) continue;
    total += len;
    for (const r of e.ranges) utilise += r.end - r.start;
  }
  return { total_octets: total, utilise_octets: utilise, inutilise_pct: total ? ((total - utilise) / total) * 100 : 0 };
}

async function nouvellePage(navigateur) {
  const contexte = await navigateur.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1, locale: 'fr-FR' });
  const page = await contexte.newPage();
  const cdp = await contexte.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Performance.enable');
  return { contexte, page, cdp };
}

async function tempsCpu(cdp) {
  const { metrics } = await cdp.send('Performance.getMetrics');
  return metrics.find((m) => m.name === 'TaskDuration')?.value || 0;
}

async function mesurerPage(navigateur, url, def) {
  const { contexte, page, cdp } = await nouvellePage(navigateur);
  const net = suiviReseau(cdp);

  // 1. Premier chargement (cache vide)
  log('    1/4 Visite 1 — cache vide : enregistrement des fichiers reçus et analyse de la page');
  await page.coverage.startJSCoverage({ resetOnNavigation: false });
  await page.coverage.startCSSCoverage({ resetOnNavigation: false });
  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  if (def.pret) await page.waitForSelector(def.pret, { timeout: 180000 });
  await page.waitForTimeout(STABILISATION_MS);
  const js = await page.coverage.stopJSCoverage();
  const css = await page.coverage.stopCSSCoverage();

  const instantane = await page.evaluate(() => {
    const vh = window.innerHeight;
    const imgs = [...document.images].map((i) => {
      const r = i.getBoundingClientRect();
      return {
        src: i.currentSrc || i.src, nw: i.naturalWidth, rw: r.width, rh: r.height, haut: r.top + window.scrollY,
        charge: i.complete && i.naturalWidth > 0, differee: i.loading === 'lazy',
      };
    });
    const videos = [...document.querySelectorAll('video')].map((v) => ({ auto: v.autoplay, enLecture: !v.paused }));
    const dom = document.getElementsByTagName('*').length - document.querySelectorAll('svg *').length;
    return { vh, dpr: window.devicePixelRatio, imgs, videos, dom };
  });

  const initiales = net.requetes('chargement');
  const poids = net.phase('chargement').octets;
  const parType = {};
  for (const r of initiales) {
    const t = r.type === 'XHR' || r.type === 'Fetch' ? 'XHR/Fetch' : r.type;
    parType[t] ||= { requetes: 0, octets: 0 };
    parType[t].requetes += 1;
    parType[t].octets += r.total;
  }

  const textes = initiales.filter((r) => r.statut === 200 && MIME_TEXTE.test(r.mime) && r.total > 1024);
  const nonCompressees = textes.filter((r) => !/(gzip|br|zstd|deflate)/i.test(r.entetes['content-encoding'] || '')).map((r) => r.url);
  const statiques = initiales.filter((r) => TYPES_STATIQUES.has(r.type) && r.statut >= 200 && r.statut < 400);
  const sansCache = statiques.filter((r) => {
    const cc = (r.entetes['cache-control'] || '').toLowerCase();
    const maxAge = Number((cc.match(/max-age=(\d+)/) || [])[1] || 0);
    return cc.includes('no-store') || !(maxAge > 0 || cc.includes('immutable'));
  }).map((r) => r.url);

  const formatsAnciens = initiales
    .filter((r) => r.type === 'Image' && MIME_IMAGE_ANCIEN.test(r.mime) && r.total > SEUILS.imageLegacyKo * 1024)
    .map((r) => ({ url: r.url, octets: r.total, mime: r.mime }));
  const surdimensionnees = instantane.imgs
    .filter((i) => i.charge && i.rw > 0 && i.nw > SEUILS.ratioSurdimension * i.rw * instantane.dpr)
    .map((i) => ({ url: i.src, largeur_reelle: i.nw, largeur_affichee: Math.round(i.rw), ratio: Math.round((i.nw / i.rw) * 10) / 10 }));
  const horsEcranNonDifferees = instantane.imgs
    .filter((i) => i.charge && !i.differee && (i.rw === 0 || i.rh === 0 || i.haut >= instantane.vh))
    .map((i) => ({ url: i.src }));
  const octetsVideo = initiales.filter((r) => r.type === 'Media').reduce((s, r) => s + r.total, 0);

  const eco = ecoindex(instantane.dom, initiales.length, poids / 1024);

  // 2. Inactivité : l'utilisateur lit la page sans interagir
  log(`    2/4 Pause de ${INACTIVITE_S} s sans interaction : trafic et processeur`);
  net.changerPhase('inactivite');
  const cpu0 = await tempsCpu(cdp);
  await page.waitForTimeout(INACTIVITE_S * 1000);
  const cpu1 = await tempsCpu(cdp);
  const inactivite = { duree_s: INACTIVITE_S, ...net.phase('inactivite'), cpu_s: Math.round((cpu1 - cpu0) * 1000) / 1000 };

  // 3. Visite répétée (même navigateur, cache conservé)
  log('    3/4 Visite 2 — avec cache : ce qui est retéléchargé');
  net.changerPhase('repetee');
  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  if (def.pret) await page.waitForSelector(def.pret, { timeout: 180000 });
  await page.waitForTimeout(STABILISATION_MS);
  const repetee = { ...net.phase('repetee') };
  await contexte.close();

  // 4. Chargement en 3G simulée (cache vide)
  let reseau3g = null;
  if (opt['sans-3g']) log('    4/4 Visite 3 — 3G simulée : ignorée (--sans-3g)');
  if (!opt['sans-3g']) {
    log('    4/4 Visite 3 — 3G simulée : chronométrage (peut durer plus d\'une minute)');
    const s = await nouvellePage(navigateur);
    await s.cdp.send('Network.emulateNetworkConditions', {
      offline: false,
      latency: RESEAU_3G.latence_ms,
      downloadThroughput: (RESEAU_3G.descendant_kbps * 1000) / 8,
      uploadThroughput: (RESEAU_3G.montant_kbps * 1000) / 8,
    });
    await s.page.goto(url, { waitUntil: 'load', timeout: 600000 });
    if (def.pret) await s.page.waitForSelector(def.pret, { timeout: 600000 });
    const t = await s.page.evaluate(() => {
      const nav = performance.getEntriesByType('navigation')[0];
      const fcp = performance.getEntriesByName('first-contentful-paint')[0];
      return { load_ms: Math.round(nav.loadEventEnd), fcp_ms: fcp ? Math.round(fcp.startTime) : null, maintenant_ms: Math.round(performance.now()) };
    });
    reseau3g = { load_ms: t.load_ms, fcp_ms: t.fcp_ms, pret_ms: def.pret ? t.maintenant_ms : t.load_ms };
    await s.contexte.close();
  }

  return {
    url,
    poids_octets: poids,
    requetes: initiales.length,
    dom: instantane.dom,
    ecoindex: eco,
    par_type: parType,
    compression: { total: textes.length, non_compressees: nonCompressees },
    cache: { total: statiques.length, sans_cache: sansCache },
    images: {
      octets: parType.Image?.octets || 0,
      formats_anciens: formatsAnciens,
      surdimensionnees,
      hors_ecran_non_differees: horsEcranNonDifferees,
    },
    video: { lecture_auto: instantane.videos.filter((v) => v.auto || v.enLecture).length, octets: octetsVideo },
    polices: parType.Font?.requetes || 0,
    couverture: couverture(js, css),
    api_octets: parType['XHR/Fetch']?.octets || 0,
    inactivite,
    visite_repetee: repetee,
    reseau_3g: reseau3g,
  };
}

function gain(avant, apres) {
  if (avant === null || apres === null || avant === undefined || apres === undefined) return null;
  if (avant === 0) return apres === 0 ? 0 : null;
  return ((avant - apres) / avant) * 100;
}

async function main() {
  const lancement = { headless: true };
  if (opt.chromium) lancement.executablePath = opt.chromium;
  const navigateur = await chromium.launch(lancement);
  const resultats = { date: new Date().toISOString(), conditions: {}, pages: [] };
  resultats.conditions = {
    navigateur: `Chromium ${navigateur.version()} (headless)`,
    viewport: `${VIEWPORT.width}×${VIEWPORT.height}, DPR 1`,
    stabilisation_ms: STABILISATION_MS,
    inactivite_s: INACTIVITE_S,
    reseau_3g: opt['sans-3g'] ? null : RESEAU_3G,
    visites_mensuelles: Number(opt.visites),
    urls: Object.fromEntries(VERSIONS.map((v) => [v.id, v.url])),
    seuils: SEUILS,
  };

  for (const p of PAGES) {
    const entree = { id: p.id, titre: p.titre, chemin: p.chemin, versions: {} };
    for (const v of VERSIONS) {
      log(`→ Mesure ${v.titre.padEnd(10)} · ${p.titre} (${v.url}${p.chemin})…`);
      const m = await mesurerPage(navigateur, v.url + p.chemin, p);
      entree.versions[v.id] = { mesure: m, checks: evaluer(m) };
    }
    resultats.pages.push(entree);
  }
  await navigateur.close();

  // Synthèse console
  for (const p of resultats.pages) {
    const c = p.versions.classique.mesure;
    const e = p.versions.ecoconcu.mesure;
    log(`\n=== ${p.titre} ===`);
    const lignes = [
      ['Poids transféré (Ko)', ko(c.poids_octets), ko(e.poids_octets), gain(c.poids_octets, e.poids_octets)],
      ['Requêtes', c.requetes, e.requetes, gain(c.requetes, e.requetes)],
      ['Éléments DOM', c.dom, e.dom, gain(c.dom, e.dom)],
      ['EcoIndex', `${c.ecoindex.note} ${c.ecoindex.score}`, `${e.ecoindex.note} ${e.ecoindex.score}`, null],
      ['GES / vue (gCO2e)', fr(c.ecoindex.ges_g, 2), fr(e.ecoindex.ges_g, 2), gain(c.ecoindex.ges_g, e.ecoindex.ges_g)],
      [`Trafic inactivité ${INACTIVITE_S}s (Ko)`, ko(c.inactivite.octets), ko(e.inactivite.octets), gain(c.inactivite.octets, e.inactivite.octets)],
      ['Visite répétée (Ko)', ko(c.visite_repetee.octets), ko(e.visite_repetee.octets), gain(c.visite_repetee.octets, e.visite_repetee.octets)],
      ['Page prête 3G (s)', c.reseau_3g ? fr(c.reseau_3g.pret_ms / 1000, 1) : '—', e.reseau_3g ? fr(e.reseau_3g.pret_ms / 1000, 1) : '—',
        c.reseau_3g && e.reseau_3g ? gain(c.reseau_3g.pret_ms, e.reseau_3g.pret_ms) : null],
    ];
    console.table(lignes.map(([k, a, b, g]) => ({ Indicateur: k, Classique: a, 'Écoconçue': b, Gain: pctGain(g) })));
    const tab = p.versions.classique.checks.map((ck, i) => {
      const ce = p.versions.ecoconcu.checks[i];
      const s = (x) => (x.ok === null ? '—' : x.ok ? 'OK' : 'KO');
      return { 'Contrôle': `${ck.id} ${ck.titre}`, Seuil: ck.seuil, Classique: `${s(ck)} ${ck.valeur}`, 'Écoconçue': `${s(ce)} ${ce.valeur}` };
    });
    console.table(tab);
  }

  await mkdir(opt.sortie, { recursive: true });
  const d = new Date(resultats.date);
  const z = (v) => String(v).padStart(2, '0');
  const horo = `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}_${z(d.getHours())}h${z(d.getMinutes())}m${z(d.getSeconds())}s`;
  const fJson = path.join(opt.sortie, `mesures-${horo}.json`);
  const fHtml = path.join(opt.sortie, `comparatif-${horo}.html`);
  await writeFile(fJson, JSON.stringify(resultats, null, 2));
  await writeFile(fHtml, genererRapport(resultats));
  log(`\nRapport JSON : ${fJson}\nRapport HTML : ${fHtml}`);

  const echecsEco = resultats.pages.flatMap((p) => p.versions.ecoconcu.checks.filter((c) => c.ok === false).map((c) => `${p.titre} · ${c.id} ${c.titre}`));
  if (echecsEco.length) log(`\nContrôles en échec sur la version écoconçue :\n - ${echecsEco.join('\n - ')}`);
  else log('\nVersion écoconçue : tous les contrôles mesurés sont validés.');
  if (opt.strict && echecsEco.length) process.exit(1);
}

main().catch((err) => { console.error(err); process.exit(2); });
