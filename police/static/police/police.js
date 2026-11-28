(function () {
  var el = document.getElementById("donnees-police");
  if (!el) return;
  var d = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var col = function (v) { return css.getPropertyValue(v).trim(); };
  var fr = function (v, n) { return Number(v).toFixed(n).replace(".", ","); };
  var UK = [[49.9, -6.5], [58.7, 1.8]];
  var aLeaflet = typeof L !== "undefined";

  function carte(id) {
    var c = L.map(id, { scrollWheelZoom: false, zoomSnap: 0.5, minZoom: 5, preferCanvas: true,
                        maxBounds: [[47.5, -12], [61.5, 5]], maxBoundsViscosity: 0.8 });
    fondCarte(c);
    c.fitBounds(UK);
    return c;
  }

  // ------------------------------------------------ DS 7.1 : carte des profils
  if (aLeaflet && d.points && document.getElementById("carte-profils")) {
    var cp = carte("carte-profils");
    var marques = d.points.map(function (p) {
      return L.circleMarker([p[0], p[1]], { radius: 2, stroke: false, fillColor: "#8a9097", fillOpacity: 0.35 })
        .addTo(cp);
    });
    var boutons = document.querySelectorAll(".profil");
    function choisir(k) {
      var n = 0;
      marques.forEach(function (m, i) {
        var actif = d.points[i][2] === k;
        if (actif) n++;
        m.setStyle(actif ? { fillColor: col("--mortel"), fillOpacity: 0.85, radius: 3 }
                         : { fillColor: "#8a9097", fillOpacity: 0.18, radius: 2 });
        if (actif) m.bringToFront();
      });
      boutons.forEach(function (b) { b.setAttribute("aria-pressed", String(Number(b.dataset.cluster) === k)); });
      var bouton = document.querySelector(".profil[data-cluster='" + k + "']");
      document.getElementById("legende-profils").textContent =
        "Profil " + (bouton ? bouton.dataset.num : k) + " en rouge (" + n + " collisions de l'échantillon) ; les autres en gris. "
        + "Les points rouges couvrent tout le pays : le profil dépend du moment et de la météo, pas du lieu.";
    }
    boutons.forEach(function (b) {
      b.addEventListener("click", function () {
        choisir(Number(b.dataset.cluster));
        var el = document.getElementById("carte-profils"), r = el.getBoundingClientRect();
        var entete = document.querySelector(".entete"), haut = entete ? entete.getBoundingClientRect().bottom : 0;
        if (r.top < haut || r.bottom > window.innerHeight) {      // carte hors de l'écran (petit écran) : on y va
          window.scrollTo({ top: window.scrollY + r.top - haut - 16, behavior: "smooth" });
        }
      });
    });
    if (boutons.length) choisir(Number(boutons[0].dataset.cluster));
  }

  // ------------------------------------------------ carte du taux de présence
  if (aLeaflet && d.grille && document.getElementById("carte-grille")) {
    var cg = carte("carte-grille");
    var min = 38, max = 98;
    function teinte(t) {
      var a = Math.max(0, Math.min(1, (t - min) / (max - min)));
      var c0 = [231, 240, 251], c1 = [13, 79, 158];
      return "rgb(" + c0.map(function (v, i) { return Math.round(v + (c1[i] - v) * a); }).join(",") + ")";
    }
    d.grille.forEach(function (g) {
      L.rectangle([[g[0] - 0.125, g[1] - 0.125], [g[0] + 0.125, g[1] + 0.125]],
        { color: "#ffffff", weight: 1, fillColor: teinte(g[2]), fillOpacity: 0.85 })
        .bindTooltip(fr(g[2], 1) + " % de présence policière<br>" + g[3].toLocaleString("fr-FR") + " collisions")
        .addTo(cg);
    });
  }

  // ------------------------------------------------ graphiques
  if (typeof Chart !== "undefined") {
    Chart.defaults.font.family = col("--police");
    Chart.defaults.color = "#5b6168";
    var grille = { color: "#e7e7e7" };

    if (d.choix_k && document.getElementById("g-silhouette")) {
      new Chart(document.getElementById("g-silhouette"), {
        type: "line",
        data: { labels: d.choix_k.k.map(function (k) { return "k=" + k; }),
                datasets: [{ label: "Silhouette", data: d.choix_k.silhouette, borderColor: col("--bleu-autoroute"),
                             borderWidth: 2, tension: 0.2,
                             pointRadius: d.choix_k.k.map(function (k) { return k === d.choix_k.retenu ? 7 : 3; }),
                             pointBackgroundColor: d.choix_k.k.map(function (k) { return k === d.choix_k.retenu ? "#ffd200" : col("--bleu-autoroute"); }),
                             pointBorderColor: "#1c1f22" }] },
        options: { maintainAspectRatio: false, plugins: { legend: { display: false },
                   tooltip: { callbacks: { label: function (x) { return "Silhouette : " + fr(x.parsed.y, 3); } } } },
                   scales: { x: { grid: { display: false } }, y: { grid: grille } } },
      });
    }
    if (d.acp && document.getElementById("g-eboulis")) {
      new Chart(document.getElementById("g-eboulis"), {
        data: { labels: d.acp.labels, datasets: [
          { type: "bar", label: "Valeur propre", data: d.acp.vp, borderRadius: 3, maxBarThickness: 22,
            backgroundColor: d.acp.vp.map(function (v) { return v > 1 ? col("--bleu-autoroute") : "#c2c7cd"; }) },
          { type: "line", label: "λ = 1 (Kaiser)", data: d.acp.vp.map(function () { return 1; }),
            borderColor: col("--mortel"), borderDash: [6, 4], borderWidth: 2, pointRadius: 0 }] },
        options: { maintainAspectRatio: false,
                   plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } } },
                   scales: { x: { grid: { display: false } }, y: { grid: grille, beginAtZero: true } } },
      });
    }
    if (d.heure && document.getElementById("g-heure")) {
      new Chart(document.getElementById("g-heure"), {
        type: "line",
        data: { labels: d.heure.labels, datasets: [{ label: "Présence policière (%)", data: d.heure.taux,
                borderColor: col("--bleu-autoroute"), backgroundColor: "rgba(13,79,158,.10)", fill: true,
                borderWidth: 2, pointRadius: 3, tension: 0.3 }] },
        options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
                   plugins: { legend: { display: false },
                              tooltip: { callbacks: { label: function (x) { return fr(x.parsed.y, 1) + " % avec un policier"; } } } },
                   scales: { x: { grid: { display: false } }, y: { min: 50, max: 90, grid: grille,
                             ticks: { callback: function (v) { return v + " %"; } } } } },
      });
    }
    if (d.modeles_graph && document.getElementById("g-modeles")) {
      new Chart(document.getElementById("g-modeles"), {
        type: "bar",
        data: { labels: d.modeles_graph.labels, datasets: [
          { label: "AUC test", data: d.modeles_graph.auc, backgroundColor: col("--bleu-autoroute"), borderRadius: 4, maxBarThickness: 26 },
          { label: "AUC entraînement", data: d.modeles_graph.auc_train, backgroundColor: "#f47230", borderRadius: 4, maxBarThickness: 26 }] },
        options: { maintainAspectRatio: false,
                   plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } },
                              tooltip: { callbacks: { label: function (x) { return x.dataset.label + " : " + fr(x.parsed.y, 3); } } } },
                   scales: { x: { grid: { display: false } }, y: { min: 0.5, max: 0.9, grid: grille } } },
      });
    }
  }

  // ------------------------------------------------ simulateur
  var form = document.getElementById("form-police");
  if (!form) return;
  var minuterie = null, n = 0;
  function estimer() {
    clearTimeout(minuterie);
    minuterie = setTimeout(function () {
      var k = ++n;
      fetch(form.dataset.api, { method: "POST", body: new FormData(form) })
        .then(function (r) { return r.json(); })
        .then(function (r) {
          if (k !== n) return;
          document.getElementById("p-police").textContent = fr(r.proba, 0) + " %";
          document.getElementById("p-barre").style.width = r.proba + "%";
          var niv = r.proba >= 80 ? ["faible", "▲", "Très probable"]
                  : r.proba >= 55 ? ["moyen", "●", "Probable"] : ["eleve", "▼", "Peu probable"];
          var st = document.getElementById("p-statut");
          st.className = "statut " + niv[0];
          document.getElementById("p-icone").textContent = niv[1];
          document.getElementById("p-texte").textContent = niv[2];
          document.getElementById("p-force").textContent = r.force
            ? "Pour la force « " + r.force + " », la police vient en moyenne dans " + fr(r.taux_force, 1) + " % des collisions."
            : "";
        })
        .catch(function () {});
    }, 150);
  }
  form.addEventListener("input", function (e) {
    if (e.target.type === "range") e.target.nextElementSibling.textContent = e.target.value;
    estimer();
  });
  estimer();
})();
