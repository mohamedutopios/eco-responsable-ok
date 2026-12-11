/* Version CLASSIQUE — pratiques courantes mais coûteuses, volontairement conservées pour la démonstration :
 * - jQuery, lodash, moment (toutes les langues) et Chart.js chargés sur toutes les pages
 * - les 12 actualités complètes (textes intégraux, biographies) téléchargées pour n'en afficher que 6, en résumé
 * - « ticker » qui interroge le serveur toutes les 10 secondes, même si rien ne change
 * - compteurs animés et carrousel automatique
 */
moment.locale('fr');

function chargerActualites() {
  return $.getJSON('api/actualites.json?t=' + Date.now());
}

function afficherActualites(actus) {
  var $liste = $('#liste-actus').empty();
  _.take(_.orderBy(actus, ['date'], ['desc']), 6).forEach(function (a) {
    $liste.append(
      '<div class="col-md-4"><div class="card actu h-100">' +
      '<img src="' + a.image.replace(/^\//, '') + '" class="card-img-top" alt="">' +
      '<div class="card-body"><small class="text-muted"><i class="fa-regular fa-calendar"></i> ' +
      moment(a.date).format('dddd D MMMM YYYY') + '</small>' +
      '<h3 class="h5 mt-2">' + _.escape(a.titre) + '</h3>' +
      '<p class="resume">' + _.escape(a.contenu) + '</p></div></div></div>'
    );
  });
}

function rafraichirTicker() {
  chargerActualites().done(function (actus) {
    var derniere = _.maxBy(actus, 'date');
    $('#ticker-texte').text(moment(derniere.date).fromNow() + ' — ' + derniere.titre);
  });
}

function animerCompteurs() {
  $('.compteur').each(function () {
    var $c = $(this);
    $({ v: 0 }).animate({ v: $c.data('cible') }, {
      duration: 2500,
      step: function (now) { $c.text(Math.round(now).toLocaleString('fr-FR')); }
    });
  });
}

$(function () {
  chargerActualites().done(afficherActualites);
  rafraichirTicker();
  setInterval(rafraichirTicker, 10000);
  animerCompteurs();
});
