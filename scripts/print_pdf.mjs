// Print an HTML file to PDF with headless Chrome over the DevTools protocol.
// No npm packages: needs Node 22+ (built-in WebSocket) and Google Chrome or Chromium.
// Usage: node scripts/print_pdf.mjs <input.html> <output.pdf> [footer text]
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [input, output, footer = ""] = process.argv.slice(2);
if (!input || !output) {
  console.error("usage: node scripts/print_pdf.mjs <input.html> <output.pdf> [footer text]");
  process.exit(2);
}

const CANDIDATES = [
  process.env.CHROME_PATH,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser",
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
].filter(Boolean);
const chromePath = CANDIDATES.find((p) => existsSync(p));
if (!chromePath) {
  console.error("Google Chrome or Chromium not found; set CHROME_PATH.");
  process.exit(1);
}

const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), "cmm-pdf-"));
const chrome = spawn(chromePath, [
  "--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  "--no-first-run", "--no-default-browser-check", "--allow-file-access-from-files", "about:blank",
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function pageTarget() {
  for (let i = 0; i < 100; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
      const page = list.find((t) => t.type === "page");
      if (page) return page;
    } catch { /* not up yet */ }
    await sleep(150);
  }
  throw new Error("Chrome did not start");
}

let exitCode = 0;
try {
  const page = await pageTarget();
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.addEventListener("open", r, { once: true }); ws.addEventListener("error", j, { once: true }); });
  let id = 0;
  const pending = new Map();
  const events = [];
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
    else if (msg.method) events.forEach((e) => e(msg));
  });
  const send = (method, params = {}) => new Promise((res, rej) => {
    const n = ++id;
    pending.set(n, (m) => (m.error ? rej(new Error(`${method}: ${m.error.message}`)) : res(m.result)));
    ws.send(JSON.stringify({ id: n, method, params }));
  });
  await send("Page.enable");
  const loaded = new Promise((r) => events.push((m) => { if (m.method === "Page.loadEventFired") r(); }));
  await send("Page.navigate", { url: pathToFileURL(resolve(input)).href });
  await loaded;
  await send("Runtime.evaluate", { expression: "document.fonts.ready.then(() => true)", awaitPromise: true });
  await sleep(300);
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const { data } = await send("Page.printToPDF", {
    printBackground: true,
    preferCSSPageSize: true,
    displayHeaderFooter: true,
    headerTemplate: "<span></span>",
    footerTemplate: `<div style="width:100%;padding:0 16mm;font:8px -apple-system,Helvetica,Arial,sans-serif;color:#8b8b95;display:flex;justify-content:space-between"><span>${esc(footer)}</span><span class="pageNumber"></span></div>`,
  });
  writeFileSync(output, Buffer.from(data, "base64"));
  ws.close();
  console.log(`wrote ${output}`);
} catch (err) {
  console.error(String(err));
  exitCode = 1;
} finally {
  chrome.kill();
  await sleep(200);
  rmSync(profile, { recursive: true, force: true });
}
process.exit(exitCode);
