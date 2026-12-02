/* MathMark table of contents: fold sub-sections, follow the page (scroll-spy), put the sidebar
   next to the text, and turn it into a drawer on narrow screens. Inlined after the sidebar. */
(function () {
  "use strict";
  var root = document.currentScript && document.currentScript.parentNode;
  if (!root || !root.classList.contains("mm-toc-root")) return;
  var WIDE = window.matchMedia("(min-width: 64rem)"); /* keep in step with toc.css */

  /* Run once the whole page has been parsed. Not on DOMContentLoaded: that waits for deferred
     scripts (MathJax from a CDN), which could keep the sidebar hidden for a long time. */
  function ready(fn) {
    if (document.readyState !== "loading") return fn();
    var done = false;
    function go() {
      if (done || document.readyState === "loading") return;
      done = true;
      fn();
    }
    document.addEventListener("readystatechange", go);
    document.addEventListener("DOMContentLoaded", go);
  }

  /* Keep the sidebar out of sight until it is folded and placed, so the page never shows it
     unfolded at the window edge for a moment and then jumping into position. Set here, not in
     the sheet, so it works with any copy of toc.css; without scripting nothing is hidden. */
  root.style.visibility = "hidden";
  ready(function () {
    try {
      start();
    } finally {
      root.style.visibility = "";
    }
  });

  function start() {
    var nav = root.querySelector(".mm-toc");
    var openButton = root.querySelector(".mm-toc-open");
    var backdrop = root.querySelector(".mm-toc-backdrop");
    var collapsed = root.getAttribute("data-collapsed") === "true";

    /* --- entries: each link, its list item and the heading it points at --------------------- */
    var entries = [];
    Array.prototype.forEach.call(nav.querySelectorAll("a.mm-toc-link"), function (link) {
      var id = link.getAttribute("href").slice(1);
      try { id = decodeURIComponent(id); } catch (e) { /* keep the raw id */ }
      var heading = document.getElementById(id);
      if (heading) entries.push({ link: link, item: link.closest("li"), heading: heading });
    });
    entries.sort(function (a, b) {
      return a.heading.compareDocumentPosition(b.heading) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1;
    });

    /* --- fold and unfold ------------------------------------------------------------------- */
    function fold(item, open) {
      var button = item.querySelector(":scope > .mm-toc-row > .mm-toc-fold");
      var list = item.querySelector(":scope > .mm-toc-list");
      if (!button || !list) return;
      button.setAttribute("aria-expanded", open ? "true" : "false");
      list.hidden = !open;
      item.classList.toggle("is-folded", !open);
    }

    Array.prototype.forEach.call(nav.querySelectorAll("li.has-children"), function (item) {
      if (collapsed) fold(item, false);
      item.querySelector(":scope > .mm-toc-row > .mm-toc-fold").addEventListener("click", function () {
        var open = this.getAttribute("aria-expanded") !== "true";
        item.setAttribute("data-manual", "1");
        fold(item, open);
      });
    });
    root.classList.add("is-ready");

    /* --- scroll-spy ------------------------------------------------------------------------ */
    /* The entry being read is highlighted together with its parents. Like an accordion, only the
       branch being read is unfolded (when the theme says `collapsed`); a branch the reader folds
       or unfolds by hand stays that way until the reading moves to another top-level section. */
    var current = null;
    var section = null; /* the top-level <li> being read */
    var lit = [];

    function show(entry) {
      if (entry === current) return;
      if (current) current.link.removeAttribute("aria-current");
      lit.forEach(function (link) { link.classList.remove("is-current", "is-on-path"); });
      lit = [];
      current = entry;
      var branch = [];
      if (entry) {
        entry.link.setAttribute("aria-current", "location");
        entry.link.classList.add("is-current");
        lit.push(entry.link);
        for (var li = entry.item.parentNode.closest("li"); li; li = li.parentNode.closest("li")) {
          branch.push(li);
          var parent = li.querySelector(":scope > .mm-toc-row > .mm-toc-link");
          parent.classList.add("is-on-path");
          lit.push(parent);
        }
      }
      var top = branch.length ? branch[branch.length - 1] : entry ? entry.item : null;
      var moved = top !== section;
      section = top;
      Array.prototype.forEach.call(nav.querySelectorAll("li.has-children"), function (item) {
        if (moved) item.removeAttribute("data-manual");
        if (item.hasAttribute("data-manual")) return;
        var inBranch = branch.indexOf(item) >= 0 || (entry && item === entry.item);
        if (inBranch) fold(item, true);
        else if (collapsed) fold(item, false);
      });
      if (entry) keepInView(entry.link);
    }
    function keepInView(link) {
      if (nav.scrollHeight <= nav.clientHeight) return;
      var box = nav.getBoundingClientRect();
      var at = link.getBoundingClientRect();
      if (at.top < box.top + 48) nav.scrollTop -= box.top + 48 - at.top;
      else if (at.bottom > box.bottom - 16) nav.scrollTop += at.bottom - box.bottom + 16;
    }

    function spy() {
      var line = Math.min(120, window.innerHeight * 0.25);
      var found = null;
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].heading.getBoundingClientRect().top <= line) found = entries[i];
        else break;
      }
      var doc = document.documentElement;
      if (entries.length && window.innerHeight + window.pageYOffset >= doc.scrollHeight - 2) {
        found = entries[entries.length - 1]; /* the end of the page belongs to the last section */
      }
      show(found);
    }

    var waiting = false;
    function schedule() {
      if (waiting) return;
      waiting = true;
      window.requestAnimationFrame(function () { waiting = false; spy(); });
    }
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    spy();

    /* --- the drawer of narrow screens ------------------------------------------------------- */
    function isOpen() {
      return root.classList.contains("is-open");
    }

    function sync() {
      openButton.setAttribute("aria-expanded", isOpen() ? "true" : "false");
    }

    /* --- next to the text -------------------------------------------------------------------- */
    /* Put the sidebar just outside the article when the window has room there (it is then
       floating beside the text, as on a wiki page); otherwise it stays at the window edge and the
       page is moved over (see toc.css). Measured with the page unmoved. */
    var GAP = 24, MIN = 176;
    function place() {
      root.classList.remove("is-near");
      follow(); /* clears the placement set for the beside-the-text state */
      if (!WIDE.matches) return;
      var article = document.querySelector("article");
      if (!article) return;
      root.classList.add("is-measuring"); /* no page padding while measuring */
      var box = article.getBoundingClientRect();
      root.classList.remove("is-measuring");
      var left = root.getAttribute("data-position") === "left";
      var room = left ? box.left : document.documentElement.clientWidth - box.right;
      var fit = Math.floor(room - GAP - 12);  /* the widest the sidebar can be */
      if (fit < MIN) return;
      /* The sidebar hugs the article: it is as wide as its widest entry (up to the room there is)
         and sits the gap away from the text. The width is fixed here, with every branch counted,
         so folding and unfolding while scrolling never moves it sideways. */
      root.classList.add("is-near"); /* measured with the padding it will have */
      var width = Math.max(MIN, Math.min(fit, naturalWidth(), 384));
      root.style.setProperty("--mm-toc-w", width + "px");
      var edge = left ? box.left - GAP - width : box.right + GAP;
      root.style.setProperty("--mm-toc-edge", edge + "px");
      follow();
    }

    /* The width the list needs when it is as wide as its longest line, every branch unfolded. */
    function naturalWidth() {
      var lists = nav.querySelectorAll(".mm-toc-list");
      var hidden = [];
      Array.prototype.forEach.call(lists, function (list) {
        hidden.push(list.hidden);
        list.hidden = false;
      });
      nav.style.width = "max-content";
      nav.style.maxWidth = "none";
      var width = Math.ceil(nav.getBoundingClientRect().width);
      nav.style.width = nav.style.maxWidth = "";
      Array.prototype.forEach.call(lists, function (list, i) { list.hidden = hidden[i]; });
      return width;
    }
    /* The sidebar starts level with the first section of the page, after the title block and its
       abstract. It rises with the page until it reaches the top margin, where it stays. Returns
       that place, in window coordinates. */
    var TOP = 24;
    function startOfBody() {
      var article = document.querySelector("article");
      if (!article) return TOP;
      var section = article.querySelector(":scope > section");
      var first = section && (section.firstElementChild || section);
      if (first) return first.getBoundingClientRect().top;
      var header = article.querySelector(":scope > header");
      return (header || article).getBoundingClientRect()[header ? "bottom" : "top"];
    }
    function follow() {
      if (!WIDE.matches) {
        nav.style.top = nav.style.maxHeight = nav.style.paddingTop = ""; /* the drawer: the sheet's */
        return;
      }
      var top = Math.max(TOP, Math.round(startOfBody()));
      root.style.setProperty("--mm-toc-top", top + "px");
      /* set on the element too, so an older copy of toc.css next to the page cannot pin it high */
      nav.style.top = top + "px";
      if (root.classList.contains("is-near")) {
        nav.style.maxHeight = "calc(100vh - " + (top + TOP) + "px)";
      } else {
        nav.style.maxHeight = ""; /* at the window edge it runs down to the bottom */
        nav.style.paddingTop = "0";
      }
    }
    place();
    follow();
    window.addEventListener("scroll", follow, { passive: true });
    window.addEventListener("resize", follow);
    window.addEventListener("load", follow);
    /* images, diagrams and typeset math change the page's height after it loads */
    if (window.ResizeObserver) new ResizeObserver(follow).observe(document.body);
    window.addEventListener("resize", place);
    window.addEventListener("load", place);

    function setOpen(open) {
      root.classList.toggle("is-open", open);
      sync();
    }

    openButton.addEventListener("click", function () {
      setOpen(true);
      if (current) keepInView(current.link);
      var first = nav.querySelector("a.mm-toc-link");
      if (first) first.focus();
    });
    backdrop.addEventListener("click", function () { setOpen(false); });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && isOpen()) {
        setOpen(false);
        openButton.focus();
      }
    });
    nav.addEventListener("click", function (event) {
      var link = event.target.closest ? event.target.closest("a.mm-toc-link") : null;
      if (link && !WIDE.matches) setOpen(false); /* the drawer gets out of the way */
    });
    if (WIDE.addEventListener) WIDE.addEventListener("change", place);
    sync();
  }
})();
