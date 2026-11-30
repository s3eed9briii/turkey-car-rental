/* Rota's map: a pin on each Istanbul district that has cars, with the number of cars.
   Uses Leaflet (vendor/leaflet, BSD licence) and OpenStreetMap's map pictures.
   The points come from the page (<script type="application/json" id="map-points">);
   without JavaScript the page shows the same districts as a list. */
(function () {
  "use strict";

  function showCard(p) {
    var card = document.getElementById("map-car-card");
    if (!card || !p.car) return;
    function field(name) { return card.querySelector('[data-field="' + name + '"]'); }
    field("name").textContent = p.car.name;
    field("district").textContent = p.name;
    field("transmission").textContent = p.car.transmission;
    field("seats").textContent = p.car.seats + " seats";
    field("count").textContent = p.cars + (p.cars === 1 ? " car here" : " cars here");
    field("price").textContent = p.car.price;
    field("link").href = p.url;
    var photo = field("photo");
    photo.hidden = !p.car.photo;
    field("placeholder").hidden = !!p.car.photo;
    if (p.car.photo) { photo.src = p.car.photo; photo.alt = p.car.name; }
    card.hidden = false;
  }

  document.addEventListener("DOMContentLoaded", function () {
    var data = document.getElementById("map-points");
    if (!data || !window.L) return;
    var points = JSON.parse(data.textContent);

    document.querySelectorAll("[data-map]").forEach(function (box) {
      box.classList.add("is-live");
      var map = L.map(box, {scrollWheelZoom: false, zoomControl: true, attributionControl: true});
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
        // OpenStreetMap refuses map pictures when it can't see which website asks. Our
        // pages send no address to other sites, so the map sends just the site name
        // (e.g. https://rota.com.tr), never the page or its private links.
        referrerPolicy: "strict-origin-when-cross-origin",
        attribution: "&copy; <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a>",
      }).addTo(map);

      var bounds = [];
      points.forEach(function (p) {
        var pin = L.divIcon({
          className: "map-pin",
          html: '<span class="map-pin-count">' + p.cars + "</span>",
          iconSize: [36, 36],
          iconAnchor: [18, 18],
        });
        var marker = L.marker([p.lat, p.lng], {icon: pin, title: p.name + ": " + p.cars + " cars"}).addTo(map);
        var popup = document.createElement("div");
        popup.className = "map-popup";
        var name = document.createElement("strong");
        name.textContent = p.name;
        var cars = document.createElement("span");
        cars.textContent = p.cars + (p.cars === 1 ? " car" : " cars");
        var link = document.createElement("a");
        link.href = p.url;
        link.textContent = "Pick dates here";
        popup.append(name, cars, link);
        if (document.getElementById("map-car-card")) {
          // Map tab: tapping a pin fills the car card at the bottom instead of a bubble.
          marker.on("click", function () { showCard(p); });
        } else {
          marker.bindPopup(popup);
        }
        bounds.push([p.lat, p.lng]);
      });
      if (points.length && document.getElementById("map-car-card")) showCard(points[0]);

      if (bounds.length > 1) {
        map.fitBounds(bounds, {padding: [40, 40], maxZoom: 12});
      } else if (bounds.length === 1) {
        map.setView(bounds[0], 12);
      } else {
        map.setView([41.02, 28.98], 10);  // Istanbul
      }
    });
  });
})();
