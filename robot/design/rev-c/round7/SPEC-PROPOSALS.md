# Round 7: proposals for the next spec change

One list for every lane of round 7 (the lead's decisions, "What never changes in round 7"). The spec
(`design/spec.json`, `design/rev-c/spec.json`) is not edited in round 7: a conflict found inside it is written here as a
dated entry with the two sentences and their paths, what the code does, and what is proposed. Paths are relative to
`robot/`; spec line numbers are lines of `design/spec.json`.

## 2026-12-19, SETUP lane: the set-up program (from `design/rev-c/round7/DESIGN-SETUP.md`)

### SP-SETUP-01 Which eye shows the pairing code (C-01; decision 4)
- `brain.local_page.pairing` (6545): "the 6-digit code the left eye then shows (never spoken)".
- `displays[1].render` (2151), the RIGHT eye: "also shows a pairing code, QR code, timer ring or progress ring".
  `brain.local_page.transport` (6546) says the fingerprint "is shown on the eye during pairing" without saying which.
- Code: the model's `show` tool always uses the right eye (`brain/risha_brain/data/tool_defaults.json` "show_tool"
  eye "right"). The design puts the pairing code on the LEFT eye (the one the model cannot reach) and the certificate
  fingerprint on the RIGHT eye; while the set-up ring is up the `show` tool draws on neither eye.
- Proposal: `displays[1].render`: "also shows a QR code, timer ring or progress ring, and the certificate fingerprint
  during pairing"; `displays[0].render` add "shows the pairing code during pairing"; `local_page.transport`: "is shown
  on the right eye during pairing".

### SP-SETUP-02 "Reachable only from a paired phone" and the unpaired view (C-02)
- `brain.processes[7].job` (6241): "Local page at risha.local, reachable only from a paired phone (brain.local_page)".
- `brain.local_page.unpaired_view` (6550): "An unpaired visitor sees only the robot's name, battery, mode and 'pair
  this phone'".
- Design: an unpaired visitor gets exactly those four facts and the pairing steps; everything else needs a paired
  phone's session.
- Proposal: `processes[7].job`: "Local page at risha.local: an unpaired visitor sees only brain.local_page.unpaired_view;
  everything else needs a paired phone".

### SP-SETUP-03 The first request of a phone that is not yet paired (request checks)
- `brain.local_page.request_checks` (6549): "Every state-changing request needs the session cookie, a per-session
  anti-forgery token ...".
- `brain.local_page.unpaired_view` (6550) offers 'pair this phone', and `pairing` (6545) has the new phone type a code:
  both change state before the phone has any session.
- Design: these requests use a short-lived pairing-attempt cookie and token of their own (same flags as the session
  cookie), with the same Origin, Host and JSON checks, rate-limited.
- Proposal: add to `request_checks`: "Before pairing, the pairing steps use a pairing-attempt cookie and token of
  their own, with the same Origin, Host and JSON checks".

### SP-SETUP-04 What setupd may do as `setup`: SSH and the factory reset need a root action (C-05)
- `brain.unix_users` (6259): setupd as `setup` gets, "through polkit rules and nothing more, control of the Wi-Fi
  connection and the set-up access point (NetworkManager) and start and stop of the product-mode and owner-mode units".
- `brain.local_page.ssh` (6552) and `.unlock` (6548) put SSH and factory reset on the page, and
  `secrets_at_rest.factory_reset` (6564) erases the data partition's key slots, a root action.
- Design: the SSH and reset actions are behind small ports; their root helper units are written in `brain/deploy/`
  but their permission rule ships as a `.proposed` file that is not installed until this sentence allows it.
- Proposal: `unix_users`: "... and start and stop of the product-mode and owner-mode units, the SSH on and off units
  and the factory-reset unit".

### SP-SETUP-05 Who writes the approved-skills list (C-06; decision 7)
- `brain.unix_users` (6259): `setup` "alone may write the owner's policy files (connector table, approved skills,
  house classes)".
- `brain.skills[3]` (6359) says the model "can write a new skill on the robot, dry-run its moves and install it", and
  `policy_defaults.confirmation.crown_or_phone` (6509) lets a crown hold approve "installing a skill".
- Code today: the brain writes `<state_dir>/skills_approved.json` itself (`brain/risha_brain/app/skills.py` lines
  4-12). Design (decision 7): after the crown or phone approval mindd hands the skill to setupd over the link and
  setupd writes the list; for a crown approval setupd writes on mindd's word, for a phone approval it checks the
  answer itself; in both it re-hashes the folder.
- Proposal: `skills[3]`: "... and install it after the owner's crown hold or phone answer; the approved list is then
  written by setupd (brain.unix_users)".

### SP-SETUP-06 Where the owner's name comes from (C-07)
- `policy_defaults.house_controls.refusal_lines.rule` (6495): "it uses the owner's name from the memory book".
- Code: the brain reads `owner_name` from the owner table `connectors.json` (`brain/risha_brain/policy.py` 834-835),
  which setupd writes.
- Proposal: "... it uses the owner's name the owner gave on the set-up page (kept in the owner table) in place of
  'the owner'".

### SP-SETUP-07 "Sign out every phone" (U-04)
- `brain.local_page.sessions` (6547): the credential lapses "at once ... when the owner taps 'sign out every phone'".
- `brain.local_page.lost_phone` (6551) and `pairing` (6545): a phone comes back only through an approval on a paired
  phone; with none left, only a factory reset.
- Design: 'sign out every phone' unpairs every OTHER phone at once and renews the tapping phone's credential (if it
  signed out every phone, the robot would have no phone that can approve, and only a factory reset would help).
- Proposal: "... and at once, for every other phone, when the owner taps 'sign out every other phone' (the tapping
  phone gets a new credential)".

### SP-SETUP-08 The fresh-unlock list and pairing a new phone
- `brain.local_page.unlock` (6548): "Actions that change permissions or secrets need an unlock from that phone in the
  last 5 minutes: the API key, MCP servers and the connector table, skills, the mode switch, SSH, unpairing, the
  memory book (read or edit) and factory reset".
- `brain.local_page.pairing` (6545): a later phone needs "an owner unlock" only, though pairing a phone gives it
  every permission.
- Design: 'pair a new phone' and 'sign out every phone' also need the 5-minute unlock (stricter), and so do retention
  changes and the owner's house answers (they are part of the connector table).
- Proposal: add "pairing a new phone, signing phones out, retention" to that list.

### SP-SETUP-09 setupd needs no internet, but the owner may add an MCP server on the internet (U-07)
- `brain.processes[7].needs_internet` (6242): "No".
- `policy_defaults.connector_table.how_proposed` (6524): "setupd reads the server's tool list"; servers may be
  "reached over the network" (`local_servers`, 6527), and `modes[2].product_mode` (6286) says Home Assistant "takes
  two commands" without saying which.
- Design: setupd reads tool lists only of servers on the home network or on the robot; an internet server's tool list
  is read by mindd on setupd's request over the link, after a fresh unlock.
- Proposal: `how_proposed`: "setupd reads the tool list of a server on the home network or on the robot; for a server
  on the internet mindd reads it on setupd's request"; and spell out the two Home Assistant commands, or drop them.

### SP-SETUP-10 A lapsed or removed last phone, and "a thief cannot pair a phone"
- `brain.local_page.pairing` (6545): the set-up ring and the open first-phone pairing come "while no phone is paired
  (first boot, or after a factory reset)"; `sessions` (6547): a credential "lapses after 90 days without use".
- `secrets_at_rest.what_a_thief_can_still_do` (6565): "A thief cannot pair a phone without a factory reset, which
  erases the data first".
- If a lapsed or removed last phone counted as "no phone paired", a thief could wait 90 days and pair at the robot
  with the data kept. Design: a lapsed phone stays listed as lapsed (its credential cleared), and the last phone
  cannot be removed from the page; the way back is a factory reset.
- Proposal: `pairing`: "while no phone has ever been paired since the last factory reset (first boot, or after a
  factory reset)"; `lost_phone`: "the last paired phone cannot be unpaired; a factory reset is the way".

## 2026-12-19, SETUP lane: after the two design checks of the set-up program (`design/rev-c/round7/CHECK-SETUP-7.md`)

### SP-SETUP-11 Who may read the owner's table: mindd only, or also the MCP servers it starts (DC08)
- `policy_defaults.connector_table.stored` (6513): the table is "readable, not writable, by risha (mindd and the MCP
  servers it starts)".
- `brain.unix_users` (6259) and `connector_table.local_servers` (6527): owner-added local MCP servers "run as `mcp`
  without access to either" (the policy files and the key file).
- Design: the table is `setup:risha 0640`; local MCP servers run as `mcp` and cannot read it (`unix_users` followed;
  CH-18). Nothing in the brain needs an MCP server to read the table.
- Proposal: `stored`: "... readable, not writable, by risha (mindd); owner-added MCP servers run as mcp and cannot
  read it".

### SP-SETUP-10, widened (DC08): "each named and removable"
- `brain.local_page.pairing` (6545): "At most 4 paired phones, each named and removable on the page".
- Design (CH-32): the last paired phone cannot be removed from the page; a factory reset is the way (SP-SETUP-10).
- Proposal, in addition to SP-SETUP-10: `pairing`: "... each named, and each but the last removable on the page".

### SP-SETUP-12 A certificate warning after pairing (DS02)
- `brain.local_page.transport` (6546): "The browser warns at pairing and the guide says what to compare; how each
  browser behaves later has not been tried, and some may warn again".
- `brain.local_page.sessions` (6547): the session cookie is the whole credential of a paired phone.
- A phone that clicks through a warning after pairing sends its cookie to whoever showed the warning (cookies follow
  the name, not the certificate). Design: the page and guide say a warning after pairing means stop; a 3 s crown hold
  with nothing pending shows the fingerprint inside the set-up frame so the owner can compare.
- Proposal: `transport`, after "some may warn again": "A warning after pairing means stop: the guide tells the owner
  not to continue and how to see the robot's fingerprint again (a 3 s crown hold)".

### SP-SETUP-13 Lock-out actions need a crown hold as well (DS02)
- `brain.local_page.unlock` (6548): factory reset and the rest need "an unlock from that phone in the last 5
  minutes"; `brain.retention.owner_may_change` (6576): "'Erase everything' empties ... at once"; `sessions` (6547):
  the credential lapses "when the owner taps 'sign out every phone'".
- Design: 'sign out every phone', factory reset and 'erase everything' need, besides the fresh unlock, a crown hold at
  the robot started after the eyes ask for it (PRESENCE, CH-35), so a copied cookie used from the network cannot lock
  the owner out or erase the data. Stricter than the spec.
- Proposal: `unlock`: add "'sign out every phone', 'erase everything' and factory reset also need a 3 s crown hold at
  the robot".

### SP-SETUP-14 How the 90 days are counted (DS04, DC02)
- `brain.local_page.sessions` (6547): a credential "lapses after 90 days without use".
- `brain.secrets_at_rest.what_a_thief_can_still_do` (6565): "A thief cannot pair a phone without a factory reset".
- Counting the 90 days on the wall clock lets one forged network-time answer lapse every phone at once, which leaves
  only a factory reset. Design (CH-08 corrected): the robot counts the 90 days on its running clock, plus, once at
  start, the off-time its real-time clock shows; a wall-clock jump while running is logged, not counted.
- Proposal: `sessions`: "lapses after 90 days without use, counted by the robot's running clock and, while it is
  switched off, by its real-time clock; a jump of the clock is not counted".

## 2026-12-19, MIND lane (decisions 15, 16 and 17; record `design/rev-c/round7/ROUND-7-MIND.md`)

The two spec files hold these leaves at the same lines (`design/spec.json` and `design/rev-c/spec.json`, lines 6479 to
6495). Neither file was edited.

### SP-MIND-01 Which sentence a guest hears for a refused device that is not comfort (S05 with M11; decision 16)
- `brain.policy_defaults.house_controls.refusal_lines.security_to_guest` (6492): "That's a security device. Locks,
  alarms, the garage and cameras are only for the owner, from their phone. I can do the lights, heating, music or
  blinds."
- `refusal_lines.unclassed_to_guest` (6493): "I don't know what kind of device that is yet, so I treat it like a lock:
  only the owner can use it. They can sort it out on my set-up page."
- `refusal_lines.rule` (6495): "The robot names no device state and does not say whether the device exists".
- The conflict: a guest who names a device that is not in the owner's table hears the unclassed sentence, and one who
  names a listed security device hears the security sentence, so the choice of sentence tells the guest whether the
  device is in the table (M11): the two sentences and the rule cannot all hold.
- Code (unchanged, as decision 16 says): `brain/risha_brain/policy.py` picks `house_refusal(klass)` by the class the
  reading gives; a no-row id of a lock, camera, alarm, siren, valve, cover or image domain already gets the security
  sentence, so nothing is learned there; a no-row id of any other domain (and a misspelt name) gets the unclassed one.
- Proposal: `refusal_lines.rule`: add "A guest hears the same sentence for every refused device that is not comfort
  (security_to_guest), whatever the owner's table holds; unclassed_to_guest is said to the owner only."

### SP-MIND-02 The security sentence's last sentence while guests are off (found in round 7 while building decision 17)
- `refusal_lines.security_to_guest` (6492), its third sentence: "I can do the lights, heating, music or blinds."
- `house_controls.guest_switch` (6488): "One owner setting, 'Guests may use lights, heating, music and blinds'. The
  set-up page asks it; until the owner answers, it is off".
- The conflict: while the switch is off (the default) the third sentence is untrue: a guest who then asks for a light
  is refused.
- Code: the policy still says the whole spec sentence when it refuses a security device (unchanged). The brain's
  `[house]` line for guests while the switch is off (`brain/risha_brain/app/house_line.py`,
  `security_sentence_guests_off`) gives the character only the first two sentences, so the character does not repeat
  the untrue promise.
- Proposal: split the leaf: `security_to_guest`: "That's a security device. Locks, alarms, the garage and cameras are
  only for the owner, from their phone." and a new `security_to_guest_comfort_tail`: "I can do the lights, heating,
  music or blinds.", said only while the guest switch is on.

### SP-MIND-03 The account in the warning form of the confirmation question (decision 15)
- `brain.policy_defaults.confirmation_prompt` (6479): "Says, in one or two sentences, what will happen and through
  which account, ... and whether it can be undone; then how to answer".
- Decision 15: "the warning form at most 30 words in English and in Arabic for device names up to 24 characters".
- The conflict: with the account ("through home assistant", "عبر نظام المنزل") the warning form reaches 32 to 35 words
  in English for a 24-character name (measured, `ROUND-7-MIND.md` section F), so both cannot hold for that form.
- Code (round 7): every form keeps the account except the warning form of a house call (the question that ends "this
  may unlock, disarm or open, and can't be undone"), which names the device and the warning and leaves the account to
  the paired phone, which shows the tool's full name and its account (`confirm_phone_text`, "Tool: ... (account:
  ...)"). That question is always answered on the phone.
- Proposal: `confirmation_prompt`: add "In the warning form of a house call (brain decision H6), the account may be left
  to the paired phone, which shows it."

### SP-MIND-04 Whether a house command can be undone (2026-12-22, the lead's decision N14)
- `brain.policy_defaults.confirmation_prompt` (6479): "Says, in one or two sentences, what will happen and through
  which account, ... and whether it can be undone; then how to answer".
- N14: the robot does not say what is false. "It can't be undone" is untrue of a locked door, and "it can be undone" is
  not to be said about a security device or a device the owner's table does not hold.
- The conflict: for those devices no short sentence is both true and safe, so the question cannot say whether.
- Code (round 7, fix round 2): a house question about a lock, alarm, door, garage, camera, valve, another security
  device or a device with no row says nothing about undoing (`confirm_text._first_sentence`, "unsaid"). The warning
  form keeps its own words ("this may unlock, disarm or open, and can't be undone"). Every other question is unchanged.
- Proposal: `confirmation_prompt`: add "For a security device, or a device with no row in the owner's table, whether it
  can be undone may be left out."

## 2026-12-22, SETUP lane: the house step, brain side (record `design/rev-c/round7/ROUND-7-SETUP.md`)

### SP-SETUP-15 A name or a room, when the house server's device list is missing or old (decision 14, notes N2 and N5)
- `brain.policy_defaults.house_controls.named_calls` (6498): a call by name or area "is resolved against the house
  server's device list to the owner's table rows: exactly one comfort row makes it comfort; no match, several matches
  or any security row makes it security".
- `brain.unix_users` (6259): "`setup` runs setupd and alone may write the owner's policy files (connector table,
  approved skills, house classes)".
- The gap: the spec does not say what holds when there is no such list or an old one, nor who keeps it. And "several
  matches" read word for word makes a room with two comfort lamps security, although the table shows both.
- Code: the brain fetches the list itself and keeps it in its own sub-folder of the policy folder (it is not one of the
  owner's files). The list holds for 24 hours. Without it only a comfort row's exact entity id is sure. A room is
  comfort only when every device the list puts there is a comfort row of the kind the call acts on. A name of the
  assistant's own tools that is also a room's is judged as a name.
- Proposal: `named_calls`: add "A device list older than 24 hours, or none, makes every such call security unless the
  name is exactly a comfort row's entity id. An area is comfort only if every device the list puts in it is a comfort
  row of the kind the call acts on. The brain fetches the list at start, at each change of the owner's files and at
  least every 15 minutes."
