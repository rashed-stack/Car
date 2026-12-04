# SEC: permissions, privacy and security for revision C (brain side)

Lane sec, 2026-12-04. Proposals Q13, Q14, Q15, Q17, Q18, Q20 and Q25 to Q31 from
`review/mind/SPEC_CHANGES_PROPOSED.md`, decided against the revision C candidate.

| Q | Decision | In one line |
|---|---|---|
| Q25 | Accept with changes | Two classes, set per device in the owner's table: comfort (lights, scenes, climate, media, blinds) for guests if the owner says yes; security (locks, alarms, garage, gates, cameras and more) owner only. An unclassed device counts as security. |
| Q26 | Accept (a), founder decision on spoken yes | Only during the owner unlock. Answer by a 1 s crown hold or the paired phone. Opening a lock or disarming needs the phone. A spoken yes counts only for undoable actions on the robot. The question says what, to whom, through which account, and what it costs. |
| Q17 | Accept with changes | The owner edits the table on the paired local page only. It is stored where the agent cannot write it. Defaults: read allow, write/send/delete confirm, pay never (locked). Unknown tools are asked. Guests get no outside tools. |
| Q27 | Accept with changes | Pair a phone once: hold the crown 3 s, type the 6-digit code shown on the eye. HTTPS with a per-device certificate. Cookie sessions of 90 days. A fresh unlock is needed for permission and secret changes. SSH is off by default and key-only. |
| Q28 | Accept with changes, no new hardware | Encrypted data partition, its key wrapped by the computer's own one-time-programmable key. Product: CM5 with built-in eMMC and locked signed boot. A Console key with its own spend limit. A lost-robot list. A wipe that erases the key. |
| Q29 | Prototype: radio code removed and checked; production: radio-less part | No prototype BOM change. The production eye-driver line stays at USD 28 with an RP2350-class part. |
| Q30 | Charge only | Data lines not connected. Service is done over the network. The internal pads need the shell opened. |
| Q13 | Accept with changes, founder decision on the figures | Journal 90 days, forgotten notes restorable 7 days, audit 30 days, undelivered messages 7 days. The audit keeps no outside-tool text. The owner may change these within limits. |
| Q20 | Accept with changes | A new spec sentence and a box text that say what is sent where. The set-up page shows the full list. |
| Q18 | Accept with changes, founder decision on standing permission | Every owner-mode session is announced and violet, with no console exemption. The camera is allowed by a crown hold at the robot, for one session only. Each photo chimes and flashes the eyes. Owner mode ships only after bodyd. |
| Q15 | Drop the developer switch from product mode (founder decision) | Shell and file tools exist only in owner mode, under the owner's own login, with no API key in the environment. |
| Q14 | Accept with changes | "Slow" is fixed at half the level cap: 75 mm/s, 25 mm/s in reverse, 25 deg/s on the spot, 15 deg/s in an arc. It is never re-sent during a move. The spine's cap stays the limit. |
| Q31 | Option (b) with two guest calls (founder decision) | A guest may leave a message for a named person and may say "forget me". Nothing else: no recall, and no notes about others. |

## Reconcile lane changes (2026-12-04)

The verifier (`SEC-verdicts.md`) marked Q27 wrong and Q25, Q26, Q17, Q28, Q13, Q20, Q31, Q29, Q30, X1, X2, X5
change-needed. All are answered in the fixed `sec.patch.json` (43 operations; the lane's original is in
`evidence-reconcile/lanes-before/`), and item by item in `MIND.md` section 3:
- **Q27 (was wrong):** the first phone pairs at the robot; every later phone needs approval on a paired phone during an
  owner unlock, and every paired phone is told. With no phone left, the only way at the robot is a factory reset, which
  erases keys and memory. The certificate fingerprint is shown on the eye only (not on the card, which is printed before
  first boot); the certificate is made again after a reset. Browser behaviour is marked untried.
- **Q25:** a scene is comfort only if every device in it is comfort; calls by name or area resolve to exactly one
  comfort row or count as security; the offline sentence is fixed; tests named.
- **Q26:** a confirm hold inside the confirm ring does not wake or interrupt; the "never possible" clause is gone from
  `phone_only`; the persona lines are listed exactly.
- **Q17:** whole-field-name matching with a listed set, money-looking values (IBAN, currency) caught at every call, the
  bank test denied through "server marked as a bank", three ordinary tools that must stay unlocked; the `mcp` launcher
  (systemd template unit plus a polkit rule) and setupd's polkit rights named, not built.
- **Q28:** `brain.memory[0]` now points at the encrypted `/var/lib/risha/memory/`; enrolling an owner key first erases
  the data key slots.
- **Q13:** the undo period never goes under 7 days.
- **Q20:** box text and the visiond note fixed.
- **Q31:** `brain.offline` gives offline recall and notes to the unlocked owner only; guest messages stay out of the
  prompt and are read out word for word; "forget me" never applies to the owner's name.
- **Q29:** a bench gate for the production eye driver, the memory arithmetic, a fallback and "unverified" on USD 28.
- **Q30:** one text with the control lane: the spine's BOOTSEL is reached only with the shell opened.
- **Q14 (sound):** merge note for the other team: candidate `CHANGES.md` line 205 "pace halves them" should read "slow
  is 0.075 m/s, fixed"; the brain plan lists the two `test_body.py` tests (the one that expects 125 mm/s, and the slow
  pace test).
- **Factory items (X5):** OTP provisioning, the key ceremony and the eye-driver proof are factory or bench steps with a
  cost to be quoted.
The sentences below that were wrong are corrected in place.

## Base, files and how to check

- Base: the revision C candidate `design/rev-c/spec.json` as it stood when this lane started. It is copied to the private folder as `base.spec.json`, sha256 `3369e292f3bd02ebb4fcb75a377e745d8fb6d0562f3d909301f8238f9d98a989`.
- Patch: `sec.patch.json`, 41 operations (22 set, 19 add, 0 delete). `evidence-sec/build_patch.py` builds it and reads every "old" value from the base.
  - `python3 design/rev-c/tools/apply_patch.py --check base.spec.json sec.patch.json` gives `CHECK OK: 41 operations (22 set, 19 add, 0 delete) apply cleanly`.
- Budgets: I ran the candidate's `budgets.py` on the patched spec, in a private copy with the candidate's MASTER_SPEC.md.
  - Result: `RESULT: PASS (no failures; 4 warnings listed above)`. The report is the same, line for line, as on the base.
  - This patch adds no hardware, mass, cost or geometry (`evidence-sec/budgets_on_patched.txt`).
- Evidence folder: `design/rev-c/proposals-mind/evidence-sec/`. It holds the probes, their outputs and the patch builder.
  - All runs used a private copy (tar) of `robot/brain`, `robot/persona` and `robot/protocol` in the session scratchpad.
  - For Q25 I also ran a read-only copy of the leftover-fix lane's work-in-progress brain, which has a Q25 implementation.
- Real-model spend: USD 0.00. No model was called.
- Nothing has run on hardware or on a Raspberry Pi. Every statement about the Pi 5 or the CM5 below is marked "from memory" where it is.

### Spec paths touched

- `brain.policy_defaults`:
  - set: `guests`, `confirmation_prompt`, `sensitive_tools`
  - add: `house_controls`, `confirmation`, `connector_table`, `guest_memory`
- `brain`:
  - set: `mode_notes[3]`, `mode_notes[4]`, `mode_notes[5]`, `memory[2]`, `no_brick[1]`, `unix_users`, `processes[process=setupd].unix_user`, `processes[process=setupd].job`
  - add: `local_page`, `secrets_at_rest`, `retention`, `privacy_notice`, `owner_mode_body`, `developer_tools`
- `body_tools[name=see].limits` and `body_tools[name=go].args.pace`
- `realtime_controller.other_controllers[0]`
- `electronics`:
  - set: `processor_count`, `radio`, `connectors[3].type`
  - add: `eye_board_radio`, `service_access`
- `controls_and_ports[5].note`. The item name "USB-C port (charge and service)" is kept, because `cad/risha_cad/body.py` looks the port up by it.
- `bom_production_estimate.lines[5].line` (text only; USD 28 kept)
- `audience.secondary`, `demonstrations[3].needs`, `demonstrations[4].script`
- `open_decisions[+]`: seven founder questions appended (23 -> 30). They are listed in `sec_founder.md`.

No path in this patch is touched by the mechanical, motion-safety, text or merge patches. No path is touched by the other mind lanes' patches either (ctrl, poses).
- The ctrl lane sets `safety_limits.firmware_update` (Q10). This lane does not touch it.
- If two lanes append to `open_decisions`, they need no index; the merge numbers them.

---

## Q25. House controls: comfort for guests, security for the owner only

**Decision: accept with changes.**

**Spec (all in `brain.policy_defaults`):**

`guests` (set). The new text:
- conversation, timers, web search;
- the comfort house controls, when the owner has allowed guests;
- every body tool except changing the named places;
- never security devices, never the owner's accounts;
- never memory, except a message and "forget me".

`house_controls` (new) holds the rules below.

- **Comfort:**
  - lights, scenes, climate (heating, cooling, fans), media players;
  - covers whose device class is blind, shade, curtain or awning.
- **Security:** anything that opens the home or switches off protection:
  - locks, alarm panels, garage doors, gates;
  - doors and windows (covers of those classes);
  - cameras and their power, sirens, safes, keypads and codes, intercoms, doorbells;
  - water and gas valves;
  - generic calls that can reach any of these: call_service, automations, scripts, notify.
  - Reading the state of a security device is owner only too. "Is the door locked?" tells a burglar something.
- **How a device is classed:**
  - By the owner's connector table, one row per device (Home Assistant entity). It is filled on the local page when the house server is added.
  - setupd proposes each row from the device's domain and device class. A device of any other domain, such as a switch or a smart plug, is proposed as security.
  - The owner may move any row to security.
  - The owner may move a row of another domain to comfort (for example a plug that feeds a lamp).
  - The owner can never move a device of the security domains or classes to comfort.
  - A tool's name never makes a device comfort. Security words in the tool name or its arguments (unlock, disarm, garage, door, gate, camera, alarm ...) stay an extra refusal in front of the table.
- **Unclassed:** a device with no row, or a call that names no single device (a generic service call, a "turn on" with no entity), counts as security.
- **Guest switch:** one owner setting, "Guests may use lights, heating, music and blinds". The set-up page asks it, and it is **off until the owner answers** (founder decision 2 in `sec_founder.md`).
- **The unlocked owner:**
  - comfort runs without a question;
  - locking, arming and closing need a crown hold or the paired phone;
  - unlocking, disarming, opening, and viewing or switching off a camera need the paired phone (Q26).
- **Offline:** the offline grammar follows the same classes.
- **What the robot says to a guest:**
  - Security device: "That's a security device. Locks, alarms, the garage and cameras are only for the owner, from their phone. I can do the lights, heating, music or blinds."
  - Unclassed device: "I don't know what kind of device that is yet, so I treat it like a lock: only the owner can use it. They can sort it out on my set-up page."
  - Guests not allowed: "Guests can't use the house controls here. The owner can turn that on in my set-up page."
  - The robot never says whether the device exists or what state it is in. It uses the owner's name in place of "the owner" when it knows it.

The patch also sets `audience.secondary` and the guest sentence in `brain.mode_notes[3]` to match.

**Why:**
- A guest is anyone in the room: a child, a visitor, a voice from a television. Revision B gave all of them "house controls", which the brain read as every house tool.
- Classing by device, not by tool name, matters for two reasons:
  - Home Assistant's own tools are often generic ("turn on", "open") and say nothing about the device.
  - A server's tool names can change.
- Unclassed counts as security, so a new or odd device fails safe.

**Evidence:**

`python3 evidence-sec/house_probe.py robot/brain`: 17 house calls, guest and unlocked owner.
- Official brain (revision B code): the guest is allowed **17 of 17**, including `unlock_front_door`, `alarm_disarm`, `lock_unlock` on `lock.front`, `camera_snapshot`, and `cover_open` on the garage (rule guest_ability).
- Leftover-fix brain (the other team's work in progress, copied read-only): the guest is allowed the 4 comfort calls (light, climate, media, scene). The guest is refused 13 of 13 others (rule house_owner_only). These include the blinds, which my rule calls comfort. For the owner it asks on every non-comfort call (house_confirm).
- Both brains ask the owner even for a light (confirm_unknown), because no owner table exists yet.

`python3 evidence-sec/q25_rule.py patched.spec.json` is a **reference model of the proposed rule, not the brain** (it reads the spec only to check two keys exist; it shows the rule is self-consistent, not that any brain does it), run on 16 calls:
- With the guest switch **off**, the guest gets 0 of 16.
- With the switch **on**, the guest gets 5 of 16: kitchen light, climate, TV volume, the living-room blinds, and a plug the owner classed as a lamp.
- The guest is refused the garage, the gate, the lock (lock and unlock), the alarm, the camera, a plug left unclassed, an unknown switch, generic `call_service`, and `HassTurnOn` with no entity.
- The owner tried to class `lock.front` and `cover.front_gate` as comfort. Both stayed security.
- The owner classed the porch light as security. It stayed security.
- For the owner: unlocking the lock, the gate, the garage, the alarm and the camera map to "phone"; locking the lock maps to "crown or phone".

**What each package must change:**
- **brain**:
  - `policy.py` classes house calls from the owner table's rows per entity. The leftover-fix `house_class` stays as the extra word refusal.
  - Remove "blind", "blinds", "shutter" and "window"-as-blind from the security words, or keep them only when the entity's device class is not blind, shade, curtain or awning.
  - The guest switch, off until answered.
  - Security reads are owner only.
  - The three refusal lines.
  - The offline intents follow the classes.
- **persona**: the home-control skill and the guest-welcome text use the three refusal lines and do not promise locks to guests.
- **setupd** (not built): proposes classes from the domain and device class, enforces "never loosen security", and asks the guest-switch question.
- **integration**: `cross_check guest_house_controls` also checks blinds are allowed with the switch on and refused with it off.

**Test that proves it:** the brain test runs these 16 calls against a fixture owner table and expects exactly the guest and owner columns of `evidence-sec/q25_rule.txt`. It is run with the guest switch off and on, plus a mutant that lets a security row be loosened, which must be caught.

---

## Q26. Who may answer a confirmation, and what the question says

**Decision: accept option (a).** Whether a spoken yes may stay for sends is a founder decision. The safe default is that it does not.

**Spec (`brain.policy_defaults`):**

`confirmation_prompt` (set). The question says, in one or two sentences:
- what will happen, and through which account;
- to whom: the first recipient and how many more;
- the first words or the item;
- the cost, when there is one (the deep model's cost class);
- whether it can be undone;
- how to answer: "Hold my crown to send it, or say no".

The paired phone shows the same question with the full text.

`confirmation` (new):
- **Who may answer:** only while the owner is unlocked.
  - During the unlock the owner vouches for the room, so any person at the robot can give the crown hold. The spec now says so plainly, because there is no voice identification.
  - The paired phone is the owner's own answer.
  - A guest is never asked; without the unlock these calls are refused.
- **What counts as yes:**
  - A crown hold of at least 1.0 s, started after the question has finished, while the eyes show the confirm ring. A stroke or a tap (petting) does not count.
  - Or "Allow" on the paired phone.
  - The answer window is 20 s; no answer means no.
  - A yes allows that one call, with that exact input, for 30 s (`confirmation_valid_s`, unchanged).
- **A spoken yes:** counts only for actions that stay on the robot and can be undone (forgetting a note, which stays restorable). For anything that leaves the robot, costs money or touches a security device, it is not an answer.
- **No:** any no, stop or negation from anyone cancels at once, and wins over a yes.
- **Phone only:** unlocking, disarming or opening a security device; viewing or switching off a house camera.
- **Crown or phone:**
  - sends, shares, posts and invites;
  - deletes in the owner's accounts;
  - unknown outside tools;
  - locking or arming;
  - installing a skill;
  - the deep model;
  - approvals forwarded by the knock.

`brain.mode_notes[5]` is rewritten to match. It covers Q15 and Q17 too.

Demonstration 5 (the knock) now reads "holds Risha's crown for a second" in place of "says yes".

**Why:**
- The spec forbids voice identification, so "only the owner's yes counts" cannot be kept by voice. A spoken yes can also come from a television or from the next room.
- A crown hold proves a person is at the robot. A paired phone proves it is the owner.
- I kept the existing figures the brain already uses: 20 s answer window, 30 s grant, "no wins".

**Evidence:** `python3 evidence-sec/lane_probe.py` in the private brain copy, with the owner unlocked. Output in `evidence-sec/lane_probe.txt`.
- A send to `someone@example.com` is asked as: `Before I send email to someone@example.com, saying "Here are the photos from the party last ...": this sends, deletes or shares something; the owner has to say yes. Allow? Say yes or no.`
- An unknown voice then says "yeah sure": **allow (confirmed)**. "ok" gives the same.
- The question names the recipient and the first words, as the review fix promised. It does not name the account, the number of recipients, the cost or whether it can be undone.
- The existing B09 tests pass in this copy: `pytest -k "...b09..."` is part of 64 passed (`evidence-sec/pytest_lane.txt`).

**What each package must change:**
- **brain**:
  - `RishaApp._confirm` takes the answer from a new crown-hold event (eyes firmware: touch held 1.0 s while the confirm ring shows) or from the phone page.
  - The spoken-yes path is kept only for the memory server's forget.
  - The question builder adds the account, the recipient count, the cost class and undo.
  - Security opening actions need the phone.
- **eyes firmware**: report a crown hold of 1.0 s or more as its own event, separate from a touch.
- **persona** (line list corrected by the reconcile lane after the verifier; there is no "read-message" skill):
  - `CHARACTER.md` lines 191 ("Allow? Say yes or no.") and 338 ("without the unlocked owner's spoken yes");
  - `skills/home-control/SKILL.md` lines 19 and 21 (locks "need ... a spoken yes");
  - `skills/agent-concierge/SKILL.md` lines 21 and 30 ("a guest's yes does not count", "Only an unlocked owner's yes is passed back");
  - each becomes: "hold my crown or use your phone; a spoken yes does not send anything" (locks and alarms: "only from the owner's phone").
- **integration**: `cross_check confirm_question` checks for the account, the recipient count and "Hold my crown".

**Test that proves it:**
- An app test: an owner-unlocked send, then hear "yes" gives **deny** (not an answer), and the question is repeated once.
- A crown event of 0.5 s gives no answer. A crown event of 1.2 s gives allow.
- A phone allow gives allow.
- `unlock_front_door` with a crown hold gives deny (phone only).
- Mutants: "spoken yes accepted for send", and "crown tap accepted". Both must be caught.

---

## Q17. The per-connector table

**Decision: accept with changes.** "Unknown means ask" is accepted for the owner. Guests get no outside tool, except web search and allowed comfort controls.

**Spec:** `brain.policy_defaults.sensitive_tools` is set, and `brain.policy_defaults.connector_table` is new.

- **Stored:** `/var/lib/risha/policy/connectors.json`, on the encrypted data partition.
  - Owned by a new user, `setup`, which runs setupd.
  - Readable, not writable, by `risha` (mindd and the MCP servers it starts).
  - Every change keeps the previous version, and the page lists each change with its time.
- **Edited by:** only the owner, on the local page, from a paired phone, while unlocked. Never by voice, by the model or by a tool call.
- **Defaults when a server is added:**

| Kind of tool | Default |
|---|---|
| read (list, get, search) | allow for the unlocked owner, never for a guest |
| write the owner's own items | confirm |
| send, share, post, invite | confirm |
| delete, cancel, revoke | confirm |
| pay | never, locked |
| unknown, or a tool added to a server later | confirm |

- **How rows are proposed:**
  - setupd reads the server's tool list: names, descriptions, input fields and the MCP read-only and destructive hints.
  - The hints may only make a row stricter.
  - The owner confirms the table before the server is switched on.
- **How "never pays" is enforced** (`money_lock`):
  - When a server is added, a tool is locked to never if any of these holds:
    - its name or description has a payment word in any supported language;
    - its input has a money field (amount, price, total, currency, payment method, card, IBAN, account number);
    - the owner marks the server as a shop, bank or payment service (then every tool of that server).
  - The page offers no other choice for a locked row.
  - At every call, mindd refuses again any call whose name has a payment word or whose input has a money field, whatever the table says.
- **Owner-added local servers** run as their own user `mcp`. They cannot reach the key file, the state folder or the memory book.

`brain.unix_users` becomes four users, and setupd's `unix_user` becomes `setup`.

**Why:**
- If the table sat where the agent's own user can write it, an injected MCP server or a future tool could widen its own permissions.
- Today a tool with a harmless name but money fields is only asked, not refused (evidence below). The money rule must look at the input fields too, not only at names.

**Evidence:** `evidence-sec/lane_probe.txt`, owner unlocked, current brain.
- `mcp__shop__finalize {"amount": 129.0, "currency": "USD"}` -> **ask** (confirm_unknown).
- `mcp__shop__submit {"payment_method": "card_on_file", "total": "49.90"}` -> **ask**.
- `mcp__bank__move {"value": 500}` -> **ask**.
- `placeOrder` and `createPaymentIntent` -> deny (never_moves_money).
- `sendEmail` -> ask (confirm_sensitive).
- An unknown read `mcp__notes__search` -> ask.
- A guest gets `WebSearch` allowed, and `notes__search` and `gmail__list_messages` refused.
- The current table lives in the brain's state folder (`app_defaults.json` `state_dir`), which the `risha` user can write.

**What each package must change:**
- **brain**:
  - `policy.py` adds the input-field money rule (amount, price, total, currency, payment_method, card, iban, account_number) as a deny before the table.
  - It reads the table from `/var/lib/risha/policy/` (read-only).
  - The defaults become read allow, write/send/delete confirm.
  - Unknown remains confirm for the owner and deny for a guest (already so).
- **setupd** (not built): the add-server flow, the locked rows and the change history.
- **docs (RUN_ON_ROBOT)**: the `setup` and `mcp` users, and directory owners.
- **persona**: nothing.

**Test that proves it:**
- The three money-field calls above give deny (never_moves_money) for the unlocked owner, even with a table row "allow".
- A table file written by the `risha` user is refused at load (wrong owner) and falls back to "everything asked".
- A mutant that drops the input-field rule must be caught.

---

## Q27. The local page needs authentication

**Decision: accept with changes.** The scheme is simple enough for a non-technical owner. The new section is `brain.local_page`, and the setupd job text points at it.

- **Pairing:**
  - The first phone: starts only at the robot, while no phone is paired (first boot or after a factory reset): hold the crown 3 s while the eyes show the set-up ring.
  - Every later phone: approved on an already paired phone during an owner unlock ("pair a new phone"), which shows the set-up ring for 120 s; every paired phone is told (reconcile lane).
  - The left eye then shows a 6-digit code. It is never spoken.
  - The phone's page asks for the code.
  - The code is single-use and valid 120 s. 5 wrong codes end pairing for 15 minutes.
  - At most 4 paired phones, each named and removable.
- **Transport:**
  - HTTPS only, with a per-device certificate made on first boot and again after a factory reset.
  - The certificate's fingerprint is shown on the eye during pairing. (Reconcile lane: not printed on the card, which is printed at the factory before first boot.)
  - The browser warns at pairing. The guide says what to compare. How browsers behave later has not been tried; some may warn again.
  - HTTP only redirects.
  - The page listens only on the home network and the set-up access point, and refuses public source addresses.
- **Sessions:**
  - A random 256-bit credential in a Secure, HttpOnly, SameSite=Strict cookie.
  - It lapses after 90 days unused, and at once on unpairing, on a factory reset, or with "sign out every phone".
- **Unlock:**
  - Owner unlock (30 min, unchanged) is a button on a paired phone.
  - Changing permissions or secrets needs an unlock from that phone in the last 5 minutes. This covers: the API key, MCP servers and the table, skills, the mode switch, SSH, unpairing, reading or editing the memory book, and factory reset.
- **Every state-changing request needs:**
  - the session cookie;
  - a per-session anti-forgery token;
  - the robot's own Origin and Host;
  - a JSON body.
- **Unpaired visitor:** sees only the name, battery, mode and "pair this phone".
- **Lost phone:** unpair it from another paired phone. With none left, the only way at the robot is a factory reset, which erases keys, memory and every pairing (reconcile lane; the earlier "keeps memory and keys" let a guest take over).
- **SSH:** off until turned on from a paired phone; key only, no password.

**Why:**
- A network attacker cannot start pairing, because pairing needs a hand on the robot.
- (Reconcile lane: the sentence "a person in the room can already do more" was false and is deleted. After the first
  phone, a new phone needs approval on a paired phone during an owner unlock, and clearing all pairings at the robot is
  a full factory reset that erases keys and memory, so a visitor alone with the robot cannot make themselves the owner.)
- The code is shown on the eye, not spoken, so a microphone in the room or a call on speaker does not leak it.

**Evidence:**
- `evidence-sec/q27_pairing.txt` (a calculation I ran):
  - one pairing window allows 5 guesses of 1,000,000 codes, so the chance of a guess is **0.0005%**;
  - even if pairing were held open all day (it cannot be), the limit is 480 guesses a day, **0.048%**;
  - a 4-digit code would give 0.05% per window.
- The existing demo page fix (B13/S9: token, Origin and Host checks, JSON only) passes in the private copy (`test_viewer_refuses_cross_site_and_tokenless_requests`, run as part of the brain fixes).
- setupd itself does not exist, so nothing of this scheme has run.

**What each package must change:**
- **setupd** (new code, not built): everything above.
- **eyes firmware**: a set-up ring, the code display, the fingerprint display.
- **brain**: owner unlock only through setupd's signed local call, never from a guest-reachable path.
- **docs and guide**: the pairing steps and the browser-warning step.

**Test that proves it:** a setupd test suite (to be written with setupd) checks that:
- an unpaired request to unlock, read memory or add a server gets 403;
- a cross-origin POST gets 403;
- the sixth wrong code within 120 s gets locked for 15 min;
- a paired phone's cookie after 90 days unused gets 403;
- the key change without a 5-minute-fresh unlock gets 403;
- SSH password login is refused.

---

## Q28. Secrets on a removable card

**Decision: accept with changes. No hardware added.** The new section is `brain.secrets_at_rest`, and `brain.no_brick[1]` is updated.

**What is realistically available:**
- **Raspberry Pi 5 / CM5 device key (from memory, unverified: confirm in week 1):**
  - The board has a one-time-programmable (OTP) area that can hold a 256-bit customer key.
  - It has signed boot, which can be locked so that only signed software runs.
  - With both: a data partition encrypted with LUKS2, whose key is wrapped by the OTP key, is unreadable on another computer.
- **TPM add-on board: considered and not taken.**
  - The Pi's boot chain does not measure itself into a TPM.
  - So a thief with the robot boots their own system and asks the TPM for the key.
  - Against a thief who takes only the card, the OTP key already protects.
  - Nothing to add to the budgets: no part, no mass, no cost.
- **Keep long-lived secrets off the robot:**
  - At set-up the owner is told to make a Console key for the robot alone, in its own workspace, with a monthly spend limit set in the Console. That limit is enforced by the server and still holds when the robot is stolen.
  - Our optional plan gives the robot tokens of at most 24 h from our gateway, not a key, and the owner can revoke them.
  - Tokens for outside services should be the narrowest the service offers.
- **Product:** Compute Module 5 with eMMC is already the production line ("Compute Module 5, 4 GB, eMMC, Wi-Fi"), so production has no removable card. Signed boot is locked at the factory.
- **Prototype:** Pi 5 with a microSD card. The data partition is encrypted with the OTP-held key. Signed boot is **not** locked (a development board).
- **Lost-robot list,** in the guide and on the page:
  1. revoke the API key in the Console;
  2. sign the robot out of the owner's Claude account;
  3. revoke the Home Assistant token and any other service tokens;
  4. change the Wi-Fi password;
  5. unpair phones.
- **Factory reset:** from a paired phone, or crown plus stop button for 10 s at power-on, confirmed on the eye. It erases the encrypted partition's key slots, so the contents become unreadable at once.

**What a thief can still do, honestly:**
- **With the whole product robot:**
  - Switch it on and talk to it as a guest. This spends the owner's key up to the monthly cap until the owner revokes it.
  - Use comfort house controls, if the owner allowed guests and the robot is still on that Wi-Fi.
  - Not without lab tools: read memory, keys or the login. With lab tools (memory probing, fault injection) they may; we do not claim otherwise.
- **With the prototype:** everything, by booting their own card on the same Pi.
- **With the card alone:** nothing readable.

**Evidence:**
- `evidence-sec/q28_inventory.txt` (a grep of `brain/docs/RUN_ON_ROBOT.md`): the key file `/etc/risha/anthropic.key` (mode 0400), `/home/risha/memory` and `/home/risha/state` (0700). That is permissions only, no encryption, as review S11 found.
- I could not test LUKS or the OTP on this machine: no Pi, and no device-mapper in the container.

**What each package must change:**
- **brain**: no code change. `RUN_ON_ROBOT.md` moves `/etc/risha`, the memory and the state folder onto the encrypted partition (`/var/lib/risha`), and adds the lost-robot list.
- **updated / image build** (not built): partition layout, OTP provisioning, key-slot erase.
- **setupd**: the Console-key advice and the reset.

**Test that proves it:** the week-1 Pi check:
- `vcgencmd` / OTP read shows a programmed customer key (and on the product, signed boot locked);
- the card read on another computer shows a LUKS header and no readable files;
- after factory reset, `cryptsetup luksDump` shows no key slots.

---

## Q29. Radios on the eye boards

**Decision:**
- **Prototype:** keep the two Waveshare ESP32-S3 boards. The firmware is built without the Wi-Fi and Bluetooth libraries, and the build fails if radio symbols appear (as the spine's `check_image` does). There is an assembly check: with the eyes running, a 2.4 GHz scan shows no new device, and the firmware build hash is read back and compared.
- **Production:** an eye driver **without a radio** (RP2350 class with QSPI memory for the frame, or another radio-less part the eye designer proves at 60 fps), with signed firmware and its USB update closed.

**Spec:**
- Set: `realtime_controller.other_controllers[0]`, `electronics.processor_count`, `electronics.radio`.
- New: `electronics.eye_board_radio`.
- Production BOM line 5 text: "driver without a radio (RP2350 class)".

**BOM consequence:**
- Prototype: none (2 x USD 30 kept).
- Production: the line stays USD 28. An RP2350 is cheaper than an ESP32-S3 module (unverified, from memory).
- No mass change.

**Why:**
- Radios that are "off in firmware" come back on for whoever controls the Pi, which can reflash the boards over USB.
- Firmware-off radios also leave the product with three radios for compliance.
- A part without a radio settles both.
- For founder-held prototypes, which are not sold, the build check and the assembly scan are enough.

**Evidence:**
- `grep` of the base spec found: `realtime_controller.other_controllers[0]` "(radios off)", `electronics.radio` "One ... No Bluetooth", and the MASTER_SPEC compliance line "one pre-certified radio ... no Bluetooth".
- No eye firmware exists in the repository (`find robot -ipath "*eye*"` returns nothing), so I could not run the radio-symbol check. It is specified, not shown.

**What each package must change:**
- **eyes firmware** (not in the repository): the link check and the read-back of the build hash.
- **design** (head board, production): radio-less driver.
- **docs**: the compliance line.

**Test:**
- The eye firmware build fails when `esp_wifi_init` or `esp_bt_controller_init` is linked (a planted call must fail the build).
- The assembly scan record for every prototype.

---

## Q30. The stern USB-C port

**Decision: charge only.**

**Spec:**
- `electronics.connectors[3].type` becomes "USB-C receptacle, power delivery sink only: charge only, the USB data lines are not connected".
- `controls_and_ports[5].note` adds "Charge only". The item name is kept for the CAD.
- New `electronics.service_access`:
  - no data port outside;
  - service over the network (paired page; key-only SSH when the owner turns it on);
  - the compute module's USB boot pads and the spine's BOOTSEL and SWD pads are reachable only with the shell opened;
  - recovery by the second system partition, or in service.

**BOM:** no change. The prototype charge module is a power-delivery sink, and its data pins stay unconnected.

**Why:**
- A port anyone can reach (a guest, a child, a thief, a malicious charger or stick) must not reach the spine's bootloader or a login.
- "Device mode, gated by service mode" would need a data path, a hub port and a gate.
- Charge-only needs none of that and costs the owner nothing they use.

**Evidence:**
- `grep "charge and service"` finds the name only in the spec, in MASTER_SPEC and in `cad/risha_cad/body.py` lines 172 and 211 (a position lookup). This is why the name is kept.
- No data path is drawn anywhere.

**What each package must change:**
- **design / drawings**: the wiring note.
- **firmware**: nothing.
- **brain**: nothing.

**Test:** a production check. With a laptop plugged into the stern port, `lsusb` on the laptop lists no new device, and the robot charges.

---

## Q13. How long the robot keeps what it hears, sees and does

**Decision: accept with changes.** The figures are the founder's decision (founder decision 3). The stricter default is in force.

**Spec (new `brain.retention`):**

| What | Revision C | Implemented by the review fixers |
|---|---|---|
| Journal | 90 days | 365 days |
| Forgotten notes kept restorable | 7 days | 30 days |
| Audit log | 30 days | 90 days |
| Undelivered guest messages (new, Q31) | 7 days | none |

- **Audit content:** time, tool, decision, rule, and the arguments of body tools. For outside tools and memory, it keeps only field names and lengths: no message text, and recipients only as a count.
- **Never kept:** audio, video, photos (product mode), transcripts outside the memory book and journal, voiceprints, face templates.
- **The owner may change the periods:**
  - shorten them, down to 0 (journal), 7 days (undo: reconcile lane, so that a forget and a guest's "forget me" stay undoable; the owner can still delete one forgotten note at once from the phone) or 7 days (audit);
  - lengthen them up to 365 days (journal), 30 days (undo) or 90 days (audit);
  - "Erase everything" empties memory, journal, undo copies, messages and the audit log at once.
- **Tidy-up:** daily, at the nightly tidy, and at every start.

**Why:**
- A household robot hears visitors. A year of journal is more than "what did we do last week" needs.
- A "forget" that stays restorable for a month is not really a forget.
- 30 days of audit is enough to look into a problem.
- The audit log today keeps the first 300 characters of an email's text. That is the very content a forget or a privacy promise is about.

**Evidence:** `evidence-sec/lane_probe.txt`.
- The current `AuditLog` writes, for `mcp__mail__send_email`, `"input": {"to": "someone@example.com", "body": "Here are the photos from the party last night, enjoy Here are ...` (up to 300 characters).
- For `mcp__memory__remember` it writes only `"note": "<19 chars>"`.
- `app_defaults.json` is `{'journal_retention_days': 365, 'forget_undo_days': 30, 'audit_retention_days': 90}`.
- The tidy tests `test_b19_*` pass in the private copy (part of 64 passed).
- The `heard` event holds the transcript only in the app's in-memory list. Nothing in the brain writes it to disk (grep of `log.*text` in `risha_brain` found no utterance logging).

**What each package must change:**
- **brain**:
  - `app_defaults.json` 90 / 7 / 30 and a new `message_retention_days` 7.
  - `AuditLog` redacts every outside tool's input and result the way it redacts memory today. Body tools stay readable.
  - Cap `RishaApp.events` (a bounded deque), so a long-running app does not hold a day of transcripts in memory.
- **persona**: `PRIVACY.md` table, rows Journal / Forgotten notes / Audit log.
- **setupd**: the owner's retention settings and "Erase everything".

**Test:**
- With an audit file, after a `send_email` with a 60-character body, the file contains neither the body nor the address.
- `tidy()` with a 91-day-old journal day removes it.
- An 8-day-old undo copy is removed.
- A 31-day-old audit line is removed.

---

## Q20. The truthful privacy sentence

**Decision: accept with changes.**

**Spec `brain.memory[2]`, new text:**

> People are known by what they say ('it's Omar'), not by biometrics. No voiceprints, no face templates.
> The robot keeps no audio or video recordings: audio is discarded once it is turned into text, and the
> camera frames visiond uses on the robot (person boxes, pad and place markers) are discarded at once. What
> the robot hears, as text, a memory excerpt, and any photo it takes when asked to look are sent to Claude at
> Anthropic so it can answer, and audio goes to the speech provider when cloud speech is on; those services
> keep them under their own retention terms, which the robot cannot shorten. In product mode photos leave
> the robot's own session history after each turn; in owner mode they stay in the owner's Claude Code
> history. What the robot keeps, and for how long, is in brain.retention.

**Box text (new `brain.privacy_notice.box_text`):**

> Risha keeps no audio or video recordings, and photos you ask for are not kept in everyday mode. To understand
> you, what it hears is sent as text, with a few of its notes and any photo it takes when asked to look, to Claude by
> Anthropic, and to a speech service if you turn on cloud voice. It keeps short written notes in a memory book you
> can read, change and erase. Fold the crest to cut the camera and microphones off in hardware.

(Box text corrected by the reconcile lane after the verifier: owner-mode photos stay in the owner's history, and notes
are sent with each request.)

Also new:
- `privacy_notice.setup_page`: the full flow list (from `persona/PRIVACY.md`) is shown before the API key is entered, and the owner taps "I have read this".
- `privacy_notice.photos_rule`: in product mode a photo is taken only when a person asks Risha to look, or when a skill the owner turned on needs one and says so aloud.
- `body_tools[name=see].limits` now says what happens to photos in each mode.

**Why:**
- Revision B's "Audio is deleted after transcription; camera frames are dropped from history" is true only of the robot's own copy.
- The proposal's sentence (Q20) is right. I added three things to it:
  - the on-robot camera frames (person boxes, pad markers), which visiond uses all the time and which are not "photos";
  - the memory book, because "keeps no recordings" alone would hide the notes;
  - the photo rule. The cost table counts "30 glances a day", so "photos only when asked" must be a rule, not an assumption.

**Evidence:**
- I compared the new sentence row by row with `persona/PRIVACY.md`:
  - audio on-device and cloud;
  - every turn to Anthropic;
  - the memory excerpt;
  - the nightly tidy (covered by "memory excerpt ... sent", and stated in full on the set-up page);
  - photos by mode;
  - remote sessions (`mode_notes[4]`);
  - journal, undo and audit (`brain.retention`).
- None of the phrases banned by `persona/tests/test_review_fixes.py::test_s21_no_text_overclaims_what_stays_on_the_robot` appears in the new texts ("Nothing survives in a cloud copy", "audio is deleted once transcribed", "not kept.", "Photos are dropped from history after the turn", "it's deleted once it's turned into text", "Audio is deleted after it is turned into text"). Checked by `evidence-sec/q20_banned.txt` (a script over the patched spec): 0 banned phrases in `brain.memory[2]`, the box text, the `see` limits and `mode_notes[4]`.

**What each package must change:**
- **persona**:
  - `PRIVACY.md` retention rows (Q13).
  - `system_prompt.md` keeps "photos only when asked". It matches the new rule.
  - Add the box text to the product facts used by the judge in `evals/run.py`.
- **brain**: the `see` text (already by mode).
- **docs**: the box and the guide.

**Test:** extend `test_s21` so that the spec's `brain.memory[2]` and `privacy_notice.box_text` contain none of the banned phrases, and so that `PRIVACY.md`'s retention rows equal `brain.retention`.

---

## Q18. Owner mode: bodyd, the announcement and the camera

**Decision: accept with changes.**

**Spec:**
- `brain.mode_notes[4]` (set):
  - Every owner-mode session is a remote session, wherever the owner types from. **No exemption** for a console at the robot.
  - Violet for the whole session. The light tool cannot change it or switch it off.
  - The camera stays off until a person at the robot **holds the crown after the announcement**. That allows it for that session only. It cannot be allowed from away or in advance.
  - Each photo is marked by a shutter chime and a white flash of both eyes.
  - The crest always wins.
- New `brain.owner_mode_body`:
  - The owner-mode body server reaches the body only through bodyd's local socket, never the serial port.
  - bodyd runs the disclosure before any tool except stop and status.
  - Owner mode on a robot ships only after bodyd exists.
  - The end-to-end test is named below.
- `body_tools[name=see].limits` and `demonstrations[3].needs` are updated. The film's person at the robot holds the crown after the announcement.

**Why:**
- The current `--local-console` flag lets a session skip the announcement and use the camera. Whoever starts the session sets that flag, so anyone holding the owner's account can set it from anywhere. That is exactly the S1 risk.
- A crown hold proves a person is at the robot. It cannot be faked from away.
- The chime and flash tell the people in the room each time a photo is taken. This matters because the white camera LED only shows that the camera is powered.
- A standing permission ("watch the empty house") is the founder's to decide (founder decision 6). The default is no.

**Evidence:**
- `grep -rn "enable_remote_camera\|local_console" risha_brain`: `enable_remote_camera` has **no caller** in production code, so today there is no way at all to allow the camera in a remote session. `local_console` is a server option (`mcp_stdio.py` lines 53, 58, 88, 151).
- In the private copy:
  - `test_owner_mode_discloses_and_never_opens_the_serial_port` passes: announced, violet, light-off refused, serial path refused.
  - `test_owner_at_the_robot_console_is_not_a_remote_session` passes too. It shows no announcement and `see` allowed with `--local-console`. That is the exemption this decision removes.
  - Both are among the 64 passed in `evidence-sec/pytest_lane.txt`.

**What each package must change:**
- **brain**:
  - Remove `--local-console`; delete that test or turn it into one that expects the announcement.
  - Call `policy.enable_remote_camera` only from a crown-hold event that arrives after the announcement, in that session.
  - The shutter chime and eye flash on each remote `see`.
  - Camera use ends with the session.
- **bodyd** (not built): the socket and the disclosure gate.
- **persona**:
  - `owner_mode.md` and `CHARACTER.md` ("Is someone watching through you?") add the chime.
  - Demonstration 4 wording.
- **docs**: `OWNER_MODE.md`.

**Test:** the end-to-end test in `brain.owner_mode_body.test`, as the spec now states it:
- announcement, violet;
- `see` refused before the crown hold and allowed after it;
- light change refused;
- camera refused after the session ends;
- plus: a crown hold *before* the announcement does not allow the camera.

---

## Q15. The developer switch and the API key

**Decision: drop the developer switch from product mode** (option 3). This is founder decision 4; the stricter option is in force.

**Spec:**
- New `brain.developer_tools`: product mode has none, and owner mode is where developers work.
- `brain.mode_notes[5]` states it.

**Why:**
- The product API key is in the environment of the process that runs the agent.
- The review fixers' per-command question and secret-word refusal narrow the risk. They do not close it: an approved command can still print the environment by another route.
- A separate user or a gateway token would close it, but it is new engineering for a feature owner mode already provides. Owner mode is the owner's own Claude Code, under their own login, with no API key in its environment.

**What it costs:** an owner who has only an API key and no Claude plan gets no shell on the robot through Risha. They can still use SSH (Q27) with their own tools.

**Evidence:** `evidence-sec/lane_probe.txt`, owner unlocked, current brain.
- Switch off: `Bash ls`, `cat /etc/risha/anthropic.key`, a `python3 -c 'import os;print(os.environ)'`, and `Read /home/risha/.bashrc` all give deny (developer_switch).
- Switch on:
  - `cat /etc/risha/anthropic.key` -> deny (secret);
  - `xargs ... /proc/self/environ` -> deny (secret);
  - but `python3 -c 'import os;print(os.environ)'` -> **ask** (developer_confirm): one yes prints the key;
  - and `Read /home/risha/.bashrc` -> **allow** with no question.

**What each package must change:**
- **brain**:
  - Remove `developer_switch` from `Policy` and `RishaApp`, or make it refuse to start in product mode.
  - `developer_only` tools are always deny in product mode.
  - Keep the secret-marker rule as defence in depth.
- **docs**: the developer section points at owner mode.

**Test:** `Policy(developer_switch=True)` cannot be built in product mode (or every developer tool gives deny), and the S12 mutant is caught.

---

## Q14. Does "slow" follow the speed cap during a move?

**Decision: accept with changes.** "Slow" is fixed for the whole move at **half the level forward cap**:
- 75 mm/s forward;
- 25 mm/s back along the path;
- 25 deg/s turning on the spot;
- 15 deg/s in an arc.

It is never raised by floor confirmation and never re-sent during a move. The spine's cap stays the limit, and the spine lowers "normal" by itself.

**Spec:** `body_tools[name=go].args.pace`.

**Why:**
- Revision C has three forward caps (180 confirmed, 150 level, 120 slope mode). Under today's rule, "slow" started at 90 mm/s and then sat above half of a cap that fell.
- Fixing slow at half the lowest cap that normally applies (the level cap) keeps it at or under 62% of every cap, with no mid-move re-send. A re-send is a new WHEEL_MOVE, which would interact with leases and the retrace record.
- Where speed matters for an edge, the spine's own caps already decide.

**Evidence:** `python3 evidence-sec/q14_pace.py base.spec.json` (`evidence-sec/q14_pace.txt`).
- Caps: level 150, floor-confirmed 180, slope 120, reverse 50 mm/s; yaw 50 on the spot, 30 slope, 30 arc.
- Today's rule:
  - start confirmed (slow 90), then confirmation lost: **+15 mm/s** over half the new cap;
  - start confirmed, then slope mode: **+30 mm/s** (75% of the slope cap);
  - start level (slow 75), then slope: +15.
- Chosen rule: 75 mm/s is 50% of the level cap, 42% of the confirmed cap and 62% of the slope cap. 1 m takes 13.3 s at slow, against 6.7 s at normal on the level.

**What each package must change:**
- **brain**: `Body._speed_for` for slow returns `wheel_speed_fwd_mm_s // 2` (forward) or `wheel_speed_rev_mm_s // 2` (reverse), whatever the floor state. `_yaw_for` returns half the on-the-spot yaw, and half the arc yaw in arcs. Drop Q14 from `open_proposals.py`.
- **persona**: nothing.

**Test:** with `floor_confirmed` true and the rev-C limits, `go(500, pace="slow")` sends `speed_mm_s` 75 (not 90) and `yaw_rate_dps` 25.

---

## Q31. Which memory calls a guest may make

**Decision: option (b), with two guest calls.** Whether guests may keep their own notes is the founder's call (founder decision 5).

**Spec (new `brain.policy_defaults.guest_memory`):**
- **Leave a message** for a named person.
  - It is kept in the memory book's messages section and given to whoever later says that name. Names are not checked, and the robot tells the sender so.
  - It is deleted when delivered, and kept at most 7 days (`brain.retention`).
- **"Forget me".** Notes under the name the guest gives are moved to the undo copies, which stay restorable for 7 days. They leave the prompt at once, and the owner sees a notice.
- A guest cannot recall any note, cannot write notes about anyone, and cannot forget anything else.
- The unlocked owner keeps remember, recall and forget.

**Why:**
- Guest recall would let anyone who says "I'm Omar" read the household's notes about Omar.
- "Forget me" is a person's privacy request. Abuse of it can only remove notes, and they stay restorable for 7 days with a notice to the owner.
- Messages are the house-messenger skill's purpose, so they get their own place and a short life.

**Evidence:** `evidence-sec/lane_probe.txt`: a guest gets `remember`, `recall` and `forget` all **deny** (owner_unlock_needed). The persona README was already corrected to say guests have no memory calls (FIXES-integration, S20).

**What each package must change:**
- **brain**: two memory tools, `leave_message` and `forget_me`, allowed for guests in the connector table. Everything else in the memory server stays owner only. The MemoryBook gets a messages section with delivery and a 7-day tidy.
- **persona**:
  - `memory/README.md` lists the two guest calls.
  - The house-messenger skill uses `leave_message` and says "names are not checked".
- **integration**: `cross_check guest_memory` expects exactly these two.

**Test:**
- A guest gets `leave_message` allow, `forget_me` allow, `recall` deny, `remember` deny.
- `forget_me("Omar")` moves Omar's notes to `.forgotten/` and writes an owner notice.
- A message older than 7 days is tidied.

---

## Differences from what the review fixers implemented

| Figure | Implemented (brain) | Revision C (this lane) | Proof |
|---|---|---|---|
| Journal retention | 365 days | 90 days | Q13 |
| Forget undo | 30 days | 7 days | Q13 |
| Audit retention | 90 days | 30 days | Q13 |
| Audit content, outside tools | first 300 characters of the input | field names and lengths only | Q13 probe |
| Confirmation answer window | 20 s | 20 s (adopted) | B09 tests |
| Grant | 30 s | 30 s (spec, unchanged) | |
| Spoken yes | counts for every confirmation | counts only for undoable actions on the robot | Q26 probe |
| Unknown outside tool | ask (owner), deny (guest) | adopted | Q17 probe |
| Money rule | name words and phrases | plus input money fields | Q17 probe |
| Developer switch | per-command ask, secret refusal | removed from product mode | Q15 probe |
| Owner mode | remote unless `--local-console` | always remote, crown hold for the camera | Q18 tests |
| Slow pace | half the cap in force at the start | half the level cap, fixed | Q14 calculation |
| Guest house controls (leftover-fix copy, not landed) | comfort words and domains; blinds and all covers are security | blinds/shades/curtains/awnings are comfort; classed per entity by the owner table | Q25 probes |

## What I did not do

- I did not edit any package. Nothing in `robot/brain`, `persona`, `firmware`, `protocol`, `integration` or `docs` was changed.
- I did not write setupd, bodyd, the eye firmware or the image build. Q27, Q28 and Q29 are specifications only, and no code of them has run.
- No hardware or Pi was used. The Pi 5 / CM5 OTP key and signed boot are from memory and must be confirmed in week 1.
- I did not test LUKS here.
- I did not run the eye-board radio-symbol check: there is no eye firmware in the repository.
- No real model was called (USD 0.00). The model's own refusals of door unlocks (review S4) were not re-run.
- I did not write MASTER_SPEC.md. The sentences to add are in `sec_master_spec_edits.md`.
- I did not change `budgets.py`. The patch has no figures it checks, and its report is unchanged.
