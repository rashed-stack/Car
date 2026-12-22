// The set-up page's one script (design section 6). No framework, no outside resource. Every action is a JSON POST
// with the anti-forgery token; every text from the server is put on the page with textContent, never as HTML.
"use strict";
(function () {
  var lang = document.documentElement.lang === "ar" ? "ar" : "en";
  var T = {};
  var token = "";
  var change = 0;
  var $ = function (id) { return document.getElementById(id); };
  function say(key, args) {
    var s = T[key] || key;
    Object.keys(args || {}).forEach(function (k) { s = s.split("{" + k + "}").join(String(args[k])); });
    return s;
  }
  function post(path, body) {
    return fetch(path, { method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-Risha-Token": token },
      body: JSON.stringify(body || {}) }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { j._status = r.status; return j; });
      });
  }
  function get(path) {
    return fetch(path, { credentials: "same-origin" }).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (j) { return { status: r.status, body: j }; });
    });
  }
  function li(parent, text) { var e = document.createElement("li"); e.textContent = text; parent.appendChild(e); return e; }

  // ---------------------------------------------------------------- unpaired and pairing
  var pairTimer = null;
  function startPairing() {
    post("/api/pair/start", {}).then(function (j) {
      if (j._status !== 200) { $("pair-msg").textContent = say("ended"); return; }
      token = j.token;
      $("pairing").hidden = false;
      $("pair-start").hidden = true;
      pollPair();
    });
  }
  function pollPair() {
    get("/api/pair/state").then(function (r) {
      if (r.status !== 200 || !r.body) { $("pair-msg").textContent = say("ended"); return; }
      var s = r.body;
      if (s.state === "wait_approval" || s.state === "approved") {
        $("pair-tag").hidden = false; $("pair-tag").textContent = s.tag || "";
        $("pair-msg").textContent = say("wait_approval");
      }
      if (s.state === "approved") {
        post("/api/pair/finish", {}).then(function (j) { if (j.ok) { location.replace("/?lang=" + lang); } });
        return;
      }
      if (s.state === "ended") { $("pair-msg").textContent = say(s.why === "two_devices" ? "two_devices" : "ended"); return; }
      pairTimer = setTimeout(pollPair, 2000);
    });
  }
  function sendCode(ev) {
    ev.preventDefault();
    post("/api/pair/code", { code: $("code").value.trim(), name: $("phone-name").value,
      fingerprint_checked: $("fp-check").checked === true }).then(function (j) {
        if (j.ok && j.state === "paired") { location.replace("/?lang=" + lang); return; }
        if (j.ok && j.state === "wait_approval") {
          $("pair-tag").hidden = false; $("pair-tag").textContent = j.tag; $("pair-msg").textContent = say("wait_approval");
          return;
        }
        var why = String(j.why);
        if (why === "code_busy") { return; }                  // a second tap: the first one's answer is on its way
        if (why.indexOf("name_") === 0) { $("pair-msg").textContent = say("name_refused"); return; }
        $("pair-msg").textContent = say(why === "used_code" ? "used_code" : why === "locked_out" ? "locked_out" : "wrong_code");
      });
  }
  function initUnpaired() {
    $("pair-start").addEventListener("click", startPairing);
    $("fp-check").addEventListener("change", function () {
      var on = $("fp-check").checked === true;
      $("step3").hidden = !on; $("code-form").hidden = !on;      // the code field only after the fingerprint step (DS01)
    });
    $("code-form").addEventListener("submit", sendCode);
  }

  // ---------------------------------------------------------------- the paired phone
  var question = null;
  function refresh() {
    return get("/api/session").then(function (r) {
      if (r.status !== 200) { location.replace("/?lang=" + lang); return; }
      var s = r.body;
      token = s.token; change = s.change;
      $("mind-down").hidden = s.mind === "up";
      $("unlock-btn").hidden = s.unlock.mine; $("lock-btn").hidden = !s.unlock.mine;
      $("unlock-state").textContent = s.unlock.mine ? say("minutes_left", { n: Math.ceil(s.unlock.left_s / 60) }) +
        (s.unlock.fresh_left_s > 0 ? " " + say("fresh_left", { n: Math.ceil(s.unlock.fresh_left_s / 60) }) : "") : say("locked");
      $("presence-msg").hidden = !s.presence;
      showQuestion(s.unlock.mine && s.question);
      showNotices(); showPhones(s.unlock.mine); showActivity();
    });
  }
  function showQuestion(on) {
    if (!on) { $("question-card").hidden = true; question = null; return; }
    get("/api/question").then(function (r) {
      var q = r.status === 200 ? r.body : null;
      if (!q) { $("question-card").hidden = true; question = null; return; }
      question = q.question;
      $("question-card").hidden = false;
      $("q-text").textContent = q.phone_text;
      $("q-left").textContent = q.left_s > 0 ? say("seconds_left", { n: q.left_s }) : say("expired");
    });
  }
  function answer(allow) {
    if (!question) { return; }
    post("/api/question/answer", { question: question, allow: allow }).then(function (j) {
      if (!j.ok) { $("q-left").textContent = say("expired"); }
      refresh();
    });
  }
  var lastNotice = "";
  function showNotices() {
    get("/api/notices").then(function (r) {
      var ul = $("notices"); ul.textContent = "";
      (r.body || []).forEach(function (n) {
        var a = n.args || {};
        if (n.kind === "phone_paired") { a = { name: a.name, time: a.paired_at, by: a.by === "crown" ? say("by_crown") : a.by }; }
        li(ul, n.ts + "  " + say("n_" + n.kind, a));
        if (n.ts > lastNotice) { lastNotice = n.ts; }
      });
    });
  }
  function showPhones(unlocked) {
    get("/api/phones").then(function (r) {
      var ul = $("phones"); ul.textContent = "";
      (r.body || []).forEach(function (p) {
        var e = li(ul, p.name + (p.this ? " (" + say("this_phone") + ")" : "") + " · " + say("paired_at") + " " +
          p.paired_at + " " + say("paired_by") + " " + (p.paired_by === "crown" ? say("by_crown") : p.paired_by) +
          " · " + say("last_used") + " " + p.last_used + (p.lapsed ? " · " + say("lapsed") : ""));
        var rn = document.createElement("button"); rn.type = "button"; rn.textContent = say("rename");
        rn.addEventListener("click", function () {
          var name = prompt(say("phone_name"), p.name);
          if (name) { post("/api/phones/rename", { phone: p.id, name: name }).then(refresh); }
        });
        var rm = document.createElement("button"); rm.type = "button"; rm.textContent = say("remove");
        rm.addEventListener("click", function () {
          post("/api/phones/remove", { phone: p.id }).then(function (j) {
            if (j.why === "last_phone") { alert(say("last_phone")); } refresh();
          });
        });
        e.appendChild(rn); e.appendChild(rm);
      });
    });
    var box = $("approvals"); box.textContent = "";
    if (!unlocked) { return; }
    get("/api/phones/waiting").then(function (r) {
      (r.body || []).forEach(function (w) {
        var d = document.createElement("div");
        var p = document.createElement("p");
        p.textContent = say("approval_card", { name: w.name, address: w.address, time: w.entered_at }) +
          (w.two_devices ? " " + say("two_devices") : "");
        var q = document.createElement("label"); q.textContent = say("tag_question") + " ";
        var input = document.createElement("input"); input.maxLength = 4; input.dir = "ltr"; q.appendChild(input);
        var ok = document.createElement("button"); ok.type = "button"; ok.textContent = say("approve");
        ok.addEventListener("click", function () {
          post("/api/phones/approve", { attempt: w.attempt, allow: true, tag: input.value.trim().toUpperCase() }).then(refresh);
        });
        var no = document.createElement("button"); no.type = "button"; no.textContent = say("refuse");
        no.addEventListener("click", function () { post("/api/phones/approve", { attempt: w.attempt, allow: false }).then(refresh); });
        d.appendChild(p); d.appendChild(q); d.appendChild(ok); d.appendChild(no); box.appendChild(d);
      });
    });
  }
  // review S1A-R101: every place of the activity answer has its own list and its own "older" button. The kept lines
  // (wrong codes, lockouts, two devices on one code, phones, unlocks) are all shown as they come; of the others 50 at
  // a time. No line of one list ever takes the place of a line of another.
  var SHOW = 50;
  var RUN = 200;                                    // PAGE_LINES of the server: a shorter run has nothing older
  var lists = {};
  function newestFirst(x, y) { return x.ts < y.ts ? 1 : (x.ts > y.ts ? -1 : 0); }
  function drawActivity(place) {
    var a = lists[place];
    var run = place === "kept" ? a.run : a.run.slice(0, a.shown);
    var ids = {};
    run.forEach(function (x) { if (x.id) { ids[x.id] = true; } });
    var ul = $("act-" + place); ul.textContent = "";
    run.concat(a.pinned.filter(function (x) { return !ids[x.id]; })).sort(newestFirst).forEach(function (x) {
      var what = x.kind === "audit_summary" ? x.of_kind + " x" + x.count : x.kind;
      li(ul, x.ts + "  " + what + (x.check ? " (" + x.check + ")" : "") + (x.peer ? "  " + x.peer : ""));
    });
    $("older-" + place).hidden = a.end && run.length === a.run.length;
  }
  function showActivity() {
    get("/api/activity").then(function (r) {
      if (r.status !== 200 || !r.body) { return; }
      ["kept", "brain", "attempts", "general"].forEach(function (place) {
        var rows = r.body.filter(function (x) { return x.place === place; });
        var run = rows.filter(function (x) { return !x.pinned; });
        lists[place] = { run: run, pinned: rows.filter(function (x) { return x.pinned; }), shown: SHOW,
          end: place === "brain" || run.length < RUN };
        drawActivity(place);
      });
    });
  }
  function older(place) {
    var a = lists[place];
    if (!a) { return; }
    a.shown += SHOW;
    if (a.end || (place !== "kept" && a.shown <= a.run.length)) { drawActivity(place); return; }
    get("/api/activity?place=" + place + "&before=" + encodeURIComponent(a.run[a.run.length - 1].id)).then(function (r) {
      if (r.status !== 200 || !r.body || lists[place] !== a) { return; }
      a.run = a.run.concat(r.body);
      a.end = r.body.length < RUN;
      drawActivity(place);
    });
  }
  function longPoll() {
    get("/api/wait?since=" + change).then(function (r) {
      if (r.status === 200 && r.body) { change = r.body.change; if (r.body.changed.length) { return refresh().then(longPoll); } }
      setTimeout(longPoll, r.status === 200 ? 0 : 5000);
    }, function () { setTimeout(longPoll, 5000); });
  }
  function initPaired() {
    $("unlock-btn").addEventListener("click", function () { post("/api/unlock", {}).then(refresh); });
    $("lock-btn").addEventListener("click", function () { post("/api/lock", {}).then(refresh); });
    $("q-allow").addEventListener("click", function () { answer(true); });
    $("q-deny").addEventListener("click", function () { answer(false); });
    $("pair-new").addEventListener("click", function () { post("/api/phones/pair-new", {}).then(refresh); });
    $("sign-out-all").addEventListener("click", function () {
      post("/api/phones/sign-out-all", { confirm: true }).then(function (j) { $("presence-msg").hidden = !j.hold_crown; });
    });
    $("notices-seen").addEventListener("click", function () {
      if (lastNotice) { post("/api/notices/seen", { upto: lastNotice }).then(refresh); }
    });
    ["kept", "brain", "attempts", "general"].forEach(function (place) {
      $("older-" + place).addEventListener("click", function () { older(place); });
    });
    refresh().then(longPoll);
  }

  fetch("/i18n/" + lang + ".json", { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (t) {
    T = t;
    if (document.body.dataset.paired === "1") { initPaired(); } else { initUnpaired(); }
  });
})();
