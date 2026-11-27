(function () {
  // Interrupteurs dérapage / sortie de route (barres HTML)
  document.querySelectorAll(".bascule[data-cible]").forEach(function (g) {
    var cible = document.getElementById(g.dataset.cible);
    g.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () {
        g.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        if (cible) cible.dataset.mode = b.dataset.mode;
      });
    });
  });

  var el = document.getElementById("donnees-conducteurs");
  if (!el || typeof Chart === "undefined") return;
  var d = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var col = function (v) { return css.getPropertyValue(v).trim(); };
  var fr = function (v, n) { return Number(v).toFixed(n).replace(".", ","); };
  Chart.defaults.font.family = col("--police");
  Chart.defaults.color = "#5b6168";
  var grille = { color: "#e7e7e7" };
  var BLEU = col("--bleu-autoroute"), ROUGE = col("--mortel"), ORANGE = "#f47230";
  var legende = { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } };

  if (d.choix_k && document.getElementById("g-k")) {
    new Chart(document.getElementById("g-k"), {
      type: "line",
      data: { labels: d.choix_k.k.map(function (k) { return "k=" + k; }),
              datasets: [{ label: "Silhouette", data: d.choix_k.silhouette, borderColor: BLEU, borderWidth: 2, tension: 0.2,
                           pointRadius: d.choix_k.k.map(function (k) { return k === 4 ? 7 : 3; }),
                           pointBackgroundColor: d.choix_k.k.map(function (k) { return k === 4 ? "#ffd200" : BLEU; }),
                           pointBorderColor: "#1c1f22" }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false },
                 tooltip: { callbacks: { label: function (x) { return "Silhouette : " + fr(x.parsed.y, 3); } } } },
                 scales: { x: { grid: { display: false } }, y: { grid: grille } } },
    });
  }
  if (d.acp && document.getElementById("g-acp")) {
    new Chart(document.getElementById("g-acp"), {
      type: "bar",
      data: { labels: d.acp.labels, datasets: [{ label: "Variance (%)", data: d.acp.pct, borderRadius: 3, maxBarThickness: 20,
              backgroundColor: d.acp.labels.map(function (_, i) { return i < 4 ? BLEU : "#c2c7cd"; }) }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } },
                 scales: { x: { grid: { display: false } }, y: { grid: grille, beginAtZero: true } } },
    });
  }
  if (d.age_sexe && document.getElementById("g-age")) {
    var mode = "derapage";
    var gAge = new Chart(document.getElementById("g-age"), {
      type: "bar",
      data: { labels: d.age_sexe.tranches.map(function (t) { return t + " ans"; }), datasets: [
        { label: "Hommes", data: d.age_sexe.derapage.hommes, backgroundColor: BLEU, borderRadius: 4, maxBarThickness: 28 },
        { label: "Femmes", data: d.age_sexe.derapage.femmes, backgroundColor: ORANGE, borderRadius: 4, maxBarThickness: 28 }] },
      options: { maintainAspectRatio: false, plugins: { legend: legende,
                 tooltip: { callbacks: { label: function (x) { return x.dataset.label + " : " + fr(x.parsed.y, 1) + " %"; } } } },
                 scales: { x: { grid: { display: false } }, y: { grid: grille, beginAtZero: true,
                           ticks: { callback: function (v) { return v + " %"; } } } } },
    });
    document.querySelectorAll("#bascule-age button").forEach(function (b) {
      b.addEventListener("click", function () {
        document.querySelectorAll("#bascule-age button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        mode = b.dataset.mode;
        gAge.data.datasets[0].data = d.age_sexe[mode].hommes;
        gAge.data.datasets[1].data = d.age_sexe[mode].femmes;
        gAge.update();
      });
    });
  }
  if (d.annees && document.getElementById("g-annees")) {
    new Chart(document.getElementById("g-annees"), {
      type: "line",
      data: { labels: d.annees.labels, datasets: [
        { label: "Dérapage (%)", data: d.annees.derapage, borderColor: ROUGE, borderWidth: 2, pointRadius: 0, tension: 0.2 },
        { label: "Sortie de route (%)", data: d.annees.sortie, borderColor: BLEU, borderWidth: 2, pointRadius: 0, tension: 0.2 }] },
      options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false }, plugins: { legend: legende },
                 scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 10 } }, y: { grid: grille, beginAtZero: true } } },
    });
  }
  if (d.deciles && document.getElementById("g-deciles")) {
    new Chart(document.getElementById("g-deciles"), {
      type: "bar",
      data: { labels: d.deciles.map(function (_, i) { return String(i + 1); }),
              datasets: [{ label: "Taux réel de dérapage (%)", data: d.deciles, borderRadius: 4, maxBarThickness: 30,
                           backgroundColor: d.deciles.map(function (_, i) { return i === d.deciles.length - 1 ? ROUGE : BLEU; }) }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false },
                 tooltip: { callbacks: { title: function (x) { return "Décile " + x[0].label; },
                                         label: function (x) { return fr(x.parsed.y, 1) + " % ont dérapé"; } } } },
                 scales: { x: { title: { display: true, text: "Décile de risque prédit" }, grid: { display: false } },
                           y: { grid: grille, beginAtZero: true, ticks: { callback: function (v) { return v + " %"; } } } } },
    });
  }
  if (d.roc && document.getElementById("g-roc")) {
    new Chart(document.getElementById("g-roc"), {
      type: "scatter",
      data: { datasets: [
        { label: "XGBoost", data: d.roc.map(function (p) { return { x: p[0], y: p[1] }; }), showLine: true,
          borderColor: BLEU, borderWidth: 2, pointRadius: 0 },
        { label: "Hasard", data: [{ x: 0, y: 0 }, { x: 1, y: 1 }], showLine: true, borderColor: "#9aa0a6",
          borderDash: [5, 4], borderWidth: 1.5, pointRadius: 0 }] },
      options: { maintainAspectRatio: false, plugins: { legend: legende },
                 scales: { x: { min: 0, max: 1, title: { display: true, text: "Taux de faux positifs" }, grid: grille },
                           y: { min: 0, max: 1, title: { display: true, text: "Taux de vrais positifs" }, grid: grille } } },
    });
  }
})();
