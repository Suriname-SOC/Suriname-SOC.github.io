// Cyber Academy (SOC Suriname): menu, illustraties en het kompas.
(function () {

  // --- Menu op smalle schermen ---
  var menuKnop = document.getElementById("menu-knop");
  var menu = document.getElementById("hoofdmenu");
  if (menuKnop && menu) {
    menuKnop.addEventListener("click", function () {
      var open = menu.classList.toggle("open");
      menuKnop.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // --- Illustraties bewegen alleen als ze in beeld zijn ---
  var illus = document.querySelectorAll(".illus-kader");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (items) {
      items.forEach(function (it) { it.target.classList.toggle("speelt", it.isIntersecting); });
    }, { threshold: 0.25 });
    illus.forEach(function (el) { io.observe(el); });
  } else {
    illus.forEach(function (el) { el.classList.add("speelt"); });
  }

  // --- Kompas: deuren gaan één voor één open, de naald wijst naar de deur ---
  // Zonder JS, zonder IntersectionObserver of bij prefers-reduced-motion staan
  // alle deuren gewoon open (zie style.css). Alleen hier gaan ze eerst dicht.
  var rustig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll("[data-kompas]").forEach(function (kompas) {
    var deuren = Array.prototype.slice.call(kompas.querySelectorAll(".deur"));
    var punten = kompas.querySelectorAll(".k-punt");
    if (rustig || !("IntersectionObserver" in window) || !deuren.length) return;
    var hoek = function (d) { return parseFloat(d.getAttribute("data-hoek")) || 0; };
    var zetNaald = function (h) { kompas.style.setProperty("--naald", h + "deg"); };
    var eindHoek = parseFloat(kompas.style.getPropertyValue("--naald")) || 0;
    kompas.classList.add("wacht");
    zetNaald(hoek(deuren[0]) - 35);

    var gezien = -1, volgende = 0, bezig = false;
    function pomp() {
      bezig = true;
      if (volgende > gezien || volgende >= deuren.length) { bezig = false; return; }
      bezig = true;
      var d = deuren[volgende];
      deuren.forEach(function (x) { x.classList.remove("huidig"); });
      if (d.classList.contains("op-slot")) {
        // de naald probeert het slot, het slot rammelt, de naald veert terug
        zetNaald(hoek(d) - 4);
        d.classList.add("rammelt");
        setTimeout(function () { zetNaald(eindHoek); d.classList.remove("rammelt"); }, 1100);
        volgende = deuren.length; bezig = false;
        return;
      }
      d.classList.add("open", "huidig");
      if (punten[volgende]) punten[volgende].classList.add("bereikt");
      zetNaald(hoek(d));
      volgende++;
      setTimeout(pomp, 950);
    }
    var io = new IntersectionObserver(function (items) {
      items.forEach(function (it) {
        if (!it.isIntersecting) return;
        gezien = Math.max(gezien, deuren.indexOf(it.target));
        io.unobserve(it.target);
      });
      if (!bezig) pomp();
    }, { rootMargin: "0px 0px -15% 0px", threshold: 0.6 });
    deuren.forEach(function (d) { io.observe(d); });
  });
})();
