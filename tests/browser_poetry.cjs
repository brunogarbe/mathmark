/* Verse layout, source attribution and wrapping must also work without a server. */
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.MATHMARK_PLAYWRIGHT || "playwright");
const output = path.resolve(process.argv[2] || "output");

(async function () {
  const browser = await chromium.launch({headless: true,
    ...(process.env.MATHMARK_BROWSER ? {executablePath: process.env.MATHMARK_BROWSER} : {})});
  try {
    const page = await browser.newPage({offline: true});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(pathToFileURL(path.join(output, "42_poetry.html")).href);
    assert.equal(await page.locator(".poem").count(), 4);
    assert.equal(await page.locator("#window .poem-stanza").count(), 2);
    assert.equal(await page.locator("#window .poem-line").count(), 6);
    assert.match(await page.locator("#window .poem-author").innerText(), /Mara Vale/);
    assert.match(await page.locator("#window .citation").innerText(), /p\. 12/);
    assert.equal(await page.locator("#window .citation a").getAttribute("href"), "#ref-vale2026");
    for (const width of [1280, 390]) {
      await page.setViewportSize({width, height: 960});
      const measurements = await page.evaluate(() => {
        const poem = [...document.querySelectorAll(".poem")].find(
          element => element.querySelector(".poem-title")?.textContent === "One Long Breath");
        const line = poem.querySelector(".poem-line");
        const text = line.firstChild;
        const range = document.createRange();
        range.selectNodeContents(line);
        const rows = [...range.getClientRects()];
        const first = document.createRange();
        first.setStart(text, 0); first.setEnd(text, 1);
        const continuation = rows.find(row => row.y > rows[0].y + 2);
        const indented = document.querySelectorAll("#window .poem-line")[1];
        return {
          overflow: document.documentElement.scrollWidth > innerWidth,
          indent: getComputedStyle(indented).marginLeft,
          rows: rows.length,
          hanging: continuation ? continuation.x - first.getBoundingClientRect().x : 0,
          whitespace: getComputedStyle(line).whiteSpace,
        };
      });
      assert.equal(measurements.overflow, false);
      assert(parseFloat(measurements.indent) > 0);
      assert.equal(measurements.whitespace, "pre-wrap");
      assert(measurements.rows > 1 && measurements.hanging > 10);
    }
    await page.emulateMedia({media: "print"});
    assert.equal(await page.locator("#window .poem-stanza").first().evaluate(
      element => getComputedStyle(element).breakInside), "avoid");
    assert.deepEqual(errors, []);
    console.log("Poetry browser checks passed offline: stanzas, citation links, mobile and hanging wraps.");
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
