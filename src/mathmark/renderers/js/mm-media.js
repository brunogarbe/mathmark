/* MathMark local media and alphaTab. No document-supplied JavaScript is evaluated. */
(function () {
  "use strict";
  var configNode = document.getElementById("mm-config");
  var config = configNode ? JSON.parse(configNode.textContent) : {base: "js/"};
  var base = new URL(config.base + "vendor/", document.baseURI);
  var alphaReady;
  var mediaReady = {};
  var cleanups = [];
  var localFile = window.location.protocol === "file:";

  function bytes(encoded) {
    var raw = atob(encoded);
    var data = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) data[i] = raw.charCodeAt(i);
    return data;
  }

  function notice(figure, message) {
    var status = figure.querySelector(".mm-media-status");
    if (!status) {
      status = document.createElement("p");
      status.className = "mm-media-status";
      status.setAttribute("role", "status");
      figure.appendChild(status);
    }
    status.textContent = message;
  }

  function alpha() {
    if (!alphaReady) alphaReady = new Promise(function (resolve, reject) {
      if (window.alphaTab) { resolve(window.alphaTab); return; }
      var script = document.createElement("script");
      script.src = new URL("alphatab/alphaTab.min.js", base).href;
      script.onload = function () { resolve(window.alphaTab); };
      script.onerror = function () { reject(new Error("alphaTab could not be loaded")); };
      document.head.appendChild(script);
    });
    return alphaReady;
  }

  function specOf(figure) {
    return JSON.parse(figure.querySelector("script.mm-spec").textContent);
  }

  function setupMedia(figure) {
    var spec = specOf(figure);
    var media = figure.querySelector("audio, video");
    if (!media) return;
    var start = spec.start || 0;
    function initialize() {
      if (start >= media.duration || (spec.end && spec.end > media.duration + 0.1)) {
        notice(figure, "The requested playback interval exceeds this media's duration.");
      }
      if (start < media.duration && media.currentTime < start) media.currentTime = start;
    }
    media.addEventListener("loadedmetadata", initialize);
    if (media.readyState >= 1) initialize();
    media.addEventListener("play", function () {
      if (media.currentTime < start || (spec.end && media.currentTime >= spec.end)) {
        media.currentTime = start;
      }
    });
    media.addEventListener("seeked", function () {
      if (media.currentTime < start) media.currentTime = start;
      else if (spec.end && media.currentTime > spec.end) media.currentTime = spec.end;
    });
    media.addEventListener("timeupdate", function () {
      if (spec.end && media.currentTime >= spec.end) {
        if (spec.loop) media.currentTime = start;
        else { media.pause(); media.currentTime = spec.end; }
      }
    });
    media.addEventListener("error", function () {
      notice(figure, "The media file could not be played. Try the download link or another format.");
    });
    if (localFile || (spec.engine !== "auto" && spec.engine !== "videojs")) return;
    // Native controls stay usable if module loading fails (including restricted file:// pages).
    var kind = spec.kind;
    if (!mediaReady[kind]) mediaReady[kind] = import(new URL("videojs/" + kind + ".js", base).href);
    mediaReady[kind].then(function () {
      var player = document.createElement(kind + "-player");
      var skin = document.createElement(kind + "-skin");
      media.parentNode.insertBefore(player, media);
      player.appendChild(skin);
      skin.appendChild(media);
      // The native element remains the clock used by score synchronization.
      media.controls = false;
      figure.classList.add("mm-media-enhanced");
    }).catch(function () {
      notice(figure, "Using browser media controls. Serve this folder locally for enhanced controls.");
    });
  }

  // Fixed icon markup (never document text), drawn in the button's colour.
  var ICONS = {
    play: '<path d="M8 5.2v13.6a.6.6 0 0 0 .9.5l11-6.8a.6.6 0 0 0 0-1l-11-6.8a.6.6 0 0 0-.9.5z"/>',
    pause: '<rect x="6" y="5" width="4.2" height="14" rx="1"/><rect x="13.8" y="5" width="4.2" height="14" rx="1"/>',
    stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
    loop: '<path d="M17 2l4 4-4 4M3 11V9a4 4 0 0 1 4-4h14M7 22l-4-4 4-4M21 13v2a4 4 0 0 1-4 4H3" ' +
      'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
  };

  function icon(name) {
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("width", "18");
    svg.setAttribute("height", "18");
    svg.setAttribute("fill", "currentColor");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    svg.innerHTML = ICONS[name];
    return svg;
  }

  // A toolbar button: an icon and a text label. `className` can hide the label on small screens.
  function button(label, action, name, className) {
    var node = document.createElement("button");
    node.type = "button";
    node.className = className || "";
    node.title = label;
    var text = document.createElement("span");
    text.className = "mm-btn-text";
    text.textContent = label;
    if (name) node.appendChild(icon(name));
    node.appendChild(text);
    node.addEventListener("click", action);
    return node;
  }

  function setButton(node, label, name) {
    node.title = label;
    node.querySelector(".mm-btn-text").textContent = label;
    node.replaceChild(icon(name), node.querySelector("svg"));
  }

  // A select with a short visible caption, kept as a labelled group for assistive technology.
  function field(caption, select) {
    var wrap = document.createElement("label");
    wrap.className = "mm-score-field";
    var text = document.createElement("span");
    text.textContent = caption;
    wrap.appendChild(text);
    wrap.appendChild(select);
    return wrap;
  }

  function external(api, media, figure) {
    var timer = 0;
    var output = api.player.output;
    var ready = false;
    var activated = false;
    function activate(event) {
      if (!event || event.target.closest(".mm-score-host")) activated = true;
    }
    figure.addEventListener("pointerdown", activate, true);
    figure.addEventListener("keydown", activate, true);
    output.handler = {
      get backingTrackDuration() { return Number.isFinite(media.duration) ? media.duration * 1000 : 0; },
      get playbackRate() { return media.playbackRate; },
      set playbackRate(value) { media.playbackRate = value; },
      get masterVolume() { return media.volume; },
      set masterVolume(value) { media.volume = value; },
      seekTo: function (ms) { if (ready && activated) media.currentTime = ms / 1000; },
      play: function () {
        activate();
        media.play().catch(function (error) { notice(figure, error.message); });
      },
      pause: function () { media.pause(); }
    };
    function push() { output.updatePosition(media.currentTime * 1000); }
    function playing() {
      activate();
      clearInterval(timer);
      api.play();
      push();
      timer = setInterval(push, 50);
    }
    function paused() { clearInterval(timer); api.pause(); push(); }
    function rate() { api.playbackSpeed = media.playbackRate; }
    function volume() { api.masterVolume = media.volume; }
    // Attach after alphaTab's initial seek, so loading never rewinds a media player already in use.
    api.playerReady.on(function () {
      ready = true;
      rate(); volume(); push();
      if (!media.paused) playing();
    });
    media.addEventListener("play", playing);
    media.addEventListener("pause", paused);
    media.addEventListener("ended", paused);
    media.addEventListener("seeking", push);
    media.addEventListener("seeked", push);
    media.addEventListener("ratechange", rate);
    media.addEventListener("volumechange", volume);
    cleanups.push(function () {
      clearInterval(timer);
      figure.removeEventListener("pointerdown", activate, true);
      figure.removeEventListener("keydown", activate, true);
      [["play", playing], ["pause", paused], ["ended", paused], ["seeking", push],
        ["seeked", push], ["ratechange", rate], ["volumechange", volume]].forEach(function (pair) {
        media.removeEventListener(pair[0], pair[1]);
      });
    });
  }

  function setupScore(figure) {
    var spec = specOf(figure);
    return alpha().then(function (at) {
      var host = figure.querySelector(".mm-score-host");
      var modes = {off: at.PlayerMode.Disabled, synth: at.PlayerMode.EnabledSynthesizer,
        backing: at.PlayerMode.EnabledBackingTrack, media: at.PlayerMode.EnabledExternalMedia};
      var settings = new at.Settings();
      settings.fillFromJson({
        core: {engine: "svg", enableLazyLoading: false,
          scriptFile: new URL("alphatab/alphaTab.min.js", base).href,
          fontDirectory: new URL("alphatab/font/", base).href},
        display: {layoutMode: spec.layout === "horizontal" ? at.LayoutMode.Horizontal : at.LayoutMode.Page,
          staveProfile: {tab: at.StaveProfile.Tab, score: at.StaveProfile.Score,
            "score-tab": at.StaveProfile.ScoreTab}[spec.notation]},
        player: {playerMode: modes[spec.playback], enableCursor: true, enableUserInteraction: true,
          soundFont: spec.playback === "synth" ? new URL("alphatab/soundfont/sonivox.sf2", base).href : null}
      });
      if (localFile) {
        if (!config.score) throw new Error("Re-render this document to enable direct-file tablature playback.");
        settings.core.useWorkers = false;
        settings.core.smuflFontSources = new Map([[at.FontFileFormat.Woff2, config.score.font]]);
        settings.player.soundFont = null;
        settings.player.outputMode = at.PlayerOutputMode.WebAudioScriptProcessor;
        if (spec.playback === "synth") {
          settings.core.scriptFile = "data:application/javascript;base64," + config.score.worker;
        }
      }
      // The score is drawn with a fixed ink colour, so follow the colour scheme by hand:
      // light glyphs on the page background in a dark scheme, alphaTab's own colours otherwise.
      var darkQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
      var printQuery = window.matchMedia ? window.matchMedia("print") : null;
      var inkFor = function () {
        var dark = darkQuery && darkQuery.matches && !(printQuery && printQuery.matches);
        var ink = dark ? {main: "#e6edf3", secondary: "#9198a1", line: "#6e7681"}
          : {main: "#000000", secondary: "#a6a6a6", line: "#a5a5a5"};
        var res = settings.display.resources;
        var color = function (value) { return at.model.Color.fromJson(value); };
        res.mainGlyphColor = color(ink.main);
        res.scoreInfoColor = color(ink.main);
        res.secondaryGlyphColor = color(ink.secondary);
        res.barNumberColor = color(ink.secondary);
        res.staffLineColor = color(ink.line);
        res.barSeparatorColor = color(ink.main);
      };
      inkFor();
      var api = new at.AlphaTabApi(host, settings);
      var repaint = function () { inkFor(); api.updateSettings(); api.render(); };
      [darkQuery, printQuery].forEach(function (query) {
        if (!query || !query.addEventListener) return;
        query.addEventListener("change", repaint);
        cleanups.push(function () { query.removeEventListener("change", repaint); });
      });
      if (localFile && spec.playback === "synth") {
        // playerReady waits for both MIDI and the SoundFont, so load bytes on synth readiness.
        var loadSoundFont = function () { api.loadSoundFont(bytes(config.score.soundFont)); };
        api.player.ready.on(loadSoundFont);
        if (api.player.isReady) loadSoundFont();
      }
      figure.mmScore = api;
      cleanups.push(function () { api.destroy(); });
      var toolbar = document.createElement("div");
      toolbar.className = "mm-score-toolbar";
      toolbar.setAttribute("role", "group");
      toolbar.setAttribute("aria-label", "Score playback controls");
      figure.insertBefore(toolbar, host);
      var play = button("Play", function () {
        if (api.playerState === at.synth.PlayerState.Playing) api.pause();
        else if (!api.play()) notice(figure, "Playback is still loading. Try Play again shortly.");
      }, "play", "mm-score-play");
      var stop = button("Stop", function () { api.stop(); }, "stop", "mm-score-icon");
      var loop = button("Loop selection", function () {
        api.isLooping = !api.isLooping;
        loop.setAttribute("aria-pressed", String(api.isLooping));
      }, "loop", "mm-score-icon");
      loop.setAttribute("aria-pressed", "false");
      var speed = document.createElement("select");
      speed.setAttribute("aria-label", "Playback speed");
      [0.5, 0.75, 1, 1.25, 1.5].forEach(function (rate) {
        var option = new Option(rate + "×", rate, rate === 1, rate === 1);
        speed.appendChild(option);
      });
      speed.addEventListener("change", function () { api.playbackSpeed = Number(speed.value); });
      if (spec.playback !== "off") {
        var transport = document.createElement("div");
        transport.className = "mm-score-group";
        [play, stop, loop].forEach(function (node) { transport.appendChild(node); });
        toolbar.appendChild(transport);
        toolbar.appendChild(field("Speed", speed));
        api.playerStateChanged.on(function (event) {
          var playing = event.state === at.synth.PlayerState.Playing;
          setButton(play, playing ? "Pause" : "Play", playing ? "pause" : "play");
          play.setAttribute("data-playing", String(playing));
        });
      }
      api.error.on(function (error) { notice(figure, "Tablature: " + (error.message || error)); });
      api.renderFinished.on(function () { figure.classList.add("mm-score-live"); });
      api.scoreLoaded.on(function (score) {
        if (spec.tracks && spec.tracks.some(function (index) { return index >= score.tracks.length; })) {
          notice(figure, "A requested track is outside the score's track range.");
        }
        if (spec.playback === "backing" && !score.backingTrack) {
          notice(figure, "This score has no embedded backing track.");
        }
        if (spec.sync) {
          if (spec.sync.some(function (point) { return point.barIndex >= score.masterBars.length; })) {
            notice(figure, "A synchronization point is outside the score's measure range.");
          } else { score.applyFlatSyncPoints(spec.sync); api.updateSyncPoints(); }
        }
        if (score.tracks.length < 2) return; // one track: nothing to choose
        var tracks = document.createElement("select");
        tracks.setAttribute("aria-label", "Displayed score tracks");
        tracks.appendChild(new Option("All tracks", "all"));
        score.tracks.forEach(function (track, index) {
          tracks.appendChild(new Option((index + 1) + ": " + (track.name || "Track " + (index + 1)), index));
        });
        if (spec.tracks && spec.tracks.length === 1) tracks.value = spec.tracks[0];
        tracks.addEventListener("change", function () {
          api.renderTracks(tracks.value === "all" ? score.tracks : [score.tracks[Number(tracks.value)]]);
        });
        var picker = field("Track", tracks);
        picker.classList.add("mm-score-tracks");
        toolbar.appendChild(picker);
      });
      if (spec.playback === "media") {
        var target = document.getElementById(spec.media);
        var media = target && target.classList.contains("mm-media") && target.querySelector("audio, video");
        if (!media) throw new Error("Linked local media is unavailable");
        // The output exists at construction, but the playerReady event fires after its initial setup.
        external(api, media, figure);
      }
      if (spec.source !== undefined) api.tex(spec.source, spec.tracks);
      else if (localFile) api.load(bytes(config.score.files[spec.src]), spec.tracks);
      else api.load(spec.src, spec.tracks);
    }).catch(function (error) { notice(figure, error.message || String(error)); });
  }

  function run() {
    document.querySelectorAll("figure.mm-media").forEach(setupMedia);
    document.querySelectorAll("figure[data-mm-score]").forEach(setupScore);
  }
  window.addEventListener("pagehide", function (event) {
    if (!event.persisted) cleanups.reverse().forEach(function (cleanup) { cleanup(); });
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run);
  else run();
})();
