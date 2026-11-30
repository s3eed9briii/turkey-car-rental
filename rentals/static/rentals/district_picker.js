/* Rota's district picker: the browser's long plain list becomes a sheet with a search box,
   airports, popular places and the two sides of the Bosphorus, each with its number of cars.
   The real <select data-district-picker> stays in the form (and works without JavaScript);
   this only sets its value. The data comes from <script id="district-picker-data">. */
(function () {
  "use strict";

  var PIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>';
  var PLANE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10.5 21l1.5-1v-5.5l8 2.5v-2l-8-5V4.5a1.5 1.5 0 0 0-3 0V10l-8 5v2l8-2.5V20l1.5 1z"/></svg>';
  var GLOBE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>';
  var CLOSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg>';
  var CHEVRON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
  var SEARCH = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>';

  // "Beşiktaş" and "besiktas" match: Turkish letters and capitals don't matter in the search.
  function plain(text) {
    return text.toLocaleLowerCase("tr").replace(/ı/g, "i").replace(/ş/g, "s").replace(/ğ/g, "g")
      .replace(/ü/g, "u").replace(/ö/g, "o").replace(/ç/g, "c").replace(/â/g, "a");
  }

  function esc(text) {
    var div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  function setUp(select, data) {
    var label = function () {
      var option = select.options[select.selectedIndex];
      return option ? option.textContent : "All of Istanbul";
    };

    // The field: looks like the other fields, opens the sheet.
    var field = document.createElement("button");
    field.type = "button";
    field.className = "district-field";
    field.setAttribute("aria-haspopup", "dialog");
    if (select.id) {
      var lab = document.querySelector('label[for="' + select.id + '"]');
      if (lab) { lab.id = lab.id || select.id + "-label"; field.setAttribute("aria-labelledby", lab.id + " " + select.id + "-value"); }
    }
    field.innerHTML = PIN + '<span class="district-field-text" id="' + select.id + '-value"></span>' + CHEVRON;
    var wrap = select.closest(".select-wrap") || select.parentNode;
    wrap.classList.add("has-district-picker");
    wrap.appendChild(field);
    select.tabIndex = -1;
    select.setAttribute("aria-hidden", "true");
    function showValue() { field.querySelector(".district-field-text").textContent = label(); }
    showValue();

    // The sheet.
    var sheet = document.createElement("div");
    sheet.className = "district-sheet";
    sheet.hidden = true;
    sheet.innerHTML =
      '<div class="district-sheet-backdrop" data-close></div>' +
      '<div class="district-sheet-panel" role="dialog" aria-modal="true" aria-labelledby="district-sheet-title">' +
        '<div class="district-sheet-head"><span class="district-sheet-grip" aria-hidden="true"></span>' +
          '<h2 id="district-sheet-title">' + esc(data.title || "Pick-up place") + '</h2>' +
          '<button type="button" class="district-sheet-close" data-close aria-label="Close">' + CLOSE + "</button></div>" +
        '<label class="district-search">' + SEARCH +
          '<input type="search" placeholder="Search a district or airport" autocomplete="off" aria-label="Search a district or airport"></label>' +
        '<div class="district-sheet-list"></div>' +
        '<p class="district-none" hidden>No district with that name. Try another spelling.</p>' +
      "</div>";
    document.body.appendChild(sheet);
    var list = sheet.querySelector(".district-sheet-list");
    var search = sheet.querySelector("input");

    function rowHtml(r, icon) {
      var cars = r.cars === undefined ? ""  // the office sign-up lists districts without counts
               : r.cars ? '<span class="district-cars">' + r.cars + (r.cars === 1 ? " car" : " cars") + "</span>"
               : '<span class="district-cars is-none">No cars yet</span>';
      return '<button type="button" class="district-row" data-value="' + esc(r.value) + '" data-search="' +
        esc(plain(r.name + " " + r.sub)) + '">' + '<span class="district-row-icon">' + icon + "</span>" +
        '<span class="district-row-text"><strong>' + esc(r.name) + "</strong>" + (r.sub ? "<span>" + esc(r.sub) + "</span>" : "") +
        "</span>" + cars + "</button>";
    }
    var html = data.all ? '<div class="district-group">' + rowHtml(data.all, GLOBE) + "</div>" : "";
    data.groups.forEach(function (g) {
      // "Popular" repeats districts listed below it, so it steps aside while searching.
      html += '<div class="district-group' + (g.title === "Popular" ? " is-shortcut" : "") + '"><h3>' + esc(g.title) + "</h3>" +
        g.rows.map(function (r) { return rowHtml(r, g.title === "Airports" ? PLANE : PIN); }).join("") + "</div>";
    });
    list.innerHTML = html;

    function mark() {
      list.querySelectorAll(".district-row").forEach(function (b) {
        b.setAttribute("aria-pressed", b.dataset.value === select.value ? "true" : "false");
      });
    }

    function open() {
      mark();
      sheet.hidden = false;
      document.body.classList.add("sheet-open");
      search.value = "";
      filter();
      var current = list.querySelector('.district-row[aria-pressed="true"]');
      if (current) current.scrollIntoView({block: "center"});
      setTimeout(function () { (window.matchMedia("(pointer: fine)").matches ? search : sheet.querySelector(".district-sheet-close")).focus(); }, 30);
    }
    function close() {
      sheet.hidden = true;
      document.body.classList.remove("sheet-open");
      field.focus();
    }
    function choose(value) {
      select.value = value;
      select.dispatchEvent(new Event("change", {bubbles: true}));
      showValue();
      close();
    }
    function filter() {
      var q = plain(search.value.trim());
      var any = false;
      list.querySelectorAll(".district-group").forEach(function (g) {
        var shown = 0;
        g.querySelectorAll(".district-row").forEach(function (b) {
          var hit = !q ? true : !g.classList.contains("is-shortcut") && b.dataset.search.indexOf(q) !== -1;
          b.hidden = !hit;
          if (hit) shown++;
        });
        g.hidden = !shown;
        if (shown) any = true;
      });
      sheet.querySelector(".district-none").hidden = any;
    }

    field.addEventListener("click", open);
    search.addEventListener("input", filter);
    sheet.addEventListener("click", function (e) {
      if (e.target.closest("[data-close]")) return close();
      var row = e.target.closest(".district-row");
      if (row) choose(row.dataset.value);
    });
    sheet.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); close(); }
      if (e.key === "Enter" && e.target === search) {
        e.preventDefault();
        var first = list.querySelector(".district-row:not([hidden])");
        if (first && search.value.trim()) choose(first.dataset.value);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var data = document.getElementById("district-picker-data");
    var select = document.querySelector("select[data-district-picker]");
    if (data && select) setUp(select, JSON.parse(data.textContent));
  });
})();
