(function () {
  // Onglets des matrices de confusion
  document.querySelectorAll(".onglets").forEach(function (g) {
    g.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        g.querySelectorAll("button").forEach(function (x) {
          x.setAttribute("aria-pressed", String(x === b));
          var o = document.getElementById(x.dataset.onglet);
          if (o) o.hidden = x !== b;
        });
      });
    });
  });
  // Tableaux validation / test
  document.querySelectorAll("[data-cible-periode] button").forEach(function (b, _, tous) {
    b.addEventListener("click", function () {
      tous.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      document.querySelectorAll(".tableau-prev").forEach(function (t) { t.hidden = t.dataset.periode !== b.dataset.periode; });
    });
  });

  var el = document.getElementById("donnees-gravite");
  if (!el || typeof Chart === "undefined") return;
  var d = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var col = function (v) { return css.getPropertyValue(v).trim(); };
  var fr = function (v, n) { return Number(v).toFixed(n).replace(".", ","); };
  Chart.defaults.font.family = col("--police");
  Chart.defaults.color = "#5b6168";
  var grille = { color: "#e7e7e7" };
  var BLEU = col("--bleu-autoroute"), ROUGE = col("--mortel");
  var legende = { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } };

  if (d.modeles && document.getElementById("g-classif")) {
    var couleurs = ["#9aa0a6", ROUGE, "#f47230", BLEU];
    new Chart(document.getElementById("g-classif"), {
      type: "bar",
      data: { labels: d.modeles.labels, datasets: d.modeles.series.map(function (s, i) {
        return { label: s.nom, data: s.v, backgroundColor: couleurs[i], borderRadius: 4, borderColor: "#fff",
                 borderWidth: 2, maxBarThickness: 30 };
      }) },
      options: { maintainAspectRatio: false, plugins: { legend: legende,
                 tooltip: { callbacks: { label: function (x) { return x.dataset.label + " : " + fr(100 * x.parsed.y, 0) + " %"; } } } },
                 scales: { x: { grid: { display: false } }, y: { min: 0, max: 1, grid: grille,
                           ticks: { callback: function (v) { return Math.round(v * 100) + " %"; } } } } },
    });
  }

  if (d.series && document.getElementById("g-prev")) {
    var g0 = Object.keys(d.series)[0];
    function jeux(g) {
      var s = d.series[g];
      return [
        { label: "Intervalle 2026", data: s.haut, borderColor: "transparent", backgroundColor: "rgba(220,60,61,.14)",
          pointRadius: 0, fill: "+1", spanGaps: false },
        { label: "_bas", data: s.bas, borderColor: "transparent", pointRadius: 0, fill: false },
        { label: "Réel", data: s.reel, borderColor: BLEU, borderWidth: 2, pointRadius: 0, tension: 0.2 },
        { label: "Prévision 2025 (test)", data: s.test, borderColor: "#f47230", borderWidth: 2, borderDash: [5, 4],
          pointRadius: 2, tension: 0.2 },
        { label: "Prévision 2026", data: s.prev, borderColor: ROUGE, borderWidth: 2.5, pointRadius: 3, tension: 0.2 },
      ];
    }
    var gp = new Chart(document.getElementById("g-prev"), {
      type: "line",
      data: { labels: d.series[g0].labels, datasets: jeux(g0) },
      options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
                 plugins: { legend: Object.assign({}, legende, { labels: Object.assign({}, legende.labels,
                              { filter: function (i) { return i.text !== "_bas"; } }) }),
                            tooltip: { filter: function (i) { return i.dataset.label !== "_bas" && i.parsed.y !== null; },
                                       callbacks: { label: function (x) { return x.dataset.label + " : " + Math.round(x.parsed.y).toLocaleString("fr-FR"); } } } },
                 scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } },
                           y: { grid: grille, beginAtZero: false } } },
    });
    function maj(g) {
      var s = d.series[g];
      gp.data.datasets = jeux(g);
      gp.update();
      document.getElementById("p-2026").textContent = s.tot_2026;
      document.getElementById("p-2026-lib").textContent = "accidents " + s.libelle.toLowerCase() + " prévus en 2026 ("
        + (s.hausse ? "+" : "") + s.evol + " % par rapport à 2025)";
      document.getElementById("p-modele").textContent = s.modele;
      var c = document.getElementById("constat-prev");
      c.innerHTML = "";
      c.appendChild(document.createTextNode("En 2026 : environ "));
      var st = document.createElement("strong");
      st.textContent = s.tot_2026 + " accidents " + s.libelle.toLowerCase();
      c.appendChild(st);
      c.appendChild(document.createTextNode(", contre " + s.tot_2025 + " en 2025. Pic attendu en " + s.pic + "."));
    }
    document.querySelectorAll("#bascule-gravite button").forEach(function (b, _, tous) {
      b.addEventListener("click", function () {
        tous.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        maj(b.dataset.gravite);
      });
    });
    maj(g0);
  }
})();
