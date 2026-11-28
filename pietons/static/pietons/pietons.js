(function () {
  var el = document.getElementById("donnees-pietons");
  if (!el) return;
  var d = JSON.parse(el.textContent);
  var css = getComputedStyle(document.documentElement);
  var col = function (v) { return css.getPropertyValue(v).trim(); };
  var fr = function (v, n) { return Number(v).toFixed(n).replace(".", ","); };
  var UK = [[49.9, -6.5], [58.7, 1.8]];
  var couleurProfil = function (k) { return col("--p" + k); };

  // ------------------------------------------------ carte
  var carte = null;
  if (typeof L !== "undefined" && d.grille && document.getElementById("carte-pietons")) {
    carte = L.map("carte-pietons", { scrollWheelZoom: false, zoomSnap: 0.5, minZoom: 5, preferCanvas: true,
                                     maxBounds: [[47.5, -12], [61.5, 5]], maxBoundsViscosity: 0.8 });
    fondCarte(carte);
    carte.fitBounds(UK);
    var Recentrer = L.Control.extend({ options: { position: "topright" }, onAdd: function () {
      var b = L.DomUtil.create("button", "recentrer"); b.type = "button"; b.textContent = "Tout le Royaume-Uni";
      L.DomEvent.on(b, "click", function (e) { L.DomEvent.stop(e); carte.fitBounds(UK); }); return b; } });
    carte.addControl(new Recentrer());

    function teinte(t) {
      var a = Math.max(0, Math.min(1, (t - 20) / 30)), c0 = [243, 244, 241], c1 = [220, 60, 61];
      return "rgb(" + c0.map(function (v, i) { return Math.round(v + (c1[i] - v) * a); }).join(",") + ")";
    }
    var couches = { grille: L.layerGroup(), tues: L.layerGroup() };
    d.grille.slice().sort(function (a, b) { return b[2] - a[2]; }).forEach(function (g) {
      L.circleMarker([g[0], g[1]], { radius: Math.max(3, Math.sqrt(g[2]) * 0.55), color: "#8a9097", weight: 1,
                                     fillColor: teinte(g[3]), fillOpacity: 0.8 })
        .bindTooltip("<strong>" + g[2].toLocaleString("fr-FR") + " piétons blessés</strong><br>"
                     + fr(g[3], 0) + " % tués ou gravement blessés<br>"
                     + fr(g[4], 0) + " % des victimes du carré sont des piétons")
        .addTo(couches.grille);
    });
    d.tues.forEach(function (t) {
      L.circleMarker([t[0], t[1]], { radius: 3, color: "#ffffff", weight: 1, fillColor: "#1c1f22", fillOpacity: 0.9 })
        .bindTooltip("<strong>Piéton tué en " + t[2] + "</strong><br>" + (t[5] != null ? t[5] + " ans, " : "")
                     + t[3] + " h, " + String(t[4]).toLowerCase() + "<br>" + (t[6] ? t[6] + " mph, " : "") + String(t[7]).toLowerCase())
        .addTo(couches.tues);
    });
    couches.grille.addTo(carte);
    couches.tues.addTo(carte);
    document.querySelectorAll("[data-couche]").forEach(function (b) {
      b.addEventListener("click", function () {
        var on = b.getAttribute("aria-pressed") !== "true";
        b.setAttribute("aria-pressed", String(on));
        if (on) couches[b.dataset.couche].addTo(carte); else carte.removeLayer(couches[b.dataset.couche]);
      });
    });
    document.querySelectorAll(".classement.mailles li").forEach(function (li) {
      function aller() { carte.setView([Number(li.dataset.lat), Number(li.dataset.lon)], 10); }
      li.addEventListener("click", aller);
      li.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); aller(); } });
    });
  }

  if (typeof Chart !== "undefined") {
    Chart.defaults.font.family = col("--police");
    Chart.defaults.color = "#5b6168";
    var grille = { color: "#e7e7e7" };

    // ------------------------------------------------ explorateurs DS 3.1 / DS 3.2
    function explorateur(id, series, ref, couleur, unite) {
      var cv = document.getElementById(id);
      if (!cv) return;
      var premier = Object.keys(series)[0];
      var g = new Chart(cv, {
        data: { labels: [], datasets: [
          { type: "bar", label: unite, data: [], backgroundColor: couleur, borderRadius: 4, maxBarThickness: 48 },
          { type: "line", label: "Moyenne", data: [], borderColor: "#1c1f22", borderDash: [6, 4], borderWidth: 1.5,
            pointRadius: 0 }] },
        options: { maintainAspectRatio: false,
                   plugins: { legend: { display: false },
                              tooltip: { callbacks: { label: function (x) {
                                if (x.datasetIndex === 1) return "Moyenne : " + fr(ref, 1) + " %";
                                var s = series[g.$var];
                                return fr(x.parsed.y, 1) + " % " + unite + " (" + s.n[x.dataIndex].toLocaleString("fr-FR") + ")";
                              } } } },
                   scales: { x: { grid: { display: false } },
                             y: { beginAtZero: true, grid: grille, ticks: { callback: function (v) { return v + " %"; } } } } },
      });
      function montrer(v) {
        var s = series[v];
        g.$var = v;
        g.data.labels = s.labels;
        g.data.datasets[0].data = s.taux;
        g.data.datasets[1].data = s.labels.map(function () { return ref; });
        g.update();
      }
      var groupe = document.querySelector("[data-cible='" + id + "']");
      groupe.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () {
          groupe.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
          montrer(b.dataset.var);
        });
      });
      montrer(premier);
    }
    explorateur("g-ds31", d.ds31, d.ref31, col("--bleu-autoroute"), "de piétons parmi les victimes");
    explorateur("g-ds32", d.ds32, d.ref32, col("--mortel"), "de KSI");

    // ------------------------------------------------ importance des variables (XGBoost seul)
    if (d.importance && document.getElementById("g-importance")) {
      new Chart(document.getElementById("g-importance"), {
        type: "bar",
        data: { labels: d.importance.labels, datasets: [
          { label: "XGBoost (gain)", data: d.importance.xgb, backgroundColor: col("--bleu-autoroute"), borderRadius: 3 }] },
        options: { indexAxis: "y", maintainAspectRatio: false,
                   plugins: { legend: { display: false },
                              tooltip: { callbacks: { label: function (x) { return "Part du gain : " + fr(x.parsed.x, 1) + " %"; } } } },
                   scales: { x: { beginAtZero: true, max: 75, grid: grille,
                                  ticks: { callback: function (v) { return v + " %"; } } },
                             y: { grid: { display: false } } } },
      });
    }

    // ------------------------------------------------ cercle des corrélations
    function cercle(id, acp) {
      if (!acp || !document.getElementById(id)) return;
      var plug = {
        id: "cercle",
        beforeDatasetsDraw: function (c) {
          var x = c.scales.x, y = c.scales.y, ctx = c.ctx;
          ctx.save(); ctx.strokeStyle = "#c2c7cd"; ctx.lineWidth = 1; ctx.beginPath();
          ctx.ellipse(x.getPixelForValue(0), y.getPixelForValue(0), x.getPixelForValue(1) - x.getPixelForValue(0),
                      y.getPixelForValue(0) - y.getPixelForValue(1), 0, 0, 2 * Math.PI);
          ctx.stroke();
          acp.cercle.forEach(function (v) {
            ctx.strokeStyle = v.illus ? col("--mortel") : col("--bleu-autoroute");
            ctx.setLineDash(v.illus ? [4, 3] : []);
            ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x.getPixelForValue(0), y.getPixelForValue(0));
            ctx.lineTo(x.getPixelForValue(v.x), y.getPixelForValue(v.y)); ctx.stroke();
          });
          ctx.restore();
        },
        afterDatasetsDraw: function (c) {
          var x = c.scales.x, y = c.scales.y, ctx = c.ctx;
          ctx.save(); ctx.font = "600 11px " + col("--police");
          acp.cercle.forEach(function (v) {
            if (!v.illus && Math.hypot(v.x, v.y) < 0.5) return;   // étiquettes des variables bien représentées seulement
            ctx.fillStyle = v.illus ? col("--mortel") : "#1c1f22";
            ctx.textAlign = v.x >= 0 ? "left" : "right";
            ctx.fillText(v.nom, x.getPixelForValue(v.x) + (v.x >= 0 ? 6 : -6), y.getPixelForValue(v.y) + 4);
          });
          ctx.restore();
        },
      };
      new Chart(document.getElementById(id), {
        type: "scatter",
        data: { datasets: [{ data: acp.cercle.map(function (v) { return { x: v.x, y: v.y, nom: v.nom }; }), pointRadius: 3,
                             pointBackgroundColor: acp.cercle.map(function (v) { return v.illus ? col("--mortel") : col("--bleu-autoroute"); }) }] },
        options: { aspectRatio: 1,
                   plugins: { legend: { display: false },
                              tooltip: { callbacks: { label: function (x) { return x.raw.nom + " (" + fr(x.raw.x, 2) + " ; " + fr(x.raw.y, 2) + ")"; } } } },
                   scales: { x: { min: -1, max: 1, grid: grille, title: { display: true, text: "CP1" } },
                             y: { min: -1, max: 1, grid: grille, title: { display: true, text: "CP2" } } } },
        plugins: [plug],
      });
    }
    cercle("g-cercle31", d.acp_ds31);

    // ------------------------------------------------ nuage des profils
    var nuage = null;
    if (d.nuage && document.getElementById("g-nuage")) {
      var profils = Object.keys(d.noms_profils).map(Number);
      nuage = new Chart(document.getElementById("g-nuage"), {
        type: "scatter",
        data: { datasets: profils.map(function (k) {
          return { label: k + ". " + d.noms_profils[k], profil: k, pointRadius: 2, pointHoverRadius: 4,
                   backgroundColor: couleurProfil(k),
                   data: d.nuage.filter(function (p) { return p[2] === k; }).map(function (p) { return { x: p[0], y: p[1] }; }) };
        }) },
        options: { aspectRatio: 1, animation: false,
                   plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, font: { size: 11 } } },
                              tooltip: { callbacks: { label: function (x) { return x.dataset.label; } } } },
                   scales: { x: { grid: grille, title: { display: true, text: "CP1" } },
                             y: { grid: grille, title: { display: true, text: "CP2" } } } },
      });
    }
    document.querySelectorAll(".cartes-profils.pietons .profil").forEach(function (b) {
      b.addEventListener("click", function () {
        var k = Number(b.dataset.profil), actif = b.getAttribute("aria-pressed") !== "true";
        document.querySelectorAll(".cartes-profils.pietons .profil").forEach(function (x) {
          x.setAttribute("aria-pressed", String(actif && x === b)); });
        if (!nuage) return;
        nuage.data.datasets.forEach(function (ds) {
          var c = couleurProfil(ds.profil);
          ds.backgroundColor = !actif || ds.profil === k ? c : "rgba(160,165,170,.18)";
          ds.pointRadius = actif && ds.profil === k ? 3 : 2;
        });
        if (actif) {   // profil choisi dessiné au-dessus
          nuage.data.datasets.sort(function (a, c) { return (a.profil === k) - (c.profil === k); });
        } else {
          nuage.data.datasets.sort(function (a, c) { return a.profil - c.profil; });
        }
        nuage.update();
        document.getElementById("legende-nuage").textContent = actif
          ? "Profil " + k + " (" + d.noms_profils[k] + ") en couleur, les autres en gris."
          : "Échantillon de 3 000 piétons, coloré par profil.";
        if (actif && window.amenerEnVue) window.amenerEnVue(document.getElementById("g-nuage"));
      });
    });

    if (d.choix_k && document.getElementById("g-choix-k")) {
      new Chart(document.getElementById("g-choix-k"), {
        type: "line",
        data: { labels: d.choix_k.k.map(function (k) { return "k=" + k; }), datasets: [{
          label: "Silhouette", data: d.choix_k.silhouette, borderColor: col("--bleu-autoroute"), borderWidth: 2, tension: 0.2,
          pointRadius: d.choix_k.k.map(function (k) { return k === d.choix_k.retenu ? 7 : 3; }),
          pointBackgroundColor: d.choix_k.k.map(function (k) { return k === d.choix_k.retenu ? "#ffd200" : col("--bleu-autoroute"); }),
          pointBorderColor: "#1c1f22" }] },
        options: { maintainAspectRatio: false,
                   plugins: { legend: { display: false },
                              tooltip: { callbacks: { label: function (x) {
                                return "Silhouette " + fr(x.parsed.y, 3) + " ; inertie expliquée " + fr(d.choix_k.inter[x.dataIndex], 0) + " %"; } } } },
                   scales: { x: { grid: { display: false } }, y: { grid: grille } } },
      });
    }
  }

  // ------------------------------------------------ simulateur
  var form = document.getElementById("form-pietons");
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
          document.getElementById("r-proba").textContent = fr(r.cal, 0) + " %";
          document.getElementById("r-barre").style.width = r.cal + "%";
          var st = document.getElementById("r-statut");
          st.className = "statut " + (r.pieton ? "eleve" : "faible");
          document.getElementById("r-icone").textContent = r.pieton ? "▲" : "●";
          document.getElementById("r-texte").textContent = r.pieton
            ? "Le modèle conclut : piéton" : "Le modèle conclut : conducteur ou passager";
          var bloc = document.getElementById("r-profil");
          bloc.style.setProperty("--couleur", couleurProfil(r.profil));
          document.getElementById("r-num").textContent = r.profil;
          document.getElementById("r-titre").textContent = r.titre;
          document.getElementById("r-ksi").textContent = r.ksi_fr + " %";
          var ul = document.getElementById("r-traits");
          ul.innerHTML = "";
          r.traits.forEach(function (t) { var li = document.createElement("li"); li.textContent = t; ul.appendChild(li); });
          bloc.style.opacity = r.pieton ? 1 : 0.55;
        })
        .catch(function () { document.getElementById("r-texte").textContent = "Le calcul n'a pas abouti : relancez le serveur Django."; });
    }, 120);
  }
  form.addEventListener("input", function (e) {
    if (e.target.type === "range") e.target.nextElementSibling.textContent = e.target.value;
    estimer();
  });
  document.querySelectorAll(".puce-scenario").forEach(function (b) {
    b.addEventListener("click", function () {
      var s = d.scenarios[Number(b.dataset.i)].valeurs;
      form.reset();
      Object.keys(s).forEach(function (nom) {
        var c = form.elements[nom];
        c.value = s[nom];
        if (c.type === "range") c.nextElementSibling.textContent = s[nom];
      });
      form.querySelectorAll("input[type=range]").forEach(function (c) { c.nextElementSibling.textContent = c.value; });
      document.querySelectorAll(".puce-scenario").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      estimer();
    });
  });
  estimer();
})();
