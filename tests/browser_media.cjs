/* Optional browser integration check. Requires Playwright and rendered examples served over HTTP.
   MATHMARK_PLAYWRIGHT may name an absolute path to an existing Playwright package.
   MATHMARK_BROWSER may name a Chromium/Edge executable; otherwise Playwright's Chromium is used. */
const assert = require("node:assert/strict");
const {chromium} = require(process.env.MATHMARK_PLAYWRIGHT || "playwright");
const origin = process.argv[2] || "http://127.0.0.1:8765/";

(async function () {
  const browser = await chromium.launch({headless: true,
    ...(process.env.MATHMARK_BROWSER ? {executablePath: process.env.MATHMARK_BROWSER} : {})});
  try {
    const page = await browser.newPage({viewport: {width: 1280, height: 900}});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    // Verify that the extensions need no network service. MathMark's unrelated MathJax CDN is blocked.
    await page.route("**/*", route => {
      const url = route.request().url();
      return url.startsWith(origin) || url.startsWith("blob:") || url.startsWith("data:")
        ? route.continue() : route.abort();
    });
    await page.goto(new URL("29_local_media.html", origin).href);
    await page.waitForFunction(() => document.querySelectorAll(".mm-media-enhanced").length === 2);
    assert.equal(await page.locator("video-skin").count(), 1);
    assert.equal(await page.locator("audio-skin").count(), 1);
    assert.equal(await page.locator("track[kind=captions]").count(), 1);
    await page.waitForFunction(() => document.querySelector("track[kind=captions]").readyState === 2);
    const segment = page.locator("audio").nth(1);
    await segment.evaluate(media => { media.currentTime = 6.95; return media.play(); });
    await page.waitForTimeout(450);
    assert(await segment.evaluate(media => media.currentTime >= 3 && media.currentTime < 4));
    await segment.evaluate(media => media.pause());

    await page.goto(new URL("30_tablature.html", origin).href);
    await page.waitForFunction(() => document.querySelectorAll(".mm-score-live").length === 4);
    await page.waitForFunction(() => document.getElementById("gp-score").mmScore.isReadyForPlayback);
    assert(await page.locator("#gp-score svg").count() > 0);
    await page.locator("#gp-score button").filter({hasText: /^Play$/}).click();
    await page.waitForTimeout(450);
    assert(await page.evaluate(() => document.getElementById("gp-score").mmScore.tickPosition > 0));
    await page.locator("#gp-score button").filter({hasText: /^Stop$/}).click();
    await page.locator("#gp-score select[aria-label='Playback speed']").selectOption("0.75");
    assert.equal(await page.evaluate(() => document.getElementById("gp-score").mmScore.playbackSpeed), .75);
    await page.locator("#gp-score button").filter({hasText: "Loop selection"}).click();
    assert(await page.evaluate(() => document.getElementById("gp-score").mmScore.isLooping));
    await page.emulateMedia({media: "print"});
    assert.equal(await page.locator("#gp-score .mm-score-toolbar").evaluate(
      node => getComputedStyle(node).display), "none");
    assert(await page.locator("#gp-score svg").count() > 0);
    await page.emulateMedia({media: "screen"});

    await page.goto(new URL("31_synchronized_guitar.html", origin).href);
    await page.waitForFunction(() => ["video-score", "audio-score"].every(
      id => document.getElementById(id)?.mmScore?.isReadyForPlayback));
    const video = page.locator("#performance video");
    assert(await video.evaluate(media => media.currentTime < .1 && media.paused),
      "initial alphaTab seeks must preserve the recording's lead-in");
    await page.locator("#video-score button").filter({hasText: /^Play$/}).click();
    await page.waitForTimeout(150);
    assert(await video.evaluate(media => media.currentTime < .8 && !media.paused),
      "score Play must start with the recording's lead-in");
    await video.evaluate(media => media.pause());
    await video.evaluate(media => { media.currentTime = 3; return media.play(); });
    await page.waitForTimeout(450);
    const position = await page.evaluate(() => ({
      video: document.querySelector("#performance video").currentTime,
      score: document.getElementById("video-score").mmScore.tickPosition,
      audioPaused: document.querySelector("#lesson-audio audio").paused
    }));
    assert(position.video > 3 && position.score > 3840);
    assert(position.audioPaused, "independent media must not start together");
    await video.evaluate(media => {media.pause(); media.currentTime = 5; media.playbackRate = .75;});
    await page.waitForTimeout(150);
    assert.equal(await page.evaluate(() => document.getElementById("video-score").mmScore.playbackSpeed), .75);
    // alphaTab's transport must seek the same native media element used by Video.js.
    await page.evaluate(() => {document.getElementById("video-score").mmScore.tickPosition = 3840;});
    await page.waitForTimeout(150);
    assert(Math.abs(await video.evaluate(media => media.currentTime) - 3) < .2);
    assert.equal(await page.locator(".mm-media-status").count(), 0);
    assert.deepEqual(errors, []);
    console.log("Media browser checks passed: offline libraries, score rendering, synthesis, clips, print, seek and speed sync.");
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
