// Série de checks d'écoconception appliqués à chaque page mesurée.
// Chaque check renvoie { ok: true | false | null, valeur: texte }. null = non mesuré.
// Les seuils sont des valeurs pédagogiques, inspirées des bonnes pratiques d'écoconception web
// et des familles du RGESN (Arcep, Arcom, ADEME). Ils sont modifiables ci-dessous.

export const SEUILS = {
  poidsKo: 1024,
  requetes: 40,
  dom: 600,
  notesEcoindex: ['A', 'B'],
  visiteRepeteePct: 10,
  imageLegacyKo: 10,
  ratioSurdimension: 1.5,
  polices: 2,
  inutilisePct: 50,
  apiKo: 50,
  inactiviteOctets: 1024,
  cpuInactiviteS: 1,
  chargement3gMs: 5000,
};

const ko = (o) => `${(o / 1024).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} Ko`;
const n = (v) => v.toLocaleString('fr-FR');
const fr = (v, d) => v.toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d });

export const CHECKS = [
  {
    id: 'C01', moment: 'V1', question: "Combien d'octets le visiteur télécharge-t-il pour afficher la page ?", methode: "Somme des octets reçus par le navigateur (fichiers et en-têtes, après compression), de l'ouverture de la page jusqu'à 3 s après la fin du chargement.",
    titre: 'Poids transféré de la page', famille: 'Contenus · Frontend', seuil: `≤ ${n(SEUILS.poidsKo)} Ko`,
    evaluer: (m) => ({ ok: m.poids_octets / 1024 <= SEUILS.poidsKo, valeur: ko(m.poids_octets) }),
  },
  {
    id: 'C02', moment: 'V1', question: 'Combien de fichiers le navigateur doit-il demander au serveur ?', methode: "Nombre de requêtes HTTP émises pendant la visite 1.",
    titre: 'Nombre de requêtes HTTP', famille: 'Frontend', seuil: `≤ ${SEUILS.requetes}`,
    evaluer: (m) => ({ ok: m.requetes <= SEUILS.requetes, valeur: n(m.requetes) }),
  },
  {
    id: 'C03', moment: 'V1', question: 'La page est-elle lourde à construire et à afficher pour le terminal ?', methode: "Nombre d'éléments HTML présents dans la page affichée (hors intérieur des icônes SVG, règle EcoIndex).",
    titre: 'Taille du DOM (éléments)', famille: 'UX/UI · Frontend', seuil: `≤ ${SEUILS.dom}`,
    evaluer: (m) => ({ ok: m.dom <= SEUILS.dom, valeur: n(m.dom) }),
  },
  {
    id: 'C04', moment: 'V1', question: 'Quelle note globale selon la méthode EcoIndex ?', methode: "Note calculée à partir des trois mesures précédentes : poids (C01), requêtes (C02) et éléments HTML (C03).",
    titre: 'Note EcoIndex', famille: 'Global', seuil: SEUILS.notesEcoindex.join(' ou '),
    evaluer: (m) => ({ ok: SEUILS.notesEcoindex.includes(m.ecoindex.note), valeur: `${m.ecoindex.note} (${m.ecoindex.score}/100)` }),
  },
  {
    id: 'C05', moment: 'V1', question: 'Le serveur compresse-t-il les fichiers texte avant de les envoyer ?', methode: "Pour chaque fichier HTML, CSS, JavaScript, JSON ou SVG de plus de 1 Ko : présence de l'en-tête Content-Encoding (gzip, br) dans la réponse.",
    titre: 'Compression HTTP des ressources texte', famille: 'Hébergement', seuil: '100 % compressées',
    evaluer: (m) => ({
      ok: m.compression.non_compressees.length === 0,
      valeur: `${m.compression.total - m.compression.non_compressees.length} / ${m.compression.total} compressées`,
    }),
  },
  {
    id: 'C06', moment: 'V1', question: 'Le navigateur peut-il garder les fichiers pour la prochaine visite ?', methode: "Pour chaque CSS, JavaScript, image, police et vidéo : en-tête Cache-Control avec une durée de conservation (max-age) et sans no-store.",
    titre: 'Cache navigateur des ressources statiques', famille: 'Hébergement', seuil: '100 % cachables',
    evaluer: (m) => ({
      ok: m.cache.sans_cache.length === 0,
      valeur: `${m.cache.total - m.cache.sans_cache.length} / ${m.cache.total} cachables`,
    }),
  },
  {
    id: 'C07', moment: 'V2', question: 'Que retélécharge un visiteur qui revient sur la page ?', methode: "Octets reçus quand le robot recharge la page en gardant son cache, comparés aux octets de la visite 1.",
    titre: 'Poids d\'une visite répétée', famille: 'Hébergement · Backend', seuil: `≤ ${SEUILS.visiteRepeteePct} % de la 1re visite`,
    evaluer: (m) => {
      const pct = m.poids_octets ? (m.visite_repetee.octets / m.poids_octets) * 100 : 0;
      return { ok: pct <= SEUILS.visiteRepeteePct, valeur: `${ko(m.visite_repetee.octets)} (${fr(pct, 1)} %)` };
    },
  },
  {
    id: 'C08', moment: 'V1', question: 'Les images sont-elles dans un format compressé moderne ?', methode: "Type de chaque image reçue : WebP, AVIF ou SVG attendus ; tout JPEG, PNG ou GIF de plus de 10 Ko est signalé.",
    titre: 'Formats d\'image adaptés (WebP, AVIF, SVG)', famille: 'Contenus', seuil: `0 JPEG/PNG/GIF > ${SEUILS.imageLegacyKo} Ko`,
    evaluer: (m) => ({ ok: m.images.formats_anciens.length === 0, valeur: `${m.images.formats_anciens.length} image(s) concernée(s)` }),
  },
  {
    id: 'C09', moment: 'V1', question: 'Les images sont-elles envoyées à la taille où elles sont affichées ?', methode: "Pour chaque image affichée : largeur du fichier comparée à la largeur à l'écran ; signalée si le fichier est plus de 1,5 fois trop large.",
    titre: 'Images non surdimensionnées', famille: 'Contenus', seuil: `ratio ≤ ${fr(SEUILS.ratioSurdimension, 1)}`,
    evaluer: (m) => ({ ok: m.images.surdimensionnees.length === 0, valeur: `${m.images.surdimensionnees.length} image(s) surdimensionnée(s)` }),
  },
  {
    id: 'C10', moment: 'V1', question: "Les images absentes du premier écran attendent-elles d'être utiles ?", methode: "Images situées sous le premier écran (ou masquées) déjà téléchargées alors qu'elles n'ont pas l'attribut loading=\"lazy\".",
    titre: 'Chargement différé des images hors écran', famille: 'Frontend', seuil: '0 image hors écran sans lazy loading',
    evaluer: (m) => ({ ok: m.images.hors_ecran_non_differees.length === 0, valeur: `${m.images.hors_ecran_non_differees.length} image(s)` }),
  },
  {
    id: 'C11', moment: 'V1', question: "Une vidéo se télécharge-t-elle sans que le visiteur l'ait demandée ?", methode: "Vidéos en lecture automatique dans la page et octets de vidéo reçus pendant la visite 1.",
    titre: 'Pas de vidéo en lecture automatique ni préchargée', famille: 'UX/UI · Contenus', seuil: '0 lecture auto, 0 octet vidéo',
    evaluer: (m) => ({
      ok: m.video.lecture_auto === 0 && m.video.octets === 0,
      valeur: `${m.video.lecture_auto} lecture(s) auto, ${ko(m.video.octets)}`,
    }),
  },
  {
    id: 'C12', moment: 'V1', question: 'Combien de fichiers de polices de caractères sont téléchargés ?', methode: "Nombre de fichiers de type police reçus pendant la visite 1.",
    titre: 'Fichiers de polices téléchargés', famille: 'UX/UI', seuil: `≤ ${SEUILS.polices}`,
    evaluer: (m) => ({ ok: m.polices <= SEUILS.polices, valeur: n(m.polices) }),
  },
  {
    id: 'C13', moment: 'V1', question: 'Quelle part du code JavaScript et CSS téléchargé sert réellement ?', methode: "Chromium trace le code JavaScript exécuté et les règles CSS appliquées ; on calcule la part du code téléchargé jamais utilisée.",
    titre: 'Code JS et CSS inutilisé', famille: 'Frontend', seuil: `≤ ${SEUILS.inutilisePct} %`,
    evaluer: (m) => ({
      ok: m.couverture.inutilise_pct <= SEUILS.inutilisePct,
      valeur: `${fr(m.couverture.inutilise_pct, 0)} % de ${ko(m.couverture.total_octets)}`,
    }),
  },
  {
    id: 'C14', moment: 'V1', question: "Combien de données l'application va-t-elle chercher pour s'afficher ?", methode: "Octets reçus par les appels de données lancés par le JavaScript de la page (fetch, XMLHttpRequest) pendant la visite 1.",
    titre: 'Données échangées via API au chargement', famille: 'Backend · Architecture', seuil: `≤ ${SEUILS.apiKo} Ko`,
    evaluer: (m) => ({ ok: m.api_octets / 1024 <= SEUILS.apiKo, valeur: ko(m.api_octets) }),
  },
  {
    id: 'C15', moment: 'P', question: "La page continue-t-elle à télécharger quand personne ne s'en sert ?", methode: "Le robot ne touche plus à la page pendant la pause et compte les octets et requêtes reçus.",
    titre: 'Trafic réseau en inactivité', famille: 'Architecture · Backend', seuil: `≤ ${ko(SEUILS.inactiviteOctets)}`,
    evaluer: (m) => ({
      ok: m.inactivite.octets <= SEUILS.inactiviteOctets,
      valeur: `${ko(m.inactivite.octets)} / ${m.inactivite.duree_s} s (${m.inactivite.requetes} req.)`,
    }),
  },
  {
    id: 'C16', moment: 'P', question: "La page fait-elle travailler le processeur quand personne ne s'en sert ?", methode: "Temps de calcul consommé par la page pendant la pause (indicateur TaskDuration de Chromium), ramené à 30 s.",
    titre: 'Activité CPU en inactivité (terminal)', famille: 'Frontend', seuil: `≤ ${SEUILS.cpuInactiviteS} s / 30 s`,
    evaluer: (m) => {
      const parTrente = (m.inactivite.cpu_s * 30) / m.inactivite.duree_s;
      return { ok: parTrente <= SEUILS.cpuInactiviteS, valeur: `${fr(parTrente, 2)} s / 30 s` };
    },
  },
  {
    id: 'C17', moment: 'V3', question: 'Combien de temps attend un visiteur sur une connexion 3G ?', methode: "Nouveau chargement, cache vide, débit bridé à 1,6 Mbit/s et 150 ms de latence ; chronomètre jusqu'à la fin du chargement (accueil) ou jusqu'à l'apparition de la 1re ligne du tableau (suivi).",
    titre: 'Page prête en 3G simulée', famille: 'UX/UI', seuil: `≤ ${SEUILS.chargement3gMs / 1000} s`,
    evaluer: (m) => (m.reseau_3g
      ? { ok: m.reseau_3g.pret_ms <= SEUILS.chargement3gMs, valeur: `${fr(m.reseau_3g.pret_ms / 1000, 1)} s` }
      : { ok: null, valeur: 'non mesuré' }),
  },
];

// Les quatre temps de la mesure, dans l'ordre où le robot les réalise pour chaque page
export const MOMENTS = {
  V1: 'Visite 1 — cache vide',
  P: 'Pause sans interaction',
  V2: 'Visite 2 — avec cache',
  V3: 'Visite 3 — 3G simulée',
};

export function evaluer(mesure) {
  return CHECKS.map((c) => ({
    id: c.id, titre: c.titre, question: c.question, methode: c.methode, moment: MOMENTS[c.moment],
    famille: c.famille, seuil: c.seuil, ...c.evaluer(mesure),
  }));
}
