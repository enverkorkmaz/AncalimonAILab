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
        can_resume: i === 1,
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
        {
          runs: [run],
          model: "fixture",
          models: { fixture: ["medium", "high"], other: ["medium"] },
          key: "offline",
        },
      );
      let resumed = false;
      await page.route("**/*", (route) => {
        const url = new URL(route.request().url());
        if (url.origin !== "http://localhost:9999") return route.abort();
        if (url.pathname === "/runs/41/agents/1/resume") {
          assert.equal(route.request().method(), "POST");
          assert.equal(route.request().headers()["x-fleet"], "offline");
          resumed = true;
          return route.fulfill({json: {id: 42}});
        }
        if (url.pathname === "/telemetry") {
          const agent = {
            lane: "lead",
            model: "fixture",
            effort: "medium",
            status: "done",
            start,
            end: start + 3000,
            input: 1000,
            cached: 500,
            output: 200,
            reasoning: 80,
            total: 1200,
            retries: 0,
            files: 1,
            added: 5,
            deleted: 2,
          };
          return route.fulfill({
            json: {
              quota: {
                five_hour: {
                  remaining: 73,
                  reset: null,
                  at: start / 1000,
                  stale: true,
                  source: "fixture",
                },
                weekly: null,
              },
              runs: [
                {
                  id: "01a29a65-0000-7000-8000-000000000000",
                  project: "Alpha",
                  status: "done",
                  start,
                  end: start + 4000,
                  tests: "Başarılı",
                  decision: "Kabul",
                  agents: [
                    agent,
                    { ...agent, lane: "conductor" },
                    { ...agent, lane: "1" },
                    { ...agent, lane: "2" },
                  ],
                },
                {
                  id: "run-42",
                  project: "Beta",
                  status: "running",
                  start,
                  end: null,
                  tests: null,
                  decision: null,
                  agents: [
                    {
                      lane: "lead",
                      status: "running",
                      start,
                      end: null,
                      total: null,
                    },
                  ],
                },
              ],
            },
          });
        }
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
      const effort = page.getByLabel("Efor");
      await effort.selectOption("high");
      await page.getByLabel("Planlayıcı modeli").selectOption("other");
      assert.equal(await effort.inputValue(), "medium");
      await page.getByLabel(/Kod yaz, test et/).check();
      assert.equal(
        await page.getByLabel(/Doğrulanan katkıları/).isChecked(),
        false,
      );
      await page.keyboard.press("Escape");
      await page.locator("aside").getByText("Telemetri").click();
      const meter = page.locator(".telemetry");
      await meter.getByText("Eski ölçüm").waitFor();
      assert.match(await meter.innerText(), /Son ölçüm %73/);
      assert.match(await meter.locator(".liveOrchestra").innerText(), /Beta/);
      assert.match(await meter.locator(".liveOrchestra").innerText(), /Çalışıyor/);
      assert.match(await meter.innerText(), /Model ve efor · — token/);
      await meter.getByRole("searchbox").fill("alpha");
      assert.match(await meter.innerText(), /4\.800 token/);
      assert.equal(await meter.locator("details").count(), 1);
      assert.equal(
        await meter
          .getByRole("table", { name: "Model ve efor toplamları" })
          .locator("tbody tr")
          .count(),
        3,
      );
      assert.match(await meter.innerText(), /2\.400/);
      await meter.locator("summary").click();
      assert.equal(await meter.locator("details tbody tr").count(), 4);
      assert.match(await meter.innerText(), /Orkestratör/);
      await page.setViewportSize({ width: 390, height: 900 });
      assert.ok(
        await page
          .locator(".meterDialog")
          .evaluate((el) => el.scrollWidth <= el.clientWidth),
      );
      await page.keyboard.press("Escape");
      for (const width of [390, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        assert.equal(
          await page.evaluate(() => document.body.scrollWidth),
          width,
        );
        await page.locator(".branch").last().click();
      }
      await page.locator(".scrub button").last().click();
      await page.locator("aside button").filter({ hasText: "Ajanlar" }).click();
      await page.locator("dialog button.nav").filter({hasText: "Rol 1"}).first().click();
      await page.getByRole("button", {name: "Oturumu sürdür"}).click();
      await page.waitForFunction(() => !document.querySelector("dialog[open]"));
      assert.equal(resumed, true);
      await page.locator("aside button").filter({ hasText: "Geçmiş" }).click();
      await page.waitForSelector(".archive .track");
      assert.equal(await page.locator(".archive .track").count(), size + 1);
      await page.locator(".archive button").last().click();
      await page.waitForSelector(".branch", { state: "detached" });
      assert.deepEqual(errors, []);
      await page.close();
    }
    console.log(
      "Geçti · 1/2/5/20 alt ajan, grafik, filtre, telemetri, model ve efor, geçmiş, tekrar, görev penceresi, mobil ve masaüstü",
    );
  } finally {
    await browser.close();
  }
}
check().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
