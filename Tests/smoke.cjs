// Run the built UI in an isolated browser with fixture data and no external requests.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const root = path.resolve("dist");
async function check() {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    for (const lang of ["en", "tr"]) {
      const tr = lang === "tr";
      for (const size of [1, 2, 5, 20]) {
        const page = await browser.newPage({ serviceWorkers: "block" });
        page.setDefaultTimeout(8000);
        const errors = [];
        page.on("pageerror", (e) => {
          console.error(e);
          errors.push(e.message);
        });
        const start = Date.now() - 5000;
        const brainNotes = [
          {
            id: "fixture-a",
            source: "knowledge/concepts/a.md",
            title: "Fixture bilgi",
            kind: "fact",
            updated: new Date(start).toISOString(),
            preview: "Öğrenilen örnek",
            status: "",
          },
          {
            id: "fixture-b",
            source: "notes/b.md",
            title: "Fixture kaynak",
            kind: "note",
            updated: new Date(start).toISOString(),
            preview: "Kaynak örneği",
            status: "",
          },
        ];
        const agents = Array.from({ length: size }, (_, i) => ({
          thread: "test-" + i,
          lane: i ? "worker" : "conductor",
          parent: i ? "test-0" : null,
          status: "running",
          start,
          model: "fixture",
          effort: "medium",
          input: 100,
          cached: 20,
          uncached: 80,
          output: 10,
          total: 110,
          reasoning: 3,
          reported: { role: i ? "Developer" : "Conductor" },
          timeline: [[start, "task_started"]],
        }));
        const runs = [
          {
            id: "test-0",
            project: "Fixture",
            agents,
            start,
            status: "running",
          },
        ];
        const unexpected = [];
        await page.route("**/*", (route) => {
          const url = new URL(route.request().url());
          if (
            url.origin !== "http://localhost:9999" ||
            route.request().method() !== "GET"
          ) {
            unexpected.push(url.pathname);
            return route.abort();
          }
          if (url.pathname === "/observer")
            return route.fulfill({ json: { key: "offline" } });
          if (url.pathname === "/")
            return route.fulfill({ path: path.join(root, "index.html") });
          if (url.pathname.startsWith("/assets/"))
            return route.fulfill({ path: path.join(root, url.pathname) });
          if (url.pathname === "/telemetry")
            return route.fulfill({
              json: { runs, quota: {}, refresh_unavailable: 0 },
            });
          if (url.pathname === "/skills")
            return route.fulfill({
              json: {
                source: "SKILL.md",
                body: "Orchestra v1.1",
                linked: true,
              },
            });
          if (url.pathname === "/history") return route.fulfill({ json: [] });
          if (url.pathname === "/memory") return route.fulfill({ json: [] });
          if (url.pathname === "/brain/catalog") {
            assert.equal(route.request().headers()["x-fleet"], "offline");
            return route.fulfill({
              json: {
                notes: brainNotes,
                edges: [{ source: "fixture-a", target: "fixture-b" }],
                receipt_total: 1,
                refreshed_at: new Date(start).toISOString(),
                truncated: false,
                receipts: [
                  {
                    id: "receipt-fixture",
                    source: "receipts/fixture.md",
                    created_at: new Date(start).toISOString(),
                    summary: "Örnek çalışma kaydı",
                    evidence: "verified",
                    withheld: false,
                    refs: [{ id: "fixture-b", source: "notes/b.md" }],
                    links: [],
                  },
                ],
              },
            });
          }
          if (url.pathname.startsWith("/brain/source/")) {
            assert.equal(route.request().headers()["x-fleet"], "offline");
            const note = brainNotes.find((n) => url.pathname.endsWith(n.id));
            if (!note) return route.fulfill({ status: 404 });
            return route.fulfill({
              json: {
                ...note,
                body: "# " + note.title + "\n\nKaynak içeriği",
                sha256: "a".repeat(64),
                refs:
                  note.id === "fixture-a"
                    ? [
                        {
                          id: "fixture-b",
                          source: "notes/b.md",
                          label: "Fixture kaynak",
                        },
                      ]
                    : [],
                links: [],
              },
            });
          }
          unexpected.push(url.pathname);
          return route.abort();
        });
        for (const width of [1440, 390]) {
          await page.setViewportSize({ width, height: 900 });
          await page.goto("http://localhost:9999/");
          await page.locator(".run").waitFor();
          if (tr && width === 1440)
            await page
              .getByRole("button", { name: "Switch to Turkish" })
              .click();
          await page
            .getByRole("button", {
              name: tr ? "Temayı değiştir" : "Switch theme",
            })
            .click();
          const go = async (slug) => {
            await page
              .locator('a[href="#/' + slug + '"]')
              .first()
              .click();
          };
          const fits = async () =>
            assert.equal(
              await page.evaluate(
                () => document.documentElement.scrollWidth <= innerWidth,
              ),
              true,
              page.url(),
            );
          await fits();
          await go("live");
          await page.locator(".timeRow").first().waitFor();
          assert.equal(await page.locator(".timeRow").count(), size);
          await page.locator(".run").click();
          await page.locator("input[type=range]").waitFor();
          await page.reload();
          await page.locator("dl").first().waitFor();
          assert.equal(await page.locator("dl").count(), size * 2);
          await fits();
          await go("projects");
          if (!tr && size === 1 && width === 1440) {
            await page
              .getByRole("button", { name: "Switch to Turkish" })
              .click();
            const heading = page.getByRole("heading", { level: 1 });
            assert.equal(await heading.innerText(), "Projeler");
            await page.reload();
            assert.equal(await heading.innerText(), "Projeler");
            await page.getByRole("button", { name: "İngilizceye geç" }).click();
          }
          await page.locator("select").selectOption("Fixture");
          await go("telemetry");
          await page
            .locator("tbody")
            .getByText("fixture", { exact: false })
            .waitFor();
          await page.locator("input[type=search]").fill("missing");
          assert.equal(await page.locator(".run").count(), 0);
          await fits();
          await go("skills");
          await page.locator("pre").waitFor();
          await go("brain");
          await page.locator(".brain-note-body").waitFor();
          assert.match(
            await page.locator(".brain-note-body").innerText(),
            /Kaynak içeriği/,
          );
          assert.equal(await page.locator(".brain-node").count(), 1);
          await page
            .getByRole("textbox", {
              name: tr ? "Bilgi ara" : "Search knowledge",
            })
            .fill("Fixture kaynak");
          assert.equal(await page.locator(".brain-note-row").count(), 1);
          await page
            .locator(".atlas-recent button")
            .filter({ hasText: "Fixture kaynak" })
            .first()
            .click();
          await page
            .locator(".brain-note-heading")
            .getByText("Fixture kaynak", { exact: true })
            .waitFor();
          await page.locator(".brain-node").click();
          await page
            .locator(".brain-note-heading")
            .getByText("Fixture bilgi", { exact: true })
            .waitFor();
          await page.locator(".brain-node").click();
          await page
            .locator(".brain-note-heading")
            .getByText("Fixture kaynak", { exact: true })
            .waitFor();
          await page
            .getByRole("button", {
              name: tr ? "Son kayıtlar" : "Recent records",
              exact: true,
            })
            .click();
          await page.getByText("Örnek çalışma kaydı").waitFor();
          await page.locator(".brain-recent .brain-receipt summary").click();
          await page
            .locator(".brain-recent .brain-receipt .brain-sources button")
            .click();
          await page.locator(".brain-note-body").waitFor();
          await fits();
          assert.equal(
            await page
              .locator("button")
              .filter({ hasText: /Başlat|Durdur|Sürdür|Start|Stop|Resume/ })
              .count(),
            0,
          );
        }
        assert.deepEqual(errors, []);
        assert.deepEqual(unexpected, []);
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
}
check()
  .then(() =>
    console.log(
      "Edge 390/1440, 1/2/5/20, GET only, replay, filters, Brain, theme OK",
    ),
  )
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  });
