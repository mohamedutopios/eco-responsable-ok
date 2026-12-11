// Génère le rapport comparatif HTML autonome (aucune ressource externe).
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const nf = (v, d = 0) => Number(v).toLocaleString('fr-FR', { maximumFractionDigits: d, minimumFractionDigits: d });
const ko = (o) => `${nf(o / 1024, 1)} Ko`;

function gain(a, b) {
  if (a === null || b === null || a === undefined || b === undefined) return '';
  if (a === 0) return b === 0 ? '=' : '';
  const g = ((a - b) / a) * 100;
  const d = Math.abs(g) >= 99 ? 1 : 0;
  return g >= 0 ? `−${nf(g, d)} %` : `+${nf(-g, d)} %`;
}

function etat(ok) {
  if (ok === null) return '<span class="na">—</span>';
  return ok ? '<span class="ok">✔ OK</span>' : '<span class="ko">✘ KO</span>';
}

function liste(titre, items, rendu) {
  if (!items.length) return '';
  return `<details><summary>${esc(titre)} (${items.length})</summary><ul>${items.map((i) => `<li>${rendu(i)}</li>`).join('')}</ul></details>`;
}

function chemin(url) {
  try { const u = new URL(url); return esc(u.pathname + u.search); } catch { return esc(url); }
}

function details(m) {
  return [
    liste('Ressources texte non compressées', m.compression.non_compressees, chemin),
    liste('Ressources statiques sans cache navigateur', m.cache.sans_cache, chemin),
    liste('Images en format ancien', m.images.formats_anciens, (i) => `${chemin(i.url)} — ${esc(i.mime)}, ${ko(i.octets)}`),
    liste('Images surdimensionnées', m.images.surdimensionnees, (i) => `${chemin(i.url)} — ${i.largeur_reelle} px pour ${i.largeur_affichee} px affichés (×${nf(i.ratio, 1)})`),
    liste('Images hors écran chargées sans lazy loading', m.images.hors_ecran_non_differees, (i) => chemin(i.url)),
  ].join('') || '<p class="muted">Aucune ressource en défaut.</p>';
}

function repartition(m) {
  const types = Object.entries(m.par_type).sort((a, b) => b[1].octets - a[1].octets);
  return `<table class="t"><tr><th>Type</th><th class="n">Requêtes</th><th class="n">Poids</th></tr>${types
    .map(([t, v]) => `<tr><td>${esc(t)}</td><td class="n">${v.requetes}</td><td class="n">${ko(v.octets)}</td></tr>`).join('')}</table>`;
}

export function genererRapport(r) {
  const c3g = r.conditions.reseau_3g;
  const visites = r.conditions.visites_mensuelles;
  const pages = r.pages.map((p) => {
    const c = p.versions.classique.mesure;
    const e = p.versions.ecoconcu.mesure;
    const okC = p.versions.classique.checks.filter((x) => x.ok === true).length;
    const okE = p.versions.ecoconcu.checks.filter((x) => x.ok === true).length;
    const nbMesures = p.versions.ecoconcu.checks.filter((x) => x.ok !== null).length;
    const max = Math.max(c.poids_octets, e.poids_octets, 1);
    const ind = [
      ['Poids transféré', ko(c.poids_octets), ko(e.poids_octets), gain(c.poids_octets, e.poids_octets)],
      ['Requêtes HTTP', nf(c.requetes), nf(e.requetes), gain(c.requetes, e.requetes)],
      ['Éléments DOM', nf(c.dom), nf(e.dom), gain(c.dom, e.dom)],
      ['EcoIndex', `${c.ecoindex.note} · ${c.ecoindex.score}/100`, `${e.ecoindex.note} · ${e.ecoindex.score}/100`, ''],
      ['GES estimés par page vue', `${nf(c.ecoindex.ges_g, 2)} gCO₂e`, `${nf(e.ecoindex.ges_g, 2)} gCO₂e`, gain(c.ecoindex.ges_g, e.ecoindex.ges_g)],
      ['Eau estimée par page vue', `${nf(c.ecoindex.eau_cl, 2)} cl`, `${nf(e.ecoindex.eau_cl, 2)} cl`, gain(c.ecoindex.eau_cl, e.ecoindex.eau_cl)],
      ['Images', ko(c.images.octets), ko(e.images.octets), gain(c.images.octets, e.images.octets)],
      ['JS + CSS chargés', ko(c.couverture.total_octets), ko(e.couverture.total_octets), gain(c.couverture.total_octets, e.couverture.total_octets)],
      ['Données API au chargement', ko(c.api_octets), ko(e.api_octets), gain(c.api_octets, e.api_octets)],
      [`Trafic pendant ${r.conditions.inactivite_s} s d'inactivité`, ko(c.inactivite.octets), ko(e.inactivite.octets), gain(c.inactivite.octets, e.inactivite.octets)],
      [`CPU pendant ${r.conditions.inactivite_s} s d'inactivité`, `${nf(c.inactivite.cpu_s, 2)} s`, `${nf(e.inactivite.cpu_s, 2)} s`, gain(c.inactivite.cpu_s, e.inactivite.cpu_s)],
      ['Visite répétée (cache)', ko(c.visite_repetee.octets), ko(e.visite_repetee.octets), gain(c.visite_repetee.octets, e.visite_repetee.octets)],
      ['Page prête en 3G simulée', c.reseau_3g ? `${nf(c.reseau_3g.pret_ms / 1000, 1)} s` : '—', e.reseau_3g ? `${nf(e.reseau_3g.pret_ms / 1000, 1)} s` : '—',
        c.reseau_3g && e.reseau_3g ? gain(c.reseau_3g.pret_ms, e.reseau_3g.pret_ms) : ''],
    ];
    const checks = p.versions.classique.checks.map((ck, i) => {
      const ce = p.versions.ecoconcu.checks[i];
      return `<tr><td><b>${ck.id}</b></td><td><b>${esc(ck.titre)}</b><div class="q">${esc(ck.question || '')}</div>
        <div class="fam"><b>Comment :</b> ${esc(ck.methode || '')}</div></td><td class="mo">${esc(ck.moment || '')}</td><td>${esc(ck.seuil)}</td>
        <td>${etat(ck.ok)}<div class="val">${esc(ck.valeur)}</div></td><td>${etat(ce.ok)}<div class="val">${esc(ce.valeur)}</div></td></tr>`;
    }).join('');
    return `
<section class="page">
  <h2>${esc(p.titre)} <span class="muted">${esc(p.chemin)}</span></h2>
  <div class="cartes">
    <div class="carte"><div class="k">${gain(c.poids_octets, e.poids_octets) || '='}</div><div class="l">de poids transféré</div></div>
    <div class="carte"><div class="k">${c.ecoindex.note} → ${e.ecoindex.note}</div><div class="l">note EcoIndex (${c.ecoindex.score} → ${e.ecoindex.score})</div></div>
    <div class="carte"><div class="k">${okC} → ${okE}</div><div class="l">contrôles validés sur ${nbMesures}</div></div>
    <div class="carte"><div class="k">${gain(c.inactivite.octets, e.inactivite.octets) || '='}</div><div class="l">de trafic en inactivité</div></div>
  </div>
  <div class="barres">
    <div><span>Classique</span><div class="barre c" style="width:${(c.poids_octets / max) * 100}%"></div><b>${ko(c.poids_octets)}</b></div>
    <div><span>Écoconçue</span><div class="barre e" style="width:${Math.max((e.poids_octets / max) * 100, 0.4)}%"></div><b>${ko(e.poids_octets)}</b></div>
  </div>
  <h3>Indicateurs</h3>
  <table class="t"><tr><th>Indicateur</th><th class="n">Classique</th><th class="n">Écoconçue</th><th class="n">Gain</th></tr>
  ${ind.map(([k, a, b, g]) => `<tr><td>${esc(k)}</td><td class="n">${a}</td><td class="n">${b}</td><td class="n gain">${g}</td></tr>`).join('')}</table>
  <h3>Les 17 contrôles</h3>
  <table class="t"><tr><th>#</th><th>Contrôle : question posée et méthode</th><th>Moment</th><th>Seuil</th><th>Classique</th><th>Écoconçue</th></tr>${checks}</table>
  <h3>Détail par version</h3>
  <div class="deux">
    <div><h4>Classique</h4>${repartition(c)}${details(c)}</div>
    <div><h4>Écoconçue</h4>${repartition(e)}${details(e)}</div>
  </div>
</section>`;
  }).join('');

  const tot = (v, f) => r.pages.reduce((s, p) => s + f(p.versions[v].mesure), 0);
  const proj = (v) => ({
    go: (tot(v, (m) => m.poids_octets) * visites * 12) / 1024 ** 3,
    ges: (tot(v, (m) => m.ecoindex.ges_g) * visites * 12) / 1000,
    eau: (tot(v, (m) => m.ecoindex.eau_cl) * visites * 12) / 100 / 1000,
  });
  const pc = proj('classique');
  const pe = proj('ecoconcu');

  return `<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comparatif écoconception — HexaLog</title>
<style>
:root{--g:#0f5a4a;--g2:#1e7a63;--o:#c85f22;--r:#a8323e;--m:#5f6f6a;--l:#d5d9d3}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#1b2a27;background:#f6f4ee;line-height:1.45}
header{background:var(--g);color:#fff;padding:24px 32px}header h1{margin:0 0 6px;font-size:26px}
main{max-width:1180px;margin:0 auto;padding:24px 32px}
h2{color:var(--g);border-bottom:3px solid var(--o);padding-bottom:6px;margin-top:36px}h3{color:var(--g)}
.muted{color:var(--m);font-weight:400;font-size:.8em}
.cartes{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:14px 0}
.carte{background:#fff;border:1px solid var(--l);border-radius:12px;padding:14px 16px}.carte .k{font-size:28px;font-weight:800;color:var(--g)}.carte .l{color:var(--m);font-size:14px}
.barres div{display:grid;grid-template-columns:100px 1fr 110px;align-items:center;gap:10px;margin:6px 0}
.barre{height:18px;border-radius:4px}.barre.c{background:var(--o)}.barre.e{background:var(--g2)}.barres b{text-align:right}
table.t{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;margin:8px 0 14px;font-size:14px}
.t th{background:var(--g);color:#fff;text-align:left;padding:8px 10px}.t td{padding:7px 10px;border-bottom:1px solid var(--l);vertical-align:top}
.t .n{text-align:right;white-space:nowrap}.gain{font-weight:700;color:var(--g2)}
.ok{color:var(--g2);font-weight:700}.ko{color:var(--r);font-weight:700}.na{color:var(--m)}
.val,.fam{font-size:12.5px;color:var(--m)}.q{font-size:13.5px;margin:2px 0}.mo{font-size:12.5px;white-space:nowrap}
.temps{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:10px 0}.temps div{background:#fff;border:1px solid var(--l);border-top:4px solid var(--g2);border-radius:8px;padding:10px 12px;font-size:13.5px}.temps b{display:block;color:var(--g);margin-bottom:4px}
.deux{display:grid;grid-template-columns:1fr 1fr;gap:20px}
details{background:#fff;border:1px solid var(--l);border-radius:8px;padding:6px 12px;margin:6px 0;font-size:13.5px}summary{cursor:pointer;font-weight:600}
.encadre{background:#fff;border-left:6px solid var(--o);border-radius:8px;padding:12px 18px;margin:14px 0}
.encadre.g{border-color:var(--g2)}
@media (max-width:800px){.cartes,.deux{grid-template-columns:1fr 1fr}}
@media print{body{background:#fff}details{display:block}details>*{display:block}}
</style></head><body>
<header><h1>Comparatif d'écoconception — HexaLog (site fictif)</h1>
<div>Mesure du ${esc(new Date(r.date).toLocaleString('fr-FR', { timeZone: 'Europe/Paris' }))} · ${esc(r.conditions.navigateur)}</div></header>
<main>
<div class="encadre g"><b>Conditions de mesure.</b> Viewport ${esc(r.conditions.viewport)} · cache vide au premier chargement ·
stabilisation ${r.conditions.stabilisation_ms / 1000} s après l'événement <i>load</i> · inactivité observée ${r.conditions.inactivite_s} s ·
${c3g ? `3G simulée : ${c3g.descendant_kbps} kbit/s descendant, ${c3g.montant_kbps} kbit/s montant, ${c3g.latence_ms} ms de latence` : '3G non mesurée'}.<br>
Classique : <code>${esc(r.conditions.urls.classique)}</code> · Écoconçue : <code>${esc(r.conditions.urls.ecoconcu)}</code></div>
<h2>Comment lire ce rapport</h2>
<p>Un navigateur Chromium piloté par un script (le « robot ») a visité <b>chaque page des deux versions exactement de la même façon</b>,
en quatre temps successifs. Il a enregistré chaque fichier reçu (nom, type, taille, en-têtes du serveur) et analysé la page affichée.
La même grille de 17 contrôles est ensuite appliquée aux deux versions.</p>
<div class="temps">
<div><b>1. Visite 1 — cache vide</b>Un nouveau visiteur arrive. Le robot ouvre la page et attend la fin du chargement + ${r.conditions.stabilisation_ms / 1000} s. Contrôles C01 à C06 et C08 à C14.</div>
<div><b>2. Pause sans interaction</b>Le visiteur lit la page sans rien toucher pendant ${r.conditions.inactivite_s} s. Le robot compte ce qui est encore téléchargé et calculé. Contrôles C15 et C16.</div>
<div><b>3. Visite 2 — avec cache</b>Le même visiteur recharge la page. Le robot compte ce qui est retéléchargé. Contrôle C07.</div>
<div><b>4. Visite 3 — 3G simulée</b>${c3g ? 'Un nouveau visiteur sur réseau lent. Le robot chronomètre le temps d\'attente. Contrôle C17.' : 'Non réalisée lors de cette mesure (option --sans-3g).'}</div>
</div>
<p><span class="ok">✔ OK</span> : la page respecte le seuil · <span class="ko">✘ KO</span> : elle le dépasse · <b>Gain</b> = (classique − écoconçue) / classique.</p>
${pages}
<h2>Projection annuelle <span class="muted">${nf(visites)} visites par mois et par page</span></h2>
<table class="t"><tr><th>Indicateur annuel</th><th class="n">Classique</th><th class="n">Écoconçue</th><th class="n">Gain</th></tr>
<tr><td>Données transférées (premières visites)</td><td class="n">${nf(pc.go, 1)} Go</td><td class="n">${nf(pe.go, 1)} Go</td><td class="n gain">${gain(pc.go, pe.go)}</td></tr>
<tr><td>GES estimés (modèle EcoIndex)</td><td class="n">${nf(pc.ges, 1)} kgCO₂e</td><td class="n">${nf(pe.ges, 1)} kgCO₂e</td><td class="n gain">${gain(pc.ges, pe.ges)}</td></tr>
<tr><td>Eau estimée (modèle EcoIndex)</td><td class="n">${nf(pc.eau, 2)} m³</td><td class="n">${nf(pe.eau, 2)} m³</td><td class="n gain">${gain(pc.eau, pe.eau)}</td></tr>
</table>
<div class="encadre"><b>Limites à présenter.</b> Les octets, requêtes, DOM, temps CPU et temps de chargement sont <b>mesurés</b>.
Les GES et l'eau sont des <b>estimations</b> du modèle EcoIndex (ordre de grandeur pour comparer deux versions, pas un bilan carbone).
La projection suppose que chaque visite est une première visite : elle surestime le trafic réel de la version écoconçue, dont les visites répétées profitent du cache.
Le trafic en inactivité n'est pas inclus dans la projection. Une mesure en laboratoire (Chromium headless, réseau local) ne remplace pas une mesure sur terminaux réels.</div>
</main></body></html>`;
}
