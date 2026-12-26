// Opt-in live smoke. Supply a registered group with at least one turn.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
async function check() {
  const port = Number(process.env.LAB_PORT || 8742),
    root = process.env.LAB_GROUP;
  assert.match(root || "", /^[a-f0-9-]{36}$/);
  const base = "http://127.0.0.1:" + port;
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    for (const width of [390, 1440]) {
      const p = await browser.newPage({ viewport: { width, height: 900 } });
      const errors = [];
      p.on("pageerror", (e) => errors.push(e.message));
      await p.route("**/*", (route) => {
        const r = route.request();
        if (new URL(r.url()).origin !== base || r.method() !== "GET") {
          errors.push("Unexpected request");
          return route.abort();
        }
        return route.continue();
      });
      await p.addInitScript(() => localStorage.setItem("lang", "tr"));
      await p.goto(base + "/#/economy/" + root);
      const select = p.locator(".eco-filters select");
      await p.locator(".growth svg").first().waitFor();
      const refresh = async (i, v) => {
        const [res] = await Promise.all([
          p.waitForResponse(
            (r) =>
              r.url().includes("/telemetry/economy?") && r.url().includes(v),
          ),
          select.nth(i).selectOption(v.replace(/^[^=]*=/, "")),
        ]);
        assert.ok(res.ok());
        return res.json();
      };
      const d = await refresh(1, "turn=1");
      await p
        .getByText(d.stats.total.toLocaleString("tr-TR"), { exact: true })
        .first()
        .waitFor();
      await p.locator(".eco-detail summary").first().click();
      await p.getByLabel("Gruplama").selectOption("model");
      await p.getByLabel("Çağrı seç", { exact: true }).press("Home");
      for (let i = 0; i < 2; i++) {
        await p.getByLabel("Temayı değiştir").click();
        assert.ok(
          await p.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth + 1,
          ),
        );
        assert.ok(await p.locator(".growth svg").first().isVisible());
      }
      await refresh(2, "agent=" + root);
      await refresh(3, "model=" + d.agents[0].calls[0].model);
      await p.waitForFunction(
        () => document.querySelectorAll(".eco-detail").length === 1,
      );
      assert.deepEqual(errors, []);
      console.log(width, "OK", d.stats.count, d.stats.total);
      await p.close();
    }
  } finally {
    await browser.close();
  }
}
check().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
