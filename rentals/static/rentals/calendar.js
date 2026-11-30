/* Rota's date picker: replaces the browser's own date popup with a calendar in the
   site's look. Without JavaScript the plain date fields still work.

   Each <input type="date" data-calendar> becomes a read-only text box showing the date
   in words ("Fri 11 Dec 2026"); a hidden field carries the real yyyy-mm-dd value with the
   same name, so the server sees exactly what it saw before. Two date fields in one
   form are a range: the days between them are tinted, and the second field can't be
   on or before the first. Keyboard: arrows move, Enter picks, Escape closes. */
(function () {
  "use strict";

  var MONTHS = ["January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December"];
  var DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];  // Monday first, as in Türkiye
  var SHORT_DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

  function iso(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function parse(value) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || "");
    return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
  }
  function words(d) {
    return SHORT_DAYS[d.getDay()] + " " + d.getDate() + " " + MONTHS[d.getMonth()].slice(0, 3) + " " + d.getFullYear();
  }
  function sameDay(a, b) { return a && b && iso(a) === iso(b); }
  function today() { var t = new Date(); return new Date(t.getFullYear(), t.getMonth(), t.getDate()); }

  var openPicker = null;

  function setUp(input) {
    var hidden = document.createElement("input");
    hidden.type = "hidden";
    hidden.name = input.name;
    hidden.value = input.value;
    input.removeAttribute("name");
    input.type = "text";
    input.readOnly = true;
    input.classList.add("calendar-field");
    input.setAttribute("aria-haspopup", "dialog");
    input.placeholder = "Choose a date";
    input.after(hidden);

    var picker = {input: input, hidden: hidden, partner: null, isEnd: false, view: null, panel: null};
    input.calendar = picker;
    show(picker);

    input.addEventListener("click", function () { open(picker); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " " || e.key === "ArrowDown") { e.preventDefault(); open(picker); }
    });
    return picker;
  }

  function show(picker) {
    var d = parse(picker.hidden.value);
    picker.input.value = d ? words(d) : "";
  }

  function choose(picker, d) {
    picker.hidden.value = iso(d);
    show(picker);
    // Tell the page (e.g. the car page's live price) that a date was picked.
    picker.hidden.dispatchEvent(new Event("change", {bubbles: true}));
    close();
    // Picking the start of a range: move the end on if it no longer fits, then ask for it.
    if (picker.partner && !picker.isEnd) {
      var end = parse(picker.partner.hidden.value);
      if (!end || end <= d) {
        picker.partner.hidden.value = "";
        show(picker.partner);
        open(picker.partner, new Date(d.getFullYear(), d.getMonth(), 1));
        return;
      }
    }
    picker.input.focus();
  }

  function close() {
    if (!openPicker) return;
    openPicker.panel.remove();
    document.body.style.paddingBottom = "";
    openPicker.panel = null;
    openPicker.input.setAttribute("aria-expanded", "false");
    openPicker = null;
  }

  function open(picker, month) {
    close();
    var start = picker.isEnd && picker.partner ? parse(picker.partner.hidden.value) : null;
    var chosen = parse(picker.hidden.value);
    var base = month || chosen || start || today();
    picker.view = new Date(base.getFullYear(), base.getMonth(), 1);
    picker.panel = document.createElement("div");
    picker.panel.className = "calendar";
    picker.panel.setAttribute("role", "dialog");
    picker.panel.setAttribute("aria-label", "Choose a date");
    picker.input.parentNode.appendChild(picker.panel);
    picker.input.setAttribute("aria-expanded", "true");
    openPicker = picker;
    draw(picker, chosen || (start ? new Date(start.getTime() + 86400000) : null) || today());
    // Near the bottom of the screen the price bar and menu would hide part of it:
    // open it above the field when there is room there, otherwise scroll it into view.
    var box = picker.panel.getBoundingClientRect();
    var limit = window.innerHeight;
    document.querySelectorAll(".price-bar, .tab-bar").forEach(function (bar) {
      var top = bar.getBoundingClientRect().top;
      if (top > 0 && top < limit) limit = top;  // stay clear of the bars fixed at the bottom
    });
    var over = box.bottom - (limit - 12);
    if (over > 0) {
      var field = picker.input.getBoundingClientRect();
      if (field.top - box.height - 12 > 80) {
        picker.panel.classList.add("calendar-up");
      } else {
        // Give the page room below for a moment, so it can scroll the whole calendar into view.
        document.body.style.paddingBottom = over + 120 + "px";
        window.scrollBy(0, over);
      }
    }
  }

  function draw(picker, focusDay) {
    var panel = picker.panel;
    var view = picker.view;
    var first = today();
    var rangeStart = picker.isEnd && picker.partner ? parse(picker.partner.hidden.value) : parse(picker.hidden.value);
    var rangeEnd = picker.isEnd ? parse(picker.hidden.value) : (picker.partner ? parse(picker.partner.hidden.value) : null);
    if (picker.isEnd && rangeStart) first = new Date(rangeStart.getTime() + 86400000);  // return after pickup

    var html = '<div class="calendar-head">' +
      '<button type="button" class="calendar-nav" data-step="-1" aria-label="Previous month">&#8249;</button>' +
      '<p class="calendar-month" aria-live="polite">' + MONTHS[view.getMonth()] + " " + view.getFullYear() + "</p>" +
      '<button type="button" class="calendar-nav" data-step="1" aria-label="Next month">&#8250;</button></div>' +
      '<div class="calendar-grid" role="grid">';
    DAYS.forEach(function (name) { html += '<span class="calendar-weekday" aria-hidden="true">' + name + "</span>"; });
    var offset = (view.getDay() + 6) % 7;  // Monday = 0
    for (var i = 0; i < offset; i++) html += "<span></span>";
    var days = new Date(view.getFullYear(), view.getMonth() + 1, 0).getDate();
    for (var day = 1; day <= days; day++) {
      var d = new Date(view.getFullYear(), view.getMonth(), day);
      var classes = ["calendar-day"];
      if (sameDay(d, today())) classes.push("is-today");
      if (sameDay(d, rangeStart) || sameDay(d, rangeEnd)) classes.push("is-chosen");
      if (rangeStart && rangeEnd && d > rangeStart && d < rangeEnd) classes.push("in-range");
      var off = d < first;
      html += '<button type="button" class="' + classes.join(" ") + '" data-date="' + iso(d) + '"' +
        (off ? " disabled" : "") + ' tabindex="' + (sameDay(d, focusDay) ? "0" : "-1") + '"' +
        ' aria-label="' + words(d) + '"' + (sameDay(d, picker.isEnd ? rangeEnd : rangeStart) ? ' aria-pressed="true"' : "") +
        ">" + day + "</button>";
    }
    html += '</div><div class="calendar-foot"><button type="button" class="calendar-close">Close</button></div>';
    panel.innerHTML = html;

    var focusButton = panel.querySelector('.calendar-day[tabindex="0"]:not([disabled])') ||
      panel.querySelector(".calendar-day:not([disabled])");
    if (focusButton) { focusButton.tabIndex = 0; focusButton.focus({preventScroll: true}); }

    panel.querySelectorAll(".calendar-nav").forEach(function (b) {
      b.addEventListener("click", function () {
        picker.view = new Date(view.getFullYear(), view.getMonth() + +b.dataset.step, 1);
        draw(picker, picker.view);
      });
    });
    panel.querySelector(".calendar-close").addEventListener("click", function () { close(); picker.input.focus(); });
    panel.addEventListener("click", function (e) {
      // Clicks inside stay inside: the panel redraws, so the clicked button may be gone
      // by the time the page-wide "click outside closes" handler would look at it.
      e.stopPropagation();
      var b = e.target.closest(".calendar-day");
      if (b && !b.disabled) choose(picker, parse(b.dataset.date));
    });
    panel.addEventListener("keydown", function (e) {
      var b = e.target.closest(".calendar-day");
      if (e.key === "Escape") { e.preventDefault(); close(); picker.input.focus(); return; }
      if (!b) return;
      var step = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7}[e.key];
      if (!step) return;
      e.preventDefault();
      var next = new Date(parse(b.dataset.date).getTime());
      next.setDate(next.getDate() + step);
      if (next.getMonth() !== view.getMonth()) picker.view = new Date(next.getFullYear(), next.getMonth(), 1);
      draw(picker, next);
    });
  }

  document.addEventListener("click", function (e) {
    if (openPicker && !openPicker.panel.contains(e.target) && e.target !== openPicker.input) close();
  });

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("form").forEach(function (form) {
      var pickers = Array.prototype.map.call(form.querySelectorAll('input[type="date"][data-calendar]'), setUp);
      if (pickers.length === 2) {  // a range: pickup and return, or first and last day
        pickers[0].partner = pickers[1];
        pickers[1].partner = pickers[0];
        pickers[1].isEnd = true;
      }
    });
  });
})();
