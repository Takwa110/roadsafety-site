/* Fond de carte commun à toutes les cartes du site.
 *
 * 1. Essaie plusieurs fournisseurs de tuiles, sans clé, et passe au suivant si le premier ne répond pas.
 *    OpenStreetMap n'est PAS utilisé : ses serveurs bloquent les sites lancés en local (image « Access blocked »,
 *    que le navigateur affiche comme une tuile normale, donc impossible à détecter).
 * 2. Si aucun ne répond (pas d'internet, réseau filtré), les données restent affichées sur un fond uni,
 *    avec le nom des grandes villes pour se repérer.
 * 3. Si Leaflet lui-même n'a pas pu être chargé, chaque carte affiche un message clair au lieu d'un cadre vide.
 */
(function () {
  var SOURCES = [
    { url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      noms: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
      opt: { maxZoom: 16, attribution: "Fond &copy; Esri, &copy; contributeurs OpenStreetMap" } },
    { url: "https://tiles.stadiamaps.com/tiles/alidade_smooth/{z}/{x}/{y}.png",
      opt: { maxZoom: 16, attribution: "&copy; Stadia Maps, &copy; OpenMapTiles, &copy; contributeurs OpenStreetMap" } },
  ];
  var VILLES = [["Londres", 51.507, -0.128], ["Birmingham", 52.486, -1.89], ["Manchester", 53.48, -2.24],
    ["Leeds", 53.8, -1.55], ["Liverpool", 53.41, -2.98], ["Newcastle", 54.98, -1.61], ["Glasgow", 55.86, -4.25],
    ["Édimbourg", 55.95, -3.19], ["Cardiff", 51.48, -3.18], ["Bristol", 51.45, -2.59], ["Sheffield", 53.38, -1.47],
    ["Nottingham", 52.95, -1.15], ["Southampton", 50.9, -1.4], ["Plymouth", 50.38, -4.14], ["Norwich", 52.63, 1.3],
    ["Aberdeen", 57.15, -2.09], ["Inverness", 57.48, -4.22]];

  function villes(carte) {
    var groupe = L.layerGroup();
    VILLES.forEach(function (v) {
      L.marker([v[1], v[2]], { interactive: false, keyboard: false,
        icon: L.divIcon({ className: "etiquette-ville", html: "<span>" + v[0] + "</span>", iconSize: null }) })
        .addTo(groupe);
    });
    groupe.addTo(carte);
  }

  window.fondCarte = function (carte) {
    var i = 0, couche = null, noms = null;
    function essayer() {
      if (couche) carte.removeLayer(couche);
      if (noms) carte.removeLayer(noms);
      couche = noms = null;
      if (i >= SOURCES.length) {                 // aucun fournisseur : fond uni + villes
        carte.getContainer().classList.add("sans-fond");
        villes(carte);
        return;
      }
      var s = SOURCES[i], erreurs = 0, chargees = 0;
      couche = L.tileLayer(s.url, s.opt);
      couche.on("tileload", function () { chargees++; });
      couche.on("tileerror", function () {
        erreurs++;
        if (erreurs >= 3 && chargees === 0) { i++; essayer(); }
      });
      couche.addTo(carte);
      if (s.noms) {                              // noms des villes au-dessus des données, sans les masquer
        if (!carte.getPane("noms")) {
          carte.createPane("noms");
          carte.getPane("noms").style.zIndex = 450;
          carte.getPane("noms").style.pointerEvents = "none";
        }
        noms = L.tileLayer(s.noms, { maxZoom: 16, pane: "noms", opacity: 0.85 }).addTo(carte);
      }
    }
    essayer();
    // délai de sécurité : rien n'a répondu au bout de 6 s (réseau qui bloque sans erreur)
    setTimeout(function () {
      var cont = carte.getContainer();
      if (!cont.querySelector(".leaflet-tile-loaded") && !cont.classList.contains("sans-fond")) {
        i = SOURCES.length; essayer();
      }
    }, 6000);
  };

  /* Fait défiler la page jusqu'à un élément (carte, graphique) s'il n'est pas entièrement visible :
     utile quand un clic plus haut dans la page change ce qu'il affiche. */
  window.amenerEnVue = function (el) {
    if (!el) return;
    var r = el.getBoundingClientRect(), entete0 = document.querySelector(".entete");
    var haut = entete0 ? entete0.getBoundingClientRect().bottom : 0;
    if (r.top >= haut && r.bottom <= window.innerHeight) return;           // déjà entièrement visible
    var doux = !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    var entete = document.querySelector(".entete");
    var marge = (entete ? entete.getBoundingClientRect().height : 0) + 16;   // sous l'en-tête fixe
    window.scrollTo({ top: window.scrollY + r.top - marge, behavior: doux ? "smooth" : "auto" });
  };

  window.addEventListener("load", function () {
    if (typeof L !== "undefined") return;
    document.querySelectorAll(".carte").forEach(function (c) {
      c.classList.add("carte-absente");
      c.innerHTML = "<p>La carte n'a pas pu se charger : la bibliothèque Leaflet vient d'internet. "
        + "Vérifiez la connexion, puis rechargez la page (Ctrl + F5).</p>";
    });
  });
})();
