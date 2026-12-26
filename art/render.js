// Render the box art pages to PNG and PDF with headless Chromium.
// usage: node art/render.js      (run python3 art/scene.py first)
// The .jpg files are kept in git; the full-size .png and print .pdf are not.
"use strict";
const path = require("path");
const { chromium } = require("playwright");
const HERE = __dirname;

const PAGES = [
    // file, width, height, output name, PDF size (inches)
    ["inlay.html", 2400, 1612, "5DZONE-inlay", [10, 1612 / 240]],
    ["poster.html", 1800, 2700, "5DZONE-poster", [12, 18]],
    ["hero.html", 1600, 760, "../docs/img/hero", null],    // README banner: JPEG only
];

(async () => {
    const browser = await chromium.launch();
    for (const [file, w, h, name, pdfSize] of PAGES) {
        const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
        await page.goto("file://" + path.join(HERE, file));
        await page.evaluate(() => document.fonts.ready);
        await page.waitForTimeout(300);
        const clip = { x: 0, y: 0, width: w, height: h };
        await page.screenshot({ path: path.join(HERE, name + ".jpg"), clip, type: "jpeg", quality: 88 });
        if (!pdfSize) { console.log("art:", name + ".jpg", w + "x" + h); await page.close(); continue; }
        const [pw, ph] = pdfSize;
        await page.screenshot({ path: path.join(HERE, name + ".png"), clip });                 // full quality (not in git)
        await page.pdf({ path: path.join(HERE, name + ".pdf"), width: pw + "in", height: ph + "in",
                         printBackground: true, scale: pw * 96 / w, pageRanges: "1" });
        console.log("art:", name + ".png/.jpg/.pdf", w + "x" + h);
        await page.close();
    }
    await browser.close();
})();
