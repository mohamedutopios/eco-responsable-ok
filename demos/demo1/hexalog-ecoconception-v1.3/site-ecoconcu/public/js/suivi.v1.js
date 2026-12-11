/* Version ÉCOCONÇUE — suivi des expéditions
 * - indicateurs pré-calculés côté serveur (stats.json, quelques octets)
 * - pages de 20 expéditions limitées aux 8 champs affichés
 * - dates formatées avec l'API native Intl (pas de bibliothèque)
 * - pas d'actualisation automatique : l'utilisateur actualise quand il en a besoin
 */
(function () {
  var LIBELLES = { en_preparation: 'En préparation', en_transit: 'En transit', en_livraison: 'En cours de livraison', livre: 'Livré', incident: 'Incident' };
  var dateFr = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  var nombreFr = new Intl.NumberFormat('fr-FR');
  var page = 1, pages = 1;

  function el(id) { return document.getElementById(id); }
  function texte(v) { var d = document.createElement('div'); d.textContent = v; return d.innerHTML; }

  function chargerStats() {
    return fetch('api/stats.json').then(function (r) { return r.json(); }).then(function (s) {
      var c = s.par_statut;
      el('indicateurs').innerHTML =
        '<div class="indicateur"><strong>' + nombreFr.format(s.total) + '</strong>Expéditions</div>' +
        ['en_transit', 'en_livraison', 'incident'].map(function (k) {
          return '<div class="indicateur"><strong>' + c[k] + '</strong>' + LIBELLES[k] + '</div>';
        }).join('');
      var max = Math.max.apply(null, Object.keys(c).map(function (k) { return c[k]; }));
      el('barres').innerHTML = Object.keys(LIBELLES).map(function (k) {
        return '<li><span>' + LIBELLES[k] + '</span><span class="barre" style="width:' + Math.round(c[k] / max * 100) +
          '%"></span><span>' + c[k] + '</span></li>';
      }).join('');
    });
  }

  function chargerPage(n) {
    return fetch('api/expeditions/page-' + n + '.json').then(function (r) { return r.json(); }).then(function (d) {
      page = d.page; pages = d.pages;
      el('corps-tableau').innerHTML = d.items.map(function (e) {
        return '<tr><td>' + e.reference + '</td><td>' + texte(e.client) + '</td><td>' + e.origine + '</td><td>' +
          e.destination + '</td><td><span class="statut statut-' + e.statut + '">' + LIBELLES[e.statut] + '</span></td><td>' +
          dateFr.format(new Date(e.livraison_prevue)) + '</td><td>' + nombreFr.format(e.poids_kg) + ' kg</td><td>' +
          e.transporteur + '</td></tr>';
      }).join('');
      el('position').textContent = 'Page ' + page + ' / ' + pages + ' · ' + nombreFr.format(d.total) + ' expéditions';
      el('precedent').disabled = page <= 1;
      el('suivant').disabled = page >= pages;
      el('maj').textContent = 'mis à jour à ' + new Date().toLocaleTimeString('fr-FR');
    });
  }

  el('precedent').addEventListener('click', function () { if (page > 1) chargerPage(page - 1); });
  el('suivant').addEventListener('click', function () { if (page < pages) chargerPage(page + 1); });
  el('actualiser').addEventListener('click', function () { chargerStats(); chargerPage(page); });

  chargerStats();
  chargerPage(1);
})();
