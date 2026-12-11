/* Version CLASSIQUE — suivi des expéditions
 * - télécharge les 2 000 expéditions avec TOUS leurs champs (contacts, historique, tarifs…) alors que
 *   le tableau n'en affiche que 8
 * - calcule les indicateurs côté navigateur
 * - affiche les 2 000 lignes d'un coup (DOM très volumineux)
 * - recharge l'intégralité toutes les 10 secondes, avec un paramètre anti-cache
 */
moment.locale('fr');
var LIBELLES = { en_preparation: 'En préparation', en_transit: 'En transit', en_livraison: 'En cours de livraison', livre: 'Livré', incident: 'Incident' };
var COULEURS = ['#ffc107', '#0d6efd', '#6f42c1', '#198754', '#dc3545'];
var graphique = null;

function afficher(expeditions) {
  var compte = _.countBy(expeditions, 'statut');
  var $k = $('#kpis').empty();
  $k.append('<div class="col-md-3"><div class="kpi"><div class="valeur">' + expeditions.length.toLocaleString('fr-FR') + '</div>Expéditions</div></div>');
  ['en_transit', 'en_livraison', 'incident'].forEach(function (s) {
    $k.append('<div class="col-md-3"><div class="kpi"><div class="valeur">' + (compte[s] || 0) + '</div>' + LIBELLES[s] + '</div></div>');
  });

  var codes = Object.keys(LIBELLES);
  var donnees = codes.map(function (c) { return compte[c] || 0; });
  if (graphique) { graphique.destroy(); }
  graphique = new Chart(document.getElementById('graphique-statuts'), {
    type: 'doughnut',
    data: { labels: codes.map(function (c) { return LIBELLES[c]; }), datasets: [{ data: donnees, backgroundColor: COULEURS }] },
    options: { animation: { duration: 1200 }, plugins: { legend: { position: 'bottom' } } }
  });

  var lignes = _.map(expeditions, function (e) {
    return '<tr><td>' + e.reference + '</td><td>' + _.escape(e.client.raison_sociale) + '</td><td>' + e.origine.site +
      '</td><td>' + e.destination.ville + '</td><td><span class="statut statut-' + e.statut + '">' + LIBELLES[e.statut] +
      '</span></td><td>' + moment(e.dates.livraison_prevue).format('dddd D MMMM YYYY') + '</td><td>' +
      _.round(_.sumBy(e.colis, 'poids_kg'), 1).toLocaleString('fr-FR') + ' kg</td><td>' + e.transporteur.nom + '</td></tr>';
  });
  $('#corps-tableau').html(lignes.join(''));
  $('#maj').text(moment().format('HH:mm:ss'));
}

function charger() {
  $.getJSON('api/expeditions.json?t=' + Date.now()).done(afficher);
}

$(function () {
  charger();
  setInterval(charger, 10000);
});
