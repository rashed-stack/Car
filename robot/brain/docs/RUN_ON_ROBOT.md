# Running the brain on the robot (Raspberry Pi 5, Raspberry Pi OS 64-bit)

**Status: untested on hardware.** Nothing in this guide was run on a Raspberry Pi or with the RP2350
safety controller. The commands are the plan; check each one on the first robot and correct this file.
What was tested is the same code on Linux x86-64 against the virtual controller (`VERIFICATION.md`).

## 1. What runs where (prototype)

| Unix user | Runs | Notes |
|---|---|---|
| `body` | (spec: `bodyd`, the only owner of the spine's serial port) | **Not built yet.** In this prototype the product application opens the port itself, so it runs with the port's group (below) |
| `risha` | `risha-mind` (product mode: `python3 -m risha_brain.app` without the console, see section 5) | API key file readable only by this user |
| `owner` | the owner's own Claude Code (owner mode) | Signs in themselves over SSH; see `owner_mode/OWNER_MODE.md` |

Product mode and owner mode cannot drive the body at the same time until `bodyd` exists. Since review S18
the owner-mode body server no longer opens the serial port itself (spec: only the `body` user may): it
accepts only a `tcp://` controller, which on the robot means `bodyd`, not built yet. So on a real robot
owner mode has **no body tools today**; it works against the virtual controller (`--virtual`). See
proposal Q18 in `review/mind/SPEC_CHANGES_PROPOSED.md`.

## 2. Install

On a fresh Raspberry Pi OS (64-bit, Bookworm or later), as an administrator:

```
sudo apt-get update
sudo apt-get install -y python3-venv python3-pip git
sudo useradd --system --create-home --home-dir /home/risha risha
sudo useradd --system --no-create-home --shell /usr/sbin/nologin body
sudo useradd --create-home owner            # the owner's own login, for owner mode only
sudo groupadd --system risha-spine
sudo usermod -aG risha-spine body
sudo usermod -aG risha-spine risha          # prototype only, until bodyd owns the port

sudo mkdir -p /opt/risha /etc/risha /home/risha/memory /home/risha/state
sudo git clone --branch <release tag> --depth 1 <this repository> /opt/risha/repo   # a tag, never the default branch
sudo git -C /opt/risha/repo verify-tag <release tag>   # once releases are signed (not set up yet)
sudo ln -s /opt/risha/repo/robot/brain /opt/risha/brain
sudo python3 -m venv /opt/risha/venv
sudo /opt/risha/venv/bin/pip install --require-hashes --no-deps -r /opt/risha/brain/requirements-robot.lock
sudo chown -R risha:risha /home/risha
sudo chmod 0700 /home/risha/memory /home/risha/state
```

- The Agent SDK's 64-bit ARM Linux wheel bundles the Claude Code program (research brief 04, verified on
  PyPI for 0.2.189). `requirements-robot.lock` pins it to 0.2.172, the version the suite was run with, and
  every wheel to a sha256 (review S17); pip refuses a wheel whose hash differs. Changing the SDK version
  means re-running the suite, then regenerating the lock (its header says how).
- `pillow` is used only by the simulated scene camera; the real camera path (`visiond`) is not built.
- Claude Code needs 4 GB of RAM or more (brief 04); buy the 8 GB board.

Serial port of the safety controller (USB CDC). Find its IDs with `udevadm info /dev/ttyACM0`, then:

```
# /etc/udev/rules.d/60-risha-spine.rules  (vendor and product IDs to be filled in from the board)
SUBSYSTEM=="tty", ATTRS{idVendor}=="XXXX", ATTRS{idProduct}=="YYYY", SYMLINK+="risha-spine", GROUP="risha-spine", MODE="0660"
```

## 3. The API key (product mode)

The owner types their own Anthropic Console key into the robot's local page (spec `setupd`, not built).
Until that page exists, put it in place by hand:

```
sudo install -m 0400 -o risha -g risha /dev/null /etc/risha/anthropic.key
sudoedit /etc/risha/anthropic.key           # paste the key, one line
```

- Only the `risha` user can read it. `RishaApp` reads it at session start (`RISHA_API_KEY_FILE`, default
  `/etc/risha/anthropic.key` from `risha_brain/data/app_defaults.json`) and passes it only to the Claude
  Code child process. It is never logged, copied or written anywhere else.
- **Never put the key in the repository, in a unit file, in `.mcp.json` or in the owner's environment.**
  With a key in the owner's environment, Remote Control is refused and connectors do not load.
- The monthly spend cap is `policy_defaults.json` `spend.monthly_cap_usd` (spec: owner-set, default USD 30;
  this package ships 30, the spec value).

## 4. Services

`/etc/systemd/system/risha-mind.service`:

```
[Unit]
Description=Risha product-mode brain (mindd)
After=network-online.target
Wants=network-online.target

[Service]
User=risha
Group=risha
SupplementaryGroups=risha-spine
WorkingDirectory=/opt/risha/brain
Environment=RISHA_MEMORY_DIR=/home/risha/memory
Environment=RISHA_STATE_DIR=/home/risha/state
Environment=RISHA_CONTROLLER=/dev/risha-spine
ExecStart=/opt/risha/venv/bin/python3 -m risha_brain.app --controller /dev/risha-spine --no-idle
Restart=always
RestartSec=2
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/home/risha
ProtectHome=tmpfs
BindPaths=/home/risha
PrivateTmp=true
UMask=0077

[Install]
WantedBy=multi-user.target
```

Notes:
- `python3 -m risha_brain.app` is the text console today (typed lines on standard input). A service needs
  the voice loop (`voiced`), which is specified but not built: the Protocol classes and untested engine
  adapters are in `risha_brain/voice/`. Until then, run it interactively in `tmux` as the `risha` user, or
  use the web viewer pointed at the real controller (not supported yet: `risha_brain.demo` always starts
  a virtual controller).
- The safety controller does not depend on any of this: if `risha-mind` stops, crashes or loses the
  network, the controller sees the heartbeat stop and sits (tested only on the virtual controller).
- Owner mode: the owner enables their own `claude remote-control --name "Risha"` service under their own
  user if they want it; we ship no unit for it.

Enable: `sudo systemctl daemon-reload && sudo systemctl enable --now risha-mind`.
Logs: `journalctl -u risha-mind -f`. State kept in `RISHA_STATE_DIR` (mode 0600 files, review B04/B05/S6):
`audit.jsonl` (policy decisions, rotated at 1 MB, 3 kept, lines older than 30 days dropped at start, revision C
Q13; the input and result of every tool that is not a body tool are logged only as their length), `spend.json` (the month's spend, survives restarts),
`skills_approved.json`, `connectors.json` (optional per-connector table) and `owner_notices.jsonl`
(the spend warning; there is no phone push yet).

## 5. First-boot checklist

1. Robot sitting on a flat floor, away from table edges; the stop button within reach.
2. `ls -l /dev/risha-spine` shows group `risha-spine`, mode `crw-rw----`.
3. As `risha`: `python3 -m risha_brain.virtual_mcu --port 0` is **not** needed on the robot; instead run
   `cd /opt/risha/brain && /opt/risha/venv/bin/python3 examples/quickstart.py` edited to use
   `Body("/dev/risha-spine")` and check posture, go and status (controller identity must say `glide`).
4. Check the limits checksum the controller reports against `protocol/limits.json` (Body.start() reads the
   limit table back and refuses a mismatch).
5. Press the stop button: status must show the stop latched and the robot seated; clear it.
6. Lift the robot by its grips: motion must be refused (HELD).
7. Crest half: `see` must return "shutter closed"; crest flat: the microphone LED on, microphones gone.
8. Start `risha-mind` interactively, say (type) "look to your left": the head moves, the reply prints.
9. Unplug the network while it drives 50 cm: it must stop and sit (spec: within 1.5 s) and say it is offline.
10. Kill the process (`kill -9`) while it drives: the controller must sit by itself.
11. `python3 -m pytest tests -q` on the Pi (expect the same pass count as in `VERIFICATION.md`; the link
    tests use real time and may need longer timeouts on a busy Pi).
12. Record each result in this file's "Tested on hardware" section, which does not exist yet.

## Revision C (2026-12-16)

- The owner's connector and house table is read only from `/var/lib/risha/policy/connectors.json`
  (`policy_dir` in `app_defaults.json`, or `RISHA_POLICY_DIR`). Install it owned by root (or a setup user)
  and not writable by group or others: `sudo install -d -m 0755 /var/lib/risha/policy` then
  `sudo install -m 0644 -o root -g root connectors.json /var/lib/risha/policy/`. A file that the `risha`
  user owns, or that others may write, is refused and the defaults apply (guests get no house controls).
- Retention (Q13): journal 90 days, undo copies 7 days, audit log 30 days, messages 7 days.
- The spine must report protocol 2.1 and the same `limits_ext_crc32` as this brain's `limits.json`
  (Q22); otherwise the robot speaks but does not move. Check with `examples/quickstart.py tcp://...`.
- First-boot checklist addition: hold the crown 1 s to answer a confirmation; a spoken yes does nothing
  except for "forget".

## Revision C target (from the spec; not built yet)

The prototype's commands in sections 2 to 5 above stay the ones to run: the code does not use the users, folders and
files below yet. This section only states what revision C specifies, each point with its path in `design/spec.json`.
It has no commands, because none of these parts is built, and no robot has been built to try them on. Added
2026-12-19 (round 6, open item 23).

- **Users** (`brain.unix_users`). The spec's four Linux users are `body` (owns the spine's serial port; nothing else
  can open it), `risha` (runs the services voiced, visiond and mindd), `setup` (runs setupd and alone may write the
  owner's policy files, meaning the connector table, approved skills and house classes, and the key file, which
  `risha` may read) and `owner` (runs the owner's Claude Code). MCP servers that the owner adds run as their own
  user, `mcp`, without access to the key file or the policy files (also
  `brain.policy_defaults.connector_table.local_servers`). Section 1 lists only the prototype's users: `setup` and
  `mcp` are not created because setupd and owner-added servers are not built.
- **The encrypted data partition** (`brain.secrets_at_rest.what_is_secret`, `.where`, `.key`). The API key, the
  owner's Claude login, service tokens, the Wi-Fi password, paired-phone credentials, the memory book, journal,
  audit log and the policy files live on one encrypted data partition (LUKS2, AES-XTS); the system partitions hold
  no secrets. Its key is wrapped with the computer's own device key in its one-time-programmable memory, never on the
  card. The memory book is under `/var/lib/risha/memory/` on that partition (`brain.memory`, first point). The
  prototype in section 2 keeps memory and state under `/home/risha` with no encryption.
- **The prototype caveat** (`brain.secrets_at_rest.prototype`). On the development board (Raspberry Pi 5 with a
  microSD card) signed boot is NOT locked: a card taken alone gives nothing readable, but the card with the same Pi
  gives everything to anyone who can boot their own system on it. Locked signed boot is for the product
  (`brain.secrets_at_rest.product`).
- **The key file** (`brain.unix_users`). Written by `setup`, readable by `risha`, on the encrypted partition. Section 3
  puts it in place by hand, owned by `risha`, until setupd exists.
- **The policy files** (`brain.policy_defaults.connector_table.stored`). The connector table is
  `/var/lib/risha/policy/connectors.json` on the encrypted partition, owned by the setup user and readable, not
  writable, by `risha`; every change keeps the previous version. The "Revision C" section above installs it owned
  by root, which the brain accepts today (it refuses a file that `risha` owns or that others may write).
- **The server unit and its polkit rule** (`brain.policy_defaults.connector_table.local_servers`, `brain.unix_users`).
  A systemd template unit (one instance per server, `User=mcp`) that a polkit rule lets `risha` start and stop.
  Not written here: it can be tested only on a running Raspberry Pi OS (open item 20).
- **The lost-robot list** (`brain.secrets_at_rest.lost_robot`). The guide and the local page carry it: revoke the
  robot's API key in the Console; sign the robot out of the owner's Claude account (owner mode); revoke the Home
  Assistant token and other service tokens; change the Wi-Fi password; unpair phones from the remaining devices.
- **The factory reset** (`brain.secrets_at_rest.factory_reset`). From a paired phone, or at the robot by holding the
  crown and the stop button for 10 s at power-on and confirming on the eye: the data partition's key slots are
  erased, so its contents become unreadable at once, then the partition is made afresh. Not built (it needs setupd
  and the encrypted partition).
