# Lane sec: decisions for the founder

These seven choices are yours. Each touches a person's safety, money or privacy, or what the product feels like to use.

Until you decide, the stricter option is in force in the revision C patch (`sec.patch.json`, which appends them to `open_decisions`). Everything else in `SEC.md` is an engineering decision.

Nothing here has been tried on a robot, a Raspberry Pi, a phone or a browser.

(Corrected by the reconcile lane after the verifier, 2026-12-04: decisions 1, 2, 3 and 7. One engineering fix that is not your choice: after the first phone, a new phone needs approval from a phone already paired, and clearing every pairing at the robot erases all data, so a visitor cannot make themselves the owner.)

---

## 1. Must a spoken "yes" stop counting for sends? (Q26)

**Question:** When Risha is about to send, share or delete something in your accounts, may a spoken "yes" approve it, or must someone hold Risha's crown (or tap Allow on your phone)?

**Options:**
- (a) **Crown hold of 1 second, or the paired phone.** Opening a lock, disarming the alarm or opening the garage: phone only.
- (b) A spoken "yes" counts for sends while you are unlocked. Locks and alarms are still phone only.

**Default taken:** (a).

**What the default costs:**
- Hands-free sending stops: you have to reach the robot or your phone.
- The knock film shows a crown hold, not a spoken yes.
- Why it matters: in a software test, the words "yeah sure" or "ok", typed in as if heard from an unknown person, approved an email to anyone. No microphone or real voice was used, but a real robot would hear a television or someone in the next room the same way.

**Decide by:** week 8, before household trials.

## 2. Guests and the house controls (Q25)

**Question:** Should guests be able to use lights, heating, music and blinds from the start, or only after you say yes at set-up?

**Options:**
- (a) **Off until you answer the set-up question.**
- (b) On by default, and you can turn it off.

Either way, locks, alarms, the garage, gates and cameras are never for guests.

**Default taken:** (a).

**What the default costs:**
- One more question at set-up.
- If you skip it, visitors cannot switch a lamp on by voice.
- Demonstration 3 ("lamp on") needs the setting on, unless the presenter is the unlocked owner. If the house uses Home Assistant's own name-based tools ("turn on the porch"), the robot must first match the name to exactly one lamp in your table; otherwise it treats the call as a security device.

**Decide by:** week 8.

## 3. How long Risha keeps things (Q13)

**Question:** Do you accept these retention periods?

| What | This default | Today's brain |
|---|---|---|
| Journal | 90 days | 365 days |
| A forgotten note stays restorable | 7 days | 30 days |
| Audit log | 30 days | 90 days |

You can always shorten or lengthen them within limits on your set-up page. A forgotten note always stays restorable for at least 7 days, because a spoken "forget" and a guest's "forget me" rely on it.

**Options:**
- (a) **90 / 7 / 30.**
- (b) Keep the brain's current 365 / 30 / 90.
- (c) Other figures.

**Default taken:** (a).

**What the default costs:**
- Risha cannot recall a day more than three months back unless you lengthen the journal.
- An accidental "forget" can be undone for only a week.
- A problem older than a month leaves no audit trail.

**Decide by:** week 8.

## 4. The developer switch (Q15)

**Question:** Should the everyday (product) mode keep a "developer switch" that gives Claude a shell on the robot?

**Options:**
- (a) **No switch. Developers use owner mode,** which is their own Claude Code under their own login.
- (b) Bring it back, run as a separate Linux user that cannot see the API key. This is new engineering, about a week (estimate).
- (c) Bring it back with a short-lived gateway token in place of the key. This needs our gateway.

**Default taken:** (a).

**What the default costs:**
- An owner with only an API key and no Claude plan gets no shell through Risha. They can still log in over SSH with their own tools.
- Why it matters: today, with the switch on, one approved command can print the API key.

**Decide by:** week 10.

## 5. Guest memory (Q31)

**Question:** Should guests have their own notes that Risha remembers and reads back?

**Options:**
- (a) **Guests may only leave a message for a named person, and say "forget me".**
- (b) Guests also keep and recall their own notes, under the name they give.

**Default taken:** (a).

**What the default costs:**
- Risha will not remember a visiting relative's preferences unless you tell it while unlocked.
- Why (b) is risky: names are not checked, so anyone who says "I'm Omar" could hear Omar's notes.

**Decide by:** week 10.

## 6. The camera when nobody is home (Q18)

**Question:** In a remote session from your phone, should you be able to use the camera without someone at the robot allowing it?

**Options:**
- (a) **Only after a person at the robot holds the crown,** once per session. Never from away, never in advance.
- (b) Add a standing permission for "nobody is home". It would still be announced aloud with violet eyes, and a chime would sound for every photo.

**Default taken:** (a).

**What the default costs:**
- You cannot check on an empty house, a pet or a forgotten stove through Risha's camera.
- Demonstration 4 needs someone at the robot to hold the crown.
- Why it matters: anyone who gets into your Claude account could otherwise look into your home.

**Decide by:** week 10.

## 7. The set-up page's security certificate (Q27)

**Question:** How does a phone know it is talking to your Risha and not an impostor on the Wi-Fi?

**Options:**
- (a) **A certificate made by the robot itself.** The browser warns when you pair, and you compare the short code your phone shows with the one on Risha's eye. (Not with the card: the card is printed at the factory, before the robot makes its certificate.) This depends on no server of ours. How each browser behaves later has not been tried; some may warn again.
- (b) A certificate under our own internet domain. There is no warning, but the robot needs our server to get and renew it, which goes against "works if we disappear".

**Default taken:** (a).

**What the default costs:**
- A browser warning screen at first pairing, on each phone. Non-technical owners may find it alarming; the guide must walk them through it.

**Decide by:** month 4.
