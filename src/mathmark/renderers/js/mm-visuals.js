/* MathMark: starts the interactive engines for <figure class="mm-visual" data-mm-engine="...">.
   The static fallback stays in the figure and is hidden only once the engine has drawn; on any
   failure it simply stays. Engines (function-plot, Vega-Lite, Plotly, JSXGraph, Mermaid and
   Online3DViewer) are separate files named in #mm-config and loaded on demand, one at a time.
   Engines are bundled locally. Map tiles use the source explicitly configured in the document. */
(function () {
  var config;
  try { config = JSON.parse(document.getElementById("mm-config").textContent); }
  catch (error) { return; }
  window.MM_JS_BASE = config.base;

  var queue = Promise.resolve();   // pack loads must not overlap: two plotly bundles share a global
  var loaded = {};

  function addScript(url) {
    return new Promise(function (resolve, reject) {
      var tag = document.createElement("script");
      tag.src = url;
      tag.onload = resolve;
      tag.onerror = function () { reject(new Error("cannot load " + url)); };
      document.head.appendChild(tag);
    });
  }

  function addStyle(url) {
    return new Promise(function (resolve, reject) {
      var tag = document.createElement("link");
      tag.rel = "stylesheet";
      tag.href = url;
      tag.onload = resolve;
      tag.onerror = function () { reject(new Error("cannot load " + url)); };
      document.head.appendChild(tag);
    });
  }

  function loadPack(name) {
    if (loaded[name]) return loaded[name];
    var pack = config.packs[name];
    if (!pack) return Promise.reject(new Error("pack not on this page: " + name));
    loaded[name] = new Promise(function (resolve, reject) {
      queue = queue.then(function () {
        var previous = window[pack.global];
        var chain = Promise.all(pack.styles.map(function (s) { return addStyle(config.base + s); }));
        pack.scripts.forEach(function (s) {
          chain = chain.then(function () { return addScript(config.base + s); });
        });
        return chain.then(function () {
          if (pack.alias) {           // keep each bundle under its own name
            window[pack.alias] = window[pack.global];
            window[pack.global] = previous;
          }
          resolve();
        });
      }).catch(function (error) { reject(error); });
    });
    return loaded[name];
  }

  function colors(figure) {
    var text = getComputedStyle(figure).color || "#222";
    var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    return { text: text, dark: dark, grid: dark ? "rgba(255,255,255,.15)" : "rgba(0,0,0,.12)" };
  }

  var engines = {
    leaflet: function (figure, host, spec) {
      return loadPack("leaflet").then(function () {
        var L = window.L;
        var cfg = spec.config;
        host.style.height = cfg.height + "px";
        var map = L.map(host, { scrollWheelZoom: false, maxZoom: 21 })
          .setView([cfg.center.lat, cfg.center.lon], cfg.zoom);
        var layers = [];
        function label(layer, value) {
          if (!value) return;
          var node = document.createElement("span");
          node.textContent = value;
          layer.bindPopup(node);
        }
        if (cfg.tiles) {
          var credit = document.createElement("span");
          credit.textContent = cfg.tiles.attribution;
          if (cfg.tiles.osm) {
            credit.textContent = "";
            var source = document.createElement("a");
            source.href = "https://www.openstreetmap.org/copyright";
            source.textContent = "OpenStreetMap contributors";
            credit.appendChild(document.createTextNode("\u00a9 "));
            credit.appendChild(source);
          }
          var tileLayer = L.tileLayer(cfg.tiles.url, {
            attribution: credit.outerHTML, maxZoom: 21,
            maxNativeZoom: cfg.tiles.osm ? 19 : 21
          });
          var warned = false;
          tileLayer.on("tileerror", function () {
            if (warned) return;
            warned = true;
            var notice = L.control({position: "bottomleft"});
            notice.onAdd = function () {
              var node = document.createElement("div");
              node.className = "mm-map-notice";
              node.setAttribute("role", "status");
              node.textContent = "Basemap tiles unavailable; overlays remain visible.";
              return node;
            };
            notice.addTo(map);
          });
          tileLayer.addTo(map);
        }
        if (cfg.geojson) {
          layers.push(L.geoJSON(cfg.geojson, {
            onEachFeature: function (feature, layer) {
              label(layer, feature.properties && feature.properties.name);
            },
            pointToLayer: function (feature, p) {
              return L.circleMarker(p, {radius: 6});
            }
          }).addTo(map));
        }
        (cfg.markers || []).forEach(function (item) {
          var marker = L.circleMarker([item.position.lat, item.position.lon], {
            radius: 7, color: "#075985", fillColor: "#38bdf8", fillOpacity: 0.95
          }).addTo(map);
          label(marker, item.label);
          var element = marker.getElement();
          if (element) {
            element.setAttribute("tabindex", "0");
            element.setAttribute("role", "button");
            element.setAttribute("aria-label", item.label || "Map marker");
            element.addEventListener("keydown", function (event) {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                marker.openPopup();
              }
            });
          }
          layers.push(marker);
        });
        if (cfg.fit_bounds && layers.length) {
          var bounds = L.featureGroup(layers).getBounds();
          if (bounds.isValid()) map.fitBounds(bounds, {padding: [24, 24], maxZoom: cfg.zoom});
        }
        L.control.scale().addTo(map);
        if (window.ResizeObserver) {
          new ResizeObserver(function () { map.invalidateSize({pan: false}); }).observe(host);
        }
      });
    },
    "function-plot": function (figure, host, spec) {
      return loadPack("function-plot").then(function () {
        var options = Object.assign({}, spec.options, { target: host });
        var room = host.clientWidth || figure.clientWidth;
        if (room && options.width > room) {
          options.height = Math.round(options.height * room / options.width);
          options.width = room;
        }
        window.functionPlot(options);
      });
    },

    "vega-lite": function (figure, host, spec) {
      return loadPack("vega").then(function () {
        var c = colors(figure);
        var theme = {
          background: null,
          view: { stroke: null },
          axis: { labelColor: c.text, titleColor: c.text, gridColor: c.grid, domainColor: c.text,
                  tickColor: c.text },
          legend: { labelColor: c.text, titleColor: c.text },
          title: { color: c.text }
        };
        return window.vegaEmbed(host, spec.spec, {
          actions: false, renderer: "svg", config: theme, mode: "vega-lite"
        });
      });
    },

    plotly: function (figure, host, spec) {
      var pack = spec.pack || "plotly";
      return loadPack(pack).then(function () {
        var lib = window[config.packs[pack].alias];
        var c = colors(figure);
        var layout = spec.figure.layout || {};
        layout.font = Object.assign({ color: c.text }, layout.font);
        ["xaxis", "yaxis"].forEach(function (axis) {
          if (layout[axis] !== undefined || true) {
            layout[axis] = Object.assign({ gridcolor: c.grid, zerolinecolor: c.grid }, layout[axis]);
          }
        });
        return lib.newPlot(host, spec.figure.data, layout, spec.figure.config || {});
      });
    },

    jsxgraph: function (figure, host, spec) {
      return loadPack("jsxgraph").then(function () {
        var cfg = spec.config;
        host.id = host.id || "mm-jxg-" + Math.random().toString(36).slice(2, 9);
        host.style.height = (cfg.height || 360) + "px";
        var board = window.JXG.JSXGraph.initBoard(host.id, {
          boundingbox: cfg.boundingbox, axis: cfg.axis !== false, grid: !!cfg.grid,
          showCopyright: false, showNavigation: true, keepAspectRatio: !!cfg.keepAspectRatio
        });
        var made = {};
        (cfg.elements || []).forEach(function (item) {
          var args = (item.args || []).map(function (arg) {
            if (typeof arg === "string" && arg.charAt(0) === "@" && made[arg.slice(1)]) {
              return made[arg.slice(1)];
            }
            return arg;
          });
          var element = board.create(item.type, args, item.attrs || {});
          if (item.id) made[item.id] = element;
        });
      });
    },

    mermaid: function (figure, host, spec) {
      return loadPack("mermaid").then(function () {
        var m = window.mermaid && (window.mermaid.default || window.mermaid);
        var c = colors(figure);
        if (!engines._mermaidReady) {
          m.initialize({ startOnLoad: false, securityLevel: "strict",
                         theme: c.dark ? "dark" : "default" });
          engines._mermaidReady = true;
        }
        engines._mermaidCount = (engines._mermaidCount || 0) + 1;
        return m.render("mm-mermaid-" + engines._mermaidCount, spec.source).then(function (out) {
          host.innerHTML = out.svg;
        });
      });
    },

    o3dv: function (figure, host, spec) {
      return loadPack("o3dv").then(function () {
        var OV = window.OV;
        var files = spec.files.map(function (item) {
          var raw = atob(item.data);
          var bytes = new Uint8Array(raw.length);
          for (var i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
          return new File([bytes], item.name);
        });
        var c = colors(figure);
        var bg = spec.background || (c.dark ? [22, 27, 34, 255] : [255, 255, 255, 255]);
        var params = {
          backgroundColor: new OV.RGBAColor(bg[0], bg[1], bg[2], bg[3] === undefined ? 255 : bg[3])
        };
        if (spec.color) params.defaultColor = new OV.RGBColor(spec.color[0], spec.color[1], spec.color[2]);
        host.style.height = (spec.height || 420) + "px";
        OV.Init3DViewerFromFileList(host, files, params);
      });
    }
  };

  function start(figure) {
    var holder = figure.querySelector("script.mm-spec");
    var host = figure.querySelector(".mm-host");
    if (!holder || !host) return;
    var spec;
    try { spec = JSON.parse(holder.textContent); } catch (error) { return; }
    var engine = engines[figure.getAttribute("data-mm-engine")];
    if (!engine) return;
    figure.classList.add("mm-starting");
    Promise.resolve().then(function () { return engine(figure, host, spec); }).then(
      function () { figure.classList.remove("mm-starting"); figure.classList.add("mm-live"); },
      function (error) {
        figure.classList.remove("mm-starting");
        figure.classList.add("mm-failed");
        if (window.console) console.warn("MathMark: " + figure.getAttribute("data-mm-engine") +
                                         " did not start", error);
        host.textContent = "";
      }
    );
  }

  function run() {
    var figures = document.querySelectorAll("figure.mm-visual[data-mm-engine]");
    if (!("IntersectionObserver" in window)) {
      Array.prototype.forEach.call(figures, start);
      return;
    }
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          observer.unobserve(entry.target);
          start(entry.target);
        }
      });
    }, { rootMargin: "300px" });
    Array.prototype.forEach.call(figures, function (figure) { observer.observe(figure); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run);
  else run();
})();
