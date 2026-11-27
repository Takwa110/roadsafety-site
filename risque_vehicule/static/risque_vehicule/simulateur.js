(function () {
  var form = document.getElementById("form-simulateur");
  if (!form) return;
  var scene = document.getElementById("scene");
  var API = form.dataset.api;

  var ICONES = { "Voiture": "🚗", "Moto": "🏍️", "Taxi": "🚕", "Utilitaire": "🚐", "Poids lourd": "🚚",
                 "Bus/Car": "🚌", "Agricole": "🚜", "Autre": "🛻" };
  var CYLINDREE = { "Voiture": 1600, "Moto": 600, "Taxi": 2000, "Utilitaire": 2200, "Poids lourd": 12000,
                    "Bus/Car": 7000, "Agricole": 4500, "Autre": 1600 };

  var SCENARIOS = {
    motard: { vehicle_group: "Moto", engine_capacity_cc: 600, age_of_driver: 22, sex_of_driver: "1",
              speed_limit: "60", urban_or_rural_area: "2", road_type: "6", light_conditions: "6",
              weather_conditions: "1", road_surface_conditions: "1", day_of_week: "7", hour: 23 },
    ville: { vehicle_group: "Voiture", engine_capacity_cc: 1400, age_of_driver: 40, sex_of_driver: "2",
             speed_limit: "30", urban_or_rural_area: "1", road_type: "1", light_conditions: "1",
             weather_conditions: "1", road_surface_conditions: "1", day_of_week: "4", hour: 14 },
    poidslourd: { vehicle_group: "Poids lourd", engine_capacity_cc: 12000, age_of_driver: 50, sex_of_driver: "1",
                  speed_limit: "70", urban_or_rural_area: "2", road_type: "3", light_conditions: "4",
                  weather_conditions: "2", road_surface_conditions: "2", day_of_week: "2", hour: 6 },
    verglas: { vehicle_group: "Voiture", engine_capacity_cc: 1200, age_of_driver: 19, sex_of_driver: "1",
               speed_limit: "60", urban_or_rural_area: "2", road_type: "6", light_conditions: "6",
               weather_conditions: "3", road_surface_conditions: "4", day_of_week: "6", hour: 2 },
  };

  function val(nom) {
    var el = form.elements[nom];
    if (!el) return null;
    if (el instanceof RadioNodeList) return el.value;
    return el.type === "checkbox" ? el.checked : el.value;
  }

  function fixer(nom, v) {
    var el = form.elements[nom];
    if (!el) return;
    if (el instanceof RadioNodeList) {
      Array.prototype.forEach.call(el, function (r) { r.checked = (r.value === String(v)); });
    } else { el.value = v; }
  }

  // ------------------------------------------------ scène
  function majScene() {
    var heure = parseInt(val("hour"), 10);
    var lum = val("light_conditions");
    var nuit = ["4", "5", "6", "7"].indexOf(lum) >= 0 || heure < 6 || heure >= 21;
    var crepuscule = !nuit && (heure < 8 || heure >= 19);
    scene.style.setProperty("--ciel", nuit ? "linear-gradient(180deg,#0f1a33,#26355a)"
      : crepuscule ? "linear-gradient(180deg,#5b7db8,#f0a868)" : "linear-gradient(180deg,#6fb3e6,#bfe0f5)");
    scene.dataset.nuit = nuit ? "1" : "0";
    scene.dataset.zone = val("urban_or_rural_area") || "1";
    scene.dataset.meteo = val("weather_conditions") || "1";
    scene.dataset.lumiere = lum || "1";
    scene.dataset.chaussee = val("road_surface_conditions") || "1";
    var mph = parseInt(val("speed_limit"), 10) || 30;
    scene.style.setProperty("--vitesse", (1.6 / (mph / 20)).toFixed(2) + "s");
    document.getElementById("scene-vehicule").textContent = ICONES[val("vehicle_group")] || "🚗";

    document.getElementById("out-hour").textContent = heure + " h";
    document.getElementById("out-age").textContent = val("age_of_driver") + " ans";
    var imd = document.getElementById("out-imd");
    if (imd) imd.textContent = val("driver_imd_decile");
  }

  // ------------------------------------------------ résultat
  function fr(v, d) { return Number(v).toFixed(d).replace(".", ","); }

  function afficher(r) {
    if (!r) return;
    var m = r.mortel;
    var angle = Math.min(m, 3) / 3 * 180 - 90;
    document.getElementById("aiguille").style.transform = "rotate(" + angle + "deg)";
    document.getElementById("valeur-mortel").textContent = fr(m, 1) + "×";
    var st = document.getElementById("statut");
    st.className = "statut " + r.niveau.code;
    document.getElementById("statut-icone").textContent = r.niveau.icone;
    document.getElementById("statut-texte").textContent = r.niveau.libelle;

    r.resultats.forEach(function (c) {
      var ligne = document.querySelector('.classe[data-classe="' + c.classe + '"]');
      if (!ligne || c.multiple === null) return;
      ligne.querySelector(".rempli").style.width = Math.min(c.multiple / 3, 1) * 100 + "%";
      ligne.querySelector(".val").textContent = fr(c.multiple, 1) + "×";
    });

    var ul = document.getElementById("leviers");
    ul.innerHTML = "";
    if (!r.leviers.length) {
      var li = document.createElement("li");
      li.textContent = m < 0.8 ? "Situation déjà favorable : aucun levier testé ne fait mieux."
                               : "Aucun des leviers testés ne réduit nettement le risque.";
      ul.appendChild(li);
    }
    r.leviers.forEach(function (l) {
      var li = document.createElement("li");
      var a = document.createElement("span"); a.textContent = l.libelle;
      var b = document.createElement("span"); b.className = "gain";
      b.textContent = fr(l.multiple, 1) + "× (-" + l.baisse + " %)";
      li.appendChild(a); li.appendChild(b); ul.appendChild(li);
    });
  }

  var minuterie = null, requete = 0;
  function estimer() {
    clearTimeout(minuterie);
    minuterie = setTimeout(function () {
      var n = ++requete;
      document.querySelector(".tableau-bord").classList.add("chargement");
      fetch(API, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" } })
        .then(function (rep) { return rep.json(); })
        .then(function (r) { if (n === requete && !r.erreurs) afficher(r); })
        .catch(function () {})
        .finally(function () { if (n === requete) document.querySelector(".tableau-bord").classList.remove("chargement"); });
    }, 200);
  }

  // ------------------------------------------------ événements
  form.addEventListener("input", function (e) {
    if (e.target.name === "vehicle_group" && CYLINDREE[e.target.value]) {
      fixer("engine_capacity_cc", CYLINDREE[e.target.value]);
    }
    majScene();
    estimer();
  });
  form.addEventListener("submit", function (e) { e.preventDefault(); estimer(); });

  document.querySelectorAll("[data-scenario]").forEach(function (b) {
    b.addEventListener("click", function () {
      var s = SCENARIOS[b.dataset.scenario];
      Object.keys(s).forEach(function (k) { fixer(k, s[k]); });
      majScene();
      estimer();
    });
  });

  majScene();
  var initial = document.getElementById("resultat-initial");
  var r0 = initial ? JSON.parse(initial.textContent) : null;
  if (r0) afficher(r0); else estimer();
})();
