(function () {
  var sel = document.getElementById("supplier-select");
  var nb = document.getElementById("nb_achats");
  var td = document.getElementById("total_depense");
  var pm = document.getElementById("panier_moyen");
  var labelH = document.getElementById("fournisseur_label");
  var idH = document.getElementById("fournisseur_id");
  var hint = document.getElementById("kpi-hint");

  if (!sel || !nb) return;

  function optLabel() {
    var o = sel.options[sel.selectedIndex];
    return o && o.value ? o.text.trim() : "";
  }

  sel.addEventListener("change", function () {
    var id = sel.value;
    if (!id) {
      if (labelH) labelH.value = "";
      if (idH) idH.value = "";
      if (hint) hint.textContent = "Choisissez un fournisseur ou saisissez les chiffres.";
      return;
    }
    if (labelH) labelH.value = optLabel();
    if (idH) idH.value = id;
    if (hint) hint.textContent = "Chargement…";

    fetch("/api/fournisseur/" + id + "/kpis")
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (!data.ok) {
          if (hint) hint.textContent = data.error || "Erreur KPI.";
          return;
        }
        nb.value = Math.round(data.nb_achats);
        td.value = Number(data.total_depense).toFixed(2);
        pm.value = Number(data.panier_moyen).toFixed(2);
        if (hint) hint.textContent = "Valeurs chargées depuis la base (vous pouvez les modifier).";
      })
      .catch(function () {
        if (hint) hint.textContent = "Erreur réseau.";
      });
  });

  if (sel.value) {
    sel.dispatchEvent(new Event("change"));
  }
})();
