/* MathMark: turn <figure class="chess" data-pgn="..."> into an interactive board using the
   bundled pgn-viewer (PGNV). The static SVG and move list stay in the page as the fallback and
   are hidden only once the viewer has started. Works offline.

   The figure carries the settings (from the theme's [chess] section, or the block):
   data-size, data-theme, data-orientation, data-ply, data-layout ("bottom" | "side"),
   data-coordinates, data-movelist and data-options (a JSON object: piece_style, notation,
   notation_layout, figurine, show_result, autoplay, moves_width). */
(function () {
  var THEMES = { brown: "brown", blue: "blue", green: "green", purple: "zeit", ic: "falken" };
  // our names for where the moves go -> PGNV's: "left" has the board on the left, moves right
  var LAYOUTS = { bottom: "top", side: "left" };

  function start() {
    if (!window.PGNV) return;
    var style = document.createElement("style");
    style.textContent =
      "figure.chess-interactive>svg.chess-svg,figure.chess-interactive>.chess-moves" +
      "{display:none!important}" +
      "figure.chess-interactive .chess-viewer{margin:0 auto;max-width:100%}";
    document.head.appendChild(style);
    var figures = document.querySelectorAll("figure.chess[data-pgn]");
    Array.prototype.forEach.call(figures, function (fig, i) {
      var id = "chess-viewer-" + i;
      var host = document.createElement("div");
      host.id = id;
      host.className = "chess-viewer";
      fig.insertBefore(host, fig.firstChild);
      var size = parseInt(fig.getAttribute("data-size"), 10) || 360;
      var ply = parseInt(fig.getAttribute("data-ply"), 10) || 0;
      var extra = {};
      try {
        extra = JSON.parse(fig.getAttribute("data-options") || "{}");
      } catch (error) {
        extra = {};
      }
      var side = fig.getAttribute("data-layout") === "side";
      var movesWidth = parseInt(extra.moves_width, 10) || 220;
      var options = {
        pgn: fig.getAttribute("data-pgn"),
        theme: THEMES[fig.getAttribute("data-theme")] || "brown",
        orientation: fig.getAttribute("data-orientation") || "white",
        pieceStyle: extra.piece_style || "merida",
        layout: LAYOUTS[side ? "side" : "bottom"],
        notation: extra.notation || "short",
        notationLayout:
          extra.notation_layout === "list" || extra.notation_layout === "inline"
            ? extra.notation_layout
            : side ? "list" : "inline", // "auto": a list in the side column, running text below
        figurine: extra.figurine && extra.figurine !== "none" ? extra.figurine : null,
        showResult: !!extra.show_result,
        showCoords: fig.getAttribute("data-coordinates") !== "false",
        locale: "en",
        boardSize: size + "px",
        width: (side ? size + movesWidth + 12 : size) + "px",
        headers: false,
        timerTime: parseInt(extra.autoplay, 10) || 700,
      };
      if (side) options.movesWidth = movesWidth + "px";
      if (ply > 0) options.startPlay = ply; // adjusted after testing in a browser
      try {
        PGNV.pgnView(id, options);
        fig.classList.add("chess-interactive");
        if (fig.getAttribute("data-movelist") === "false") fig.classList.add("chess-no-moves");
      } catch (error) {
        host.remove();
        if (window.console) console.warn("chess viewer failed", error);
      }
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
