# MASTER_SPEC.md edits for lane sec (permissions, privacy, security)

(Reconcile lane, 2026-12-04: corrected after the verifier for Q20, Q25, Q26, Q27, Q13, Q17, Q31; Q28 memory path and the offline sentence added.)

These are against the revision C candidate `design/rev-c/MASTER_SPEC.md`. Line numbers are from that file as it stood when this lane ran.

Each edit names its section, the old text (where something is replaced) and the new text. The spec values are in `sec.patch.json`.

Most rows in MASTER_SPEC are generated from spec.json by `tools/merge_master.py`. So the merge lane may get most of these by regenerating, and this list is the check of the result.

## 2. Who it is for (line 85)

Replace:
> **Around them.** The other people in that household, who get guest abilities (conversation, timers, house controls) and visible privacy controls.

with:
> **Around them.** The other people in that household, who get guest abilities (conversation, timers, and lights, heating, music and blinds when the owner allows it; never locks, alarms or cameras) and visible privacy controls.

(Q25)

## 3.6 Switches, ports, grips and vents (line 193)

Row "USB-C port (charge and service)". Keep the name, because the CAD reads it. Change the note to:
> Stern, under the tail. Charge only: no data path (electronics.service_access). The item name is kept because the CAD reads it

(Q30)

## 7.1 Processors (line 556)

Eyes row. Replace "Two Waveshare ESP32-S3 AMOLED boards, radios off" with:
> Two Waveshare ESP32-S3 AMOLED boards whose firmware contains no radio code (build check, assembly scan)

Replace the production column "One controller driving two bare panels" with:
> One controller without a radio (RP2350 class) driving two bare panels

In the paragraph after the table (line 559), replace:
> ESP32-S3 on the two eye boards with radios off.

with:
> ESP32-S3 on the two prototype eye boards with no radio code; the production eye driver has no radio.

In the same paragraph, replace:
> Radio: one: the computer's own Wi-Fi, used exactly as its grant describes (modular approval status from memory, unverified). No Bluetooth.

with:
> Radio: one: the computer's own Wi-Fi, used exactly as its grant describes (modular approval status from memory, unverified). No Bluetooth is used. Prototype only: the two ESP32-S3 eye boards contain radios that our firmware never starts; the production eye driver has none.

(Q29)

## 7.4 Connectors and the neck trunk (line 598)

Replace "USB-C receptacle, power delivery sink and USB 2.0 service" with:
> USB-C receptacle, power delivery sink only: charge only, the USB data lines are not connected

Add after the connector table:
> **Service access.** There is no data port outside. Servicing is done over the network, through the paired local page and, when the owner turns it on, key-only SSH. The compute module's USB boot pads and the spine's BOOTSEL button and SWD pads are reachable only with the shell opened (factory and repair). A failed update falls back to the other system partition.

(Q30)

## 10.1 Processes on the robot (lines 877, 881)

setupd row:
- Linux user `risha` becomes `setup`.
- The job starts "Local page at risha.local, reachable only from a paired phone (brain.local_page): ...". The rest is unchanged.

(Q27, Q17)

Replace the paragraph "Three Linux users. ..." with:
> Four Linux users. `body` owns the spine's serial port and nothing else can open it. `risha` runs our services (voiced, visiond, mindd). `setup` runs setupd and alone may write the owner's policy files (connector table, approved skills, house classes) and the key file, which risha may read; owner-added local MCP servers run as `mcp` without access to either. `owner` runs the owner's Claude Code; its credential file (~/.claude/.credentials.json, mode 0600) is never read, copied or sent anywhere by anything we wrote (our services run as other users without access to it, and the root-owned updater does not open that home directory), and it reaches the body only through bodyd's socket.

(Q27, Q17)

## 10.2 The body tool interface (lines 894, 899)

`go` row, args column. Replace:
> pace: slow / normal (slow = half the cap in force and half the yaw rate; normal = the cap in force)

with:
> pace: slow / normal (slow = half the level forward cap, 0.075 m/s, fixed for the whole move and never raised by floor confirmation; 0.025 m/s back along the path; half the turn rates, 25 deg/s on the spot and 15 deg/s in an arc; normal = the cap in force, which the spine lowers by itself during the move)

(Q14)

`see` row, limits column. Replace the whole cell with:
> Returns 'shutter closed' unless the crest is up. In a remote session, and every owner-mode session is one, the camera stays off until a person at the robot holds the crown after the announcement; that allows the camera for that session only, and each photo is marked by a shutter chime and a white flash of both eyes. In product mode frames are dropped from the session history after the turn; in owner mode they stay in the owner's Claude Code history

(Q18, Q20)

## 10.4 Memory (line 953)

Replace:
> - People are known by what they say ('it's Omar'), not by biometrics. No voiceprints, no face templates. Audio is deleted after transcription; camera frames are dropped from history after each turn.

with:
> - People are known by what they say ('it's Omar'), not by biometrics. No voiceprints, no face templates. The robot keeps no audio or video recordings: audio is discarded once it is turned into text, and the camera frames visiond uses on the robot (person boxes, pad and place markers) are discarded at once (a visiond requirement; visiond is not yet built or tested). What the robot hears, as text, a memory excerpt, and any photo it takes when asked to look are sent to Claude at Anthropic so it can answer, and audio goes to the speech provider when cloud speech is on; those services keep them under their own retention terms, which the robot cannot shorten. In product mode photos leave the robot's own session history after each turn; in owner mode they stay in the owner's Claude Code history. What the robot keeps, and for how long, is in brain.retention.

Replace (line 951, reconcile lane, Q28):
> - Plain Markdown on the robot under /home/risha/memory/: people.md, places.md, preferences.md, a dated journal/, and the persona in CLAUDE.md.

with:
> - Plain Markdown on the robot under /var/lib/risha/memory/ on the encrypted data partition (see 10.11): people.md, places.md, preferences.md, a dated journal/, and the persona in CLAUDE.md.

Add at the end of 10.4:
> - **Retention.** Journal 90 days; a forgotten note stays restorable 7 days; audit log 30 days; an undelivered guest message 7 days. The audit log keeps, for outside tools and memory, only field names and lengths, never message text or recipients beyond their count. Never kept: audio, video, photos (product mode), transcripts outside the memory book and journal, voiceprints, face templates. On the local page the owner may shorten the journal to 0 days, the undo to 7 days at the shortest (a forget and a guest's "forget me" must stay undoable) and the audit to 7 days, or lengthen it up to 365 / 30 / 90 days, and "Erase everything" empties memory, journal, undo copies, messages and the audit log at once.
> - **Guests and memory.** A guest may leave a message for a named person (given to whoever later says that name, and the sender is told names are not checked; deleted when delivered). Messages are kept outside the memory excerpt in the prompt, read out word for word and marked as a guest's words, and never take part in a turn that can use the owner's tools. A guest may say "forget me" (notes under that name move to the undo copies and the owner gets a notice with a one-tap restore); it never applies to the owner's own name. A guest cannot read notes, write notes about anyone, or forget anything else, online or offline.

(Q13, Q20, Q31)

## 10.6 Owner mode and product mode (lines 985 to 987)

Owner unlock bullet. Replace:
> Otherwise anyone in the room has guest abilities: conversation, timers, house controls. No biometrics.

with:
> Otherwise anyone in the room has guest abilities (brain.policy_defaults.guests): conversation, timers, web search, and lights, heating, music and blinds when the owner allows it; never locks, alarms, garage doors, gates or cameras. No biometrics.

(Q25)

Remote sessions bullet. Replace the whole bullet with:
> - Remote sessions are disclosed: violet iris rings and violet speculum for the whole session, a spoken announcement naming the owner at the start, no silent mode, and the light tool cannot change or switch off the violet. Every owner-mode session is a remote session, wherever the owner types from (no exemption for a console at the robot). The camera stays off in a remote session until a person at the robot holds the crown after the announcement; that allows it for that session only, it cannot be allowed from away or in advance, and each photo is marked by a shutter chime and a white flash of both eyes. The crest always wins.

Add after it:
> - Owner mode reaches the body only through bodyd's local socket (never the serial port), and bodyd runs the disclosure before any tool except stop and status. Owner mode on a robot ships only after bodyd exists.

(Q18)

Product-mode permissions bullet. Replace the whole bullet with:
> - Product-mode permissions: body tools, memory, the owner's MCP servers as classed in the owner's connector table, and web search. No shell and no file tools: product mode has no developer switch (developers use owner mode, under their own login, with no API key in its environment). Permission mode is default; canUseTool is answered by the physical confirmation (crown hold) or the paired phone, and a spoken yes counts only for undoable actions on the robot itself; dontAsk is not used because it denies instead of asking (brief 04). Risha never moves money: tools that can pay are locked to 'never' when the connector is added and refused again at every call; it prepares the draft or the cart and hands it to the owner's paired phone.

(Q26, Q15, Q17)

## 10.7 Offline, and not bricked if we disappear (line 995)

Replace "Keys and memory are on the robot." with:
> Keys and memory are on the robot, on its encrypted data partition (see 10.11).

(Q28)

## New section 10.11 Permissions, privacy and security (after 10.10)

> ### 10.11 Permissions, privacy and security
>
> **House controls.**
> - Two classes, set per device in the owner's connector table.
> - **Comfort:** lights, climate, media players, blinds, shades, curtains and awnings, and scenes whose every device is comfort (a scene that sets a lock, alarm, garage, gate or camera is security). Guests may use comfort devices if the owner says yes to "Guests may use lights, heating, music and blinds"; this is off until answered at set-up.
> - A call that names a device by name or area is matched to the owner's table: exactly one comfort device makes it comfort; anything else counts as security.
> - **Security:** locks, alarm panels, garage doors, gates, doors and windows, cameras and their power, sirens, safes, keypads, intercoms, water and gas valves, and generic service calls. Security is owner only, and reading its state is owner only too.
> - setupd proposes each device's class from its domain and device class. The owner may make any device stricter. The owner may move a plug or switch to comfort, but never a security device.
> - A device or call that cannot be classed counts as security.
> - Refusing a guest, Risha says: "That's a security device. Locks, alarms, the garage and cameras are only for the owner, from their phone. I can do the lights, heating, music or blinds."
>
> **Confirmations.**
> - Only while the owner is unlocked. During the unlock anyone at the robot can confirm; the owner vouches for the room, and there is no voice identification.
> - The question says what will happen and through which account, to whom (first recipient and how many more), the first words or the item, what it costs, and whether it can be undone.
> - What counts as yes:
>   - a crown hold of at least 1 s, after the question, while the eyes show the confirm ring (inside the confirm ring such a hold does not wake Risha or interrupt it);
>   - or "Allow" on the paired phone;
>   - within 20 s; the yes holds for that exact call for 30 s.
> - Unlocking, disarming or opening a security device, and viewing or switching off a house camera, need the phone.
> - A spoken yes counts only for undoable actions on the robot (forgetting a note).
> - Any "no" from anyone cancels.
>
> **Connector table.**
> - Kept in /var/lib/risha/policy/connectors.json, written only by setupd (user `setup`) and readable by mindd.
> - Edited only by the owner, on a paired phone, while unlocked.
> - Defaults when a server is added:
>   - read: allow;
>   - writing the owner's own items: confirm;
>   - send and share: confirm;
>   - delete: confirm;
>   - pay: never, locked;
>   - unknown or new tools: confirm.
> - A tool is locked to never when its name or description has a payment word, its input has a money field (whole field names: amount, price, total, currency, payment method, card number, IBAN, account number; card_id or total_results stay ordinary), or the owner marks the server as a shop, bank or payment service (setupd asks for every server). mindd refuses such calls again at every call, and also any value that looks like money (an IBAN, or a number with a currency code or sign).
> - Guests use no outside tool except web search and allowed comfort devices.
> - Local MCP servers the owner adds run as their own user without access to the key or memory.
>
> **The local page.**
> - The first phone is paired at the robot: hold the crown 3 s, then type the 6-digit code the left eye shows (single use, 120 s, 5 tries then 15 minutes locked; at most 4 phones). Every later phone must be approved on a paired phone during an owner unlock, and every paired phone is told.
> - With no paired phone left, the only way at the robot is a factory reset, which erases keys, memory and every pairing.
> - HTTPS with a per-device certificate, made on first boot and again after a factory reset. Its fingerprint is shown on the eye during pairing; the browser warns at pairing (later browser behaviour not yet tried).
> - The session cookie lapses after 90 days unused.
> - Changing keys, servers, the table, skills, the mode, SSH, pairings, or reading the memory book needs an owner unlock from that phone in the last 5 minutes.
> - Every change carries an anti-forgery token, and Origin and Host are checked.
> - SSH is off until the owner turns it on from a paired phone, and key login only.
>
> **Secrets at rest.**
> - The API key, the owner's login, service tokens, the Wi-Fi password, pairings, memory, journal, audit and policy files live on one encrypted data partition.
> - Its key is wrapped by the computer's own one-time-programmable device key (from memory, unverified: confirmed in week 1).
> - Production: Compute Module 5 with eMMC and locked signed boot. Prototype: Pi 5 with a card, signed boot not locked.
> - No extra hardware: a TPM board was considered and not taken, because the Pi's boot does not measure into it.
> - The owner makes a Console key for the robot alone, with its own monthly spend limit set in the Console.
> - Lost robot: revoke the key, sign the robot out of the Claude account, revoke service tokens, change the Wi-Fi password, unpair phones.
> - Factory reset erases the partition's key slots. Enrolling an owner signing key (10.7) erases them first too.
> - OTP provisioning and the signing-key ceremony are factory steps, cost to be quoted.
> - What a thief can still do:
>   - with the whole product robot: talk to it as a guest, spending up to the monthly cap until the key is revoked, and use comfort devices if allowed; not read keys or memory without lab tools;
>   - with the prototype: everything;
>   - with a card alone: nothing.
>
> **Privacy on the box.** "Risha keeps no audio or video recordings, and photos you ask for are not kept in everyday mode. To understand you, what it hears is sent as text, with a few of its notes and any photo it takes when asked to look, to Claude by Anthropic, and to a speech service if you turn on cloud voice. It keeps short written notes in a memory book you can read, change and erase. Fold the crest to cut the camera and microphones off in hardware."
> - The set-up page shows every data flow and how long it is kept before the API key is entered.
> - In product mode a photo is taken only when a person asks Risha to look, or when a skill the owner turned on needs one and says so aloud.

(Q25, Q26, Q17, Q27, Q28, Q20)

## 10.7 Offline (line 992) (added by the reconcile lane, Q31)

Replace "dictated notes queued for Claude, recall of stored memory by keyword," with:
> dictated notes queued for Claude (from the unlocked owner only; a guest's "remember" is refused, or kept as a message for a named person), recall of stored memory by keyword (for the unlocked owner only),

## 11.1 Demonstrations (lines 1051, 1052)

Demonstration 4. Replace "(Owner mode; someone at the robot enabled the remote camera beforehand.)" with:
> (Owner mode; a person at the robot held its crown after the announcement to allow the camera for this session.)

(Q18)

Demonstration 5. Replace "The owner, unlocked from their phone, says yes;" with:
> The owner, unlocked from their phone, holds Risha's crown for a second;

(Q26)

## 13. Production estimate (line 1125, and line 1155)

Eyes line. Replace "Eyes: two bare 1.43 in AMOLED panels, driver, domes" with:
> Eyes: two bare 1.43 in AMOLED panels, driver without a radio (RP2350 class), domes

USD 28 is unchanged.

(Q29)

Compliance paragraph. Replace "one pre-certified radio with its antenna untouched; no Bluetooth;" with:
> one pre-certified radio with its antenna untouched, and no other radio in the product (the production eye driver has none); no Bluetooth;

In the same paragraph, replace "payments kept off the device;" with:
> payments kept off the device (paying tools locked to 'never' when a connector is added); a charge-only USB-C port; secrets on an encrypted partition keyed to the device; a paired, authenticated local page;

(Q29, Q30, Q28, Q27, Q17)

## 17. Open decisions for the founder

Append the seven items that `sec.patch.json` adds to `open_decisions`, numbered after the last one (24 to 30 if no other lane adds any first). Their text is in `sec_founder.md`.
