/* MathMark: turn <figure class="chess" data-pgn="..."> into an interactive board using the
   bundled pgn-viewer (PGNV). The static SVG and move list stay in the page as the fallback and
   are hidden only once the viewer has started. Works offline. */
(function () {
  var THEMES = { brown: "brown", blue: "blue", green: "green", purple: "zeit", ic: "falken" };

  function start() {
    if (!window.PGNV) return;
    var style = document.createElement("style");
    style.textContent =
      "figure.chess-interactive>svg.chess-svg,figure.chess-interactive>.chess-moves{display:none}" +
      "figure.chess-interactive .chess-viewer{margin:0 auto;max-width:100%}";
    document.head.appendChild(style);
    var figures = document.querySelectorAll("figure.chess[data-pgn]");
    Array.prototype.forEach.call(figures, function (fig, i) {
      var id = "chess-viewer-" + i;
      var host = document.createElement("div");
      host.id = id;
      host.className = "chess-viewer";
      fig.insertBefore(host, fig.firstChild);
      var size = parseInt(fig.getAttribute("data-size"), 10) || 280;
      var ply = parseInt(fig.getAttribute("data-ply"), 10) || 0;
      var options = {
        pgn: fig.getAttribute("data-pgn"),
        theme: THEMES[fig.getAttribute("data-theme")] || "brown",
        orientation: fig.getAttribute("data-orientation") || "white",
        pieceStyle: "merida",
        locale: "en",
        width: size + "px",
        headers: false,
        timerTime: 700,
      };
      if (ply > 0) options.startPlay = ply; // adjusted after testing in a browser
      try {
        PGNV.pgnView(id, options);
        fig.classList.add("chess-interactive");
      } catch (error) {
        host.remove();
        if (window.console) console.warn("chess viewer failed", error);
      }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
