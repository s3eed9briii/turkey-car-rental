/* The Map tab on Google Maps (when the site has a Google Maps key).
   Google calls rotaGoogleMap() once its script has loaded. One pin per district with
   cars, in Rota's colours; tapping a pin fills the car card at the bottom (map.js). */
(function () {
  "use strict";

  // A calm grey map, close to Rota's look: no shops or bus stops, muted roads.
  var STYLE = [
    {elementType: "geometry", stylers: [{color: "#F2F3F1"}]},
    {elementType: "labels.text.fill", stylers: [{color: "#5A6168"}]},
    {elementType: "labels.text.stroke", stylers: [{color: "#FFFFFF"}]},
    {featureType: "poi", stylers: [{visibility: "off"}]},
    {featureType: "transit", stylers: [{visibility: "off"}]},
    {featureType: "road", elementType: "geometry", stylers: [{color: "#FFFFFF"}]},
    {featureType: "road.highway", elementType: "geometry", stylers: [{color: "#E4E7E2"}]},
    {featureType: "road", elementType: "labels.icon", stylers: [{visibility: "off"}]},
    {featureType: "water", elementType: "geometry", stylers: [{color: "#CFDCDB"}]},
    {featureType: "water", elementType: "labels.text.fill", stylers: [{color: "#7E8C8A"}]},
    {featureType: "administrative", elementType: "geometry.stroke", stylers: [{color: "#D5DAD6"}]},
  ];

  function pinIcon(count, active) {
    var fill = active ? "#B5D334" : "#23272B";
    var ring = active ? "#23272B" : "#B5D334";
    var text = active ? "#23272B" : "#FFFFFF";
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44">' +
      '<circle cx="22" cy="22" r="18" fill="' + fill + '" stroke="' + ring + '" stroke-width="4"/>' +
      '<text x="22" y="27" text-anchor="middle" font-family="Arial, sans-serif" font-size="15" font-weight="700" fill="' + text + '">' +
      count + "</text></svg>";
    return {
      url: "data:image/svg+xml;charset=UTF-8," + encodeURIComponent(svg),
      scaledSize: new google.maps.Size(44, 44),
      anchor: new google.maps.Point(22, 22),
    };
  }

  // Google calls this when it refuses the key (wrong key, no billing, over the limit):
  // show Rota's own district map instead of Google's "Oops" box.
  window.gm_authFailure = function () {
    if (window.console) console.warn("Google Maps refused the key; showing Rota's own map.");
    location.replace(location.pathname + "?map=rota");
  };

  window.rotaGoogleMap = function () {
    var box = document.getElementById("google-map-full");
    var data = document.getElementById("map-points");
    if (!box || !data) return;
    var points = JSON.parse(data.textContent);
    var map = new google.maps.Map(box, {
      center: {lat: 41.02, lng: 28.98}, zoom: 11, styles: STYLE,
      disableDefaultUI: true, zoomControl: false,  // pinch or scroll to zoom; no +/- buttons
      gestureHandling: "greedy", clickableIcons: false,
      keyboardShortcuts: false,  // removes "Keyboard shortcuts" from the bottom line
    });
    var markers = [];
    var bounds = new google.maps.LatLngBounds();

    function choose(i) {
      markers.forEach(function (m, j) { m.setIcon(pinIcon(points[j].cars, i === j)); m.setZIndex(i === j ? 10 : 1); });
      if (window.rotaShowCard) window.rotaShowCard(points[i]);
    }

    points.forEach(function (p, i) {
      var marker = new google.maps.Marker({
        position: {lat: p.lat, lng: p.lng}, map: map, icon: pinIcon(p.cars, false),
        title: p.name + ": " + p.cars + (p.cars === 1 ? " car" : " cars"),
      });
      marker.addListener("click", function () { choose(i); map.panTo(marker.getPosition()); });
      markers.push(marker);
      bounds.extend(marker.getPosition());
    });

    var card = document.getElementById("map-car-card");
    if (points.length) {
      choose(0);
      var padding = {top: 90, left: 40, right: 40, bottom: (card && !card.hidden ? card.offsetHeight : 0) + 40};
      if (points.length > 1) {
        map.fitBounds(bounds, padding);
      } else {
        map.setCenter(bounds.getCenter());
        map.setZoom(13);
        map.panBy(0, padding.bottom / 2 - padding.top / 2);
      }
    }
  };
})();
