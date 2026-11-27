(function () {
  var el = document.getElementById("donnees-carte");
  if (!el) return;
  var d = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var ROUGE = css.getPropertyValue("--mortel").trim() || "#dc3c3d";
  var fr = function (v, n) { return Number(v).toFixed(n).replace(".", ","); };
  var UK = [[49.9, -6.5], [58.7, 1.8]];
  // Bouton pour recentrer la carte sur le Royaume-Uni
  var Recentrer = (typeof L !== "undefined" && L.Control) ? L.Control.extend({
    options: { position: "topright" },
    onAdd: function (carte) {
      var b = L.DomUtil.create("button", "recentrer");
      b.type = "button"; b.textContent = "Tout le Royaume-Uni";
      L.DomEvent.on(b, "click", function (e) { L.DomEvent.stop(e); carte.fitBounds(UK); });
      return b;
    },
  }) : null;

  function nouvelleCarte(id) {
    var c = L.map(id, { scrollWheelZoom: false, zoomSnap: 0.5, minZoom: 5,
                        maxBounds: [[47.5, -12], [61.5, 5]], maxBoundsViscosity: 0.8 });
    fondCarte(c);
    c.fitBounds(UK);
    if (Recentrer) new Recentrer().addTo(c);
    return c;
  }

  // ------------------------------------------------ carte des hotspots
  if (typeof L !== "undefined" && d.hotspots && document.getElementById("carte-hotspots")) {
    var carte = nouvelleCarte("carte-hotspots");
    var maxD = Math.max.apply(null, d.hotspots.map(function (h) { return h.densite; })) || 1;
    var cercles = {};
    d.hotspots.slice().reverse().forEach(function (h) {
      var intensite = 0.15 + 0.6 * Math.sqrt(h.densite / maxD);
      var c = L.circle([h.lat, h.lon], {
        radius: h.rayon_km * 1000, color: ROUGE, weight: h.rang <= 10 ? 2 : 1,
        fillColor: ROUGE, fillOpacity: intensite,
      }).addTo(carte);
      c.bindTooltip("<strong>" + h.lieu + "</strong> (zone n°" + h.rang + ")<br>" + h.ksi_an +
        " accidents graves par an, dont " + h.mortels_an + " mortels<br>" + fr(h.taux_ksi, 1) +
        " % des accidents y sont graves");
      cercles[h.id] = c;
      if (h.rang <= 10) {
        L.marker([h.lat, h.lon], { icon: L.divIcon({ className: "", html: '<div class="badge-hotspot">' + h.rang + "</div>",
          iconSize: [24, 24], iconAnchor: [12, 12] }) }).addTo(carte).bindTooltip(h.lieu);
      }
    });
    document.querySelectorAll(".classement li").forEach(function (li) {
      li.addEventListener("click", function () {
        var c = cercles[li.dataset.hotspot];
        if (c) { carte.flyToBounds(c.getBounds().pad(1.5), { duration: 0.8 }); c.openTooltip(); }
      });
    });
  }

  // ------------------------------------------------ patrouilles
  if (!d.patrouilles) return;
  var plan = d.patrouilles;
  var curseur = document.getElementById("nb-patrouilles");
  var sortie = document.getElementById("nb-sortie");
  var carteP = (typeof L !== "undefined") ? nouvelleCarte("carte-patrouilles") : null;
  var couche = carteP ? L.layerGroup().addTo(carteP) : null;
  if (carteP && d.hotspots) {
    d.hotspots.forEach(function (h) {
      L.circleMarker([h.lat, h.lon], { radius: 4, color: "#8a9097", weight: 1, fillOpacity: 0.5 }).addTo(carteP);
    });
  }

  var graphique = null;
  if (typeof Chart !== "undefined" && document.getElementById("g-couverture")) {
    Chart.defaults.font.family = css.getPropertyValue("--police").trim();
    graphique = new Chart(document.getElementById("g-couverture"), {
      type: "line",
      data: {
        labels: plan.map(function (p) { return p.rang; }),
        datasets: [{
          label: "Couverture cumulée (%)", data: plan.map(function (p) { return p.cumul; }),
          borderColor: css.getPropertyValue("--bleu-autoroute").trim(), borderWidth: 2, tension: 0.2,
          pointRadius: plan.map(function () { return 0; }), pointBackgroundColor: "#ffd200",
          pointBorderColor: "#1c1f22", pointBorderWidth: 2,
        }],
      },
      options: {
        maintainAspectRatio: false, animation: false,
        plugins: { legend: { display: false },
                   tooltip: { callbacks: { title: function (x) { return x[0].label + " patrouilles"; },
                                           label: function (x) { return fr(x.parsed.y, 1) + " % des accidents graves couverts"; } } } },
        scales: { x: { title: { display: true, text: "Nombre de patrouilles" }, grid: { display: false } },
                  y: { beginAtZero: true, title: { display: true, text: "% couverts" }, grid: { color: "#e7e7e7" } } },
      },
    });
  }

  function maj() {
    var n = parseInt(curseur.value, 10);
    sortie.textContent = n;
    var p = plan[n - 1];
    document.getElementById("stat-couverture").textContent = fr(p.cumul, 1) + " %";
    var ksi = plan.slice(0, n).reduce(function (s, x) { return s + x.ksi_an; }, 0);
    document.getElementById("stat-ksi").textContent = Math.round(ksi).toLocaleString("fr-FR");

    document.querySelectorAll("#table-plan tbody tr").forEach(function (tr) {
      tr.classList.toggle("cache", parseInt(tr.dataset.rang, 10) > n);
    });

    if (couche) {
      couche.clearLayers();
      var parLieu = {};
      plan.slice(0, n).forEach(function (x) {
        var k = x.lat + "," + x.lon;
        (parLieu[k] = parLieu[k] || { lat: x.lat, lon: x.lon, lieu: x.lieu, items: [] }).items.push(x);
      });
      Object.keys(parLieu).forEach(function (k) {
        var g = parLieu[k];
        var nums = g.items.map(function (x) { return "P" + x.rang; }).join(" ");
        var detail = g.items.map(function (x) { return "P" + x.rang + " : " + x.creneau + ", " + x.jours.toLowerCase(); }).join("<br>");
        L.marker([g.lat, g.lon], { icon: L.divIcon({ className: "", html: '<div class="badge-patrouille">' + nums + "</div>",
          iconAnchor: [10, 10] }) }).bindTooltip("<strong>" + g.lieu + "</strong><br>" + detail).addTo(couche);
      });
    }
    if (graphique) {
      graphique.data.datasets[0].pointRadius = plan.map(function (_, i) { return i === n - 1 ? 7 : 0; });
      graphique.update();
    }
  }
  curseur.addEventListener("input", maj);
  maj();
})();
