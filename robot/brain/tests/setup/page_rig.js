// Runs the page's own script (risha_setup/static/app.js) for a paired phone against a stand-in page and recorded
// answers, with no browser: node page_rig.js APP_JS < {"answers": {url: json}, "clicks": [id, ...]}. Prints what
// each activity list shows after the load and after every click (test_setup_review2.py, S1A-R101 and S1A-R104).
"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const input = JSON.parse(fs.readFileSync(0, "utf8"));

class El {
  constructor() { this.kids = []; this.text = ""; this.hidden = false; this.on = {}; this.dataset = {}; }
  get textContent() { return this.text; }
  set textContent(v) { this.text = String(v); this.kids = []; }
  appendChild(e) { this.kids.push(e); return e; }
  addEventListener(k, f) { this.on[k] = f; }
}
const els = {};
const asked = [];
const document = { documentElement: { lang: "en" }, body: { dataset: { paired: "1" } }, createElement: () => new El(),
  getElementById: (id) => (els[id] = els[id] || new El()) };
function fetch(url) {
  asked.push(url);
  if (url.startsWith("/api/wait")) { return new Promise(() => {}); }
  const known = Object.prototype.hasOwnProperty.call(input.answers, url);
  return Promise.resolve({ status: known ? 200 : 404, json: () => Promise.resolve(known ? input.answers[url] : null) });
}
const settle = () => new Promise((r) => setTimeout(r, 20));
function shown() {
  const out = {};
  for (const p of ["kept", "brain", "attempts", "general"]) {
    const b = els["older-" + p];
    out[p] = { lines: (els["act-" + p] || new El()).kids.map((k) => k.text), older: !!b && !b.hidden };
  }
  return out;
}
(async () => {
  vm.runInNewContext(fs.readFileSync(process.argv[2], "utf8"), { document, fetch, setTimeout, console, location: {} });
  await settle();
  const states = [shown()];
  for (const id of input.clicks) { els[id].on.click(); await settle(); states.push(shown()); }
  process.stdout.write(JSON.stringify({ states, asked }), () => process.exit(0));
})();
