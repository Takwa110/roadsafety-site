(function () {
  var el = document.getElementById("donnees-conditions");
  if (!el) return;
  var d = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var col = function (v) { return css.getPropertyValue(v).trim(); };
  var fr = function (v, n) { return Number(v).toFixed(n).replace(".", ","); };
  var UK = [[49.9, -6.5], [58.7, 1.8]];

  // ------------------------------------------------ carte 0,1°
  var carte = null;
  if (typeof L !== "undefined" && d.grille && document.getElementById("carte-conditions")) {
    carte = L.map("carte-conditions", { scrollWheelZoom: false, zoomSnap: 0.5, minZoom: 5, preferCanvas: true,
                                        maxBounds: [[47.5, -12], [61.5, 5]], maxBoundsViscosity: 0.8 });
    fondCarte(carte);
    carte.fitBounds(UK);
    var Recentrer = L.Control.extend({ options: { position: "topright" }, onAdd: function () {
      var b = L.DomUtil.create("button", "recentrer"); b.type = "button"; b.textContent = "Tout le Royaume-Uni";
      L.DomEvent.on(b, "click", function (e) { L.DomEvent.stop(e); carte.fitBounds(UK); }); return b; } });
    carte.addControl(new Recentrer());

    var rouge = [220, 60, 61], bleu = [13, 79, 158], clair = [243, 244, 241];
    function melange(c1, a) {
      a = Math.max(0, Math.min(1, a));
      return "rgb(" + clair.map(function (v, i) { return Math.round(v + (c1[i] - v) * a); }).join(",") + ")";
    }
    var h = 0.05;
    var cases = d.grille.map(function (g) {
      return L.rectangle([[g[0] - h, g[1] - h], [g[0] + h, g[1] + h]], { weight: 0, fillOpacity: 0.85 })
        .bindTooltip("<strong>" + fr(g[3], 1) + " %</strong> d'accidents graves<br>"
                     + g[2].toLocaleString("fr-FR") + " collisions").addTo(carte);
    });
    function vue(v) {
      cases.forEach(function (r, i) {
        var g = d.grille[i];
        r.setStyle({ fillColor: v === "taux" ? melange(rouge, (g[3] - 10) / 40)
                                             : melange(bleu, Math.log10(g[2] / 30) / Math.log10(20000 / 30)) });
      });
      var leg = document.getElementById("legende-carte");
      leg.innerHTML = v === "taux"
        ? "<span>10 %</span><span class=\"degrade\"></span><span>50 % d'accidents graves</span>"
        : "<span>30</span><span class=\"degrade bleu\"></span><span>19 000 collisions (échelle log)</span>";
      document.querySelectorAll("[data-vue]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.vue === v)); });
    }
    document.querySelectorAll("[data-vue]").forEach(function (b) { b.addEventListener("click", function () { vue(b.dataset.vue); }); });
    vue("taux");
    document.querySelectorAll(".classement.mailles li").forEach(function (li) {
      function aller() { carte.setView([Number(li.dataset.lat), Number(li.dataset.lon)], 8); }
      li.addEventListener("click", aller);
      li.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); aller(); } });
    });
  }

  // ------------------------------------------------ importance : par variable / par modalité
  document.querySelectorAll("[data-imp]").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll("[data-imp]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      document.getElementById("imp-groupe").hidden = b.dataset.imp !== "groupe";
      document.getElementById("imp-fine").hidden = b.dataset.imp !== "fine";
    });
  });

  // ------------------------------------------------ graphiques
  if (typeof Chart !== "undefined") {
    Chart.defaults.font.family = col("--police");
    Chart.defaults.color = "#5b6168";
    var grille = { color: "#e7e7e7" };
    var teintes = [col("--mortel"), col("--bleu-autoroute"), col("--vert-route"), "#f47230", "#8a5cc2"];

    if (d.vitesse_graph && document.getElementById("g-vitesse")) {
      new Chart(document.getElementById("g-vitesse"), {
        type: "line",
        data: { labels: d.vitesse_graph.labels, datasets: d.vitesse_graph.series.map(function (s, i) {
          return { label: s.nom, data: s.valeurs, borderColor: teintes[i], backgroundColor: teintes[i],
                   borderWidth: i === 0 ? 3 : 2, pointRadius: 4, pointBorderColor: "#fff", pointBorderWidth: 2,
                   tension: 0.25, spanGaps: false };
        }) },
        options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
                   plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } },
                              tooltip: { callbacks: { label: function (x) {
                                return x.parsed.y == null ? null : x.dataset.label + " : " + fr(x.parsed.y, 1) + " % graves"; } } } },
                   scales: { x: { grid: { display: false } },
                             y: { min: 10, max: 40, grid: grille, ticks: { callback: function (v) { return v + " %"; } } } } },
      });
    }
    if (d.acp && document.getElementById("g-eboulis")) {
      new Chart(document.getElementById("g-eboulis"), {
        data: { labels: d.acp.labels, datasets: [
          { type: "bar", label: "Valeur propre", data: d.acp.vp, borderRadius: 3, maxBarThickness: 22, yAxisID: "y",
            backgroundColor: d.acp.vp.map(function (v) { return v > 1 ? col("--bleu-autoroute") : "#c2c7cd"; }) },
          { type: "line", label: "Variance cumulée (%)", data: d.acp.cumul, yAxisID: "y2", hidden: true,
            borderColor: col("--vert-route"), borderWidth: 2, pointRadius: 2 },
          { type: "line", label: "λ = 1 (Kaiser)", data: d.acp.vp.map(function () { return 1; }), yAxisID: "y",
            borderColor: col("--mortel"), borderDash: [6, 4], borderWidth: 2, pointRadius: 0 }] },
        options: { maintainAspectRatio: false,
                   plugins: { legend: { position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12 } } },
                   scales: { x: { grid: { display: false } }, y: { grid: grille, beginAtZero: true },
                             y2: { display: false, min: 0, max: 100 } } },
      });
    }
    if (d.acp && document.getElementById("g-cercle")) {
      var cercle = {
        id: "cercle",
        beforeDatasetsDraw: function (c) {
          var x = c.scales.x, y = c.scales.y, ctx = c.ctx;
          ctx.save();
          ctx.strokeStyle = "#c2c7cd"; ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.ellipse(x.getPixelForValue(0), y.getPixelForValue(0), x.getPixelForValue(1) - x.getPixelForValue(0),
                      y.getPixelForValue(0) - y.getPixelForValue(1), 0, 0, 2 * Math.PI);
          ctx.stroke();
          ctx.strokeStyle = col("--bleu-autoroute"); ctx.lineWidth = 1.5;
          d.acp.cercle.forEach(function (v) {
            ctx.beginPath(); ctx.moveTo(x.getPixelForValue(0), y.getPixelForValue(0));
            ctx.lineTo(x.getPixelForValue(v.x), y.getPixelForValue(v.y)); ctx.stroke();
          });
          ctx.restore();
        },
        afterDatasetsDraw: function (c) {
          var x = c.scales.x, y = c.scales.y, ctx = c.ctx;
          ctx.save(); ctx.font = "600 11px " + col("--police"); ctx.fillStyle = "#1c1f22";
          d.acp.cercle.forEach(function (v) {
            if (Math.hypot(v.x, v.y) < 0.3) return;            // variables mal représentées : pas d'étiquette
            ctx.textAlign = v.x >= 0 ? "left" : "right";
            ctx.fillText(v.nom, x.getPixelForValue(v.x) + (v.x >= 0 ? 6 : -6), y.getPixelForValue(v.y) + 4);
          });
          ctx.restore();
        },
      };
      new Chart(document.getElementById("g-cercle"), {
        type: "scatter",
        data: { datasets: [{ data: d.acp.cercle.map(function (v) { return { x: v.x, y: v.y, nom: v.nom }; }),
                             pointRadius: 4, pointBackgroundColor: col("--bleu-autoroute") }] },
        options: { maintainAspectRatio: true, aspectRatio: 1,
                   plugins: { legend: { display: false },
                              tooltip: { callbacks: { label: function (x) {
                                return x.raw.nom + " (" + fr(x.raw.x, 2) + " ; " + fr(x.raw.y, 2) + ")"; } } } },
                   scales: { x: { min: -1, max: 1, grid: grille, title: { display: true, text: "PC1" } },
                             y: { min: -1, max: 1, grid: grille, title: { display: true, text: "PC2" } } } },
        plugins: [cercle],
      });
    }
  }

  // ------------------------------------------------ simulateur
  var form = document.getElementById("form-conditions");
  if (!form) return;
  var minuterie = null, n = 0;
  var POS = function (p) { return Math.max(2, Math.min(98, (p - 0.30) / (0.75 - 0.30) * 100)); };
  function estimer() {
    clearTimeout(minuterie);
    minuterie = setTimeout(function () {
      var k = ++n;
      fetch(form.dataset.api, { method: "POST", body: new FormData(form) })
        .then(function (r) { return r.json(); })
        .then(function (r) {
          if (k !== n) return;
          document.getElementById("c-triangle").dataset.niveau = r.cle;
          document.getElementById("c-niveau").textContent = r.niveau;
          document.getElementById("c-curseur").style.left = POS(r.proba) + "%";
          document.getElementById("c-phrase").innerHTML = "Dans ces conditions, environ <strong>" + r.cal_fr
            + " %</strong> des accidents seraient graves ou mortels.";
          document.getElementById("c-brut").textContent = "Probabilité brute du modèle : " + r.proba_fr
            + ". Sur le jeu de test, " + r.taux_obs + " % des accidents classés « " + r.niveau + " » étaient graves.";
          var ul = document.getElementById("c-leviers");
          ul.innerHTML = "";
          if (!r.leviers.length) {
            ul.innerHTML = "<li class=\"rien\">Aucun levier simple : vitesse déjà basse, route éclairée et dégagée.</li>";
          }
          r.leviers.forEach(function (l) {
            var li = document.createElement("li");
            li.innerHTML = "<span class=\"nom-levier\"></span><span class=\"effet\">" + l.cal_fr
              + " % <span class=\"statut-mini " + l.cle + "\">" + l.niveau + "</span></span>";
            li.querySelector(".nom-levier").textContent = l.nom;
            ul.appendChild(li);
          });
        })
        .catch(function () { document.getElementById("c-phrase").textContent = "Le calcul n'a pas abouti : relancez le serveur Django."; });
    }, 120);
  }
  form.addEventListener("input", estimer);
  document.querySelectorAll(".puce-scenario").forEach(function (b) {
    b.addEventListener("click", function () {
      var s = d.scenarios[Number(b.dataset.i)].valeurs;
      Object.keys(s).forEach(function (nom) { form.elements[nom].value = s[nom]; });
      document.querySelectorAll(".puce-scenario").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      estimer();
    });
  });
  estimer();
})();
