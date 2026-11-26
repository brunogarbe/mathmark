/* MathMark: Copy and Download buttons for code blocks (.mm-code-block).
   Prism does the colouring (loaded separately); this script only adds the buttons, so it keeps
   working if the highlighter is switched off. The text copied or saved is the block's source. */
(function () {
  var EXT = {
    python: "py", javascript: "js", typescript: "ts", bash: "sh", powershell: "ps1", c: "c",
    cpp: "cpp", csharp: "cs", java: "java", rust: "rs", go: "go", sql: "sql", markup: "html",
    html: "html", xml: "xml", css: "css", json: "json", yaml: "yaml", markdown: "md",
    latex: "tex", typst: "typ", ruby: "rb", php: "php", lua: "lua", r: "r", kotlin: "kt",
    swift: "swift", toml: "toml", ini: "ini", diff: "diff", docker: "Dockerfile"
  };

  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  function sourceOf(block) {
    var code = block.querySelector("pre code") || block.querySelector("pre");
    return code ? code.textContent : "";
  }

  function fileName(block) {
    var pre = block.querySelector("pre");
    var given = pre && pre.getAttribute("data-filename");
    if (given) return given;
    var lang = (block.getAttribute("data-lang") || "").toLowerCase();
    return "code." + (EXT[lang] || (lang && /^[a-z0-9]{1,8}$/.test(lang) ? lang : "txt"));
  }

  function flash(button, text) {
    var original = button.getAttribute("data-label") || button.textContent;
    button.setAttribute("data-label", original);
    button.textContent = text;
    button.classList.add("mm-code-done");
    clearTimeout(button._mmTimer);
    button._mmTimer = setTimeout(function () {
      button.textContent = original;
      button.classList.remove("mm-code-done");
    }, 1600);
  }

  function legacyCopy(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.cssText = "position:fixed;top:0;left:0;opacity:0";
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (error) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function copy(block, button) {
    var text = sourceOf(block);
    var done = function (ok) { flash(button, ok ? "Copied" : "Copy failed"); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); },
        function () { done(legacyCopy(text)); });
    } else {
      done(legacyCopy(text));
    }
  }

  function download(block, button) {
    var blob = new Blob([sourceOf(block)], { type: "text/plain;charset=utf-8" });
    var link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = fileName(block);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(function () { URL.revokeObjectURL(link.href); }, 2000);
    flash(button, "Saved");
  }

  ready(function () {
    Array.prototype.forEach.call(document.querySelectorAll(".mm-code-actions"), function (box) {
      box.hidden = false;  // the buttons do nothing without this script, so they start hidden
    });
    document.addEventListener("click", function (event) {
      var button = event.target.closest ? event.target.closest("[data-mm-action]") : null;
      if (!button) return;
      var block = button.closest(".mm-code-block");
      if (!block) return;
      if (button.getAttribute("data-mm-action") === "copy") copy(block, button);
      else download(block, button);
    });
  });
})();
