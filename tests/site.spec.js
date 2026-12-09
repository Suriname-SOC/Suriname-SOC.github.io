// Toegankelijkheid (axe, WCAG 2.2 AA), werking van het kompas en basis-SEO.
const { test, expect } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;

const inhoud = ["/", "/academy.html", "/avondopleiding.html", "/werkgevers.html", "/diensten.html", "/cybersecurity-suriname.html",
  "/wat-doet-een-soc-analist.html", "/over.html", "/contact.html", "/privacy.html"];
const paginas = [...inhoud, "/404.html"];

for (const pad of paginas) {
  test(`geen toegankelijkheidsfouten op ${pad}`, async ({ page }) => {
    await page.goto(pad);
    const r = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])
      .analyze();
    expect(r.violations.map((v) => `${v.id}: ${v.help}`)).toEqual([]);
  });
}

test("kompas: deuren gaan open, de SOC-deur blijft op slot", async ({ page }) => {
  await page.goto("/");
  const route = page.locator("#route .kompas");
  await route.locator(".deur.op-slot").scrollIntoViewIfNeeded(); // op mobiel gaan deuren open tijdens het scrollen
  await expect(route.locator(".deur.open")).toHaveCount(5, { timeout: 15000 });
  const slot = route.locator(".deur.op-slot");
  await expect(slot).toHaveCount(1);
  await expect(slot).not.toHaveClass(/\bopen\b/);
  await expect(slot).toContainText("SOC: mogelijk later, alleen na een nieuwe doorrekening met een bindend contract");
  await expect(slot).toContainText("Deur op slot");
});

test("kompas zonder JavaScript: alle stappen zichtbaar, deuren open", async ({ browser }) => {
  const ctx = await browser.newContext({ javaScriptEnabled: false });
  const page = await ctx.newPage();
  await page.goto("http://localhost:4173/");
  const stappen = page.locator("#route .route > li");
  await expect(stappen).toHaveCount(6);
  for (let i = 0; i < 6; i++) await expect(stappen.nth(i).locator("h3")).toBeVisible();
  const dicht = await page.locator("#route .deur:not(.op-slot) .blad").evaluateAll((b) => b.filter((x) => getComputedStyle(x).transform === "none").length);
  expect(dicht).toBe(0);
  await ctx.close();
});

test("kompas met prefers-reduced-motion: deuren meteen open, naald op de laatste open deur", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator("#route .kompas")).not.toHaveClass(/wacht/);
  const dicht = await page.locator("#route .deur:not(.op-slot) .blad").evaluateAll((b) => b.filter((x) => getComputedStyle(x).transform === "none").length);
  expect(dicht).toBe(0);
  const naald = await page.locator("#route .kompas").evaluate((k) => k.style.getPropertyValue("--naald"));
  expect(naald).toBe("45deg");
});

test("geen 24/7-pakketten of SOC-beloftes meer op de site", async ({ page }) => {
  for (const pad of paginas) {
    await page.goto(pad);
    const tekst = await page.locator("body").innerText();
    for (const oud of ["Wacht Plus", "Wacht Continu", "Dag en nacht iemand", "stage in ons", "12 weken", "twaalf weken", "Student aan huis", "Monitoring"]) {
      expect(tekst, `${pad}: ${oud}`).not.toContain(oud);
    }
  }
});

test("ankerlinks verwijzen naar bestaande secties", async ({ page }) => {
  for (const start of ["/", "/diensten.html", "/academy.html", "/avondopleiding.html", "/werkgevers.html"]) {
    await page.goto(start);
    const hrefs = await page.locator("a[href]").evaluateAll((as) => as.map((a) => a.getAttribute("href")));
    for (const h of hrefs.filter((h) => h.includes("#") && !h.startsWith("http"))) {
      const [pad, anker] = h.split("#");
      await page.goto(pad ? "/" + pad : start);
      await expect(page.locator("#" + anker), h).toHaveCount(1);
    }
  }
});

test("geen horizontale scroll op mobiel", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  for (const pad of paginas) {
    await page.goto(pad);
    const breed = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(breed, pad).toBeLessThanOrEqual(360);
  }
});

test("geen externe verzoeken (privacy: geen trackers of CDN's)", async ({ page }) => {
  const extern = [];
  page.on("request", (req) => { if (!req.url().startsWith("http://localhost")) extern.push(req.url()); });
  for (const pad of paginas) await page.goto(pad, { waitUntil: "networkidle" });
  expect(extern).toEqual([]);
});

test("geen blokkerende privacymelding: inhoud direct bruikbaar, geen opslag in de browser", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.locator("[inert]")).toHaveCount(0);
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.locator(".voet")).toContainText("Geen cookies, geen trackers");
  const opslag = await page.evaluate(() => [document.cookie, localStorage.length, sessionStorage.length]);
  expect(opslag).toEqual(["", 0, 0]);
});

test("SEO: unieke titel (max. 60) en beschrijving (120-160), og-beeld, canonical en geen SOC-merk in titels", async ({ page, request }) => {
  const titels = new Set();
  for (const pad of inhoud) {
    await page.goto(pad);
    const titel = await page.title();
    const beschrijving = await page.locator('meta[name="description"]').getAttribute("content");
    expect(titel.length, `${pad}: ${titel}`).toBeLessThanOrEqual(60);
    expect(titel, pad).not.toContain("SOC Suriname");
    expect(beschrijving.length, `${pad}: beschrijving`).toBeGreaterThanOrEqual(120);
    expect(beschrijving.length, `${pad}: beschrijving`).toBeLessThanOrEqual(160);
    titels.add(titel);
    await expect(page.locator('meta[property="og:image"]')).toHaveAttribute("content", "https://suriname-soc.github.io/assets/og-beeld.png");
    await expect(page.locator('meta[name="twitter:card"]')).toHaveAttribute("content", "summary_large_image");
    await expect(page.locator('link[rel="canonical"]')).toHaveCount(1);
    await expect(page.locator("main h1")).toHaveCount(1);
    await expect(page.locator(".voet h2")).toHaveCount(0);
    await expect(page.locator('a[href^="pitch/oud"]')).toHaveCount(0);
    for (const j of await page.locator('script[type="application/ld+json"]').allTextContents()) JSON.parse(j);
  }
  expect(titels.size).toBe(inhoud.length);
  for (const bestand of ["/assets/og-beeld.png", "/favicon.ico", "/robots.txt", "/sitemap.xml"]) {
    expect((await request.get(bestand)).status(), bestand).toBe(200);
  }
  const sitemap = await (await request.get("/sitemap.xml")).text();
  for (const pad of inhoud) expect(sitemap, pad).toContain("https://suriname-soc.github.io" + pad);
  expect(sitemap).not.toContain("/pitch/");
});

test("gestructureerde data: organisatie, cursus en FAQ gelijk aan de zichtbare vragen", async ({ page }) => {
  await page.goto("/");
  const org = JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());
  expect(org["@type"]).toBe("EducationalOrganization");
  for (const verboden of ["address", "telephone", "email", "identifier"]) expect(org).not.toHaveProperty(verboden);
  // Oprichters staan met uitdrukkelijke instemming (20-11-2026) in de JSON-LD: precies naam en functie
  // zoals op over.html, en niets anders (geen adres, e-mail, telefoon of link).
  expect(org.founder).toHaveLength(2);
  for (const f of org.founder) expect(Object.keys(f).sort()).toEqual(["@type", "jobTitle", "name"]);
  for (const f of org.founder) expect(f["@type"]).toBe("Person");
  await page.goto("/over.html");
  const mensen = await page.locator(".mensen article").evaluateAll((els) => els.map((e) => ({ name: e.querySelector("h3").textContent.trim(), jobTitle: e.querySelector(".rol").textContent.trim() })));
  for (const f of org.founder) expect(mensen, f.name).toContainEqual({ name: f.name, jobTitle: f.jobTitle });
  // Geen persoon in andere blokken dan de organisatie op de voorpagina.
  for (const pad of inhoud) {
    await page.goto(pad);
    const ld = (await page.locator('script[type="application/ld+json"]').allTextContents()).join("");
    if (pad !== "/") expect(ld, pad).not.toContain('"Person"');
  }
  await page.goto("/academy.html");
  const blokken = (await page.locator('script[type="application/ld+json"]').allTextContents()).map((j) => JSON.parse(j));
  expect(blokken.map((b) => b["@type"])).toEqual(["Course", "FAQPage"]);
  expect(blokken[0]).not.toHaveProperty("offers");
  const vragen = await page.locator(".vragen summary").allInnerTexts();
  expect(blokken[1].mainEntity.map((q) => q.name)).toEqual(vragen.map((v) => v.trim()));
});

test("pitch en doorverwijzing staan niet in zoekmachines", async ({ request }) => {
  for (const pad of ["/presentatie.html", "/pitch/", "/pitch/oud/"]) {
    const html = await (await request.get(pad)).text();
    expect(html, pad).toMatch(/<meta name="robots" content="noindex/);
  }
});

test("oude presentatie-url stuurt door naar de pitch", async ({ page }) => {
  await page.goto("/presentatie.html");
  await expect(page).toHaveURL(/\/pitch\/(#.*)?$/);
});

test("geen layoutverschuiving op desktop (avondopleiding, werkgevers)", async ({ browser }, info) => {
  test.skip(info.project.name !== "desktop", "alleen desktop");
  for (const pad of ["/avondopleiding.html", "/werkgevers.html"]) {
    const ctx = await browser.newContext({ baseURL: info.project.use.baseURL, viewport: { width: 1350, height: 940 } });
    const page = await ctx.newPage();
    await page.addInitScript(() => {
      window.__cls = 0;
      new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: "layout-shift", buffered: true });
    });
    await page.goto(pad, { waitUntil: "load" });
    await page.waitForTimeout(800);
    expect(await page.evaluate(() => window.__cls), pad).toBeLessThan(0.1);
    await ctx.close();
  }
});
