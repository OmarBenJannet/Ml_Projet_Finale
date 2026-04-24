/**
 * Pré-remplissage des champs depuis Sougui_DWH via /api/pilotage/context/<id>
 */
(function () {
  function qs(sel, root) {
    return (root || document).querySelector(sel);
  }

  function qsa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  window.pilotageFetchContext = async function () {
    var idEl = qs("[name=id_fournisseur]");
    if (!idEl || !idEl.value) return null;
    var d1 = qs("[name=date_debut]");
    var d2 = qs("[name=date_fin]");
    var q = new URLSearchParams();
    if (d1 && d1.value) q.set("date_debut", d1.value);
    if (d2 && d2.value) q.set("date_fin", d2.value);
    var url = "/api/pilotage/context/" + encodeURIComponent(idEl.value) + "?" + q.toString();
    var res = await fetch(url);
    if (!res.ok) return null;
    return res.json();
  };

  window.pilotageOnSupplierChange = function (fillFn) {
    qsa("[name=id_fournisseur], [name=date_debut], [name=date_fin]").forEach(function (el) {
      el.addEventListener("change", async function () {
        var data = await window.pilotageFetchContext();
        if (data && typeof fillFn === "function") fillFn(data);
      });
    });
  };

  window.pilotageInit = function (fillFn) {
    document.addEventListener("DOMContentLoaded", async function () {
      if (typeof fillFn !== "function") return;
      window.pilotageOnSupplierChange(fillFn);
      var data = await window.pilotageFetchContext();
      if (data) fillFn(data);
    });
  };
})();
