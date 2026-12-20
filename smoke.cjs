// Run the built UI in an isolated browser with fixture data and no external requests.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const root = path.resolve("dist");
async function check() {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    for (const size of [1, 2, 5, 20]) {
      const page = await browser.newPage({ serviceWorkers: "block" });
      page.setDefaultTimeout(8000);
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      const start = Date.now() - 5000;
      const run = {
        id: 41,
        status: "done",
        start,
        end: start + 4000,
        task: "Deneme",
        commands: [],
        events: [
          [start, "system", "Başladı", "fleet"],
          [start + 4000, "done", "Bitti", "fleet"],
        ],
        result: "Tamam",
      };
      run.lanes = Array.from({ length: size + 1 }, (_, i) => ({
        lane: i ? String(i) : "lead",
        role: "Rol " + i,
        task: "Test",
        status: "done",
        commands: [{ code: 0, command: "test" }],
        start: start + i,
        end: start + 3000,
        result: "Rapor",
      }));
      run.events.splice(
        1,
        0,
        ...run.lanes.map((a) => [a.start, "assign", a.role, a.lane]),
        ...run.lanes.map((a) => [start + 500, "start", a.role, a.lane]),
        ...run.lanes.map((a) => [a.end, "done", a.result, a.lane]),
      );
      await page.addInitScript(
        (snapshot) => {
          window.EventSource = class {
            constructor() {
              setTimeout(
                () => this.onmessage({ data: JSON.stringify(snapshot) }),
                50,
              );
            }
            close() {}
          };
        },
        { runs: [run], model: "fixture", key: "offline" },
      );
      await page.route("**/*", (route) => {
        const url = new URL(route.request().url());
        if (url.origin !== "http://localhost:9999") return route.abort();
        if (url.pathname === "/history")
          return route.fulfill({ json: [{ ...run, agents: run.lanes }] });
        const file = path.resolve(
          root,
          "." + (url.pathname === "/" ? "/index.html" : url.pathname),
        );
        if (!file.startsWith(root + path.sep) || !fs.existsSync(file))
          return route.abort();
        return route.fulfill({ path: file });
      });
      await page.goto("http://localhost:9999/");
      await page.waitForSelector(".team");
      assert.equal(await page.locator(".branch").count(), size);
      assert.equal(await page.locator(".feed button").count(), size + 1);
      assert.equal(
        await page.locator(".plot polyline[stroke]").count(),
        size + 1,
      );
      const bars = page.locator(".plot rect");
      assert.equal(await bars.count(), size + 1);
      assert.ok(
        await bars
          .last()
          .evaluate(
            (el) =>
              el.getBBox().y + el.getBBox().height <=
              el.ownerSVGElement.viewBox.baseVal.height,
          ),
      );
      await page.locator(".branch").last().click();
      assert.equal(
        await page.locator(".legend [aria-pressed=true]").count(),
        1,
      );
      assert.equal(
        await page
          .locator(".legend button")
          .last()
          .getAttribute("aria-pressed"),
        "true",
      );
      const slider = page.locator(".scrub input");
      await slider.press("Home");
      await page.waitForSelector(".branch", { state: "detached" });
      await page.waitForSelector(
        ".legend button:first-child[aria-pressed=true]",
      );
      await slider.press("ArrowRight");
      await slider.press("ArrowRight");
      await page.waitForSelector(".branch .queued");
      assert.equal(await page.locator(".branch").count(), 1);
      await slider.press("End");
      await page.waitForSelector(".branch .done");
      assert.equal(await page.locator(".branch").count(), size);
      await page.click("header .primary");
      await page.waitForSelector("dialog textarea");
      await page.keyboard.press("Escape");
      for (const width of [390, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.equal(
          await page.evaluate(() => document.body.scrollWidth),
          width,
        );
        await page.locator(".branch").last().click();
      }
      await page.locator("aside button").filter({ hasText: "Geçmiş" }).click();
      await page.waitForSelector(".archive .track");
      assert.equal(await page.locator(".archive .track").count(), size + 1);
      await page.locator(".archive button").last().click();
      await page.waitForSelector(".branch", { state: "detached" });
      assert.deepEqual(errors, []);
      await page.close();
    }
    console.log(
      "Geçti · 1/2/5/20 alt ajan, grafik, filtre, geçmiş, tekrar, görev penceresi, mobil ve masaüstü",
    );
  } finally {
    await browser.close();
  }
}
check().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
