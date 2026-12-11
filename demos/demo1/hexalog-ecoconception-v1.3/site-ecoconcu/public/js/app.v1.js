/* Version ÉCOCONÇUE — accueil
 * La vidéo n'est téléchargée que si l'utilisateur la demande (aucune lecture automatique).
 */
(function () {
  var bouton = document.getElementById('voir-video');
  if (!bouton) return;
  bouton.addEventListener('click', function () {
    var video = document.createElement('video');
    video.src = bouton.dataset.src;
    video.controls = true;
    video.preload = 'metadata';
    video.width = 640;
    video.height = 360;
    document.getElementById('zone-video').appendChild(video);
    bouton.remove();
    video.play();
  });
})();
