// Round 7, stage S1: the real-browser check (design 3.8, E2E-01 to E2E-06) with the Chromium already on this
// computer through Playwright. setupd runs with --fake (a FakeMind and fake ports) on 127.0.0.1; the browser maps
// risha.local to it. The test plays the eye board through the --control socket.
//
//   E2E_TMP=<short empty folder> NODE_PATH=<global node_modules> node tests/setup/e2e/pair.mjs
//
// Prints one line per check and a JSON summary; exits 1 when a check fails. Stops setupd and the browsers.
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import net from "node:net";
import path from "node:path";
import tls from "node:tls";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const BRAIN = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
const TMP = process.env.E2E_TMP;
if (!TMP) { console.error("set E2E_TMP"); process.exit(2); }
fs.mkdirSync(TMP, { recursive: true });

const results = [];
function check(id, ok, detail) {
  results.push({ id, ok: !!ok, detail });
  console.log(`${ok ? "PASS" : "FAIL"} ${id} ${detail}`);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function freePort() {
  return new Promise((res) => { const s = net.createServer(); s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); }); });
}
function control(cmd) {
  return new Promise((res, rej) => {
    const c = net.createConnection(path.join(TMP, "ctl.sock"), () => c.write(cmd + "\n"));
    let out = ""; c.on("data", (d) => { out += d; }); c.on("end", () => res(out.trim())); c.on("error", rej);
  });
}
function peerCert(port) {
  return new Promise((res, rej) => {
    const s = tls.connect({ host: "127.0.0.1", port, servername: "risha.local", rejectUnauthorized: false }, () => {
      const c = s.getPeerX509Certificate(); s.end(); res(c);
    });
    s.on("error", rej);
  });
}

const HTTPS = await freePort();
const HTTP = await freePort();
const ORIGIN = `https://risha.local:${HTTPS}`;
const server = spawn("python3", ["-m", "risha_setup", "--fake", "--host", "127.0.0.1", "--https-port", String(HTTPS),
  "--http-port", String(HTTP), "--data-root", path.join(TMP, "data"), "--run-dir", path.join(TMP, "run"),
  "--control", path.join(TMP, "ctl.sock")], { cwd: BRAIN, stdio: ["ignore", "pipe", "pipe"] });
let serverLog = "";
server.stdout.on("data", (d) => { serverLog += d; });
server.stderr.on("data", (d) => { serverLog += d; });
let attacker = null;
const browsers = [];

try {
  for (let i = 0; i < 100 && !fs.existsSync(path.join(TMP, "ctl.sock")); i++) await sleep(100);
  await sleep(500);
  const cert = await peerCert(HTTPS);
  const spki = crypto.createHash("sha256").update(cert.publicKey.export({ type: "spki", format: "der" })).digest("base64");
  const certHex = cert.fingerprint256.replace(/:/g, "").toLowerCase();
  const resolver = `--host-resolver-rules=MAP risha.local 127.0.0.1`;
  const noProxy = "--no-proxy-server";                 // straight to the local server, never through a proxy
  const env = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/proxy/i.test(k)));

  // E2E-01: not trusted until the fingerprint is accepted
  const plain = await chromium.launch({ args: [resolver, noProxy], env });
  browsers.push(plain);
  let err = "";
  try { await (await plain.newPage()).goto(ORIGIN + "/"); } catch (e) { err = String(e.message || e); }
  check("E2E-01a", /ERR_CERT/.test(err), `without accepting the certificate the page fails: ${(err.match(/net::ERR_CERT_[A-Z_]+/) || [err.slice(0, 60)])[0]}`);
  await plain.close();
  const pinned = await chromium.launch({ args: [resolver, noProxy, `--ignore-certificate-errors-spki-list=${spki}`], env });
  browsers.push(pinned);
  const ctx = await pinned.newContext();
  const page = await ctx.newPage();
  const hosts = new Set();
  page.on("request", (r) => hosts.add(new URL(r.url()).host));
  const resp = await page.goto(ORIGIN + "/?lang=en");
  check("E2E-01b", resp && resp.status() === 200, `with this certificate's key accepted the page loads (status ${resp && resp.status()})`);

  // E2E-06 and E2E-02: the code field only after the fingerprint step; the first phone pairs through the page
  await sleep(3200);                                   // the ring has been up longer than the hold
  await page.click("#pair-start");
  await page.waitForSelector("#pairing:not([hidden])");
  check("E2E-06a", await page.isHidden("#code-form"), "the code field is hidden before the fingerprint tick");
  const held = await control("hold 3.0");
  let code = "";
  for (let i = 0; i < 30 && !/^[0-9]{6}$/.test(code); i++) { await sleep(100); code = await control("code"); }
  check("E2E-02a", /^[0-9]{6}$/.test(code), `a 3.0 s crown hold (${held}) shows a 6-digit code on the left eye`);
  const eye = (await control("fingerprint")).replace(/\s+/g, "");
  check("E2E-01c", eye.length === 32 && certHex.startsWith(eye.toLowerCase()), `the right eye shows the first 128 bits of the SHA-256 of the certificate the browser gets (${eye.length} hex)`);
  await page.check("#fp-check");
  check("E2E-06b", await page.isVisible("#code-form"), "the code field appears after the tick");
  await page.fill("#code", code);
  await page.fill("#phone-name", "Browser");
  await Promise.all([page.waitForURL(/lang=en/), page.click("#code-form button[type=submit]")]);
  await page.waitForSelector("#home:not([hidden])", { timeout: 10000 });
  const s1 = await page.evaluate(async () => (await fetch("/api/session", { credentials: "same-origin" })).status);
  check("E2E-02b", s1 === 200, `the page is paired: /api/session answers ${s1}`);

  // E2E-04: the cookie flags as the browser keeps them
  const ck = (await ctx.cookies()).find((c) => c.name === "__Host-risha");
  const days = ck ? (ck.expires - Date.now() / 1000) / 86400 : 0;
  check("E2E-04", ck && ck.httpOnly && ck.secure && ck.sameSite === "Strict" && ck.path === "/" && !("domain" in ck && ck.domain.startsWith(".")) && days > 89.9 && days <= 90.01,
    `__Host-risha: HttpOnly ${ck && ck.httpOnly}, Secure ${ck && ck.secure}, SameSite ${ck && ck.sameSite}, Path ${ck && ck.path}, lasts ${days.toFixed(2)} days`);

  // E2E-03: a page from another origin can neither read nor change anything
  await page.click("#unlock-btn");
  await sleep(700);
  const before = await page.evaluate(async () => (await (await fetch("/api/session")).json()).unlock.mine);
  attacker = http.createServer((req, res) => {
    res.setHeader("content-type", "text/html");
    res.end(`<!doctype html><html><body><form id="f" method="POST" action="${ORIGIN}/api/lock" enctype="text/plain" target="sink"><input name='{"a":"' value='"}'></form><iframe name="sink"></iframe></body></html>`);
  });
  await new Promise((r) => attacker.listen(0, "127.0.0.1", r));
  const evil = await ctx.newPage();
  await evil.goto(`http://127.0.0.1:${attacker.address().port}/`);
  const tries = await evil.evaluate(async (o) => {
    const out = {};
    try { const r = await fetch(o + "/api/session", { credentials: "include" }); out.read = "read " + r.status; } catch (e) { out.read = "blocked"; }
    try { const r = await fetch(o + "/api/lock", { method: "POST", credentials: "include", headers: { "content-type": "application/json" }, body: "{}" }); out.json = "sent " + r.status; } catch (e) { out.json = "blocked"; }
    try { await fetch(o + "/api/lock", { method: "POST", mode: "no-cors", credentials: "include", body: "{}" }); out.simple = "sent opaque"; } catch (e) { out.simple = "blocked"; }
    return out;
  }, ORIGIN);
  await evil.evaluate(() => document.getElementById("f").submit());
  await sleep(1500);
  const after = await page.evaluate(async () => (await (await fetch("/api/session")).json()).unlock.mine);
  check("E2E-03", before === true && after === true && tries.read === "blocked" && tries.json === "blocked",
    `unlocked before ${before}, after ${after}; cross-origin read: ${tries.read}; JSON POST: ${tries.json}; no-cors POST: ${tries.simple}; form POST also sent; nothing changed`);

  // E2E-05: the Arabic page is right to left and asks no other host
  const ar = await ctx.newPage();
  const arHosts = new Set();
  ar.on("request", (r) => arHosts.add(new URL(r.url()).host));
  await ar.goto(ORIGIN + "/?lang=ar");
  await sleep(800);
  const dir = await ar.evaluate(() => [document.documentElement.getAttribute("dir"), getComputedStyle(document.body).direction, document.documentElement.lang]);
  const unp = await (await pinned.newContext()).newPage();
  const unpHosts = new Set();
  unp.on("request", (r) => unpHosts.add(new URL(r.url()).host));
  await unp.goto(ORIGIN + "/?lang=ar");
  await sleep(800);
  const unpDir = await unp.evaluate(() => getComputedStyle(document.body).direction);
  const all = new Set([...hosts, ...arHosts, ...unpHosts]);
  check("E2E-05", dir[0] === "rtl" && dir[1] === "rtl" && dir[2] === "ar" && unpDir === "rtl" && all.size === 1 && all.has(`risha.local:${HTTPS}`),
    `dir ${dir[0]}, computed ${dir[1]}, lang ${dir[2]}, unpaired page ${unpDir}; hosts asked: ${[...all].join(" ")}`);
} catch (e) {
  check("E2E-run", false, String(e && e.stack || e));
  console.log(serverLog.split("\n").slice(-25).join("\n"));
} finally {
  for (const b of browsers) { try { await b.close(); } catch (e) { /* closed */ } }
  if (attacker) attacker.close();
  server.kill("SIGTERM");
  await new Promise((r) => { server.on("exit", r); setTimeout(r, 5000); });
  const failed = results.filter((r) => !r.ok).length;
  console.log(JSON.stringify({ checks: results.length, failed, server_exit: server.exitCode, server_log_lines: serverLog.split("\n").filter(Boolean).length }));
  process.exitCode = failed ? 1 : 0;
}
