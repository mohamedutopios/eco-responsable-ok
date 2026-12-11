// Calcul EcoIndex (méthode publique de GreenIT.fr / projet open source ecoindex)
// Entrées : nombre d'éléments du DOM, nombre de requêtes HTTP, poids transféré en Ko.
// Sortie : score 0-100, note A-G, estimations de gaz à effet de serre (gCO2e) et d'eau (cl) par page vue.
// Les estimations GES/eau sont des ordres de grandeur issus du modèle EcoIndex, pas des mesures.

const Q_DOM = [0, 47, 75, 159, 233, 298, 358, 417, 476, 537, 603, 674, 753, 843, 949, 1076, 1237, 1459, 1801, 2479, 594601];
const Q_REQ = [0, 2, 15, 25, 34, 42, 49, 56, 63, 70, 78, 86, 95, 105, 117, 130, 147, 170, 205, 281, 3920];
const Q_SIZE = [0, 1.37, 144.7, 319.53, 479.46, 631.97, 783.38, 937.91, 1098.62, 1265.47, 1448.32, 1648.27, 1876.08,
  2142.06, 2465.37, 2866.31, 3401.59, 4155.73, 5400.08, 8037.54, 223212.26];
const NOTES = [['A', 80], ['B', 70], ['C', 55], ['D', 40], ['E', 25], ['F', 10], ['G', 0]];

function quantile(q, v) {
  for (let i = 1; i < q.length; i++) {
    if (v < q[i]) return i - 1 + (v - q[i - 1]) / (q[i] - q[i - 1]);
  }
  return q.length - 1;
}

export function ecoindex(dom, requetes, poidsKo) {
  const brut = 100 - (5 * (3 * quantile(Q_DOM, dom) + 2 * quantile(Q_REQ, requetes) + quantile(Q_SIZE, poidsKo))) / 6;
  const score = Math.max(0, Math.round(brut));
  const note = (NOTES.find(([, seuil]) => score > seuil) || ['G'])[0];
  const ges = Math.round(100 * (2 + (2 * (50 - score)) / 100)) / 100;
  const eau = Math.round(100 * (3 + (3 * (50 - score)) / 100)) / 100;
  return { score, note, ges_g: ges, eau_cl: eau };
}
