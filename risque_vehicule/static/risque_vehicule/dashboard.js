(function () {
  // Interrupteurs Mortels / Graves
  document.querySelectorAll(".bascule").forEach(function (groupe) {
    var cible = document.getElementById(groupe.dataset.cible);
    groupe.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        groupe.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
        if (cible) cible.dataset.mode = b.dataset.mode;
      });
    });
  });

  var el = document.getElementById("donnees");
  if (!el || typeof Chart === "undefined") return;
  var g = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var c = function (v) { return css.getPropertyValue(v).trim(); };

  Chart.defaults.font.family = c("--police");
  Chart.defaults.font.size = 13;
  Chart.defaults.color = "#5b6168";
  var grille = { color: "#e7e7e7" };
  var fr = function (v, d) { return Number(v).toFixed(d).replace(".", ","); };

  if (g.heure && document.getElementById("g-heure")) {
    new Chart(document.getElementById("g-heure"), {
      type: "line",
      data: {
        labels: g.heure.labels,
        datasets: [{
          label: "Accidents mortels (%)", data: g.heure.mortel, borderColor: c("--mortel"),
          backgroundColor: "rgba(220,60,61,.12)", fill: true, borderWidth: 2, pointRadius: 3,
          pointHoverRadius: 6, tension: .3,
        }],
      },
      options: {
        maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { label: function (x) { return "Mortels : " + fr(x.parsed.y, 2) + " %"; } } },
        },
        scales: { x: { grid: { display: false } }, y: { grid: grille, beginAtZero: true,
                  ticks: { callback: function (v) { return fr(v, 1) + " %"; } } } },
      },
    });
  }

  if (g.comparaison && document.getElementById("g-comparaison")) {
    var couleurs = [c("--bleu-autoroute"), c("--mortel"), "#00a888"];
    new Chart(document.getElementById("g-comparaison"), {
      type: "bar",
      data: {
        labels: g.comparaison.labels,
        datasets: g.comparaison.series.map(function (s, i) {
          return { label: s.nom, data: s.valeurs, backgroundColor: couleurs[i % 3], borderRadius: 4,
                   borderColor: "#fff", borderWidth: 2, maxBarThickness: 30 };
        }),
      },
      options: {
        maintainAspectRatio: false,
        plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } },
                   tooltip: { callbacks: { label: function (x) { return x.dataset.label + " : " + fr(x.parsed.y, 3); } } } },
        scales: { x: { grid: { display: false } }, y: { min: 0, max: 1, grid: grille } },
      },
    });
  }

  if (g.acp_variance && document.getElementById("g-acp")) {
    new Chart(document.getElementById("g-acp"), {
      data: {
        labels: g.acp_variance.labels,
        datasets: [
          { type: "bar", label: "Variance de l'axe (%)", data: g.acp_variance.pct,
            backgroundColor: c("--bleu-autoroute"), borderRadius: 4, maxBarThickness: 26 },
          { type: "line", label: "Variance cumulée (%)", data: g.acp_variance.cumul,
            borderColor: c("--mortel"), borderWidth: 2, pointRadius: 3, tension: .2 },
        ],
      },
      options: {
        maintainAspectRatio: false,
        plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } },
                   tooltip: { callbacks: { label: function (x) { return x.dataset.label + " : " + fr(x.parsed.y, 1); } } } },
        scales: { x: { grid: { display: false } }, y: { min: 0, max: 100, grid: grille } },
      },
    });
  }
})();
