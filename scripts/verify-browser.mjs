import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, mkdtemp, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const output = join(root, "tmp");
await mkdir(output, { recursive: true });
const profile = await mkdtemp(join(output, "chromium-"));
const browser = spawn("chromium", [
  "--headless", "--no-first-run", "--no-default-browser-check",
  "--disable-background-networking", "--remote-debugging-port=0",
  `--user-data-dir=${profile}`, "about:blank",
], {
  stdio: ["ignore", "ignore", "pipe"],
  env: { ...process.env, TMPDIR: output, XDG_CACHE_HOME: join(output, "cache") },
});

let socket;
try {
  const endpoint = await new Promise((resolve, reject) => {
    let log = "";
    const timer = setTimeout(() => reject(new Error(`Chromium did not start: ${log}`)), 15000);
    browser.once("error", (error) => { clearTimeout(timer); reject(error); });
    browser.once("exit", (code) => { clearTimeout(timer); reject(new Error(`Chromium exited: ${code}\n${log}`)); });
    browser.stderr.on("data", (data) => {
      log += data;
      const match = log.match(/DevTools listening on (ws:\/\/\S+)/);
      if (match) { clearTimeout(timer); resolve(new URL(match[1])); }
    });
  });
  const response = await fetch(`http://${endpoint.host}/json/new?about:blank`, { method: "PUT" });
  assert(response.ok, "Could not create a browser tab");
  socket = new WebSocket((await response.json()).webSocketDebuggerUrl);
  await once(socket, "open", { signal: AbortSignal.timeout(10000) });
  let id = 0;
  const pending = new Map();
  const exceptions = [];
  const resourceRequests = new Set();
  socket.addEventListener("message", ({ data }) => {
    const message = JSON.parse(data);
    if (message.method === "Runtime.exceptionThrown") exceptions.push(message.params);
    if (message.method === "Network.requestWillBeSent") resourceRequests.add(message.params.request.url);
    if (!pending.has(message.id)) return;
    const { resolve, reject, timer } = pending.get(message.id);
    pending.delete(message.id);
    clearTimeout(timer);
    if (message.error) reject(new Error(JSON.stringify(message.error)));
    else resolve(message.result);
  });
  function call(method, params = {}) {
    return new Promise((resolve, reject) => {
      const request = ++id;
      const timer = setTimeout(() => { pending.delete(request); reject(new Error(`Timed out: ${method}`)); }, 15000);
      pending.set(request, { resolve, reject, timer });
      socket.send(JSON.stringify({ id: request, method, params }));
    });
  }
  function waitForLoad() {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { socket.removeEventListener("message", listener); reject(new Error("Page did not load")); }, 15000);
      function listener({ data }) {
        if (JSON.parse(data).method !== "Page.loadEventFired") return;
        clearTimeout(timer);
        socket.removeEventListener("message", listener);
        resolve();
      }
      socket.addEventListener("message", listener);
    });
  }
  async function followLink(selector) {
    const { result } = await call("Runtime.evaluate", {
      expression: `(() => {
        const link = document.querySelector(${JSON.stringify(selector)});
        if (!link) return null;
        link.scrollIntoView({ block: 'center' });
        const box = link.getBoundingClientRect();
        return { x: box.left + box.width / 2, y: box.top + box.height / 2,
          visible: box.width > 0 && box.height > 0 && box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight };
      })()`,
      returnByValue: true,
    });
    assert(result.value?.visible, `Navigation link missing or outside the viewport: ${selector}`);
    const loaded = waitForLoad();
    await call("Input.dispatchMouseEvent", { type: "mousePressed", x: result.value.x, y: result.value.y, button: "left", clickCount: 1 });
    await call("Input.dispatchMouseEvent", { type: "mouseReleased", x: result.value.x, y: result.value.y, button: "left", clickCount: 1 });
    await loaded;
  }
  await call("Page.enable");
  await call("Runtime.enable");
  await call("Network.enable");
  await call("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
  const url = process.argv[2] || "http://127.0.0.1:8000/";
  for (const [name, width, height] of [["desktop", 1440, 1000], ["tablet", 820, 1180], ["tablet-boundary", 761, 1000], ["mobile-boundary", 760, 1000], ["mobile", 390, 844], ["small-mobile", 360, 800], ["narrow", 320, 800]]) {
    await call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 500 });
    const loaded = waitForLoad();
    await call("Page.navigate", { url });
    await loaded;
    await call("Runtime.evaluate", { expression: "document.fonts.ready", awaitPromise: true });
    // Load below-the-fold artwork before checking assets and taking full-page screenshots.
    const decoded = await call("Runtime.evaluate", {
      expression: "Promise.all([...document.images].map(image => { image.loading = 'eager'; return image.decode(); }))",
      awaitPromise: true,
    });
    assert(!decoded.exceptionDetails, `${name}: an image could not be decoded`);
    const { result } = await call("Runtime.evaluate", {
      expression: `JSON.stringify({ width: innerWidth, content: document.documentElement.scrollWidth,
        height: document.documentElement.scrollHeight,
        font: document.fonts.check('700 32px "Barlow Condensed"'),
        brokenImages: [...document.images].filter(image => !image.complete || !image.naturalWidth).length,
        phoneWidth: document.querySelector('.hero-visual .phone').getBoundingClientRect().width,
        phoneVisible: (() => { const phone = document.querySelector('.phone').getBoundingClientRect();
          const panel = document.querySelector('.hero-visual').getBoundingClientRect();
          const caption = document.querySelector('.hero-visual figcaption').getBoundingClientRect();
          return phone.left >= panel.left && phone.right <= panel.right && phone.top >= panel.top && phone.bottom <= caption.top; })(),
        productInFront: Number(getComputedStyle(document.querySelector('.phone')).zIndex) > Number(getComputedStyle(document.querySelector('.hero-art')).zIndex),
        portrait: (() => {
          const image = document.querySelector('.hero-art');
          const art = image.getBoundingClientRect();
          const phone = document.querySelector('.phone').getBoundingClientRect();
          return { size: [image.naturalWidth, image.naturalHeight],
            declaredSize: [Number(image.getAttribute('width')), Number(image.getAttribute('height'))],
            noFade: getComputedStyle(image).maskImage === 'none', topAligned: Math.abs(art.top - phone.top) < 40 };
        })(),
        personaSection: Boolean(document.querySelector('#meet-red')),
        heroRect: (() => { const box = document.querySelector('.hero-visual').getBoundingClientRect();
          return { x: box.left + scrollX, y: box.top + scrollY, width: box.width, height: box.height }; })(),
        equipment: (() => {
          const section = document.querySelector('.equipment-section');
          const panel = section.getBoundingClientRect();
          const image = section.querySelector('.equipment-action img').getBoundingClientRect();
          return { rect: { x: panel.left + scrollX, y: panel.top + scrollY, width: panel.width, height: panel.height },
            artworkVisible: image.width > 0 && image.height >= 400 && image.left >= panel.left && image.right <= panel.right && image.top >= panel.top && image.bottom <= panel.bottom,
            labels: [...section.querySelectorAll('.equipment-item h3')].map(label => label.textContent),
            hasPhone: Boolean(section.querySelector('.phone')) };
        })(),
        poseDetailsVisible: (() => {
          const art = document.querySelector('.hero-art').getBoundingClientRect();
          const clip = document.querySelector('.hero-artwork').getBoundingClientRect();
          const phone = document.querySelector('.phone').getBoundingClientRect();
          // Source-pixel bounds in the 650x1500 export: bell/grip and face.
          return [[110, 225, 328, 405], [255, 40, 407, 241]].every(([left, top, right, bottom]) => {
            const box = { left: art.left + left * art.width / 650, right: art.left + right * art.width / 650,
              top: art.top + top * art.height / 1500, bottom: art.top + bottom * art.height / 1500 };
            const inside = box.left >= clip.left && box.right <= clip.right && box.top >= clip.top && box.bottom <= clip.bottom;
            const covered = box.left < phone.right && box.right > phone.left && box.top < phone.bottom && box.bottom > phone.top;
            return inside && !covered;
          });
        })() })`,
      returnByValue: true,
    });
    const layout = JSON.parse(result.value);
    assert(layout.content <= layout.width, `${name}: horizontal overflow (${layout.content} > ${layout.width})`);
    assert(layout.font, `${name}: display font failed to load`);
    assert.equal(layout.brokenImages, 0, `${name}: broken images`);
    assert(layout.phoneWidth >= 200, `${name}: app preview is too small`);
    assert(layout.phoneVisible, `${name}: app preview is clipped or covered by its caption`);
    assert(layout.productInFront, `${name}: artwork must stay behind the app preview`);
    assert.deepEqual(layout.portrait.size, [650, 1500], `${name}: hero export must include the full figure, not a knee crop`);
    assert.deepEqual(layout.portrait.declaredSize, layout.portrait.size, `${name}: hero markup must match the full-body image dimensions`);
    assert(layout.portrait.noFade, `${name}: Red must not fade out at the knees`);
    assert(layout.portrait.topAligned, `${name}: Red must stay beside the phone, not below it`);
    assert(!layout.personaSection, `${name}: the page must not introduce a mascot persona`);
    assert(layout.poseDetailsVisible, `${name}: the bell, grip, or face is clipped or covered`);
    assert(layout.equipment.artworkVisible, `${name}: full-body equipment artwork is clipped or too small`);
    assert.deepEqual(layout.equipment.labels, ["Kettlebells", "Sandbags", "Clubs", "Ropes"], `${name}: equipment categories changed`);
    assert(!layout.equipment.hasPhone, `${name}: equipment section should show training, not phone use`);
    const screenshot = await call("Page.captureScreenshot", { format: "png" });
    await writeFile(join(output, `${name}.png`), Buffer.from(screenshot.data, "base64"));
    const full = await call("Page.captureScreenshot", {
      format: "png", captureBeyondViewport: true,
      clip: { x: 0, y: 0, width, height: layout.height, scale: 1 },
    });
    await writeFile(join(output, `${name}-full.png`), Buffer.from(full.data, "base64"));
    const hero = await call("Page.captureScreenshot", {
      format: "png", captureBeyondViewport: true, clip: { ...layout.heroRect, scale: 1 },
    });
    await writeFile(join(output, `${name}-hero.png`), Buffer.from(hero.data, "base64"));
    const equipment = await call("Page.captureScreenshot", {
      format: "png", captureBeyondViewport: true, clip: { ...layout.equipment.rect, scale: 1 },
    });
    await writeFile(join(output, `${name}-equipment.png`), Buffer.from(equipment.data, "base64"));
    const faq = await call("Runtime.evaluate", {
      expression: "document.querySelector('summary').click(); document.querySelector('details').open",
      returnByValue: true,
    });
    assert.equal(faq.result.value, true, `${name}: FAQ did not open`);
    const navigation = await call("Runtime.evaluate", {
      expression: "document.querySelector('.button[href=\"#how-it-works\"]').click(); location.hash",
      returnByValue: true,
    });
    assert.equal(navigation.result.value, "#how-it-works", `${name}: section navigation failed`);
    const footer = await call("Runtime.evaluate", {
      expression: `(() => {
        const box = document.querySelector('footer').getBoundingClientRect();
        const link = document.querySelector('footer a[href="/privacy/"]').getBoundingClientRect();
        const links = [...document.querySelectorAll('.footer-links a')];
        const styles = links.map(a => getComputedStyle(a));
        const gap = links[1].getBoundingClientRect().left - links[0].getBoundingClientRect().right;
        return { rect: { x: box.left + scrollX, y: box.top + scrollY, width: box.width, height: box.height }, height: link.height,
          styled: styles.every(style => style.fontWeight === '700' && style.textDecorationLine === 'none'), grouped: gap >= 16 && gap <= 32 };
      })()`,
      returnByValue: true,
    });
    assert(footer.result.value.height >= 44, `${name}: privacy footer link needs a usable touch target`);
    assert(footer.result.value.styled && footer.result.value.grouped, `${name}: footer links must share the site's bold navigation style and stay grouped`);
    const footerScreenshot = await call("Page.captureScreenshot", {
      format: "png", captureBeyondViewport: true, clip: { ...footer.result.value.rect, scale: 1 },
    });
    await writeFile(join(output, `${name}-footer.png`), Buffer.from(footerScreenshot.data, "base64"));
    await followLink('footer a[href="/privacy/"]');
    await call("Runtime.evaluate", { expression: "document.fonts.ready", awaitPromise: true });
    const privacy = await call("Runtime.evaluate", {
      expression: `({ path: location.pathname, title: document.title, width: innerWidth,
        content: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight,
        font: document.fonts.check('700 32px "Barlow Condensed"'),
        draft: Boolean(document.querySelector('[aria-label="Draft status"]')),
        headings: document.querySelectorAll('h1').length,
        readable: [...document.querySelectorAll('.policy section p')].every(p => parseFloat(getComputedStyle(p).fontSize) >= 16),
        linksFit: [...document.querySelectorAll('a:not(.skip-link)')].every(a => { const box = a.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth; }),
        brokenImages: [...document.images].filter(image => !image.complete || !image.naturalWidth).length,
        noTrackingState: document.cookie === '' && localStorage.length === 0 && sessionStorage.length === 0 })`,
      returnByValue: true,
    });
    const policy = privacy.result.value;
    assert.equal(policy.path, "/privacy/", `${name}: footer did not navigate to the clean privacy URL`);
    assert.equal(policy.title, "Privacy Policy | Equipped Workouts");
    assert(policy.content <= policy.width && policy.linksFit, `${name}: privacy page has horizontal overflow`);
    assert(policy.font && policy.readable && policy.draft, `${name}: privacy typography or draft notice is missing`);
    assert.equal(policy.headings, 1, `${name}: privacy page needs one main heading`);
    assert.equal(policy.brokenImages, 0, `${name}: privacy page has broken images`);
    assert(policy.noTrackingState, `${name}: site unexpectedly stored cookies or browser data`);
    const policyScreenshot = await call("Page.captureScreenshot", { format: "png" });
    await writeFile(join(output, `${name}-privacy.png`), Buffer.from(policyScreenshot.data, "base64"));
    const policyFull = await call("Page.captureScreenshot", {
      format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width, height: policy.height, scale: 1 },
    });
    await writeFile(join(output, `${name}-privacy-full.png`), Buffer.from(policyFull.data, "base64"));
    await followLink('.site-header a.nav-cta[href="/"]');
    const returned = await call("Runtime.evaluate", {
      expression: "location.pathname === '/' && Boolean(document.querySelector('#hero-heading'))",
      returnByValue: true,
    });
    assert(returned.result.value, `${name}: Back to Home did not return to the homepage`);
    console.log(`${name} (${width}px): homepage, footer-to-privacy navigation, privacy layout, and return home passed.`);
  }
  for (const request of resourceRequests) {
    if (request.startsWith("http")) assert.equal(new URL(request).origin, new URL(url).origin, `Unexpected third-party resource: ${request}`);
  }
  assert.equal(exceptions.length, 0, "Browser exceptions occurred");
  console.log(`Screenshots: ${output}`);
} finally {
  socket?.close();
  if (browser.pid && browser.exitCode === null) {
    const exited = once(browser, "exit");
    browser.kill();
    await exited;
  }
}
