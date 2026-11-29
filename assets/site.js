// Click any image with class "zoom" to see it big. Arrow keys / Esc work too.
(function () {
  var imgs = Array.prototype.slice.call(document.querySelectorAll("img.zoom"));
  if (imgs.length) {
    var box = document.createElement("div");
    box.className = "lightbox";
    box.innerHTML =
      '<button class="lb-close" aria-label="Close">&times;</button>' +
      '<button class="lb-prev" aria-label="Previous">&#8249;</button>' +
      '<img alt="">' +
      '<button class="lb-next" aria-label="Next">&#8250;</button>' +
      '<span class="lb-count"></span>';
    document.body.appendChild(box);
    var big = box.querySelector("img");
    var count = box.querySelector(".lb-count");
    var i = 0;

    function show(n) {
      i = (n + imgs.length) % imgs.length;
      big.src = imgs[i].src;
      big.alt = imgs[i].alt;
      count.textContent = imgs.length > 1 ? (i + 1) + " / " + imgs.length : "";
      box.classList.add("open");
    }
    function hide() { box.classList.remove("open"); }

    imgs.forEach(function (im, n) {
      im.addEventListener("click", function () { show(n); });
    });
    box.querySelector(".lb-close").onclick = hide;
    box.querySelector(".lb-prev").onclick = function (e) { e.stopPropagation(); show(i - 1); };
    box.querySelector(".lb-next").onclick = function (e) { e.stopPropagation(); show(i + 1); };
    box.addEventListener("click", function (e) { if (e.target === box || e.target === big) hide(); });
    document.addEventListener("keydown", function (e) {
      if (!box.classList.contains("open")) return;
      if (e.key === "Escape") hide();
      if (e.key === "ArrowLeft") show(i - 1);
      if (e.key === "ArrowRight") show(i + 1);
    });
  }

  // Close the dropdown menus when you click somewhere else
  document.addEventListener("click", function (e) {
    document.querySelectorAll("details.menu[open]").forEach(function (d) {
      if (!d.contains(e.target)) d.removeAttribute("open");
    });
  });
})();
