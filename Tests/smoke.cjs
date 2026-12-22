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
      page.on("pageerror", (e) => {console.error(e); errors.push(e.message)});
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
      const brainNotes = [
        { id: "fixture-a", source: "knowledge/concepts/a.md", title: "Fixture bilgi", kind: "fact", updated: new Date(start).toISOString(), preview: "Öğrenilen örnek", status: "" },
        { id: "fixture-b", source: "notes/b.md", title: "Fixture kaynak", kind: "note", updated: new Date(start).toISOString(), preview: "Kaynak örneği", status: "" },
      ];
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
        if (url.pathname === "/launcher") return route.fulfill({json:{models:{fixture:["medium","high"]},workspaces:{lab:"Lab",okx:"OkxWaveLab"},files:["main.tsx"]}});
        if (url.pathname === "/memory") return route.fulfill({json: []});
        if (url.pathname === "/brain/catalog") {
          assert.equal(route.request().headers()["x-fleet"], "offline");
          return route.fulfill({json: { notes: brainNotes, edges: [{source: "fixture-a", target: "fixture-b"}], receipt_total: 1, refreshed_at: new Date(start).toISOString(), truncated: false,
            receipts: [{id: "receipt-fixture", source: "receipts/fixture.md", created_at: new Date(start).toISOString(), summary: "Örnek çalışma kaydı", evidence: "verified", withheld: false, refs: [{id: "fixture-b", source: "notes/b.md"}], links: []}] }});
        }
        if (url.pathname.startsWith("/brain/source/")) {
          assert.equal(route.request().headers()["x-fleet"], "offline");
          const note = brainNotes.find(n => url.pathname.endsWith(n.id));
          if (!note) return route.fulfill({status:404});
          return route.fulfill({json: {...note, body: "# " + note.title + "\n\nKaynak içeriği", sha256: "a".repeat(64), refs: note.id === "fixture-a" ? [{id: "fixture-b", source: "notes/b.md", label: "Fixture kaynak"}] : [], links: []}});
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
      await page.waitForSelector(".lab-page");
      assert.equal(await page.locator(".team").count(),0);
      await page.locator("aside").getByText("Fleet",{exact:true}).click();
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
      await page.locator(".launcher").waitFor();
      assert.equal(await page.inputValue("[name=mode]"),"orchestra");
      await page.selectOption("[name=mode]","direct");
      await page.fill("[name=task]","Lab ".repeat(2000));
      assert.equal((await page.inputValue("[name=task]")).length,8000);
      await page.getByLabel(/Kontrollü yazma/).check();
      assert.equal(await page.inputValue("[name=merge]"),"manual");
      await page.selectOption("[name=workspace]","okx");
      assert.equal(await page.getByLabel(/Kontrollü yazma/).isDisabled(),true);
      await page.locator('dialog [aria-label="Kapat"]').click();
      await page.locator("dialog").waitFor({state:"hidden"});
      await page.getByText("Manuel Fleet",{exact:true}).click();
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
      await page.locator("dialog textarea").focus();
      await page.keyboard.press("Escape");
      await page.locator("dialog").waitFor({state:"hidden"});
      await page.locator("aside").getByText("Telemetry").click();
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
      await page.goBack();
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
      await page.locator(".lab-detail button.nav").filter({hasText: "Rol 1"}).first().click();
      assert.equal(await page.locator("dialog[open]").count(),0);
      await page.waitForURL("**/#/fleet/41/detail/1/logs");
      await page.getByText("Git diff",{exact:true}).click();
      await page.waitForURL("**/#/fleet/41/detail/1/diff");
      await page.goBack();
      await page.waitForURL("**/#/fleet/41/detail/1/logs");
      await page.goForward();
      await page.waitForURL("**/#/fleet/41/detail/1/diff");
      await page.getByRole("button", {name: "Oturumu sürdür"}).click();
      await page.waitForURL("**/#/fleet/42");
      assert.equal(resumed, true);
      await page.locator("aside button").filter({ hasText: "Geçmiş" }).click();
      await page.waitForSelector(".archive .track");
      assert.equal(await page.locator(".archive .track").count(), size + 1);
      await page.locator(".archive button").last().click();
      await page.waitForSelector(".branch", { state: "detached" });
      if (size === 1) {
        await page.locator("aside .memNav").click();
        await page.locator(".brain-note-body").waitFor();
        assert.match(await page.locator(".brain-note-body").innerText(), /Kaynak içeriği/);
        assert.equal(await page.locator(".brain-node").count(), 1);
        await page.getByRole("textbox", {name: "Bilgi ara"}).fill("Fixture kaynak");
        assert.equal(await page.locator(".brain-note-row").count(), 1);
        await page.locator(".atlas-recent button").filter({hasText:"Fixture kaynak"}).first().click();
        await page.locator(".brain-note-heading").getByText("Fixture kaynak", {exact:true}).waitFor();
        await page.locator(".brain-node").click();
        await page.locator(".brain-note-heading").getByText("Fixture bilgi", {exact:true}).waitFor();
        await page.locator(".brain-node").click();
        await page.locator(".brain-note-heading").getByText("Fixture kaynak", {exact:true}).waitFor();
        await page.getByRole("button", {name: "Son kayıtlar", exact:true}).click();
        await page.getByText("Örnek çalışma kaydı").waitFor();
        await page.locator(".brain-recent .brain-receipt summary").click();
        await page.locator(".brain-recent .brain-receipt .brain-sources button").click();
        await page.locator(".brain-note-body").waitFor();
        await page.setViewportSize({width:390,height:900});
        assert.ok(await page.locator(".brainDialog").evaluate(el => el.scrollWidth <= el.clientWidth));
        await page.locator(".lab-detail").getByRole("button", {name:"Kapat",exact:true}).click();
        await page.setViewportSize({width:1440,height:900});
        assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(12, 14, 18)");
        await page.getByRole("button", {name:"Açık tema",exact:true}).click();
        assert.equal(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), "rgb(243, 245, 249)");
      }
      assert.deepEqual(errors, []);
      await page.close();
    }
    console.log(
      "Geçti · 1/2/5/20 alt ajan, grafik, filtre, telemetri, model ve efor, geçmiş, tekrar, görev penceresi, Brain kaynakları ve harita, tema, mobil ve masaüstü",
    );
  } finally {
    await browser.close();
  }
}
check().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
