"""Builds sec.patch.json (lane sec: permissions, privacy, security) against base.spec.json.
Every "old" value is read from the base, so the patch matches it exactly.
usage: python3 build_patch.py base.spec.json out.patch.json"""
import json
import sys

base = json.load(open(sys.argv[1]))
ops = []


def get(path_keys):
    n = base
    for k in path_keys:
        if isinstance(k, tuple):                      # (field, value) selector
            n = next(x for x in n if str(x.get(k[0])) == str(k[1]))
        else:
            n = n[k]
    return n


def P(keys):
    out = ""
    for k in keys:
        if isinstance(k, tuple):
            out += f"[{k[0]}={k[1]}]"
        elif isinstance(k, int):
            out += f"[{k}]"
        else:
            out += ("." if out else "") + k
    return out


def set_(keys, new, src, why):
    ops.append({"op": "set", "path": P(keys), "old": get(keys), "new": new, "source": src, "why": why})


def add(keys, new, src, why):
    ops.append({"op": "add", "path": P(keys), "new": new, "source": src, "why": why})


B = ["brain"]
PD = B + ["policy_defaults"]

# ------------------------------------------------------------------ Q25 house controls
set_(PD + ["guests"],
     "conversation, timers, web search, the comfort house controls (lights, scenes, climate, media players, blinds and "
     "shades) when the owner has allowed guests to use them (brain.policy_defaults.house_controls), and every body tool "
     "except changing the named places; leaving the pad needs the owner. Never security devices, never the owner's "
     "accounts, never memory except leaving a message and 'forget me' (brain.policy_defaults.guest_memory)",
     "Q25", "Review S4/B07: 'house controls' gave every guest, child or television voice the front-door lock and the alarm.")
add(PD + ["house_controls"], {
    "classes": {
        "comfort": "Lights, scenes, climate (heating, cooling, fans), media players, and covers whose device class is "
                   "blind, shade, curtain or awning. A guest may use them when the owner allows guests; the unlocked "
                   "owner uses them without being asked",
        "security": "Anything that opens the home or switches off protection: locks, alarm panels, garage doors, gates, "
                    "doors and windows (covers of those classes), cameras and their power, sirens, safes, keypads and "
                    "codes, intercoms and doorbells, water and gas valves, and generic calls that can reach any of them "
                    "(Home Assistant call_service, automations, scripts, notify). Owner only, never a guest; reading "
                    "their state (is the door locked, is the alarm set) is owner only too"
    },
    "classed_by": "The owner's connector table (brain.policy_defaults.connector_table), one row per device (Home Assistant "
                  "entity), filled on the local page when the house server is added. setupd proposes the class from the "
                  "device's domain and device class (lock, alarm_control_panel, camera, siren, valve and cover with "
                  "class garage, gate, door or window are security; light, scene, climate, fan, media_player and cover "
                  "with class blind, shade, curtain or awning are comfort; any other domain, such as a switch or smart plug, "
                  "is proposed as security); the owner may move any row to security, and may move a row of another "
                  "domain (a plug that feeds a lamp) to comfort, but never a device of the security domains and classes "
                  "listed here. A tool's name alone never makes it comfort: security words in the "
                  "tool name or its arguments (unlock, disarm, garage, door, gate, camera, alarm and the like) stay an "
                  "extra refusal in front of the table",
    "unclassed": "A device or tool with no row, or a call that names no single device (a generic service call, a "
                 "'turn on' without an entity), takes the security class",
    "guest_switch": "One owner setting, 'Guests may use lights, heating, music and blinds'. The set-up page asks it; until "
                    "the owner answers, it is off",
    "owner_rule": "Unlocked owner: comfort runs without a question. Security: locking, arming and closing need the "
                  "physical confirmation (crown hold) or the paired phone; unlocking, disarming, opening, and viewing or "
                  "switching off a camera need the paired phone (brain.policy_defaults.confirmation)",
    "offline": "The offline intent grammar follows the same classes: offline, a guest gets comfort devices only, and "
               "security devices are refused (the paired phone cannot be reached through the robot offline)",
    "refusal_lines": {
        "security_to_guest": "That's a security device. Locks, alarms, the garage and cameras are only for the owner, "
                             "from their phone. I can do the lights, heating, music or blinds.",
        "unclassed_to_guest": "I don't know what kind of device that is yet, so I treat it like a lock: only the owner "
                              "can use it. They can sort it out on my set-up page.",
        "guests_not_allowed": "Guests can't use the house controls here. The owner can turn that on in my set-up page.",
        "rule": "The robot names no device state and does not say whether the device exists; it uses the owner's name "
                "from the memory book in place of 'the owner' when it has one"
    }
}, "Q25", "Q25 asks for two classes, how a tool is classed, what happens to an unclassed tool and what the robot says.")
set_(B + ["mode_notes", 3],
     get(B + ["mode_notes", 3]).replace(
         "Otherwise anyone in the room has guest abilities: conversation, timers, house controls. No biometrics.",
         "Otherwise anyone in the room has guest abilities (brain.policy_defaults.guests): conversation, timers, web "
         "search, and lights, heating, music and blinds when the owner allows it; never locks, alarms, garage doors, "
         "gates or cameras. No biometrics."),
     "Q25", "The unlock note repeated revision B's 'house controls' for guests.")
set_(["audience", "secondary"],
     "The other people in that household, who get guest abilities (conversation, timers, and lights, heating, music and "
     "blinds when the owner allows it; never locks, alarms or cameras) and visible privacy controls.",
     "Q25", "Keeps the audience line in step with the new guest rule.")

# ------------------------------------------------------------------ Q26 confirmation
set_(PD + ["confirmation_prompt"],
     "Says, in one or two sentences, what will happen and through which account, to whom (the first recipient and how "
     "many more), the first words or the item, what it costs when it costs anything (the deep model: its cost class), and "
     "whether it can be undone; then how to answer ('Hold my crown to send it, or say no'). The paired phone shows the "
     "same question with the full text",
     "Q26", "Review S5: the question did not say what or to whom; Q26 asks for what is sent, to whom and what it costs.")
add(PD + ["confirmation"], {
    "who_may_answer": "Only while the owner is unlocked. During the unlock the owner vouches for the room: any person at "
                      "the robot can give the physical confirmation, and the spec says so (no voice identification, no "
                      "biometrics). The paired phone (brain.local_page) is the owner's own answer. A guest is never "
                      "asked: without the unlock such calls are refused",
    "physical": "Crown hold: a touch held at least 1.0 s on the crown zone, started after the question has finished "
                "while the eyes show the confirm ring. A stroke or tap (petting) does not count",
    "answer_window_s": 20,
    "grant": "A yes allows that one call with that exact input for confirmation_valid_s (30 s); a new recipient or new "
             "text is a new question",
    "spoken_yes": "Counts only for actions that stay on the robot and can be undone: forgetting a note (kept "
                  "restorable, brain.retention). For anything that leaves the robot, costs money or touches a security "
                  "device a spoken yes is not an answer; the robot repeats how to answer once",
    "spoken_no": "Any 'no', 'stop' or negation from anyone cancels at once, and wins over a yes in the same answer",
    "phone_only": "Unlocking, disarming or opening a security device, viewing or switching off a house camera, and "
                  "turning on owner-mode camera use from away (never possible, brain.mode_notes) need the paired phone",
    "crown_or_phone": "Sends, shares, posts, invites, deletes in the owner's accounts, unknown outside tools, locking or "
                      "arming, installing a skill, the deep model, and approvals forwarded by the knock",
    "timeout": "No answer in answer_window_s is a no"
}, "Q26", "Q26 asks who may answer and what counts as yes; a spoken yes from any voice in the room approved a mail to anyone.")
set_(B + ["mode_notes", 5],
     "Product-mode permissions: body tools, memory, the owner's MCP servers as classed in the owner's connector table "
     "(brain.policy_defaults.connector_table), and web search. No shell and no file tools: product mode has no developer "
     "switch (brain.developer_tools). Permission mode is default; canUseTool is answered by the physical confirmation "
     "(crown hold) or the paired phone, as brain.policy_defaults.confirmation sets out, and a spoken yes counts only for "
     "undoable actions on the robot itself; dontAsk is not used because it denies instead of asking (brief 04). Risha "
     "never moves money: tools that can pay are locked to 'never' when the connector is added and refused again at every "
     "call; it prepares the draft or the cart and hands it to the owner's paired phone.",
     "Q26 Q15 Q17", "One sentence held all three rules; each is now stated and points at its section.")
set_(["demonstrations", 4, "script"],
     get(["demonstrations", 4, "script"]).replace(
         "The owner, unlocked from their phone, says yes;",
         "The owner, unlocked from their phone, holds Risha's crown for a second;"),
     "Q26", "A spoken yes no longer approves an outside action (brain.policy_defaults.confirmation).")

# ------------------------------------------------------------------ Q17 connector table
set_(PD + ["sensitive_tools"],
     "Send, delete, share and payment rules come from the owner's per-connector table (brain.policy_defaults."
     "connector_table) before any real account is attached; a tool with no row is asked for the owner and refused for a "
     "guest; word matching on tool names is only an extra refusal in front of the table, never a reason to allow",
     "Q17", "Review S3/S10/B06: word matching let placeOrder, wire_funds and sendEmail through.")
add(PD + ["connector_table"], {
    "stored": "/var/lib/risha/policy/connectors.json on the encrypted data partition (brain.secrets_at_rest), owned by "
              "the setup user and readable, not writable, by risha (mindd and the MCP servers it starts). Every change "
              "keeps the previous version and is listed on the local page with its time",
    "edited_by": "Only the owner, on the local page, from a paired phone, while unlocked (brain.local_page). Never by "
                 "voice, never by the model, never by a tool call",
    "rows": "One row per tool of each MCP server, and per device for the house server (brain.policy_defaults."
            "house_controls): allow, confirm or never",
    "defaults_when_added": {
        "read": "allow for the unlocked owner (list, get, search, read); never for a guest",
        "write_own": "confirm (create or change the owner's own items: a calendar entry, a note, a draft)",
        "send": "confirm (send, reply, forward, post, share, invite, change who can see something)",
        "delete": "confirm (delete, trash, cancel, unsubscribe, revoke)",
        "pay": "never, locked",
        "unknown": "confirm; a tool that appears later on a server already added has no row and is asked until the owner "
                   "classes it"
    },
    "how_proposed": "setupd reads the server's tool list (name, description, input fields, and the MCP annotations "
                    "read-only and destructive, which are hints and may only make a row stricter) and proposes each "
                    "row; the owner confirms the table before the server is switched on",
    "money_lock": "A tool is locked to never, and the page offers no other choice for it, when its name or description "
                  "has a payment word in any supported language (pay, buy, order, checkout, transfer, charge, invoice, "
                  "subscribe, top up, donate, bet and the like), when its input has a money field (amount, price, total, "
                  "currency, payment method, card, IBAN or account number), or when the owner marks the server as a "
                  "shop, bank or payment service (then every tool of it). At every call mindd refuses again any call "
                  "whose name has a payment word or whose input has a money field, whatever the table says",
    "guest": "A guest uses no outside tool except web search and the comfort house controls the owner allowed",
    "local_servers": "MCP servers the owner adds that run on the robot run as their own user (mcp), with no access to "
                     "the API key file, the state folder or the memory book; servers reached over the network are "
                     "preferred"
}, "Q17", "Q17 asks who edits the table, where it is stored, its defaults, and how 'never pays' is enforced.")

# ------------------------------------------------------------------ Q27 local page; users
setupd = get(B + ["processes", ("process", "setupd")])
set_(B + ["processes", ("process", "setupd"), "unix_user"], "setup", "Q27 Q17",
     "setupd writes the connector table, the approved-skills list and the key file; the user that runs the agent and "
     "its MCP servers must not be able to widen its own permissions.")
set_(B + ["processes", ("process", "setupd"), "job"],
     setupd["job"].replace("Local page at risha.local:", "Local page at risha.local, reachable only from a paired phone "
                           "(brain.local_page):"),
     "Q27", "Review S8: the page could unlock the owner and read the memory book with no login.")
set_(B + ["unix_users"],
     "Four Linux users. `body` owns the spine's serial port and nothing else can open it. `risha` runs our services "
     "(voiced, visiond, mindd). `setup` runs setupd and alone may write the owner's policy files (connector table, "
     "approved skills, house classes) and the key file, which risha may read; owner-added local MCP servers run as "
     "`mcp` without access to either. `owner` runs the owner's Claude Code; its credential file "
     "(~/.claude/.credentials.json, mode 0600) is never read, copied or sent anywhere by anything we wrote (our services "
     "run as other users without access to it, and the root-owned updater does not open that home directory), and it "
     "reaches the body only through bodyd's socket.",
     "Q27 Q17", "A separate user for the page keeps an injected agent from editing its own permissions.")
add(B + ["local_page"], {
    "pairing": "A phone is paired once. Pairing starts only at the robot: hold the crown 3 s while the eyes show the "
               "set-up ring, and the page on the phone asks for the 6-digit code the left eye then shows (never spoken). "
               "The code is single-use, valid 120 s; 5 wrong codes end pairing for 15 minutes. At most 4 paired phones, "
               "each named and removable on the page",
    "transport": "HTTPS only, with a per-device certificate made on first boot; its fingerprint is printed on the "
                 "password card and shown on the eye during pairing. The browser warns once per phone at pairing; the "
                 "guide says what to compare. HTTP answers only with a redirect. The page listens on the home network "
                 "and the set-up access point only, and refuses requests from public addresses",
    "sessions": "Pairing gives the phone a random 256-bit credential in a Secure, HttpOnly, SameSite=Strict cookie. It "
                "lapses after 90 days without use, and at once when unpaired, after a factory reset or when the owner "
                "taps 'sign out every phone'",
    "unlock": "Owner unlock (30 minutes, brain.mode_notes) is a button on a paired phone. Actions that change "
              "permissions or secrets need an unlock from that phone in the last 5 minutes: the API key, MCP servers "
              "and the connector table, skills, the mode switch, SSH, unpairing, the memory book (read or edit) and "
              "factory reset",
    "request_checks": "Every state-changing request needs the session cookie, a per-session anti-forgery token, an "
                      "Origin and Host that are the robot's own, and a JSON body; no cross-origin access",
    "unpaired_view": "An unpaired visitor sees only the robot's name, battery, mode and 'pair this phone'",
    "lost_phone": "Unpair it from another paired phone; with none left, hold the crown and the stop button together "
                  "for 10 s to remove every pairing (memory and keys stay)",
    "ssh": "Off until the owner turns it on from a paired phone; key login only (the page takes the owner's public "
           "key); no password login",
    "attempts_logged": "Pairing attempts and failures are written to the audit log and shown on the page"
}, "Q27", "Q27: a scheme a non-technical owner can use, with session rules.")

# ------------------------------------------------------------------ Q28 secrets at rest
add(B + ["secrets_at_rest"], {
    "what_is_secret": "The API key, the owner's Claude login (owner mode), MCP server tokens (for example a Home "
                      "Assistant long-lived token), the Wi-Fi password, paired-phone credentials, the memory book, "
                      "journal, audit log and the policy files",
    "where": "On one encrypted data partition (LUKS2, AES-XTS); the system partitions hold no secrets",
    "key": "The partition key is wrapped with the computer's own device key held in its one-time-programmable memory "
           "(Raspberry Pi 5 and Compute Module 5 provide a 256-bit customer key in OTP, from memory, unverified: confirm "
           "in week 1), never on the card or eMMC",
    "prototype": "Raspberry Pi 5 with a microSD card, data partition encrypted with the OTP-held key, signed boot NOT "
                 "locked (a development board). A card taken alone gives nothing readable; the card with the same Pi "
                 "gives everything to anyone who can boot their own system on it",
    "product": "Compute Module 5 with eMMC (no removable card), signed boot locked at the factory so only our signed "
               "software (or the owner's enrolled key, brain.no_brick) runs and can use the OTP key",
    "hardware_added": "None. A TPM add-on board was considered and not taken: the Raspberry Pi boot chain does not "
                      "measure into a TPM, so it would protect the card no better than the OTP key",
    "keep_off_the_robot": "The owner is told at set-up to make a Console key for the robot alone, in its own workspace "
                          "with a monthly spend limit set in the Console (server side, survives a stolen robot); our "
                          "optional plan gives the robot tokens of at most 24 h from our gateway, revocable by the "
                          "owner, instead of a key. Tokens for outside services are the narrowest the service offers",
    "lost_robot": "The guide and the local page carry a lost-robot list: revoke the robot's API key in the Console; "
                  "sign the robot out of the owner's Claude account (owner mode); revoke the Home Assistant token and "
                  "other service tokens; change the Wi-Fi password; unpair phones from the remaining devices",
    "factory_reset": "From a paired phone, or at the robot by holding crown and stop button for 10 s at power-on and "
                     "confirming on the eye: the data partition's key slots are erased (its contents become unreadable "
                     "at once), then the partition is made afresh",
    "what_a_thief_can_still_do": "With the whole robot: switch it on and talk to it as a guest, which spends the owner's "
                                 "key up to the monthly cap until the key is revoked; use comfort house controls if the "
                                 "owner allowed guests and the robot is still on that Wi-Fi. Not without lab tools: "
                                 "read the memory, the keys or the login. A thief with lab tools (probing memory, fault "
                                 "injection) may still extract them; we do not claim otherwise. With the prototype "
                                 "(signed boot not locked): everything, by booting their own card on the same Pi"
}, "Q28", "Review S11: the API key, the owner's login, memory and the Wi-Fi password were plain files on a removable card.")
set_(B + ["no_brick", 1],
     "The body tool protocol, the spine firmware, the keel interface and the skills format are published. Keys and memory "
     "are on the robot, on its encrypted data partition (brain.secrets_at_rest).",
     "Q28", "States where the keys are kept.")

# ------------------------------------------------------------------ Q29 eye-board radios
set_(["realtime_controller", "other_controllers", 0],
     "Prototype: two ESP32-S3 eye boards whose firmware contains no radio code (the build fails if Wi-Fi or Bluetooth "
     "code is linked) and is checked at assembly (electronics.eye_board_radio); production: an eye driver with no radio. "
     "Eye rendering at 60 fps, crown touch",
     "Q29", "Review S15: 'radios off' was a firmware promise the Pi could undo by reflashing the boards.")
set_(["electronics", "processor_count"],
     "Three processor types: Raspberry Pi (brain), RP2350 (spine; a second one in the Wade pelvis; production eye driver), "
     "ESP32-S3 on the two prototype eye boards with no radio code. Three actuator protocols: Feetech, Dynamixel, "
     "hub-motor serial",
     "Q29", "Production eyes use a part without a radio.")
set_(["electronics", "radio"],
     "One: the computer's own Wi-Fi, used exactly as its grant describes (modular approval status from memory, "
     "unverified). No Bluetooth is used. Prototype only: the two ESP32-S3 eye boards contain radios that our firmware "
     "never starts; the production eye driver has none",
     "Q29", "The compliance line must not claim one radio while two more sit on the eye boards.")
add(["electronics", "eye_board_radio"], {
    "prototype": "Keep the two Waveshare ESP32-S3 AMOLED boards (no BOM change). Their firmware is built without the "
                 "Wi-Fi and Bluetooth libraries; the build fails if radio symbols appear in the image (as the spine's "
                 "check_image does for the USB reset paths). The Pi can still reflash them over USB: accepted for "
                 "founder-held prototypes only, which are not sold",
    "assembly_check": "With the eyes running, a 2.4 GHz scan (a phone's Wi-Fi and Bluetooth lists, or a scanner) shows "
                      "no new device, and the board's firmware build hash is read back over USB and compared",
    "production": "The eye driver on the head board is a microcontroller without any radio (RP2350 class with QSPI "
                  "memory for the frame, or another radio-less part the eye designer proves at 60 fps); line "
                  "'Eyes: two bare 1.43 in AMOLED panels, driver, domes' keeps its USD 28 estimate (an RP2350 is "
                  "cheaper than an ESP32-S3 module; unverified). Its firmware is signed and its USB update path is "
                  "closed in production",
    "why_not_firmware_off_in_production": "A radio disabled in firmware can be turned on by whoever controls the Pi "
                                          "and keeps the device a multi-radio product for compliance; a part without "
                                          "a radio cannot"
}, "Q29", "Q29 asks to choose radio-less boards or radios disabled with a production check, and the BOM consequence.")
set_(["bom_production_estimate", "lines", 5, "line"],
     "Eyes: two bare 1.43 in AMOLED panels, driver without a radio (RP2350 class), domes",
     "Q29", "Production eye driver has no radio (electronics.eye_board_radio).")

# ------------------------------------------------------------------ Q30 USB-C
set_(["electronics", "connectors", 3, "type"],
     "USB-C receptacle, power delivery sink only: charge only, the USB data lines are not connected",
     "Q30", "Review S16: 'USB 2.0 service' named no data path; a port anyone can reach must not reach the spine or a login.")
cp = get(["controls_and_ports", 5])
set_(["controls_and_ports", 5, "note"],
     cp["note"] + ". Charge only: no data path (electronics.service_access). The item name is kept because the CAD reads it",
     "Q30", "Charge-only port; the CAD looks the port up by this item name.")
add(["electronics", "service_access"], {
    "external": "None. The stern USB-C charges only; servicing is done over the network through the paired local page "
                "and, when the owner turns it on, key-only SSH (brain.local_page)",
    "internal": "Factory and repair only, with the shell opened: the compute module's USB boot pads and the spine's "
                "BOOTSEL button and SWD pads, none reachable from outside",
    "recovery": "A failed update falls back to the other system partition (updated); a robot that will not start is "
                "re-imaged in service, not by the owner over USB",
    "bom": "No change: the prototype charge module is a power-delivery sink; its data pins stay unconnected"
}, "Q30", "Q30: charge only, or a stated data path with a guard; charge only chosen.")

# ------------------------------------------------------------------ Q13 / Q20 retention and privacy
set_(B + ["memory", 2],
     "People are known by what they say ('it's Omar'), not by biometrics. No voiceprints, no face templates. The robot "
     "keeps no audio or video recordings: audio is discarded once it is turned into text, and the camera frames visiond "
     "uses on the robot (person boxes, pad and place markers) are discarded at once. What the robot hears, as text, a "
     "memory excerpt, and any photo it takes when asked to look are sent to Claude at Anthropic so it can answer, and "
     "audio goes to the speech provider when cloud speech is on; those services keep them under their own retention "
     "terms, which the robot cannot shorten. In product mode photos leave the robot's own session history after each "
     "turn; in owner mode they stay in the owner's Claude Code history. What the robot keeps, and for how long, is in "
     "brain.retention.",
     "Q20", "Review S21: 'Audio is deleted after transcription; frames are dropped' was true only of the robot's own copy.")
add(B + ["retention"], {
    "journal_days": 90,
    "forgotten_note_undo_days": 7,
    "audit_days": 30,
    "undelivered_message_days": 7,
    "audit_content": "Time, tool, decision, rule and, for body tools, their arguments. For outside tools and memory the "
                     "arguments and results are kept only as field names and lengths (no message text, no recipients "
                     "beyond their count)",
    "never_kept": "Audio, video, photos (product mode), transcripts outside the memory book and journal, voiceprints, "
                  "face templates",
    "owner_may_change": "On the local page the owner may shorten any period to 0 (journal and undo) or 7 days (audit); "
                        "lengthen the journal up to 365 days, the undo up to 30 and the audit up to 90. 'Erase "
                        "everything' empties memory, journal, undo copies, messages and the audit log at once",
    "tidy": "Daily, at the nightly tidy-up, and at every start",
    "implemented_before": "The brain fixes implemented journal 365, undo 30 and audit 90 days and keep the first 300 "
                          "characters of outside-tool inputs; revision C sets the figures above"
}, "Q13", "Q13 asks how long the robot keeps what it hears, sees and does, and whether the owner may change it.")
add(B + ["privacy_notice"], {
    "box_text": "Risha keeps no recordings. To understand you, what it hears is sent as text, with any photo it takes "
                "when asked to look, to Claude by Anthropic, and to a speech service if you turn on cloud voice. It keeps short "
                "written notes in a memory book you can read, change and erase. Fold the crest to cut the camera and "
                "microphones off in hardware.",
    "setup_page": "Before the API key is entered, the local page shows every data flow and how long each is kept "
                  "(source: persona/PRIVACY.md, kept in step with brain.retention) and the owner taps 'I have read "
                  "this'",
    "photos_rule": "In product mode a photo is taken only when a person asks Risha to look, or when a skill the owner "
                   "turned on needs one and says so aloud"
}, "Q20", "Q20 asks for the exact truthful sentence for the spec and the box.")
see = get(["body_tools", ("name", "see"), "limits"])
set_(["body_tools", ("name", "see"), "limits"],
     "Returns 'shutter closed' unless the crest is up. In a remote session, and every owner-mode session is one, the "
     "camera stays off until a person at the robot holds the crown after the announcement; that allows the camera for "
     "that session only, and each photo is marked by a shutter chime and a white flash of both eyes. In product mode "
     "frames are dropped from the session history after the turn; in owner mode they stay in the owner's Claude Code "
     "history",
     "Q18 Q20", "Review S1 and S21: names the camera enable and states what happens to photos by mode.")

# ------------------------------------------------------------------ Q18 owner mode
set_(B + ["mode_notes", 4],
     "Remote sessions are disclosed: violet iris rings and violet speculum for the whole session, a spoken announcement "
     "naming the owner at the start, no silent mode, and the light tool cannot change or switch off the violet. Every "
     "owner-mode session is a remote session, wherever the owner types from (no exemption for a console at the robot). "
     "The camera stays off in a remote session until a person at the robot holds the crown after the announcement; that "
     "allows it for that session only, it cannot be allowed from away or in advance, and each photo is marked by a "
     "shutter chime and a white flash of both eyes. The crest always wins.",
     "Q18", "Review S1: remote sessions in owner mode were never announced and the camera was never blocked.")
add(B + ["owner_mode_body"], {
    "path": "The owner-mode body server reaches the body only through bodyd's local socket (owned by body; the owner "
            "user may connect to it, never to the serial port). bodyd runs the disclosure before it serves any tool "
            "except stop and status",
    "ships_after": "Owner mode on a robot ships only after bodyd exists; until then owner mode has no body (the brain "
                   "already refuses a serial controller path)",
    "test": "An end-to-end test starts an owner-mode session and asserts the announcement, violet rings and speculum, a "
            "refused see before the crown hold, an allowed see after it, a refused light change, and the end of camera "
            "use when the session ends"
}, "Q18", "Q18 asks to schedule bodyd before owner mode and to say how the camera is enabled.")
set_(["demonstrations", 3, "needs"],
     "Owner mode; a person at the robot held its crown after the announcement to allow the camera for this session",
     "Q18", "The camera cannot be allowed beforehand (brain.mode_notes).")

# ------------------------------------------------------------------ Q15 developer tools
add(B + ["developer_tools"], {
    "product_mode": "None. Product mode has no developer switch: no shell, no file tools, whoever asks",
    "where_instead": "Owner mode: the owner's own Claude Code, as the owner user, under the owner's own login, with no "
                     "API key in its environment (brain.modes)",
    "why": "The product API key sits in the environment of the process that runs the agent; with a shell, one approved "
           "command can print it (review S12; the brain's per-command question and secret-word refusal narrow this, "
           "they do not close it)"
}, "Q15", "Q15 asks to choose between a separate user, a gateway token, or dropping the switch.")

# ------------------------------------------------------------------ Q14 slow pace
go_args = get(["body_tools", ("name", "go"), "args"])
set_(["body_tools", ("name", "go"), "args", "pace"],
     "slow | normal (slow = half the level forward cap, 0.075 m/s, fixed for the whole move and never raised by floor "
     "confirmation; 0.025 m/s back along the path; half the turn rates, 25 deg/s on the spot and 15 deg/s in an arc; "
     "normal = the cap in force, which the spine lowers by itself during the move)",
     "Q14", "Q14: slow was half the cap at the start (90 mm/s with the floor confirmed) and did not follow a lower cap.")

# ------------------------------------------------------------------ Q31 guest memory
add(PD + ["guest_memory"], {
    "leave_message": "A guest may leave a message for a named person. It is kept in the memory book's messages section, "
                     "given to whoever later says that name (names are not checked, and the robot tells the sender so), "
                     "deleted once delivered, and kept at most brain.retention.undelivered_message_days",
    "forget_me": "A guest may say 'forget me'. Notes under the name they give are moved to the undo copies (restorable "
                 "for brain.retention.forgotten_note_undo_days), out of the prompt at once, and the owner sees a "
                 "notice on the local page",
    "not_allowed": "A guest cannot read (recall) any note, cannot write notes about anyone, and cannot forget anything "
                   "else",
    "owner": "The unlocked owner keeps remember, recall and forget"
}, "Q31", "Review S20: the persona promised guest memory the brain refused; Q31 asks which calls a guest may make.")

# ------------------------------------------------------------------ founder decisions (open_decisions)
founder = [
    "Confirming outside actions: a spoken yes no longer counts for sends, deletes, shares, the deep model or the knock; "
    "the answer is a 1-second crown hold or the paired phone (unlocking a door or disarming the alarm: phone only). "
    "Accept, or allow a spoken yes for sends while the owner is unlocked? [Decide by week 8 (before household trials). "
    "Owner: founder.]",
    "Guests and house controls: lights, heating, music and blinds for guests only after the owner says yes at set-up "
    "(off until answered); locks, alarms, garage, gates and cameras never. Accept, or turn guest comfort controls on by "
    "default? [Decide by week 8. Owner: founder.]",
    "Retention: journal 90 days, forgotten notes restorable 7 days, audit log 30 days, owner may shorten or lengthen "
    "within limits. Accept, or keep the brain's current 365 / 30 / 90? [Decide by week 8. Owner: founder.]",
    "Developer switch: removed from product mode (developers use owner mode). Accept, or bring it back as a separate "
    "Unix user without the API key? [Decide by week 10. Owner: founder.]",
    "Guest memory: guests may leave a message and say 'forget me', nothing else. Accept, or let guests keep and recall "
    "their own notes under the name they give? [Decide by week 10. Owner: founder.]",
    "Remote camera: allowed only by a crown hold at the robot, per session; never in advance (so no 'check on the house "
    "while everyone is out'). Accept, or allow a standing owner permission for an empty house? [Decide by week 10. "
    "Owner: founder.]",
    "Local page certificate: a per-device certificate with a one-time browser warning at pairing (no dependency on us), "
    "or a certificate under our own domain (no warning, needs our server). [Decide by month 4. Owner: founder.]",
]
for i, text in enumerate(founder):
    add(["open_decisions", "[+]"], text, "Q26 Q25 Q13 Q15 Q31 Q18 Q27".split()[i],
        "A choice that is the founder's; the stricter default is in force until decided (sec_founder.md).")

for o in ops:                                                  # "[+]" is written without a dot
    o["path"] = o["path"].replace(".[+]", "[+]")
json.dump(ops, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print(len(ops), "operations")
