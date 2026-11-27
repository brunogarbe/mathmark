/* Direct-file regression: open generated HTML with the browser offline, without a local server.
   Uses the same MATHMARK_PLAYWRIGHT / MATHMARK_BROWSER overrides as browser_media.cjs. */
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.MATHMARK_PLAYWRIGHT || "playwright");
const output = path.resolve(process.argv[2] || "output");

(async function () {
  const browser = await chromium.launch({headless: true,
    ...(process.env.MATHMARK_BROWSER ? {executablePath: process.env.MATHMARK_BROWSER} : {})});
  try {
    const context = await browser.newContext({offline: true});
    const page = await context.newPage();
    const errors = [];
    const failedFiles = [];
    page.on("pageerror", error => errors.push(error.message));
    context.on("requestfailed", request => {
      // Browsers cancel media range reads when seeking or leaving a page.
      if (request.url().startsWith("file:") && request.failure()?.errorText !== "net::ERR_ABORTED") {
        failedFiles.push({url: request.url(), error: request.failure()?.errorText});
      }
    });
    await page.goto(pathToFileURL(path.join(output, "30_tablature.html")).href);
    await page.waitForFunction(() => document.querySelectorAll(".mm-score-live").length === 4);
    await page.waitForFunction(() => ["gp-score", "inline-riff"].every(
      id => document.getElementById(id).mmScore.isReadyForPlayback));
    for (const id of ["gp-score", "inline-riff"]) {
      assert(await page.locator("#" + id + " svg").count() > 0);
      await page.locator("#" + id + " button").filter({hasText: /^Play$/}).click();
      await page.waitForFunction(target => document.getElementById(target).mmScore.tickPosition > 0, id);
      await page.locator("#" + id + " button").filter({hasText: /^Stop$/}).click();
    }
    assert.equal(await page.locator(".mm-media-status").count(), 0);

    await page.goto(pathToFileURL(path.join(output, "31_synchronized_guitar.html")).href);
    await page.waitForFunction(() => ["video-score", "audio-score"].every(
      id => document.getElementById(id)?.mmScore?.isReadyForPlayback));
    assert(await page.locator("#performance video").evaluate(media => media.controls && media.paused));
    await page.locator("#video-score button").filter({hasText: /^Play$/}).click();
    await page.waitForFunction(() => document.querySelector("#performance video").currentTime > .1);
    await page.locator("#performance video").evaluate(media => media.pause());
    await page.evaluate(() => {document.getElementById("video-score").mmScore.tickPosition = 3840;});
    await page.waitForFunction(() => Math.abs(document.querySelector("#performance video").currentTime - 3) < .2);
    assert.equal(await page.locator(".mm-media-status").count(), 0);
    assert.deepEqual(failedFiles, []);
    assert.deepEqual(errors, []);
    console.log("Direct-file tablature checks passed offline: notation, synthesis, native video and synchronization.");
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
