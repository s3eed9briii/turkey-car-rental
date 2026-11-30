/* Rota's drawn Istanbul map (rentals/istanbul_map.py draws it on the server).
   This script keeps pins and labels the same size on every screen, and on the Map tab
   a tapped pin fills the car card at the bottom instead of opening the search.
   Without JavaScript the map still shows, and each pin is a plain link. */
(function () {
  "use strict";

  function showCard(p) {
    var card = document.getElementById("map-car-card");
    if (!card || !p.car) return false;
    function field(name) { return card.querySelector('[data-field="' + name + '"]'); }
    field("name").textContent = p.car.name;
    field("district").textContent = p.name.split(" (")[0];
    field("transmission").textContent = p.car.transmission;
    field("seats").textContent = p.car.seats + " seats";
    field("count").textContent = p.cars === 1 ? "See the car here" : "See all " + p.cars + " cars here";
    field("price").textContent = p.car.price;
    field("link").href = p.url;
    var photo = field("photo");
    photo.hidden = !p.car.photo;
    field("placeholder").hidden = !!p.car.photo;
    if (p.car.photo) { photo.src = p.car.photo; photo.alt = p.car.name; }
    card.hidden = false;
    var close = field("close");
    if (close && !close.dataset.ready) {
      close.dataset.ready = "1";
      close.addEventListener("click", function () { card.hidden = true; });
    }
    return true;
  }

  // Fit the pins' box into the part of the map not covered by the top buttons or the car card.
  function fit(svg) {
    var b = svg.dataset.bounds.split(" ").map(Number);
    var W = svg.clientWidth, H = svg.clientHeight;
    if (!W || !H) return;
    var top = 16, bottom = 16, side = 20;
    var card = document.getElementById("map-car-card");
    if (svg.closest(".map-full")) {
      top = 84;
      bottom = card && !card.hidden ? card.offsetHeight + 34 : 30;
    }
    var safeW = Math.max(W - 2 * side, 50), safeH = Math.max(H - top - bottom, 50);
    var bw = b[2] - b[0], bh = b[3] - b[1];
    var k = Math.min(safeW / bw, safeH / bh);  // screen pixels per map unit
    var x = b[0] - (side + (safeW - bw * k) / 2) / k;
    var y = b[1] - (top + (safeH - bh * k) / 2) / k;
    svg.setAttribute("viewBox", [x, y, W / k, H / k].join(" "));
    svg.setAttribute("preserveAspectRatio", "none");
  }

  window.rotaShowCard = showCard;  // google_map.js uses the same card

  function resize(svg) {
    fit(svg);
    var ctm = svg.getScreenCTM();
    if (!ctm || !ctm.a) return;
    var s = 1 / ctm.a;  // map units per screen pixel
    svg.querySelectorAll(".map-fixed").forEach(function (g) {
      g.setAttribute("transform", "translate(" + g.dataset.x + " " + g.dataset.y + ") scale(" + s + ")");
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var data = document.getElementById("map-points");
    var points = data ? JSON.parse(data.textContent) : [];
    var maps = document.querySelectorAll(".rota-map");
    maps.forEach(resize);
    window.addEventListener("resize", function () { maps.forEach(resize); });

    if (!document.getElementById("map-car-card")) return;
    var pins = document.querySelectorAll(".map-pin");
    function choose(pin) {
      if (!showCard(points[+pin.dataset.index])) return false;
      pins.forEach(function (other) { other.classList.toggle("is-active", other === pin); });
      document.querySelectorAll(".map-district.has-cars").forEach(function (d) {
        d.classList.toggle("is-active", d.dataset.index === pin.dataset.index);
      });
      pin.parentNode.appendChild(pin);  // drawn last, so on top of its neighbours
      return true;
    }
    pins.forEach(function (pin) {
      pin.addEventListener("click", function (e) { if (choose(pin)) e.preventDefault(); });
    });
    // Tapping a lime district does the same as tapping its pin.
    document.querySelectorAll(".map-district.has-cars").forEach(function (d) {
      d.addEventListener("click", function () {
        var pin = document.querySelector('.map-pin[data-index="' + d.dataset.index + '"]');
        if (pin) choose(pin);
      });
    });
    if (pins.length) choose(pins[0]);
    maps.forEach(resize);  // again, now the card's height is known
  });
})();
