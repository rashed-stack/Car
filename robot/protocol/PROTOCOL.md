# Risha spine link, protocol 2.1

The wire protocol between the brain (`bodyd`, Python, on the Raspberry Pi) and the safety controller
("the spine", C++ on the RP2350). The spine owns every motor and enforces every limit by itself; the
brain asks, the spine decides.

How to read this document:

- "Must" marks a requirement that the conformance checklist (section 16) tests.
- `messages.json` is normative for the layout of every message (ids, fields, types, ranges, enums, bit
  numbers). `MESSAGES.md` is the same catalogue as tables. This document is normative for behaviour.
- `limits.json` is normative for every limit and timing number. Numbers quoted here are the values in
  the current `limits.json` (generated from `design/spec.json`); if they ever disagree, `limits.json` wins.
  A name in `code font` such as `heartbeat_lost_ms` is a key in `limits.json` (blocks `motion`, `link`,
  `reflex`, `safety`, `poses`, `rules`).
- `vectors.json` holds 379 golden frames, streams, envelope cases, identity images, version, checksum,
  wheel-check and cliff cases and behaviour scenarios; `ref_codec.py` is the reference codec.
- Nothing here has been run on hardware. Section 17 lists what the spec left open and what was decided;
  section 19 settles the questions I-1 to I-11 that the integration run raised.
- Revision B of the design (protocol 2.0) is listed change by change in `CHANGES_REVB.md`. Revision C
  (protocol 2.1) is described section by section below; section 5.1 says why it is a minor step.
  The `rules` and `limits_ext` blocks of `limits.json` hold the revision C figures.

## 1. Terms

| Term | Meaning |
|---|---|
| brain | The Raspberry Pi. `bodyd` is the only program that opens this link |
| spine | The RP2350 safety controller |
| host build | The spine firmware compiled for Linux; it serves the same byte stream over TCP (section 18) |
| tick | One control period: `loop_period_ms` = 5 ms (200 Hz). Every timer in this document is checked once per tick, so every time limit is met within +5 ms |
| link up | HELLO was answered with result OK and no link-loss condition has occurred since (section 11.1) |
| resource | One of eight things a command can move: N1, N2, H1, H2, H3, T1, HIPS, WHEELS (bits 0 to 7 of `resource_mask`) |
| lease | Permission to move a resource for at most `lease_max_ms` = 2000 ms (section 11.2) |
| intent | The promise that somebody still wants a running motion; lasts at most `intent_ttl_max_ms` = 250 ms (section 11.3) |
| reflex | Something the spine does without being asked (section 13) |
| reflex sit | The spine's own sit sequence (section 13.1) |

Joint order on the wire, everywhere: index 0 N1, 1 N2, 2 H1, 3 H2, 4 H3, 5 T1, 6 HL, 7 HR. HL and HR
are one resource, HIPS: they always move together. C1 (the crest) has no motor and is not on this link.

Frame and signs: x forward, y to the robot's left, z up. Joint angles use the zero and the positive
direction written for each joint in `spec.json` `joints[].zero` (for example H2 positive looks up, hips
positive lower the wheel). Yaw and turn are positive to the left (counter-clockwise seen from above).
Body pitch is positive chest-up, body roll positive left side up.

## 2. Transport and electrical assumptions

1. **Physical link.** USB 2.0 full speed, CDC-ACM class: the Pi is the host, the spine is the device. It
   appears on the Pi as a serial device (`/dev/ttyACM*`). The baud rate setting is ignored. The brain
   must open it raw: 8 data bits, no parity, no flow control, no echo, no line-ending translation.
2. **Byte stream.** The link carries only the frames of section 3, in both directions. No console text;
   the spine uses the LOG message instead.
3. **Brain-alive line.** One wire from a Pi GPIO to a spine input, 3.3 V logic, active high, pulled
   down at the spine. `bodyd` drives it high before it sends HELLO and holds it high while it runs. The
   line must fall when `bodyd` exits or the Pi resets (request the GPIO through the kernel character
   device, so the kernel releases it when the process dies). Low for `brain_alive_low_ms` = 20 ms is a
   link loss (section 11.1). The pin numbers are not fixed by the spec.
   In a development build with the jumper fitted (`build_flags` DEV_BUILD and DEV_JUMPER) the line
   is ignored and counts as high. In the host build it is simulated: high unless SIM_INPUT says
   otherwise (section 18).
4. **Power.** The spine does not depend on USB for power. Unplugging USB is not a reset; it is seen
   as a lost heartbeat.
5. **Host build.** TCP, one client at a time, default `127.0.0.1:27182`. Same bytes. Closing the
   connection is a link loss at once. Both ends set TCP_NODELAY.
6. **Client transport names.** A client must accept two forms: a serial device path (any string that
   starts with `/`, for example `/dev/ttyACM0`), and `tcp://host:port` (the port may be left out and
   then defaults to 27182; `tcp://[::1]:27182` for an IPv6 literal). `ref_codec.parse_transport_url`
   implements this.
7. **Writes.** Each side writes a whole frame, delimiter included, in one write call. The spine never
   sends part of a frame: if its transmit buffer has no room for a whole frame, it drops the frame,
   and it never waits on a write. If there has been no room for `rules.transmit_blocked_ms` = 100 ms
   the spine treats it as a lost link (R17, reason LINK_LOST, reflex sit; spec
   `brain_heartbeat.transmit_rule`).
   It drops STATE and SENSORS first, then LOG, and never drops a response or an EVENT unless the
   buffer is full of responses and events.

## 3. Framing

### 3.1 Raw frame

```
+----+-----+------------------+--------+--------+
| id | seq | payload          | crc lo | crc hi |
| u8 | u8  | 0 to 120 bytes   | u8     | u8     |
+----+-----+------------------+--------+--------+
```

- `id`: message id. `seq`: sequence number (section 6).
- The payload length is not sent; it is the frame length minus 4. Each message has a fixed payload
  length, except LOG (1 to 101 bytes).
- Largest payload 120 bytes; largest raw frame 124 bytes; smallest raw frame 4 bytes.

### 3.2 Checksum

CRC-16/CCITT-FALSE over `id`, `seq` and the payload, before stuffing:

| Parameter | Value |
|---|---|
| Width | 16 bits |
| Polynomial | 0x1021 (x^16 + x^12 + x^5 + 1) |
| Initial value | 0xFFFF |
| Bit order | Most significant bit of each byte first; no input reflection, no output reflection |
| Final XOR | 0x0000 |
| Check value | CRC of the nine ASCII bytes `123456789` is 0x29B1 |
| On the wire | Low byte first, then high byte (little-endian, like every other integer) |

```c
uint16_t crc16(const uint8_t *p, size_t n) {
    uint16_t crc = 0xFFFF;
    while (n--) {
        crc ^= (uint16_t)(*p++) << 8;
        for (int i = 0; i < 8; i++)
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
    }
    return crc;
}
```

The receiver computes the CRC of the received `id`, `seq` and payload and compares it with the two
received bytes. (Because the CRC is sent low byte first, running the CRC over the whole frame does not
give zero. Do not use that shortcut.)

### 3.3 Byte stuffing

Consistent Overhead Byte Stuffing (COBS), then one 0x00 byte as the frame delimiter. 0x00 never
appears inside a stuffed frame.

Encoding: cut the raw frame at every 0x00 byte. This gives one or more pieces (a piece may be empty;
a raw frame with k zero bytes gives k + 1 pieces). For each piece send one code byte equal to the
piece length plus 1, then the piece. Then send 0x00.

Decoding: read a code byte c (it is never 0). Copy the next c - 1 bytes. If any bytes remain after
them, append one 0x00 and repeat with the next code byte. A code byte that asks for more bytes than
remain is a stuffing error.

Because a raw frame is at most 124 bytes, no piece is longer than 124 bytes, so the code byte 0xFF
and the block-splitting rule of general COBS never occur, and stuffing always adds exactly one byte.

### 3.4 Sizes

| Quantity | Bytes |
|---|---|
| Largest payload | 120 |
| Largest raw frame (id, seq, payload, CRC) | 124 |
| Largest stuffed frame | 125 |
| Largest frame on the wire, with delimiter | 126 |
| Smallest frame on the wire (no payload) | 6 |

A receiver needs a 125-byte buffer and no more.

### 3.5 Receiving, and the order of checks

The receiver collects bytes until a 0x00 arrives, then applies these checks in this order. The first
one that fails names the error. The names are `ref_codec.ERROR_CODES`.

| # | Check | Error | Spine does | Brain does |
|---|---|---|---|---|
| 1 | A 126th non-zero byte arrives with no delimiter | OVERSIZE | Report once; discard everything up to and including the next 0x00 | Same |
| 2 | Zero bytes between two delimiters | none | Ignore; not an error | Ignore |
| 3 | COBS decoding fails | STUFFING | Drop | Drop |
| 4 | Fewer than 4 raw bytes | TOO_SHORT | Drop | Drop |
| 5 | CRC differs | CRC | Drop | Drop |
| 6 | `id` is not in the catalogue | UNKNOWN_ID | Answer ACK, result ERR_UNKNOWN_ID, `cmd_id` = the id, detail 0 | Drop |
| 7 | `id` belongs to the other direction | WRONG_DIRECTION | Answer as for 6 | Drop |
| 8 | Payload length is not one the message allows | BAD_LENGTH | Answer ACK, result ERR_BAD_LENGTH, detail = the payload length received | Drop |

- "Drop" means: no answer, and add 1 to the receive error counter. The spine reports its counter in
  STATUS `rx_errors` (it stops at 65535). Errors 1, 3, 4 and 5 count; 6, 7 and 8 do not.
- A HEARTBEAT with a wrong length is answered as in row 8 and does not reset the heartbeat timer.
- There is no inter-byte time-out. A partial frame waits for its delimiter for as long as it takes.
  To flush whatever the other side may have buffered, the brain sends one 0x00 before its first HELLO.
- TRUNCATED is used only by `ref_codec.decode()` when it is given a buffer with no delimiter; it
  cannot happen in a stream.
- After any error the receiver carries on with the next frame. No error closes the link.

### 3.6 Worked examples

**HELLO, seq 1, protocol 2.1** (vector `hello_v2_1`):

| Step | Bytes (hex) |
|---|---|
| id, seq, payload (`proto_major` 2, `proto_minor` 1) | `01 01 02 01` |
| CRC-16 of those four bytes | 0xB307 |
| Raw frame, CRC low byte first | `01 01 02 01 07 B3` |
| No zero byte: one piece of six bytes | |
| Stuffed: code 07, piece | `07 01 01 02 01 07 B3` |
| On the wire, with delimiter | `07 01 01 02 01 07 B3 00` |

The protocol 2.0 HELLO (vector `hello_v2_0_old_brain`, payload `02 00`, CRC 0xA326) has a zero in the
payload: raw `01 01 02 00 26 A3`, pieces `01 01 02` and `26 A3`, on the wire `04 01 01 02 03 26 A3 00`.

**LIGHTS, seq 26, everything zero** (vector `lights_off`), to show runs of zeros:

| Step | Bytes (hex) |
|---|---|
| id, seq, six payload bytes | `19 1A 00 00 00 00 00 00` |
| CRC-16 | 0x91B6 |
| Raw frame | `19 1A 00 00 00 00 00 00 B6 91` |
| Pieces: `19 1A`, five empty pieces, `B6 91` | |
| On the wire | `03 19 1A 01 01 01 01 01 03 B6 91 00` |

**ACK, seq 6, for LEASE (0x10), result OK** (vector `ack_ok`): raw `80 06 10 00 00 00 12 0C`, on the
wire `04 80 06 10 01 01 03 12 0C 00`.

## 4. Types and byte order

- Integer types: `u8`, `i8`, `u16`, `i16`, `u32`, `i32`. Little-endian. Signed values are two's
  complement. There is no floating point on the wire and no padding. Fields follow each other in
  catalogue order.
- An array (`count` in the catalogue) is that many values one after another.
- `text` appears only as the last field of LOG: printable ASCII 0x20 to 0x7E, no terminator; its
  length is the rest of the payload.
- Units: the catalogue gives `unit` and `scale` for every field; physical value = raw value x scale.
  Angles are in hundredths of a degree (`_cdeg`), lengths in mm, speeds in mm/s, times in ms, voltages
  in mV, temperatures in whole degrees C.
- Bit fields: bit 0 is the least significant bit. Bits the catalogue does not name must be sent as 0.
- `range` in the catalogue is in raw units and inclusive. The spine refuses a command with any field
  outside its range (ERR_RANGE); it never "corrects" such a value. The brain must tolerate enum
  values and bits it does not know in frames from the spine (a newer minor version may add some).

## 5. Versions and the hello exchange

### 5.1 Version rule

The protocol version is `major.minor`, now 2.1. Within one major version a later minor version adds
message ids, enum values and bits in positions that were unused. Different major versions do not talk
to each other. A minor version that must change an existing payload raises `proto_minor_min` (a
constant in `messages.json`, now 1): the spine refuses a HELLO whose minor is below it with
ERR_VERSION, exactly as for a different major, so two programs that would read a payload differently
never bring a link up.

Why revision C is 2.1 and not 3.0, and why it still refuses 2.0 brains:

1. Revision C adds ids (GET_LIMITS_EXT 0x07, LIMITS_EXT 0x86, SIM_STATUS 0xF0), enum values (results
   ERR_REVERSE_NOT_RETRACE; reasons CLIFF_SIDE, RETRACE_LIMIT, SLOPE_MODE; `stop_kind`), and bits
   (inhibit SLOPE_MODE 17; `cliff_sensors` SIDE_LEFT 4, SIDE_RIGHT 5). Those alone are a minor step.
2. It also lengthens three existing payloads: HELLO_ACK 27 to 31 bytes (`limits_ext_crc32` appended),
   SENSORS 35 to 37 and SIM_INPUT 16 to 20 (six cliff readings instead of four; SIM_INPUT also gains
   `stalled` and `cliff_stale`). Every old field keeps its offset; the new bytes are at the end of
   HELLO_ACK and SIM_INPUT, and the two side readings follow the four old ones inside `cliff_mm`.
3. The refusal rules changed (wheels only standing, reverse only as a retrace, slope mode). A 2.0
   brain would read ERR_POSTURE on a wheel command or ERR_REVERSE_NOT_RETRACE (0x20, unknown to it)
   as a fault. So `proto_minor_min` is 1: a 2.0 brain and a 2.1 spine never bring the link up, and the
   safe thing happens (section 5.3). The major stays 2 because nothing a 2.0 program already parses
   moved: a 2.1 brain still decodes every 2.0 field at the same offset, which is what lets it
   recognise a 2.0 spine and refuse it by name instead of failing on garbage.

Kept for the record:

Why revision B is 2.0 and not 1.1:

1. The payloads of STATE and STATUS changed: `inhibit` grew from u16 to u32 (STATE 47 to 49 bytes,
   STATUS 48 to 50 bytes), because the new SLOPE bit needed a sixteenth inhibit bit. A minor version
   may not change an existing payload.
2. The meaning of an existing field changed: `limits_crc32` now also covers the new SAFETY_LIMITS
   payload (section 9.3), and the bit number of BOOTING moved from 15 to 16.
3. Safety: a 1.x spine has no envelope check, no slope rule, a 90 deg/s yaw cap and 350 mm/s speed
   cap. A brain built for revision B must never drive it as if it had them, and a 1.x brain must not
   drive a revision B spine whose posture and refusal codes it cannot read. ERR_VERSION (section 5.2)
   guarantees both; a minor step would have let them talk.

### 5.2 Exchange

1. The brain raises the brain-alive line, sends one 0x00, then HELLO with the version it implements.
2. The spine answers within `ack_deadline_ms` = 20 ms:
   - in BOOT: ACK with result ERR_STATE, detail 0 (section 7.3, check C1);
   - otherwise HELLO_ACK.
3. The brain repeats HELLO every `hello_retry_ms` = 250 ms until a HELLO_ACK arrives, including
   while it gets ACK ERR_STATE (section 19, I-8). HELLO is the only command retried without limit.

HELLO_ACK always carries the full report, whatever its `result`:

| Field | Content |
|---|---|
| `result` | OK: the link is now up. ERR_VERSION: the major versions differ, or the brain's minor is below `proto_minor_min` (1); the link stays down. ERR_NO_LINK: the brain-alive line is low; the link stays down |
| `proto_major`, `proto_minor` | The version the spine implements |
| `fw_major`, `fw_minor`, `fw_patch` | Firmware version |
| `build_flags` | DEV_BUILD, DEV_JUMPER (jumper fitted, read at boot), HOST_BUILD |
| `body_type` | From the keel identity chip, read once in BOOT: 0 NONE, 1 GLIDE, 2 WADE, 255 UNKNOWN |
| `identity_status` | OK; NOT_PRESENT (the BODY_PRESENT pin is not grounded: `body_type` 0); READ_ERROR (no answer from the memory at I2C 0x50), BAD_CHECKSUM, UNKNOWN_TYPE (checksum good, type code not 0x01 or 0x02): `body_type` 255 for these three |
| `body_hw_rev`, `body_serial` | From the chip; zero unless `identity_status` is OK |
| `limits_crc32` | Checksum of the limit table in force (section 9.3) |
| `uptime_ms`, `reset_reason` | Time since the spine booted, and why it booted |
| `limits_ext_crc32` | Checksum of the limit table and every extended figure (section 9.5); new in 2.1, the last 4 bytes |

When the link comes up the spine: clears its duplicate cache (section 6.3); sets the counters of
STATE, SENSORS, EVENT and LOG to 0; starts the heartbeat timer as if a HEARTBEAT had just arrived;
starts sending STATE and SENSORS.

A HELLO that arrives while the link is up is a restart: the spine first does everything it does for
a lost link (section 13, row R17, reason LINK_LOST), then answers and brings the link up again. The
reflex sit keeps running; until it ends, commands for the hips and wheels get ERR_BUSY.

After HELLO_ACK OK the brain should read the limits (GET_JOINT_LIMITS for joints 0 to 7, then
GET_MOTION_LIMITS, then GET_SAFETY_LIMITS, then GET_LIMITS_EXT for pages 0 to 5) and check them
against `limits_crc32` and `limits_ext_crc32`. If either checksum differs from the one the brain
computes from its own `limits.json`, the brain takes no lease on the wheels, hips or neck: it refuses
every motion tool, keeps the eyes, lights and voice, tells the owner in one sentence that the body's
safety settings do not match its own, and logs both checksums and the build identity (spec
`realtime_controller.limits_checksum.on_mismatch`). The spine is not changed by a mismatch.

### 5.3 Old and new programs at HELLO

What each mix does, so that no mix can drive the robot with rules the other side does not hold
(vectors `version_*`, `scn_c_old_brain_hello`):

| Brain | Spine | At HELLO | Result |
|---|---|---|---|
| 2.1 | 2.1 | HELLO_ACK OK, 31 bytes | Link up; the brain checks both checksums (section 9.5) before it takes any lease |
| 2.0 (old) | 2.1 (new) | The spine answers HELLO_ACK ERR_VERSION (minor 0 is below `proto_minor_min`), 31 bytes | The link stays down. The 2.0 brain drops the 31-byte HELLO_ACK as BAD_LENGTH and keeps repeating HELLO every `hello_retry_ms` = 250 ms; the spine keeps answering ERR_VERSION. The robot stays seated (SAFE_SIT) and never moves; no telemetry flows. Update the brain |
| 2.1 (new) | 2.0 (old) | The 2.0 spine answers HELLO_ACK OK, 27 bytes (no `limits_ext_crc32`) | The 2.1 brain recognises the 27-byte HELLO_ACK as a 2.0 spine (`ref_codec.brain_hello_ack_verdict`: OLD_SPINE; vector `bad_length_hello_ack_from_2_0_spine`), stops sending HELLO and HEARTBEAT, sends nothing else, and refuses to run. The 2.0 spine loses the heartbeat after `heartbeat_lost_ms` = 100 ms and sits (R17). Update the spine |
| 1.x | 2.1 | HELLO_ACK ERR_VERSION | As for 2.0: the link stays down |

A 2.1 brain never sends a revision C command to a 2.0 spine, and a 2.0 brain never gets a link to a
2.1 spine, so neither side ever acts on a field it would read differently.

## 6. Sequence numbers, acknowledgements, retries

### 6.1 Sequence numbers

`seq` is one byte and wraps from 255 to 0.

- The brain keeps two counters. The **command counter** numbers every new command whose catalogue
  entry has `retry: true`; it goes up by one for each new command and a retry reuses the number. The
  **stream counter** numbers HEARTBEAT, RENEW and WHEEL_VELOCITY frames (`retry: false`) and goes up
  by one per frame.
- The spine copies the `seq` of a command into its response. For ACK it also copies the command id
  into `cmd_id`. The brain matches a response to a command by response id, `seq` and (for ACK) `cmd_id`.
- The spine keeps one counter for each of STATE, SENSORS, EVENT and LOG. Each starts at 0 when the
  link comes up and goes up by one per frame of that id, including frames it had to drop for lack of
  buffer room. A gap tells the brain something was lost. If the gap is in EVENT, the brain sends
  GET_STATUS to catch up.

### 6.2 Acknowledgement and retry

- Every command gets exactly one response: the one named in its `response` key (ACK, HELLO_ACK,
  STATUS, JOINT_LIMITS, MOTION_LIMITS or SAFETY_LIMITS), or an ACK carrying an error result.
  HEARTBEAT gets none.
- The spine must put the response in its transmit buffer within `ack_deadline_ms` = 20 ms of
  receiving the command's delimiter. ACK means "accepted, started" or "refused"; it never waits for a
  motion to finish. Completion is reported by an EVENT (section 10.3).
- The brain waits `ack_timeout_ms` = 50 ms from writing the command. With no response it sends the
  same bytes again, at most `max_retries` = 2 times (three attempts in all).
- Stop-and-wait: the brain has at most one `retry: true` command waiting for its response.
  HEARTBEAT, RENEW and WHEEL_VELOCITY may be sent at any time. STOP may be sent at any time too; if
  another command was waiting, the brain gives that command up and must not retry it afterwards.
- RENEW and WHEEL_VELOCITY are never retried: the next periodic frame replaces a lost one.
- Link failure: if a command gets no response after three attempts, or three RENEW or
  WHEEL_VELOCITY frames in a row get no ACK, the brain stops sending HEARTBEAT (the spine then makes
  the robot safe by itself within its own deadlines) and starts again with HELLO.
- Unsolicited frames (STATE, SENSORS, EVENT, LOG) are never acknowledged and never repeated.

### 6.3 Duplicates

The spine keeps one entry: the id, `seq`, payload and response of the most recent `retry: true`
command it answered, and the time it arrived. A command is a duplicate when all of these hold:

- its catalogue entry has `retry: true`, and it is not HELLO, GET_STATUS, GET_JOINT_LIMITS,
  GET_MOTION_LIMITS or GET_SAFETY_LIMITS (those five are always executed afresh);
- its id, `seq` and payload bytes are all equal to the entry's;
- it arrives within `dup_window_ms` = 500 ms of the entry's command.

For a duplicate the spine sends the stored response again and does nothing else. The entry is cleared
when the link comes up and when it is lost.

## 7. Results and command checks

### 7.1 Result codes

| Code | Name | Meaning | `detail` |
|---|---|---|---|
| 0x00 | OK | Accepted as sent | 0 |
| 0x01 | OK_CLAMPED | Accepted; something was reduced to the limit in force | Section 7.2 |
| 0x10 | ERR_NO_LINK | The command needs the link and the link is down. In HELLO_ACK: the brain-alive line is low | 0 |
| 0x11 | ERR_VERSION | Only in HELLO_ACK: major versions differ, or the brain's minor is below `proto_minor_min` | - |
| 0x12 | ERR_RANGE | A field is outside its catalogue range, or a cross-field rule is broken | 1-based index of the first offending field |
| 0x13 | ERR_STATE | The command is not accepted in this state | The state (enum `state`) |
| 0x14 | ERR_INHIBIT | An inhibit condition blocks this command | The inhibit bits that block it |
| 0x15 | ERR_NO_LEASE | A resource the command needs has no lease | The resources without a lease |
| 0x16 | ERR_BUSY | A reflex sequence holds a resource the command needs (C11), or an emergency wheel stop is running (C13) | The resources held; for C13, 0x80 (WHEELS) |
| 0x17 | ERR_UNSUPPORTED_BODY | The identified body cannot do this | `body_type` |
| 0x18 | ERR_DEV_ONLY | Needs a development build with the jumper fitted (DEV_HIP_MOVE; KNOCK while the knock is bench-gated off, `rules.knock_enabled` = 0), or the host build (SIM_INPUT) | 0 |
| 0x19 | ERR_FAULT_ACTIVE | A latched fault blocks this command; for FAULT_CLEAR, some named faults could not be cleared | The latched fault bits; for FAULT_CLEAR, the named bits still latched |
| 0x1A | ERR_POSTURE | Wrong posture for this command: WHEEL_MOVE or WHEEL_VELOCITY outside STAND; POSTURE TALL in slope mode; KNOCK not seated | The present posture (enum `posture`) |
| 0x1B | ERR_NO_SURFACE | KNOCK: the depth sensor shows no surface in reach | The depth reading in mm (65535 = none) |
| 0x1C | ERR_BAD_LENGTH | Wrong payload length | The payload length received |
| 0x1D | ERR_UNKNOWN_ID | The id is not a brain-to-spine message | 0 |
| 0x1E | ERR_INTERNAL | The spine could not process the command | 0 |
| 0x1F | ERR_OUT_OF_ENVELOPE | JOINT_MOVE: the target, or the present position, is outside the neck and head envelope (C14, section 8.12) | `envelope_violation` bits |
| 0x20 | ERR_REVERSE_NOT_RETRACE | WHEEL_MOVE or WHEEL_VELOCITY: a reverse that is not a retrace (C9a, section 13.4): it turns, or it is longer than the retrace allowance, or there is no allowance | The retrace allowance left, in mm |

### 7.2 `detail` for OK_CLAMPED

| Command | Bit field | Bits |
|---|---|---|
| JOINT_MOVE | `clamp_detail_joints` | 0 to 5: that joint's target was moved to its soft limit. 8 DURATION: the move takes longer than asked because of a speed cap |
| WHEEL_MOVE, WHEEL_VELOCITY | `clamp_detail_wheels` | 0 SPEED: the speed asked is above the cap in force (direction, floor confirmation, arc, slope mode). 1 YAW_RATE: the turn rate asked is above the cap in force (turn on the spot, arc, slope mode) |
| DEV_HIP_MOVE | `clamp_detail_hips` | 0 LEFT, 1 RIGHT: target moved to the soft limit. 8 DURATION |

No other command returns OK_CLAMPED. Caps can fall while a motion runs (floor no longer confirmed,
thermal step SLOW, slope mode); the spine then applies the lower cap without a message.

### 7.3 The order of checks on a command

After the frame checks of section 3.5 and the duplicate rule of section 6.3, the spine applies these
checks in this order and answers with the first that fails. A refused command changes nothing: it
starts no motion, refreshes no intent and resets no timer.

| # | Check | Result |
|---|---|---|
| C1 | State is BOOT and the command is not GET_STATUS | ERR_STATE, detail 0 |
| C2 | `needs_link` is true and the link is down | ERR_NO_LINK |
| C3 | A field is out of range, or a cross-field rule of section 8 is broken | ERR_RANGE |
| C4 | DEV_HIP_MOVE without DEV_BUILD and DEV_JUMPER; SIM_INPUT outside the host build; KNOCK while `rules.knock_enabled` = 0, outside the host build and without DEV_BUILD and DEV_JUMPER | ERR_DEV_ONLY |
| C5 | The command needs a GLIDE body (column "Needs GLIDE" below) and `body_type` is not GLIDE | ERR_UNSUPPORTED_BODY |
| C6 | Motion command and any fault is latched | ERR_FAULT_ACTIVE |
| C7 | LEASE and the state is not READY, MOVING or DOCKED | ERR_STATE |
| C8 | Motion command and a blocking inhibit bit is set (table below) | ERR_INHIBIT |
| C9 | Motion command in the wrong posture (table below), or POSTURE TALL while slope mode is on (section 13.3) | ERR_POSTURE, detail = the present posture |
| C9a | WHEEL_MOVE with `distance_mm` < 0 and (`turn_cdeg` not 0, or -`distance_mm` above the retrace allowance); WHEEL_VELOCITY with `v_mm_s` < 0 and (`yaw_rate_cdps` not 0, or no allowance) (section 13.4) | ERR_REVERSE_NOT_RETRACE, detail = allowance left in mm |
| C10 | Motion command and a needed resource has no unexpired lease | ERR_NO_LEASE |
| C11 | Motion command and a needed resource is held by a reflex sequence | ERR_BUSY |
| C12 | KNOCK and the depth sensor does not show a surface at least `knock_surface_min_mm` = 150 mm ahead of the bow and within `knock_reach_tolerance_mm` = 10 mm of the knock pose's reach (section 8.7) | ERR_NO_SURFACE |
| C13 | An emergency wheel stop is running (section 8.1) and the command is a JOINT_MOVE naming any of N1, N2, H1, H2, H3, a KNOCK, or a POSTURE TUCK, PREEN_LEFT or PREEN_RIGHT | ERR_BUSY, detail 0x80 |
| C14 | JOINT_MOVE naming any of N1, N2, H1, H2, H3, without DEV_BUILD and DEV_JUMPER both set, and the present commanded point or the new end point is outside the envelope (section 8.12) | ERR_OUT_OF_ENVELOPE |

"Motion command" means JOINT_MOVE, POSTURE, WHEEL_MOVE, WHEEL_VELOCITY, KNOCK and DEV_HIP_MOVE.

Inhibit bit SLOPE_MODE (17) is a status flag and blocks nothing through C8. A wheel command accepted
within `rules.wheel_start_settle_ms` = 200 ms of power-up, a set-down (HELD cleared), a body change or
the end of a hip move is not refused: it is answered as usual and the wheels start when the settle
time has passed (spec `wheels.slope_mode.entry_rule`); its intent runs from acceptance as always.
`ref_codec.wheel_command_check` is the reference for C8, C9, C9a and the caps; the `wheel_check`
vectors pin it.

| Command | Resources it uses (C11) | Leases it needs (C10) | Needs GLIDE (C5) | Blocking inhibit bits (C8) | Posture (C9) |
|---|---|---|---|---|---|
| JOINT_MOVE | The joints in `mask` | The same | no | HELD | any |
| POSTURE SIT | HIPS, WHEELS | none | no | HELD | any |
| POSTURE STAND, TALL | HIPS, WHEELS | HIPS, WHEELS | yes | HELD, TILT, SLOPE, BACK_TOUCH, HATCH_OPEN, THERMAL_SIT; BATTERY_LOW unless flag DOCK_APPROACH; ON_PAD unless flag LEAVE_DOCK | any |
| POSTURE TUCK, PREEN_LEFT, PREEN_RIGHT | HIPS, WHEELS, N1, N2, H1, H2, H3 | N1, N2, H1, H2, H3 | no | HELD | any |
| WHEEL_MOVE, WHEEL_VELOCITY | WHEELS | WHEELS | yes | HELD, TILT, SLOPE, BACK_TOUCH, HATCH_OPEN, THERMAL_SIT; BATTERY_LOW unless flag DOCK_APPROACH; ON_PAD unless flag LEAVE_DOCK; and by direction: forward (distance > 0 or v > 0) is blocked by CLIFF_BOW and BUMPER; reverse (distance < 0 or v < 0) and any turn (turn or yaw rate not 0) are blocked by CLIFF_STERN. A side-row cliff sets both (section 13.5), so it blocks every wheel command | STAND only (revision C, spec `wheels.travel_poses`) |
| KNOCK | N1, N2, H1, H2, H3 | The same | no | HELD | SIT |
| DEV_HIP_MOVE | HIPS, WHEELS | HIPS, WHEELS | yes | HELD, TILT, BACK_TOUCH, HATCH_OPEN, THERMAL_SIT, BATTERY_LOW, ON_PAD | any |

POSTURE SIT uses N1, N2, H1, H2, H3 as well when the posture is TUCK, PREEN_LEFT or PREEN_RIGHT (it
brings the neck back to rest, section 8.4), still with no lease.

On a body that is not GLIDE the posture is always SIT (or TUCK, PREEN_LEFT, PREEN_RIGHT), POSTURE SIT
succeeds at once, and POSTURE TUCK, PREEN_LEFT and PREEN_RIGHT move the neck only.

What each state lets through (a summary of the checks above; "checks" means C3 to C12 decide):

| Command | BOOT | SAFE_SIT | READY, MOVING | DOCKED | HELD | FAULT, ESTOP |
|---|---|---|---|---|---|---|
| GET_STATUS | answered | answered | answered | answered | answered | answered |
| HELLO, GET_JOINT_LIMITS, GET_MOTION_LIMITS, GET_SAFETY_LIMITS, GET_LIMITS_EXT, SIM_INPUT | ERR_STATE | answered | answered | answered | answered | answered |
| STOP | ERR_STATE | OK | OK | OK | OK | OK |
| HEARTBEAT | ignored | ignored | resets the timer | resets the timer | resets the timer if the link is up | resets the timer if the link is up |
| LEASE | ERR_STATE | ERR_NO_LINK | checks | checks | ERR_STATE | ERR_STATE |
| RENEW, HALT, LIGHTS, FAULT_CLEAR | ERR_STATE | ERR_NO_LINK | checks | checks | checks if the link is up | checks if the link is up |
| Motion commands | ERR_STATE | ERR_NO_LINK | checks | checks (ON_PAD) | ERR_INHIBIT (HELD) | ERR_FAULT_ACTIVE |

(In HELD, FAULT and ESTOP the link may be up or down; when it is down, C2 answers ERR_NO_LINK first.)

The state is recomputed right after each accepted command, in the same tick, so a STATE_CHANGE that a
command causes follows that command's response (section 19, I-1).

## 8. Message catalogue and what each command does

| Id | Name | Direction | Payload bytes | Response | Needs link | Retried |
|---|---|---|---|---|---|---|
| 0x01 | HELLO | brain to spine | 2 | HELLO_ACK | no | yes |
| 0x02 | HEARTBEAT | brain to spine | 0 | - | yes | no |
| 0x03 | GET_STATUS | brain to spine | 0 | STATUS | no | yes |
| 0x04 | GET_JOINT_LIMITS | brain to spine | 1 | JOINT_LIMITS | no | yes |
| 0x05 | GET_MOTION_LIMITS | brain to spine | 0 | MOTION_LIMITS | no | yes |
| 0x06 | GET_SAFETY_LIMITS | brain to spine | 0 | SAFETY_LIMITS | no | yes |
| 0x07 | GET_LIMITS_EXT | brain to spine | 1 | LIMITS_EXT | no | yes |
| 0x10 | LEASE | brain to spine | 3 | ACK | yes | yes |
| 0x11 | RENEW | brain to spine | 2 | ACK | yes | no |
| 0x12 | JOINT_MOVE | brain to spine | 17 | ACK | yes | yes |
| 0x13 | POSTURE | brain to spine | 3 | ACK | yes | yes |
| 0x14 | WHEEL_MOVE | brain to spine | 9 | ACK | yes | yes |
| 0x15 | WHEEL_VELOCITY | brain to spine | 6 | ACK | yes | no |
| 0x16 | KNOCK | brain to spine | 2 | ACK | yes | yes |
| 0x17 | HALT | brain to spine | 1 | ACK | yes | yes |
| 0x18 | STOP | brain to spine | 0 | ACK | no | yes |
| 0x19 | LIGHTS | brain to spine | 6 | ACK | yes | yes |
| 0x1A | FAULT_CLEAR | brain to spine | 2 | ACK | yes | yes |
| 0x1B | DEV_HIP_MOVE | brain to spine | 7 | ACK | yes | yes |
| 0x70 | SIM_INPUT | brain to spine | 20 | ACK | no | yes |
| 0x80 | ACK | spine to brain | 4 | - | - | - |
| 0x81 | HELLO_ACK | spine to brain | 31 | - | - | - |
| 0x82 | STATUS | spine to brain | 50 | - | - | - |
| 0x83 | JOINT_LIMITS | spine to brain | 18 | - | - | - |
| 0x84 | MOTION_LIMITS | spine to brain | 52 | - | - | - |
| 0x85 | SAFETY_LIMITS | spine to brain | 112 | - | - | - |
| 0x86 | LIMITS_EXT | spine to brain | 115 | - | - | - |
| 0xA0 | STATE | spine to brain | 49 | - | - | - |
| 0xA1 | SENSORS | spine to brain | 37 | - | - | - |
| 0xA2 | EVENT | spine to brain | 13 | - | - | - |
| 0xA3 | LOG | spine to brain | 1 to 101 | - | - | - |
| 0xF0 | SIM_STATUS | spine to brain | 48 | - | - | - |

Id ranges: 0x01 to 0x0F link and queries; 0x10 to 0x1F commands; 0x70 to 0x7F host-build and
development messages; 0x80 to 0x8F responses; 0xA0 to 0xAF unsolicited; 0xF0 to 0xFF host-build
telemetry (SIM_STATUS; real firmware never sends an id in this range). Brain-to-spine ids are below
0x80, spine-to-brain ids are 0x80 and above. Fields are in `messages.json` and `MESSAGES.md`.

What is not on this link: the eyes, the speech glow, the camera, the microphones and the crest
report belong to the head USB hub and the eye boards (spec: displays render "local"). The two
speculum light strips are on this link because the spec routes them "brain via spine". The three
privacy LEDs are hard-wired and nothing can command them.

### 8.1 Rules common to all motion

- A motion command that passes the checks starts at once and is answered OK or OK_CLAMPED.
- Every accepted motion command ends with one or more EVENT MOTION_END frames (section 10.3). Each
  resource the command started appears in exactly one of them. Resources that end in the same tick
  for the same reason share one event. This holds even when there was nothing to do (for example
  POSTURE SIT when already seated gives OK and then MOTION_END with reason DONE at once).
- A new motion command takes over the resources it uses from whatever was running on them. The old
  command gets MOTION_END with reason SUPERSEDED for those resources and carries on with any others.
  When a new wheel motion takes over the wheels, the part of the old motion that the new one does not
  keep (a turn the other way, a speed it does not ask for) is braked first, then the new motion speeds
  up (the row "Superseded" in the table below; section 19, I-9).
- A motion ends early, with the reason shown, on: intent expiry (INTENT_EXPIRED), lease expiry
  (LEASE_EXPIRED), HALT (HALTED), STOP (STOPPED), a lost link (LINK_LOST), a fault (FAULT or ESTOP)
  or a reflex (the reflex's reason).
- How a resource stops when its motion ends early: a joint stops within one tick and holds its
  commanded position; the wheels stop as the braking rules below say and then hold zero speed; the
  hips are covered in section 8.4.
- Braking (spec `wheels.brake_rule`). No wheel deceleration the spine commands is ever above
  `wheel_brake_mm_s2` = 2000 mm/s2, on any path, and in slope mode never above
  `rules.slope_mode_brake_mm_s2` = 1800 mm/s2 (every 2000 below reads 1800 then; section 13.3). There
  are three kinds of wheel stop, and a fourth the spine does not command:

  | Kind | When | Deceleration |
  |---|---|---|
  | Emergency stop | Every reflex of section 13.2 that stops the wheels (R10 to R16, R18, R24, R5 at step SIT, R22), every fault, STOP, a lost link (R17) | 2000 mm/s2 from the first tick |
  | Planned stop | HALT, INTENT_EXPIRED, LEASE_EXPIRED | Rises in a straight line from 0 to 2000 mm/s2 over `planned_stop_ramp_ms` = 200 ms, then stays at 2000 mm/s2 |
  | Planned slowing | The end of a WHEEL_MOVE; TRAVEL_CAP (section 8.6); RETRACE_LIMIT (section 13.4) | `wheel_accel_mm_s2` = 600 mm/s2 |
  | Superseded | A new WHEEL_MOVE or WHEEL_VELOCITY takes over a running wheel motion (section 19, I-9) | The part the new motion does not keep: at most 2000 mm/s2; the new motion then speeds up at no more than 600 mm/s2 |
  | Power cut | The stop button opens MOTOR_ENABLE in hardware (R21) | None: the hub motors lose power and the wheels coast (founder decision 38, safe answer kept; SIM_STATUS `stop_kind` POWER_CUT) |

  Losing floor confirmation while above `wheel_speed_fwd_mm_s` = 150 mm/s is not a stop: the speed
  is brought down to 150 mm/s at 2000 mm/s2 from the first tick, and the motion carries on (section 8.5).
  Slope mode starting while above its cap is not a stop either: the speed is brought down to
  `rules.slope_mode_speed_mm_s` = 120 mm/s at 1800 mm/s2.
  An emergency stop lasts from the tick it starts until the wheels are at rest, including any cliff
  back-off (section 13.2). While it lasts no new neck or head gesture starts (check C13); motions of
  N1 to H3 that were already running carry on.
- A joint with no motion running holds its last commanded position within its torque or current cap.
- At thermal step SLOW every joint speed cap, the hip pose rate, the wheel speed caps and the yaw
  rate caps are multiplied by `thermal_slow_pct` / 100 = 0.5. Reflex sits are not slowed.
- Wheels move only in STAND (spec `wheels.travel_poses`): straight, arcs, turning on the spot and the
  reflex back-off. In SIT, TALL or any other posture WHEEL_MOVE and WHEEL_VELOCITY are refused
  (ERR_POSTURE); the brain lowers TALL to STAND first (661 ms at the posture rate).
- Odometry (STATE `odom_x_mm`, `odom_y_mm`) and MOTION_END `a`, `b` count only wheel travel that a
  wheel command or a reflex back-off asked for. The wheel motion the spine makes during a posture
  change to keep the tyre contact in place is left out of both (section 19, I-3).

### 8.2 LEASE, RENEW, HALT, STOP

- **LEASE** (`mask`, `lease_ms`): for every resource in `mask`, the lease now ends `lease_ms` after
  the tick in which the command was accepted, replacing any earlier lease. Range 1 to 2000 ms; 2001
  is refused with ERR_RANGE, not shortened. A lease starts no motion.
- **RENEW** (`mask`, `ttl_ms`): for every resource in `mask` that has a motion running, the intent
  now ends `ttl_ms` after acceptance. Resources with no motion are skipped. It never touches a lease.
  The answer is OK even when nothing was renewed.
- **HALT** (`mask`): every named resource with a motion running stops as in section 8.1 (the hips
  stop where they are and hold) with reason HALTED, and the lease on every named resource is
  revoked. OK even when nothing was running. HALT does not interrupt a reflex sequence.
- **STOP**: every motion ends with reason STOPPED, every lease is revoked, core joints stop and hold
  where they are, and the spine runs a reflex sit. Needs no link and no lease. In HELD the sit waits
  until the robot is put down (section 13.1). In FAULT and ESTOP the answer is OK and nothing more
  can be done than the fault already did. The lights are not changed.

### 8.3 JOINT_MOVE

`mask` names joints among bits 0 to 5; `target_cdeg[6]` gives a target for each; `duration_ms` the
time to get there; `ttl_ms` the intent; `flags` bit 0 WORLD_HOLD.

Cross-field rules (ERR_RANGE): a target for a joint that is not in `mask` must be 0 (reported
against field 5); WORLD_HOLD needs H1, H2 and H3 all in `mask` (reported against field 2).

1. Each target is clamped to the joint's soft range `min_cdeg` to `max_cdeg` (clamp bits 0 to 5).
   Then check C14 (section 8.12) tests the clamped end point against the neck and head envelope; a
   point outside is refused, never moved into the envelope.
2. Each joint starts from its commanded position (from its measured position if it has none yet).
3. One duration T applies to all joints in the command: the largest of `duration_ms` and, for each
   joint, the distance to its target divided by its speed cap in force, rounded up to a whole tick.
   If T is longer than `duration_ms` and `duration_ms` is not 0, clamp bit 8 DURATION is set.
   `duration_ms` 0 means "as fast as the caps allow" and never sets the bit.
4. The commanded position of each joint moves in a straight line in time from start to target over T.
5. At T the command ends with MOTION_END reason DONE, unless WORLD_HOLD is set.
6. With WORLD_HOLD, from T onward the spine moves H1, H2 and H3 so that the head keeps the
   orientation in space it had at T, using the torso inertial sensor and the neck geometry, inside
   the soft ranges and speed caps (steady gaze, spec section 8.1). This part has no natural end: it
   runs until superseded, halted, or until its intent or lease runs out. Other joints in the same
   command finish at T as usual. WORLD_HOLD never takes the head out of the envelope: the per-tick
   guard of section 8.12 applies to it too.

The 60 deg/s head limit while a person is speaking is a `bodyd` rule; the spine does not know about speech.

### 8.4 POSTURE

`pose` SIT (0), STAND (1), TALL (2), TUCK (3), PREEN_LEFT (6) or PREEN_RIGHT (7); `flags`
DOCK_APPROACH (bit 0), LEAVE_DOCK (bit 1); `ttl_ms`. Pose values 4 and 5 are posture readings
(TRANSITION, UNKNOWN), not poses: a POSTURE with them is refused with ERR_RANGE, detail 1.

Hip targets come from `poses.hips`: sit -10.10 deg, stand 13.50 deg, tall 33.00 deg.

- **TALL in slope mode** is refused (ERR_POSTURE, detail = the present posture); slope mode starting
  in TALL lowers the robot to STAND (section 13.3). TALL clears the retrace allowance (section 13.4).
- **STAND, TALL**: the spine raises MOTOR_ENABLE if it is low, waits until both hip servos and both
  hub motors answer (at most 500 ms; otherwise fault SERVO_BUS or WHEEL_BUS), then moves both hips
  together at `hip_pose_rate_cdps` = 29.50 deg/s (0.8 s from sit to stand) to the target, controlling
  the wheels as the change needs. Going from SIT to TALL does not pause at the stand angle.
- **SIT**: the wheels brake to rest, the hips move to the sit angle at the same rate, and
  `motor_enable_off_after_sit_ms` = 200 ms later MOTOR_ENABLE goes low. The command ends then, not
  when the hips arrive: MOTION_END comes in the tick MOTOR_ENABLE goes low, and HIPS and WHEELS stay
  in `active_mask` until then (section 19, I-2). From stand that is 800 + 200 = 1000 ms. If the
  posture is TUCK, PREEN_LEFT or PREEN_RIGHT, SIT first brings N1 to H3 back to `safety.pose_rest_cdeg`
  along the straight line the posture came by, then sits.
- **TUCK, PREEN_LEFT, PREEN_RIGHT** (spine-owned postures, outside the envelope of section 8.12): the
  SIT sequence if not seated; then N1, N2, H1, H2, H3 move in one straight line, all joints arriving
  together at their speed caps, to `safety.pose_rest_cdeg` (skipped when already there); then in a
  second straight line to the pose (`safety.pose_tuck_cdeg`, `safety.pose_preen_left_cdeg`,
  `safety.pose_preen_right_cdeg`). The paths from rest to these poses are the ones checked in the CAD;
  no other path is used. From rest to preen_left takes 460 ms (N2, 68.30 deg at 150 deg/s, is the
  slowest joint).
- Leaving a spine-owned posture: only POSTURE SIT (no lease needed), STOP or a lost link (R17) take
  the neck back to rest. While the present point is outside the envelope a JOINT_MOVE naming N1 to H3
  is refused (ERR_OUT_OF_ENVELOPE, detail CURRENT_OUTSIDE); a JOINT_MOVE on T1 alone is accepted. A
  reflex does not move the neck out of a spine-owned posture except R17, which returns it along the
  same straight line.
- STAND, TALL and SIT never move a core joint (except SIT from a spine-owned posture, above). If
  WORLD_HOLD is running, it keeps the head level through the change.
- MOTION_END for a posture command has `a` = the posture reached; if the command was abandoned, `a` =
  the posture STATE reports in that tick (section 19, I-6).
- If the intent or the lease on HIPS or WHEELS runs out during a change to STAND or TALL, the spine
  abandons the change and runs a reflex sit (MOTION_END reason INTENT_EXPIRED or LEASE_EXPIRED). A
  change to SIT, once started, needs no renewal.
- HALT with HIPS during a change: the hips stop and hold where they are.

Posture reported in STATE and STATUS:

| Value | When |
|---|---|
| SIT | MOTOR_ENABLE is low, or the hips are within `hip_pose_tolerance_cdeg` = 3.00 deg of the sit angle and no posture sequence is running. Always, on a body that is not GLIDE |
| STAND, TALL | The hips are within the tolerance of that angle and no posture sequence is running |
| TUCK, PREEN_LEFT, PREEN_RIGHT | That POSTURE has finished, until the next accepted command or reflex that moves N1 to H3 |
| TRANSITION | A posture sequence or a reflex sit is running |
| UNKNOWN | None of the above (for example after HALT in mid-change, or after DEV_HIP_MOVE) |

While MOTOR_ENABLE is low the hip servos have no power and `joint_pos_cdeg` for HL and HR is 32767.

### 8.5 WHEEL_MOVE

Turn in place by `turn_cdeg`, then drive straight by `distance_mm` (either may be 0).

- Posture: STAND only (check C9). A negative `distance_mm` is a retrace (section 13.4): `turn_cdeg`
  must be 0 and the distance within the retrace allowance, or the command is refused with
  ERR_REVERSE_NOT_RETRACE (check C9a). There is no turn and reverse in one command.
- Speed: `speed_mm_s` is clamped to the cap in force for the direction of travel: forward
  `wheel_speed_fwd_mm_s` = 150 mm/s, or `wheel_speed_fwd_confirmed_mm_s` = 180 mm/s while the floor is
  confirmed (`io` bit FLOOR_CONFIRMED, below), or `rules.slope_mode_speed_mm_s` = 120 mm/s in slope mode
  (no boost); reverse `wheel_speed_rev_mm_s` = 50 mm/s. The turn on the spot is clamped to
  `yaw_rate_dps` = 50 deg/s (`rules.slope_mode_spin_dps` = 30 deg/s in slope mode). A field above the
  table value is refused (ERR_RANGE), so the most the wire can ask for is 180 mm/s and 50 deg/s.
- Floor confirmation (spec `wheels.floor_confirmation`): FLOOR_CONFIRMED is set only while the last
  `floor_frames` = 2 depth frames, each under `floor_frame_age_max_ms` = 100 ms old, both show flat
  floor (every zone within the smaller of `floor_tolerance_mm` = 10 mm and `floor_tolerance_permille`
  = 3 % of the range expected for the present pose) out to at least `floor_confirm_mm` = 300 mm
  ahead of the drive-wheel contact, and the two zones nearest the bow agree with the bow cliff
  sensors within `floor_bow_agree_mm` = 10 mm. When it clears while the wheels run above 150 mm/s,
  the spine brings them down to 150 mm/s at 2000 mm/s2 from the first tick (section 8.1); later
  commands asking for more get OK_CLAMPED with SPEED.
- Acceleration: neither wheel's rim speed changes faster than `wheel_accel_mm_s2` = 600 mm/s2, in
  the turn and in the straight, speeding up and in the planned slowing at the end.
- The path of the body centre in one command cannot exceed `travel_per_command_mm` = 1000 mm: the
  field range already prevents it. The turn in place is not part of that path.
- MOTION_END: `a` = distance covered along the heading in mm (signed), `b` = heading change in
  cdeg (signed), measured from the tick the command was accepted. Both are reported whatever the
  reason, so the caller always learns how far the robot got and why it stopped. For a command that
  took over a running wheel motion they include the old motion's run-out while it braked (section 19,
  I-9).
- When no wheel motion is running and the posture is STAND, TALL or UNKNOWN, the hub motors hold
  zero speed.

### 8.6 WHEEL_VELOCITY

A velocity set-point for `bodyd`'s local navigation behaviours. The first accepted frame while no
wheel motion is running starts a run; each later accepted frame replaces the set-point and sets the
intent to its own `ttl_ms`. `v_mm_s` and `yaw_rate_cdps` are clamped to the caps in force, and the
acceleration rule of section 8.5 applies. STAND only (check C9).

- Arc rule (spec `wheels.arc_rule`): a frame with `v_mm_s` > 0 and `yaw_rate_cdps` not 0 is an arc.
  Its turn rate is capped at `rules.arc_yaw_dps` = 30 deg/s, the faster wheel at the forward cap in
  force, and the floor-confirmed boost is off (`rules.arc_boost` = 0): at most 150 mm/s even with the
  floor confirmed (120 mm/s in slope mode). Turning on the spot (`v_mm_s` 0) keeps `yaw_rate_dps` =
  50 deg/s (30 in slope mode).
- Reverse (spec `wheels.reverse_rule`): `v_mm_s` < 0 must have `yaw_rate_cdps` 0 and a retrace
  allowance above 0 (check C9a). The run reverses along the path just driven, heading held within
  `rules.retrace_heading_tol_cdeg` = 3.00 deg, and ends with a planned slowing so that it comes to rest
  within the allowance: MOTION_END reason RETRACE_LIMIT, `a` measured at rest.

The run ends when its intent or lease runs out, on HALT, STOP, a reflex, or at the travel cap
(reason TRAVEL_CAP). The travel cap is met at standstill (section 19, I-4): the spine plans the stop
at `wheel_accel_mm_s2` = 600 mm/s2 so that the body comes to rest with the path of the body centre since
the run began at or under `travel_per_command_mm` = 1000 mm, and never more. It starts slowing when
the path plus the distance needed to stop at 600 mm/s2 reaches 1000 mm. Frames that arrive while it
slows are accepted and refresh the intent, but cannot raise the speed. MOTION_END TRAVEL_CAP comes
when the wheels are at rest, and its `a` is measured then.
A set-point of zero does not end the run. MOTION_END carries `cmd_seq` = the `seq` of the frame that
started the run, `a` = signed distance along the path in mm, `b` = net heading change in cdeg.

A refused WHEEL_VELOCITY frame (for example ERR_INHIBIT because a cliff bit has set) leaves the run
as it was and does not refresh its intent.

### 8.7 KNOCK

Only when seated. Bench-gated: while `rules.knock_enabled` = 0 (now; spec `knock.bench_gate`,
founder decision 35) real firmware answers KNOCK with ERR_DEV_ONLY unless DEV_BUILD and DEV_JUMPER
are both set; the host build runs it, so its tests still run. KNOCK is a spine-owned posture
sequence: the knock pose (`safety.pose_knock_cdeg`: N1 72, N2 52, H2 28 deg) is outside the envelope
of section 8.12, and the spine alone moves the neck
there and back. The profile (spec `safety_limits.knock`):

1. Surface check (C12): refused unless the depth sensor shows a surface at least
   `knock_surface_min_mm` = 150 mm ahead of the bow and within `knock_reach_tolerance_mm` = 10 mm of
   the knock pose's reach (`rules.knock_surface_tolerance_mm` = 10 mm, either way). Inside that band
   a surface more than `rules.knock_reach_below_mm` = 2 mm below the reach is a harmless miss (N1 never
   passes 73 deg); one up to `rules.knock_reach_above_mm` = 10 mm above is met inside the slow,
   torque-capped approach. `detail` is the depth reading in mm (65535 = none).
2. Approach: N1, N2, H1, H2, H3 move in one straight line at their speed caps from rest to the
   approach point: the knock pose with N1 `knock_approach_cdeg` = 11.00 deg short (the bill tip 25 mm
   above the estimated surface, measured on the revision C model).
3. Final approach: N1 alone moves on at no more than `knock_approach_dps` = 10 deg/s (tip about
   25 mm/s), with the N1 torque cap lowered to `knock_n1_torque_permille` = 13.6 % of stall (0.40 N-m;
   SIM_STATUS `torque_cap_permille[0]` shows it in the host build).
4. Contact is first detected when N1's measured position lags its commanded position by
   `knock_contact_lag_cdeg` = 1.00 deg (spec `knock.firmware_figures.contact_position_lag_deg`). The press goes on at the same rate to at most
   `knock_press_cdeg` = 3.00 deg past the commanded position at contact, and never past
   `env_n1_max_cdeg` = 73.00 deg. If N1 reaches 73.00 deg with no contact the tap is counted as missed
   and no further taps are made.
5. Lift: N1 back to the approach point at once, at the normal cap, with the normal torque cap.
6. Steps 3 to 5 repeat for each further tap (at most `knock_taps_max` = 5), then all five joints
   return to rest in one straight line.

The revision A lift of N2 by 15 deg between taps is gone: the spec's revision B and C profile lifts N1 back
to the approach point instead (`SPEC_ISSUES.md`, B-1). Held and impact force limits
(8.0 N held and 12.0 N impact; `knock_held_force_dN` and `knock_impact_force_dN` in tenths of a newton) are bounded by this
profile and the torque cap, not measured by the spine; they are to be measured on a force plate.
MOTION_END has `a` = taps in which contact was found. A STOP, HALT, expiry or reflex during the knock
ends it and returns the neck to rest along the line it came by.

### 8.8 LIGHTS

Shows a pattern on both speculum strips: `pattern` (0 OFF and ten named patterns), `colour`,
`brightness_pct`, `param` (bar length for LEVEL_BAR, progress for FILL, 0 to 255), `duration_ms`
(0 = until replaced). Needs the link, no lease; accepted in every state while the link is up. A new
LIGHTS replaces the old one. When the link is lost the strips go OFF. The spine never chooses a
pattern by itself. Reserving violet for remote sessions is a `bodyd` rule.

### 8.9 FAULT_CLEAR

`faults` names fault bits. Every named bit that is latched and whose clear condition holds (section
14) is cleared. Bits that are not latched are ignored. Result OK if none of the named bits is still
latched afterwards; otherwise ERR_FAULT_ACTIVE with `detail` = the named bits still latched (the
others are cleared all the same). If anything was cleared, EVENT FAULT_CLEARED follows.

### 8.10 DEV_HIP_MOVE

Direct hip targets, for development builds with the jumper fitted (spec: "raw joint targets only in
development builds with a jumper fitted"). Targets are still clamped to the soft range and the speed
cap; rules 1 to 5 of section 8.3 apply with the two hips as the joints. The posture reads UNKNOWN
afterwards unless the hips end on a named pose.

### 8.11 GET_STATUS, GET_JOINT_LIMITS, GET_MOTION_LIMITS, GET_SAFETY_LIMITS, GET_LIMITS_EXT

Answered in every state except BOOT (GET_STATUS also in BOOT), with or without the link. STATUS
repeats the state, posture, inhibit and fault bits of STATE and adds: body identity, battery, `io`,
the thermal step and hottest servo, the last fault and last reflex since boot, the receive error
count, and the time left on every lease and intent. In BOOT, STATUS has state BOOT, inhibit bit
BOOTING (bit 16), `body_type` 0 and `identity_status` NOT_PRESENT until the identity has been read.

### 8.12 Neck and head envelope

Spec `safety_limits.neck_head_keepout`, CAD-checked, not yet checked on the neck rig. A point is the
five commanded angles N1, N2, H1, H2, H3 in cdeg (H3 is the head roll). It is inside when all of these
hold, computed in integers exactly as written (no division, no rounding, no floating point), so that
the spine and the brain agree bit for bit:

| Test | Values | Bit of `envelope_violation` if broken |
|---|---|---|
| `env_n1_min_cdeg` <= N1 <= `env_n1_max_cdeg` | -46.00 to 73.00 deg | 0 N1_RANGE |
| `env_n2_min_cdeg` <= N2 <= `env_n2_max_cdeg` | 10.00 to 60.00 deg | 1 N2_RANGE |
| N1 + N2 <= `env_n1_n2_sum_max_cdeg` | 106.00 deg | 2 N1_N2_SUM |
| `env_h1_min_cdeg` <= H1 <= `env_h1_max_cdeg` | -148.00 to 148.00 deg | 3 H1_RANGE |
| H2 >= `env_h2_min_cdeg` | -28.00 deg | 4 H2_LOW |
| 1000 * H2 <= 1000 * env_h2_max_base_cdeg - env_h2_per_abs_h1_permille * \|H1\| - env_h2_per_abs_h3_permille * \|H3\| | H2 at most 29 - 0.175 x \|H1\| - 0.5 x \|H3\| deg | 5 H2_HIGH |
| `env_h3_min_cdeg` <= H3 <= `env_h3_max_cdeg` | -18.00 to 18.00 deg | 6 H3_RANGE |

In one line: 1000 * H2 <= 1000 * env_h2_max_base_cdeg - env_h2_per_abs_h1_permille * |H1| - env_h2_per_abs_h3_permille * |H3|.
Every broken test sets its bit; the bits are reported together. Bit 8 CURRENT_OUTSIDE is described
below. `ref_codec.envelope_violation(safety, point)` is the reference; the `envelope` vectors pin the
edges (for example H1 0.01 deg with H2 29.00 deg is outside, H2 28.99 deg inside).

Check C14 on a JOINT_MOVE that names any of N1 to H3 (skipped only when DEV_BUILD and DEV_JUMPER are
both set):

1. Clamp each named target to its soft range (rule 1 of section 8.3).
2. Build the check point: named joints take their clamped target; the other four take the end target
   of the motion running on them, or their present commanded position if nothing runs.
3. If the present commanded point is outside: ERR_OUT_OF_ENVELOPE, detail CURRENT_OUTSIDE (bit 8,
   value 256). This is the case after a spine-owned posture (section 8.4).
4. If the check point is outside: ERR_OUT_OF_ENVELOPE, detail = its violation bits.
5. Otherwise the command goes on and is answered OK or OK_CLAMPED.

The envelope is convex, so a straight move between two points inside stays inside. Several motions on
different joints can still combine into a path that leaves it, so the spine also checks every tick:
if the next commanded point would be outside, every JOINT_MOVE running on N1 to H3 ends at once with
reason OUT_OF_ENVELOPE (23), and those joints hold their last commanded point (which is inside).
The guard does not apply to spine-owned posture sequences, to R17's return to rest, or with the
development jumper. The named poses tuck, preen_left, preen_right and knock are outside (they run as
spine-owned sequences); the other expressive poses of the spec and the two extra frames are inside
(`limits.json` `envelope_check`).

## 9. Limits

### 9.1 The limit table

`limits.json` is generated from `design/spec.json` by `gen_limits.py` and compiled into the spine. It
holds, with the unit in every key name: per joint the hard range, the soft range (hard range less
2 degrees), the speed cap, the torque or current cap and the temperature ladder; the wheel speed,
acceleration, braking and yaw caps (also grouped per mode in `wheel_modes`); lease, intent and
heartbeat times; cliff trigger distances per sensor row and pose; tilt and battery thresholds; the
named poses; the timing decisions of this protocol (`link`, `reflex`); new in revision B, the
`safety` block: the neck and head envelope, the hip pose and reflex-sit rates, cliff reading timing,
floor confirmation, the slope rule, the planned-stop ramp, the knock profile and the rest and
spine-owned poses; and, new in revision C, the `rules` block (arc rule, slope mode, retrace rule and
back-off by pose, travel poses, the six cliff sensors and stale readings, knock surface tolerance and
bench gate, loop rule and cliff read schedule, sit-done bound, wheel plausibility, transmit-blocked
time, power-up grace) and the `limits_ext` block (section 9.5). `identity_chip` gives the layout of
the keel identity memory (section 17.1).

The identity chip selects which joints exist; it never changes a number:

| `body_type` | Joints present | MOTOR_ENABLE | HIPS and WHEELS commands |
|---|---|---|---|
| GLIDE (1) | 0 to 7 | Raised by the spine when a posture needs it | Accepted |
| NONE (0), UNKNOWN (255) | 0 to 5 | Stays low | ERR_UNSUPPORTED_BODY |
| WADE (2) | 0 to 5 | Stays low in protocol 2.x | ERR_UNSUPPORTED_BODY |

Wade is recognised and reported, but protocol 2.x does not drive it (section 17).

### 9.2 Reading the limits back

GET_JOINT_LIMITS (one joint) returns JOINT_LIMITS, GET_MOTION_LIMITS returns MOTION_LIMITS and
GET_SAFETY_LIMITS returns SAFETY_LIMITS (112 bytes, 43 fields; the five pose arrays are five values
each). Every field has the same name as its key in `limits.json` (`joints[i]`, `motion`, `safety`),
in the same order, so a spine fills them straight from the table and a brain can show them as they
are. For a joint the body does not have, `present` is 0 and every other field except `joint` is 0.
The vectors `joint_limits_*_glide`, `motion_limits` and `safety_limits` are the exact payloads a
conforming spine returns for the current table. SAFETY_LIMITS is the same for every body.

### 9.3 Limit-table checksum

`limits_crc32` in HELLO_ACK is CRC-32 (ISO-HDLC, the one in zlib: reflected polynomial 0xEDB88320,
initial value 0xFFFFFFFF, final XOR 0xFFFFFFFF, check value of `123456789` 0xCBF43926) over 308
bytes: the JOINT_LIMITS payloads for joints 0 to 7 in order (18 bytes each, as the spine would
report them for the identified body), followed by the MOTION_LIMITS payload (52 bytes), followed by
the SAFETY_LIMITS payload (112 bytes). (Protocol 1.0 covered only the first 196 bytes.)

For the current `limits.json`: Glide 0x229E3EF4; any body without hips (none, unknown, Wade)
0xAAF2AC17. `ref_codec.limits_crc32(limits, body_type)` computes it. The 308 bytes are unchanged in
layout from protocol 2.0; their values follow revision C.

### 9.5 Extended limits: LIMITS_EXT and `limits_ext_crc32`

The 308 bytes of section 9.3 do not cover every figure the spine enforces. Revision C (spec
`realtime_controller.limits_checksum.must_also_cover`) adds a second checksum and a read-back that
cover the rest: the hard range and rest angle of each joint; the hip, body-pitch, neck-rest and five
spine-owned neck poses; the Glide wheel radius and track; every `reflex` figure; every `link` figure;
the revision C wheel rules, cliff figures and knock figures; and the firmware timing figures.

- `limits.json` `limits_ext.fields` lists them in wire order as `[path, value]` (146 figures in nine
  groups, `limits_ext.groups`, one per line of `must_also_cover`, in that order). Each value is the
  integer at its path in `limits.json`; `ref_codec.limits_ext_values` reads them from the paths.
- GET_LIMITS_EXT (`page`) is answered with LIMITS_EXT: `page`, `pages` (6), `count` (values used on
  this page) and `values[28]` (i32; the unused tail is 0). Value i of page p is figure p x 28 + i.
  The vectors `limits_ext_page_0` to `limits_ext_page_5` are the exact payloads.
- `limits_ext_crc32` in HELLO_ACK is CRC-32 (as zlib) over the 308 bytes of section 9.3 followed by
  every LIMITS_EXT value as a little-endian i32, in order (308 + 4 x 146 = 892 bytes). The spine computes
  it at boot from the constants it was built with, not from a stored copy. The extended figures are
  the same for every body; the 308 bytes are not, so the checksum differs per body.
- For the current `limits.json`: Glide 0x6B891F21; any body without hips 0x4A41C1CD
  (`ref_codec.limits_ext_crc32(limits, body_type)`; vectors `checksum_glide`, `checksum_none`).
- A brain whose `limits_ext_crc32` differs takes no motion lease (section 5.2). A development build
  may override that refusal only with the hardware jumper fitted.

### 9.4 The brain can never raise a limit

- No message writes a limit. The spine's table changes only with its firmware.
- A command field cannot express a value above the table: the catalogue ranges are generated from
  `limits.json`, and a value outside its range is refused (ERR_RANGE), never accepted.
- Inside the range the spine only ever reduces: targets to the soft range, speeds to the cap in
  force. The cap in force can be lower than the table (thermal step SLOW, floor not confirmed, an arc,
  slope mode), never higher. GET_LIMITS_EXT only reads.
- A lease or an intent cannot be longer than the table allows, and nothing the brain sends extends
  a heartbeat deadline.
- Development messages do not lift a limit either: DEV_HIP_MOVE is clamped like any other move.
  The development jumper lifts only the envelope check of section 8.12, never a soft range or cap.

## 10. Telemetry and events

Unsolicited frames are sent only while the link is up.

### 10.1 STATE: every `state_period_ms` = 10 ms (100 Hz)

State, posture, inhibit bits, fault bits, `active_mask` (resources with a motion or a reflex
sequence running), `lease_mask` (resources with an unexpired lease), the eight joint positions
(32767 = not available), body speed and turn rate, odometry since boot (not reset by HELLO; posture
changes do not move it, section 8.1), torso pitch and roll, and `hb_age_ms`, the age of the last
HEARTBEAT. `inhibit` is u32 from protocol 2.0; bit 17 SLOPE_MODE is new in 2.1.

`wheel_v_mm_s` is the body's travel speed as the wheels were last read, which may be the reading at the
start of the tick, without the share of a posture change's wheel hold (section 19, I-3). A wheel stop
that ends "at rest" (MOTION_END DONE, TRAVEL_CAP or RETRACE_LIMIT) is judged on the commanded speed,
so the STATE of the tick that sends that MOTION_END may still show the last reading (at most one tick
of planned slowing, a few mm/s); the next STATE shows 0. A client that checks for rest reads the STATE
after the MOTION_END (section 19, I-10).

### 10.2 SENSORS: every `sensors_period_ms` = 100 ms (10 Hz)

Battery voltage, current and charge, pack temperature, servo temperatures and loads, the six cliff
readings (bow left, bow right, stern left, stern right, side left, side right; the two side readings
are new in 2.1, at the end of `cliff_mm`), the floor confirmed ahead, `io` and the thermal step.

`io` bits: 0 BUMPER_LEFT, 1 BUMPER_RIGHT, 2 TOUCH_BACK, 3 GRIP_LEFT, 4 GRIP_RIGHT, 5 HATCH_OPEN,
6 STOP_BUTTON (pressed), 7 DOCK_POWER (pad voltage on the belly contacts), 8 CHARGING,
9 FLOOR_CONFIRMED, 10 BRAIN_ALIVE_LINE (high), 11 MOTOR_ENABLE (driven high), 12 NECK_RAIL_ON,
13 SMALL_SERVO_RAIL_ON, 14 BODY_PRESENT, 15 DEV_JUMPER.

### 10.3 EVENT: when something happens

Fields: `t_ms`, `event`, `reason`, `mask`, `cmd_id`, `cmd_seq`, `a`, `b`. `cmd_id` and `cmd_seq` are
0 except in MOTION_END.

| `event` | Sent when | `reason` | `mask` | `a` | `b` |
|---|---|---|---|---|---|
| 1 MOTION_END | Resources of an accepted motion command have ended (section 8.1). `cmd_id`, `cmd_seq` name the command | DONE, SUPERSEDED, INTENT_EXPIRED, LEASE_EXPIRED, HALTED, STOPPED, LINK_LOST, TRAVEL_CAP, RETRACE_LIMIT, FAULT, ESTOP, OUT_OF_ENVELOPE, or a reflex reason | The resources that ended | WHEEL_MOVE, WHEEL_VELOCITY: distance in mm. POSTURE: posture reached, or for an abandoned change the posture STATE reports in that tick. KNOCK: taps with contact. Otherwise 0 | WHEEL_MOVE, WHEEL_VELOCITY: heading change in cdeg. Otherwise 0 |
| 2 REFLEX | A reflex of section 13.2 fired, or slope mode started (section 13.3) | CLIFF, CLIFF_SIDE, NO_FLOOR, BUMPER, TILT, SLOPE, SLOPE_MODE, HELD, BACK_TOUCH, HATCH, BATTERY, THERMAL, IDLE | The resources it stopped or took (0 if none) | CLIFF, CLIFF_SIDE, NO_FLOOR: every sensor that meets the condition in that tick (`cliff_sensors` bits). BUMPER: `bumpers` bits. TILT, SLOPE, SLOPE_MODE: pitch error in cdeg. HELD: `held_cause` bits. BATTERY: charge in percent. THERMAL: index of the hottest joint. Otherwise 0 | CLIFF, CLIFF_SIDE, NO_FLOOR: largest reading in mm (255 for no reading). TILT, SLOPE, SLOPE_MODE: roll error in cdeg. BATTERY: pack voltage in mV. THERMAL: its temperature in C. Otherwise 0 |
| 3 FAULT_RAISED | A fault bit latched | FAULT, or ESTOP for the stop button | The resources it stopped (0 if none) | Fault bit number | The joint index if exactly one joint is concerned, otherwise -1 |
| 4 FAULT_CLEARED | FAULT_CLEAR cleared something | NONE | 0 | The fault bits cleared | 0 |
| 5 STATE_CHANGE | The state changed (section 12) | The reason of the highest-priority cause in that tick (section 19, I-1); NONE when a command caused it | 0 | Old state | New state |
| 6 THERMAL_STEP | The thermal step changed | THERMAL | The resource of the hottest joint (ties: the lowest joint index) | New step (enum `thermal_step`) | Hottest servo temperature in C |
| 7 BATTERY_STEP | The battery step changed | BATTERY | 0 | New step (enum `battery_step`) | Pack voltage in mV |
| 8 LINK_LOST | The link was lost (the frame is sent although the link is now down; nothing follows it) | LINK_LOST (heartbeat, restart, closed connection) or BRAIN_ALIVE_LINE | 0xFF | Age of the last HEARTBEAT in ms | 0 |

When one cause produces several events they are sent in this order: MOTION_END, then REFLEX or
FAULT_RAISED or LINK_LOST, then THERMAL_STEP or BATTERY_STEP, then STATE_CHANGE. When several causes
act in one tick, their MOTION_END, REFLEX and FAULT_RAISED events come in the row order of section
13.2, then one THERMAL_STEP and one BATTERY_STEP (each with the step finally reached in that tick),
then one STATE_CHANGE. A command's response always comes before the events the command causes.

### 10.4 LOG

Free text for developers, at most `log_max_per_s` = 10 frames a second. Software never parses it.

## 11. Heartbeat, lease and intent

Three independent timers guard motion. All are checked once per tick, so each fires within 5 ms
after its limit.

| Timer | Set by | Limit | When it runs out |
|---|---|---|---|
| Heartbeat | HEARTBEAT only | `heartbeat_lost_ms` = 100 ms | Link lost: stop, neck to rest, sit (R17) |
| Lease, one per resource | LEASE only | at most `lease_max_ms` = 2000 ms | Motion on that resource ends, reason LEASE_EXPIRED |
| Intent, one per running motion | The motion command, then RENEW (WHEEL_VELOCITY: each frame) | at most `intent_ttl_max_ms` = 250 ms | That motion ends, reason INTENT_EXPIRED |

### 11.1 Heartbeat and link loss

- The brain sends HEARTBEAT every `heartbeat_period_ms` = 50 ms (20 Hz) and must keep the gap
  between two heartbeats under `heartbeat_gap_max_ms` = 80 ms. HEARTBEAT has no payload and no response.
- Only a valid HEARTBEAT frame resets the timer. No other message does: a brain that still sends
  commands but no heartbeats is lost. A HEARTBEAT that arrives while the link is down is ignored,
  with no answer.
- The link is lost when any of these is true: 100 ms have passed since the last HEARTBEAT; the
  brain-alive line has been low for `brain_alive_low_ms` = 20 ms; a HELLO arrives; (host build) the
  TCP connection closes.
- On loss the spine does row R17 of section 13.2. The link stays down until the next HELLO.
- Timing the spine must meet, measured from the tick in which the loss is detected: the wheels start
  braking and the core joints start toward rest in that tick; the robot is seated within
  `brain_lost_sit_ms` = 1500 ms. With the numbers in `limits.json` the worst case is
  `worst_case_reflex_sit_ms` = 1300 ms: braking from 180 mm/s at the slope-mode brake (1800 mm/s2) 100 ms,
  hips from tall to sit at 45 deg/s 958 ms (`worst_case_reflex_sit_hips_ms` = 1058 ms so far), then
  200 ms until MOTOR_ENABLE is low, plus six ticks of the 7 ms design-limit loop (42 ms). Revision C
  drives only standing, so braking and a tall-to-sit never happen in the same sit; the sum covers both.
  With the 100 ms detection that is 1400 ms of the 1500 ms. The spec's own budget (`sit_budget_ms`,
  total 1300 ms) agrees, and the generator stops if it does not.

### 11.2 Lease

- A lease is permission, per resource, to have motion running. It is granted and renewed only by
  LEASE and lasts at most 2000 ms from the tick in which the LEASE was accepted.
- A motion command needs an unexpired lease on every resource listed for it in section 7.3 at the
  moment it is accepted (ERR_NO_LEASE otherwise). POSTURE SIT and STOP need none.
- When a lease runs out while a motion is running on that resource, the motion ends with reason
  LEASE_EXPIRED. For the hips during a change to STAND or TALL that means a reflex sit (section 8.4).
- Leases are revoked (set to expired) by HALT for the named resources; by STOP, a lost link and any
  fault for all resources; and by a reflex for the resources in its event `mask`.
- A lease is not needed to hold still: a robot that is standing with no lease stays standing until
  the idle rule (R22) sits it.
- **Rule for the brain (spec, safety layer 2):** only `bodyd`'s own local behaviours send LEASE. A
  tool call from the model may cause one first lease of at most 2000 ms for the resources that call
  needs; no tool call, and nothing else the model can say or do, may cause a second LEASE for a
  motion that is already running. The spine cannot tell who is asking, so this rule is `bodyd`'s to
  keep and is in the conformance checklist for the brain.

### 11.3 Intent

- Every motion command carries `ttl_ms` (1 to 250). The motion's intent ends `ttl_ms` after the tick
  in which the command was accepted.
- RENEW sets the intent of the motions running on the named resources to its own `ttl_ms`. Each
  accepted WHEEL_VELOCITY frame does the same for its run.
- When the intent runs out the motion ends with reason INTENT_EXPIRED and stops as in section 8.1
  (for the wheels, a planned stop with the 200 ms ramp).
- `bodyd` should send RENEW at twice the rate the intent needs (every 100 ms for a 250 ms intent),
  so that one lost frame does not stop a motion.

### 11.4 Example: `go` 60 cm forward at 150 mm/s (about 4.3 s)

| Time (ms) | Brain sends | Spine |
|---|---|---|
| 0 | LEASE mask HIPS+WHEELS (0xC0), 2000 ms | ACK OK. Leases end at 2000 |
| 5 | WHEEL_MOVE 600 mm, 150 mm/s, ttl 250 | ACK OK. Motion starts; intent ends at 255 |
| 100, 200, ... | RENEW mask WHEELS, ttl 250 (from the local behaviour that watches the move) | ACK OK each time; intent moves on |
| 1000, 2000, 3000, 4000 | LEASE mask HIPS+WHEELS, 2000 ms (the same local behaviour, if it still wants the move) | ACK OK; lease moves on |
| about 4300 | | EVENT MOTION_END, reason DONE, `a` = 600, `b` = 0. The 600 mm driven straight give a retrace allowance of `rules.retrace_allowance_max_mm` = 200 mm |

Throughout: HEARTBEAT every 50 ms. If `bodyd` stops renewing, the wheels brake no later than 250 ms
after the last RENEW; if it stops leasing, no later than 2000 ms after the last LEASE; if it stops
altogether, 100 ms after the last HEARTBEAT.

## 12. Controller state machine

The state is a summary the spine computes every tick from six inputs. Reflexes and commands change
the inputs; the state follows. The state itself gates only one thing directly: LEASE (check C7).

Inputs:

| Input | Meaning |
|---|---|
| `boot_done` | Self-test finished and the identity chip has been read. Becomes true at most `boot_max_ms` = 2000 ms after reset and stays true |
| `faults` | The latched fault bits (section 14.1) |
| `held` | Inhibit bit HELD (R14) |
| `link` | The link is up (section 11.1) |
| `on_pad` | `io` bit DOCK_POWER and the posture is SIT or TUCK |
| `active` | `active_mask` is not 0: a motion or a reflex sequence is running |

Transition table. Every tick the rows are tried from the top; the first row whose guard is true
gives the state. A transition happens whenever that differs from the current state, so every state
can be left for any other except BOOT, which is entered only by a reset.

| # | To | Guard | From | On entering |
|---|---|---|---|---|
| T0 | BOOT | Reset (power-on, watchdog, brown-out, software) | any | All outputs off: MOTOR_ENABLE low, both core servo rails off. Self-test, read identity. Posture SIT |
| T1 | ESTOP | `boot_done` and fault bit STOP_BUTTON latched | any | Fault row 0 of section 14.1 |
| T2 | FAULT | `boot_done`, STOP_BUTTON not latched, `faults` not 0 | any | The fault's row in section 14.1 |
| T3 | HELD | `boot_done`, `faults` = 0, `held` | any | R14 |
| T4 | SAFE_SIT | `boot_done`, `faults` = 0, not `held`, not `link` | any | From BOOT: core servo rails on, joints hold where they are. Otherwise R17 has already acted |
| T5 | DOCKED | `boot_done`, `faults` = 0, not `held`, `link`, `on_pad` | any | Nothing |
| T6 | MOVING | `boot_done`, `faults` = 0, not `held`, `link`, not `on_pad`, `active` | any | Nothing |
| T7 | READY | `boot_done`, `faults` = 0, not `held`, `link`, not `on_pad`, not `active` | any | Nothing |

On every transition while the link is up the spine sends EVENT STATE_CHANGE (`a` old state, `b` new
state). Entering a state never starts a motion by itself; the actions belong to the cause. The state
is computed at the end of every tick and again right after each accepted command. At most one
STATE_CHANGE is sent per computation, from the state before to the state after; its `reason` is
chosen as section 19, I-1 says.

What each state means for the robot:

| State | Value | Robot | Link |
|---|---|---|---|
| BOOT | 0 | Nothing powered. Only GET_STATUS is answered | down |
| SAFE_SIT | 1 | Seated or sitting down, wheels stopped, neck at rest. The safe state. A body that is not recognised lives here or in READY as a seated talker | down |
| READY | 2 | Link up, nothing moving. May be seated or standing | up |
| MOVING | 3 | Link up, a motion or reflex sequence running | up |
| HELD | 4 | Picked up, falling or gripped: wheels off, neck soft, hips hold | up or down |
| DOCKED | 5 | Seated on live pad contacts. Core joints may move; the body does not | up |
| FAULT | 6 | A fault is latched. No motion until FAULT_CLEAR | up or down |
| ESTOP | 7 | The stop button opened the motor rails | up or down |

Common paths: BOOT -> SAFE_SIT (boot done) -> READY (HELLO) -> MOVING (a motion command) -> READY
(MOTION_END) -> SAFE_SIT (heartbeat lost). READY -> HELD (picked up) -> READY (put down for 1 s).
READY -> DOCKED (sat down on the pad) -> MOVING (POSTURE STAND with LEAVE_DOCK). Any -> ESTOP (stop
button) -> the state the inputs give (FAULT_CLEAR with the button released).

## 13. What the spine does on its own

Nothing in this section needs the brain, Linux or the network, and no message can switch any of it
off.

### 13.1 The reflex sit

Used by STOP and by every row below that says "sit":

1. The wheels brake at `wheel_brake_mm_s2` = 2000 mm/s2 (1800 mm/s2 in slope mode) to rest (an
   emergency stop, section 8.1), and are then held at zero speed (spec `posture.wheel_hold`).
2. The hips move to the sit angle at `hip_reflex_sit_dps` = 45 deg/s. This rate is not reduced by the
   thermal step.
3. `motor_enable_off_after_sit_ms` = 200 ms after the hips arrive, MOTOR_ENABLE goes low. The reflex
   sit ends in that tick (section 19, I-2).

While it runs, HIPS and WHEELS are in `active_mask`, the posture reads TRANSITION and commands that
use HIPS or WHEELS get ERR_BUSY (detail 0xC0). From stand it lasts 524 + 200 = 724 ms; from tall
958 + 200 = 1158 ms. It cannot be halted or superseded. If the robot is already seated
(MOTOR_ENABLE low) or the body is not GLIDE, it does nothing. While inhibit bit HELD is set the hips
do not move: the sit is remembered and runs when HELD clears.

Sit-done bound (spec `posture.sit_done_rule`): the sit counts as done, and MOTOR_ENABLE goes low,
`motor_enable_off_after_sit_ms` after the hips are within `hip_pose_tolerance_cdeg` of the sit angle.
If they are not there `rules.sit_arrive_margin_ms` = 300 ms after the planned arrival, or have made no
progress for `rules.sit_no_progress_ms` = 500 ms, the spine raises fault SERVO_STALL for the hip that
lags; at `rules.sit_give_up_ms` = 10000 ms after the start it drops MOTOR_ENABLE whatever the hips
read. A jammed hip therefore never keeps the motors powered for long.

### 13.2 Reflex table

"Abort" means: end the running motions on the resources named, with MOTION_END and the row's reason,
and revoke their leases. Persistence times are continuous time with the condition true.

| # | Condition | The spine does | Reason, inhibit bit | Ends when |
|---|---|---|---|---|
| R1 | A joint target is outside the soft range (hard range less 2 deg) | Clamps it | - | - |
| R2 | A motion would exceed a joint speed cap (N1, N2 150; H1 300; H2, H3 240; T1 400; hips 60 deg/s) | Caps the speed | - | - |
| R3 | Always | Programs each servo's torque or current cap: N1, N2 50 % of stall; hips 60 %, and 25 % while retracting; H1, H2, H3, T1 600 mA. Written at boot and after every rail power-up | - | - |
| R4 | A servo is at its cap and its position changes by less than 0.5 deg for `stall_ms` = 100 ms | That joint goes limp. Fault SERVO_STALL | FAULT | FAULT_CLEAR |
| R5 | Hottest servo at or above 55 / 62 / 68 C | 55: thermal step SLOW, caps halved (section 8.1). 62: step SIT: abort HIPS and WHEELS, sit. 68: step CUT: torque off for that servo, fault SERVO_OVERTEMP. EVENT THERMAL_STEP at each change | THERMAL; THERMAL_SLOW, THERMAL_SIT | A step is left when the hottest servo is `thermal_hysteresis_C` = 3 C below its threshold |
| R6 | A wheel command asks for more than a cap | Clamps speed, acceleration and yaw rate (sections 8.5, 8.6; the arc and slope-mode caps of 13.3) | - | - |
| R7 | A velocity run has covered `travel_per_command_mm` = 1000 mm | Abort WHEELS (brake, wait) | TRAVEL_CAP | - |
| R8 | An intent has run out | That motion ends (section 11.3) | INTENT_EXPIRED | - |
| R9 | A lease has run out under a running motion | That motion ends (section 11.2) | LEASE_EXPIRED | - |
| R10 | GLIDE: two consecutive readings of one of the six cliff sensors (two readings 10 ms apart, `cliff_sample_period_ms` = 10 ms, `cliff_confirm_readings` = 2) are each beyond the trigger distance for its row and the pose (`cliff_trigger_dmm`: bow 44.0 / 68.4 / 88.2 mm, stern 44.0 / 41.8 / 40.0 mm; `rules.cliff_trigger_side_dmm`: side 32.0 / 53.8 / 73.0 mm for sit / stand / tall), or a mix of beyond-trigger and no reading | Sets the row's bit (a side sensor sets both CLIFF_BOW and CLIFF_STERN, section 13.5). In the tick the bit sets: EVENT REFLEX (also when seated, mask 0); if the posture is not SIT, TUCK, PREEN_LEFT or PREEN_RIGHT: abort HIPS and WHEELS, emergency brake, back off (below), sit with the wheels held. While the bit stays set it blocks commands as in section 7.3 and nothing more | CLIFF (bow or stern row) or CLIFF_SIDE (side row); CLIFF_BOW or CLIFF_STERN, both for the side row | The bit clears as soon as the latest reading of every sensor that set it is under the trigger |
| R11 | GLIDE: two consecutive readings of one cliff sensor are both "no reading" (glass, gloss black), or the sensor is stale (its reading counter has not advanced over `rules.cliff_stale_readings` = 2 scheduled readings, `rules.cliff_stale_ms` = 20 ms) | As R10 | NO_FLOOR; as R10 | As R10 |
| R12 | A bumper is pressed | Sets the bit. If the wheels are driving forward: abort WHEELS (brake; no sit) | BUMPER; BUMPER | Both bumpers released |
| R13 | Torso pitch differs from the pitch commanded for the pose (`poses.body_pitch_cdeg`: 0 / 7.01 / 12.76 deg), or roll differs from 0, by more than `tilt_limit_cdeg` = 15.00 deg for `tilt_persist_ms` = 100 ms. Not evaluated while HELD | Abort HIPS and WHEELS, sit | TILT; TILT | Inside the limit for `tilt_clear_ms` = 1000 ms |
| R14 | Measured acceleration under `pickup_accel_mg` = 0.5 g for `pickup_persist_ms` = 60 ms, or wheel load gone while standing, or a grip touched | Abort everything. Wheels off (no torque). N1 and N2 limited to `neck_soft_torque_permille` = 15 % of stall. Hips hold. While the bit is set the spine drives no joint anywhere: sits, and R17's move to rest, wait until it clears | HELD; HELD | All causes gone for `held_clear_ms` = 1000 ms. Then: neck caps restored, joints hold where they are, a deferred sit runs |
| R15 | The back touch zone is touched | Abort HIPS and WHEELS, sit | BACK_TOUCH; BACK_TOUCH | Released |
| R16 | The battery hatch switch opens | Abort HIPS and WHEELS, sit | HATCH; HATCH_OPEN | Closed |
| R17 | The link is lost (section 11.1), or the transmit buffer has had no room for `rules.transmit_blocked_ms` (section 2) | EVENT LINK_LOST. Abort everything (reason LINK_LOST). Wheels brake. All six core joints go to `poses.neck_rest_cdeg` at their speed caps, in one straight line (from TUCK, PREEN or a knock this is the line the posture came by). Sit. Lights off. Telemetry stops | LINK_LOST or BRAIN_ALIVE_LINE; NO_LINK | The next HELLO answered OK |
| R18 | Charge at or under `battery_dock_only_pct` = 15 %, or voltage at or under `battery_sit_mV` = 10200 mV, for `battery_persist_ms` = 1000 ms | Battery step LOW. Abort HIPS and WHEELS and sit, unless the running wheel or posture motion carries flag DOCK_APPROACH. From then on only commands with DOCK_APPROACH may stand or drive | BATTERY; BATTERY_LOW | Charge at or over `battery_low_clear_pct` = 20 % and voltage over 10200 mV, or DOCK_POWER present |
| R19 | Voltage at or under `battery_rails_off_mV` = 9600 mV for 1000 ms | Battery step CRITICAL. Fault BATTERY_CRITICAL: MOTOR_ENABLE low, both core servo rails off. (The pack's own protection opens at 9000 mV; that is not the spine.) | FAULT | FAULT_CLEAR, section 14.1 |
| R20 | The body is not recognised or its checksum is bad (`identity_status` not OK) | MOTOR_ENABLE stays low. The core works as a seated talker | -; BODY_UNKNOWN | Reset with a good body |
| R21 | The stop button is pressed. The button itself opens MOTOR_ENABLE and both core servo rail gates; no firmware is in that path | Fault STOP_BUTTON: abort everything, drive MOTOR_ENABLE and both rail switches off so that releasing the button does not restore power | ESTOP; ESTOP | FAULT_CLEAR with the button released |
| R22 | The posture is not SIT or TUCK and neither HIPS nor WHEELS has had a motion running for `idle_sit_s` = 20 s | Sit | IDLE | - |
| R23 | A servo, a hub motor, the inertial sensor or a cliff sensor stops answering for `servo_silent_fault_ms` = 50 ms | The matching fault (section 14.1): abort everything, sit | FAULT | FAULT_CLEAR |
| R25 | Slope mode (spec `wheels.slope_mode`, section 13.3): e_p * e_p + e_r * e_r >= `rules.slope_mode_on_cdeg` squared (2.00 deg) on any reading. Not evaluated while HELD | Lower caps (13.3); if TALL: abort HIPS, lower to STAND. EVENT REFLEX `a` = e_p, `b` = e_r | SLOPE_MODE; SLOPE_MODE (status only) | Under `rules.slope_mode_off_cdeg` squared (1.50 deg) for `rules.slope_mode_off_persist_ms` = 500 ms |
| R26 | A reversing run reaches the end of its retrace allowance | Planned slowing to rest within the allowance | RETRACE_LIMIT | - |
| R24 | Floor slope (spec `safety_limits.slope`): with e_p = torso pitch less the pitch commanded for the pose and e_r = torso roll, both in cdeg, e_p * e_p + e_r * e_r > `slope_stop_cdeg` squared (7.00 deg) continuously for `slope_persist_ms` = 500 ms. Not evaluated while HELD | Abort HIPS and WHEELS, emergency brake, sit. EVENT REFLEX `a` = e_p, `b` = e_r | SLOPE; SLOPE | e_p * e_p + e_r * e_r < `slope_clear_cdeg` squared (6.00 deg) continuously for 500 ms |

Back-off after a cliff stop (R10, R11), revision C (spec `cliff.backoff_rule`, `backoff_by_pose_mm`,
`wheels.reverse_rule.reflex_backoff`): only standing (`rules.backoff_stand_mm` = 20 mm; seated and
tall `rules.backoff_sit_mm` = `rules.backoff_tall_mm` = 0: the wheels stay held) and only if the
wheels were moving toward the row that triggered. After braking, drive the other way at up to
`wheel_speed_rev_mm_s`, for at most the smaller of the pose's back-off and, when backing off, the
retrace allowance (the ground just driven), stopping early when the row reads floor again or another
row triggers. Without an allowance the back-off runs only if `rules.backoff_no_allowance_enabled` is
1 (now 0: bench gate, founder decision 23), at `rules.backoff_no_allowance_mm_s` = 20 mm/s and only
when no stern or side sensor reads beyond its trigger. A side-row trip, or both rows, gives no
back-off. Then sit with the wheels held. `ref_codec.backoff_mm` is the reference.

Stationary trip (spec `cliff.stationary_trip`): a trip while no wheel motion runs keeps the hub speed
loops at zero (held, not freewheeling), raises the bit and tells the brain. Only a standing robot
moves away by itself: if the stern row tripped and the bow and side rows read floor it drives forward
at the reverse cap until the stern row reads floor (at most `cliff_backoff_mm`); if the bow row
tripped it backs off only when the no-allowance back-off is enabled; a side-row trip is held.

Cliff trigger distance while the posture is TRANSITION or UNKNOWN: interpolated in a straight line
on the mean hip angle between the two nearest named poses, and held at the end values beyond them.
The tilt and slope reference pitch is interpolated the same way. TUCK, PREEN_LEFT and PREEN_RIGHT
are seated postures: the sit values apply.

When several rows fire in the same tick they are handled in the order R21, R23/R4/R19, R14, R17,
R10/R11, R12, R13, R24, R25, R15, R16, R18, R5, R22, R7, R26, R8, R9. Every one sends its events; a sit asked
for twice runs once. This order is also the priority order for STATE_CHANGE `reason` (section 19, I-1).

Every REFLEX row (R10 to R16, R18, R24, R25, R5 at step SIT, R22) sends EVENT REFLEX after its MOTION_END
events, in the tick its inhibit bit sets (or, for R5 and R22, the tick it acts), whatever the posture,
with `mask` 0 when it stopped nothing. One REFLEX per row and reason per tick: when both cliff rows set
in one tick for the same reason there is one REFLEX whose `a` names every sensor (section 19, I-5).
R17 sends EVENT LINK_LOST instead; fault rows send FAULT_RAISED.

Cliff reading timing: each cliff sensor gives one reading every `cliff_sample_period_ms` = 10 ms; the
spine evaluates R10 and R11 when a new reading arrives, within `cliff_reaction_ms` = 20 ms. Readings
are scheduled on a `rules.cliff_read_period_ms` = 10 ms time base, not on loop ticks (spec
`loop_timing.cliff_sampling_rule`). From crossing the edge to the start of braking the worst case is
`cliff_edge_to_brake_ms` = 55 ms (the edge crossed just after a reading 10 ms, a second reading
10 ms, one late loop tick `rules.max_single_gap_ms` = 10 ms, 5 ms sensor latency, 20 ms reaction;
45 ms on an even loop). A sensor that answers but reports no convergence within 5 ms is "no reading".

### 13.3 Slope mode (R25)

Spec `wheels.slope_mode`. The slope figure is R24's: e_p * e_p + e_r * e_r in cdeg squared.

- Starts on the first reading at or above `rules.slope_mode_on_cdeg` = 2.00 deg (persistence
  `rules.slope_mode_on_persist_ms` = 0 ms); ends when the figure has stayed under
  `rules.slope_mode_off_cdeg` = 1.50 deg for `rules.slope_mode_off_persist_ms` = 500 ms.
- While on: inhibit bit SLOPE_MODE (17) is set (a status flag: it blocks nothing through ERR_INHIBIT);
  the forward cap is `rules.slope_mode_speed_mm_s` = 120 mm/s with no floor-confirmed boost; turning on
  the spot is capped at `rules.slope_mode_spin_dps` = 30 deg/s; every brake, planned and emergency, is
  capped at `rules.slope_mode_brake_mm_s2` = 1800 mm/s2; POSTURE TALL is refused (ERR_POSTURE). A robot
  in TALL when slope mode starts is lowered to STAND at the posture rate (19.5 deg, 661 ms), not sat.
  A robot faster than the cap when slope mode starts brakes to it at the slope-mode brake.
- The stop-and-sit rule R24 is unchanged and runs alongside.
- The wheels do not start until the slope figure has been valid for `rules.wheel_start_settle_ms` =
  200 ms after power-up, a set-down, a body change or a hip move (section 7.3).
- `ref_codec.SlopeMode` and `ref_codec.posture_slope_check` are the reference; scenarios
  `scn_c_slope_mode_caps`, `scn_c_slope_mode_lowers_tall`.

### 13.4 Reverse is retrace only (C9a, R26)

Spec `wheels.reverse_rule`. The wheels reverse only back along the straight path the robot has just
driven forward, by at most the distance it drove (wheel odometry) and at most
`rules.retrace_allowance_max_mm` = 200 mm, at the reverse cap, heading held on the inertial yaw
recorded on the way forward (within `rules.retrace_heading_tol_cdeg` = 3.00 deg), with no yaw command.

- The allowance grows with straight forward driving (heading change within the tolerance) up to the
  maximum, and shrinks by what is reversed. SIM_STATUS `retrace_allowance_mm` shows it.
- It is cleared by: pick-up or HELD; a commanded sit, tuck or preen, or the idle sit; any turn on the
  spot or arc; wheel slip (odometry and inertial figures differ by more than
  `rules.retrace_slip_permille` = 10 % or `rules.retrace_slip_cdeg` = 3.00 deg); TALL; motor
  enable low (stop button, fault); power-up and a body change.
- It is kept by a reflex sit after a cliff stop while the encoders and the inertial sensor see no
  movement, so the robot can stand and back away along the path it came in on.
- Any other reverse is refused with ERR_REVERSE_NOT_RETRACE, detail = the allowance left. A
  reversing WHEEL_VELOCITY run stops at the end of the allowance (MOTION_END RETRACE_LIMIT).
- Docking never reverses, so the rule does not touch it.
- `ref_codec.Retrace` is the reference; scenario `scn_c_reverse_is_retrace`.

### 13.5 Six cliff sensors, the side row and stale readings

Revision C adds a side-left and a side-right sensor on small brackets (founder decision 21). They are
`cliff_mm[4]` and `cliff_mm[5]`, `cliff_sensors` bits 4 SIDE_LEFT and 5 SIDE_RIGHT, expected on a flat
floor at 12.0 / 33.8 / 53.0 mm (sit / stand / tall), trigger 32.0 / 53.8 / 73.0 mm (`rules.cliff_floor_side_dmm`,
`rules.cliff_trigger_side_dmm`).

- A side-row trip sets CLIFF_BOW and CLIFF_STERN together: the wheels cannot move the robot sideways,
  so every wheel command is blocked while it lasts. Reason CLIFF_SIDE (NO_FLOOR for no reading). This
  is stricter than the spec, which only says the side-row trip is held (`SPEC_ISSUES.md`); there is
  no free inhibit bit below 16 for a side row.
- Stale readings (spec `cliff.stale_reading`): each reading carries a counter set by the driver only
  when the sensor delivers a new range. A sensor whose counter has not advanced over
  `rules.cliff_stale_readings` = 2 scheduled readings (`rules.cliff_stale_ms` = 20 ms) counts as giving
  no reading (R11, reason NO_FLOOR); if it stays stale for `rules.cliff_stale_fault_ms` = 50 ms more the
  spine raises CLIFF_SENSOR.
- `ref_codec.cliff_evaluate` is the reference and the `cliff` vectors pin every sensor in every pose;
  scenarios `scn_c_side_cliff`, `scn_c_stale_cliff_reading`.

## 14. Faults and inhibits

### 14.1 Fault bits (`faults`)

A fault latches: it stays set until FAULT_CLEAR names it and its clear condition holds. Raising any
fault aborts every motion (reason FAULT, or ESTOP for bit 0), revokes every lease and, unless the row
says otherwise, runs a reflex sit. `fault_joints` in STATUS has a bit per joint that is limp or cut.

| Bit | Name | Raised when | Extra action | FAULT_CLEAR succeeds when |
|---|---|---|---|---|
| 0 | STOP_BUTTON | The stop button is pressed (R21) | Outputs off; no sit is possible | The button is released. Then: core rails on, servo caps rewritten, joints hold where they are, posture SIT |
| 1 | SERVO_OVERTEMP | A servo reaches `temp_cut_C` = 68 C (R5) | Torque off for that servo | That servo is under 52 C (`temp_slow_C` less `thermal_hysteresis_C`) |
| 2 | SERVO_STALL | R4 | That joint limp | Always. The joint then holds where it is |
| 3 | SERVO_BUS | A servo that should be present has not answered for 50 ms while its rail is on. Power-up grace (spec `realtime_controller.power_up_grace`): after MOTOR_ENABLE goes high each hip servo has up to `rules.power_up_grace_ms` = 500 ms for its first answer, and no hip or wheel move starts before all four hip and hub devices have answered; once it has answered the 50 ms rule applies. The neck and head servos have no grace | - | Every such servo answers |
| 4 | WHEEL_BUS | A hub motor has not given its first answer within `rules.power_up_grace_ms` of MOTOR_ENABLE going high, or has not answered for 50 ms after that; or either wheel's measured speed is more than `rules.wheel_mismatch_mm_s` = 50 mm/s from the speed commanded on the previous tick for `rules.wheel_mismatch_ms` = 200 ms (spec `wheels.speed_plausibility`; the travel cap counts the larger of measured and commanded travel) | - | MOTOR_ENABLE is low, or both answer |
| 5 | IMU | The inertial sensor has not answered for 50 ms | - | It answers |
| 6 | CLIFF_SENSOR | GLIDE: a cliff sensor or its multiplexer has not answered for 50 ms (different from "no reading", R11), or a sensor has stayed stale `rules.cliff_stale_fault_ms` = 50 ms beyond `rules.cliff_stale_ms` (section 13.5) | - | All six answer with fresh readings |
| 7 | BATTERY_CRITICAL | R19 | Rails off; no sit | Voltage over `battery_sit_mV`, or DOCK_POWER present. Then as for bit 0 |
| 8 | BODY_CHANGED | The BODY_PRESENT pin changed after boot | MOTOR_ENABLE low at once | Never; reset the spine |
| 9 | SELF_TEST | The boot self-test failed | - | Never; reset the spine |
| 10 | INTERNAL | Loop rule (spec `realtime_controller.loop_timing`): the sum of the last `rules.loop_late_window_ticks` = 20 loop gaps is above `rules.loop_late_window_sum_ms` = 140 ms (a mean above the `rules.loop_design_limit_ms` = 7 ms design limit), or any single gap is above `rules.max_single_gap_ms` = 10 ms (two ticks of the nominal loop); or an internal check failed | - | Never; reset the spine |

### 14.2 Inhibit bits (`inhibit`)

Inhibit bits are live conditions, not latches. Which command each one blocks is in section 7.3.

| Bit | Name | Set while |
|---|---|---|
| 0 | NO_LINK | The link is down |
| 1 | BODY_UNKNOWN | `identity_status` is not OK (R20) |
| 2 | BATTERY_LOW | R18 |
| 3 | ON_PAD | `io` bit DOCK_POWER is set |
| 4 | CLIFF_BOW | R10 or R11 on a bow or side sensor |
| 5 | CLIFF_STERN | R10 or R11 on a stern or side sensor |
| 6 | BUMPER | A bumper is pressed |
| 7 | TILT | R13 |
| 8 | BACK_TOUCH | R15 |
| 9 | HATCH_OPEN | R16 |
| 10 | THERMAL_SLOW | Thermal step is SLOW or higher |
| 11 | THERMAL_SIT | Thermal step is SIT or higher |
| 12 | HELD | R14 |
| 13 | FAULT | Any fault bit other than STOP_BUTTON is latched |
| 14 | ESTOP | Fault bit STOP_BUTTON is latched |
| 15 | SLOPE | R24 |
| 16 | BOOTING | The state is BOOT |
| 17 | SLOPE_MODE | Slope mode is on (R25, section 13.3) |

`inhibit` is u32 in STATE and STATUS. Every bit that can block a command (section 7.3) is below 16,
so ERR_INHIBIT's u16 `detail` always holds the blocking bits. BOOTING (16) blocks nothing by itself;
check C1 refuses commands in BOOT. SLOPE_MODE (17) blocks nothing: slope mode acts through the caps
and through ERR_POSTURE for TALL.

## 15. The 16 body tools and this link

| Body tool | On this link | Notes |
|---|---|---|
| `look` | LEASE (H1, H2, H3), JOINT_MOVE, RENEW | WORLD_HOLD for steady gaze. The 60 deg/s limit while a person speaks is applied by `bodyd` through `duration_ms`. `bodyd` clamps to the envelope first (spec), with `ref_codec.envelope_violation` as the reference; the spine refuses what is still outside |
| `express` | LEASE, JOINT_MOVE (a stream of short moves from the gesture engine), LIGHTS | Eyes and sound go elsewhere. Every target must be inside the envelope (section 8.12) |
| `posture` | LEASE (HIPS, WHEELS; plus neck and head for tuck and preen), POSTURE, RENEW | `bodyd` sets LEAVE_DOCK only when the owner asked. Tuck and preen are POSTURE TUCK, PREEN_LEFT, PREEN_RIGHT; POSTURE SIT ends them |
| `go` | LEASE (HIPS, WHEELS), WHEEL_MOVE, RENEW; result from MOTION_END | `pace` slow or normal is mapped to `speed_mm_s` by `bodyd`; the spec gives no figure for slow. Standing only: `bodyd` lowers TALL first; backing up is a straight retrace within the allowance |
| `go_to` | LEASE, WHEEL_VELOCITY stream from the navigation behaviour | DOCK_APPROACH for the pad |
| `knock` | LEASE (N1, N2, H1, H2, H3), KNOCK, RENEW | Bench-gated off in real firmware (ERR_DEV_ONLY) until `rules.knock_enabled` is 1 |
| `play` | LEASE, JOINT_MOVE stream | Clips cannot command the wheels: `bodyd` never maps a clip to POSTURE or WHEEL_* |
| `stop` | STOP | Always allowed |
| `light` | LIGHTS | |
| `task` | LEASE (T1), JOINT_MOVE on T1 for the tail tick | |
| `status` | GET_STATUS, the latest STATE and SENSORS, GET_JOINT_LIMITS, GET_MOTION_LIMITS, GET_SAFETY_LIMITS, GET_LIMITS_EXT | Crest position, mode and unlock state come from other parts of `bodyd` |
| `see`, `hear_direction`, `say`, `show`, `places` | Nothing | Camera, microphones, speaker, eyes and place memory are not on this link |

## 16. Conformance checklist

Both implementations:

- [ ] K1. Code is generated from, or checked at build or test time against, `messages.json`: every id, name, field order, type, range and payload size.
- [ ] K2. Every `frame` vector in `vectors.json` encodes to exactly its `hex` and decodes to exactly its `fields`.
- [ ] K3. Every `error` vector is rejected, with the error named (section 3.5).
- [ ] K4. Every `stream` vector gives exactly its `expect` list, whatever the chunking.
- [ ] K5. Every `range` vector decodes, and is refused with ERR_RANGE and the `expect_detail` given (the spine answers it; the brain refuses to send it).
- [ ] K6. The receive buffer is bounded at 125 bytes; an endless run of non-zero bytes gives one OVERSIZE and no memory growth.
- [ ] K7. After any bad frame the next good frame is decoded.
- [ ] K8. Limits come from `limits.json`; `limits_crc32` for Glide is 0x229E3EF4 and without hips 0xAAF2AC17, and `limits_ext_crc32` 0x6B891F21 and 0x4A41C1CD, for the current file.
- [ ] K9. Every `envelope` vector gives its `violation` bits, and every one with a `command` gives `expect_result` and `expect_detail` (section 8.12).
- [ ] K10. Every `identity` vector gives exactly its `expect` (section 17.1).
- [ ] K11. Every `version`, `checksum`, `wheel_check` and `cliff` vector gives exactly its expected result (sections 5.3, 9.5, 7.3, 13.5).

Spine:

- [ ] S1. Answers every command within 20 ms, with the response named in the catalogue or an ACK with an error result; HEARTBEAT gets no answer.
- [ ] S2. Applies the frame checks in the order of section 3.5 and the command checks in the order of section 7.3; a refused command changes nothing.
- [ ] S3. A repeated command (same id, `seq` and payload, within 500 ms) gets the stored response and is not executed twice (try it with LEASE and WHEEL_MOVE); the same bytes after 500 ms, or with another payload, are executed.
- [ ] S4. HELLO_ACK reports protocol 2.1, firmware, build flags, body type, identity status, `limits_crc32` and `limits_ext_crc32`; a HELLO 1.0 or 2.0 (vectors `hello_v1_0_old_brain`, `hello_v2_0_old_brain`) gets ERR_VERSION and the link stays down.
- [ ] S5. JOINT_LIMITS for joints 0 to 7, MOTION_LIMITS, SAFETY_LIMITS and LIMITS_EXT pages equal the vectors `joint_limits_*_glide`, `motion_limits`, `safety_limits` and `limits_ext_page_*` apart from `seq`; the extended values come from the constants the firmware was built with.
- [ ] S6. No motion command is accepted without the link, without a lease on each needed resource, with a fault latched, or with a blocking inhibit bit set.
- [ ] S7. With heartbeats stopped the wheels start braking within 105 ms of the last HEARTBEAT and the robot is seated (MOTOR_ENABLE low) within 1500 ms of detection in every allowed mode (budget 1300 ms: braking from 180 mm/s at 1800 mm/s2, or tall to sit).
- [ ] S8. Commands other than HEARTBEAT do not keep the link alive.
- [ ] S9. A motion stops within 5 ms after its intent runs out (at most 250 ms) and after its lease runs out (at most 2000 ms); LEASE with 2001 ms and any `ttl_ms` of 0 or 251 are refused.
- [ ] S10. No joint is ever commanded outside its soft range or faster than its cap, and the wheels never exceed the speed, acceleration, yaw and travel caps, whatever the brain sends (fuzz the command fields).
- [ ] S11. Every accepted motion command produces MOTION_END events that cover each of its resources exactly once.
- [ ] S12. Each row R4, R5, R7 and R10 to R23 does what section 13.2 says, with the persistence time, events, inhibit bit and clearing rule given.
- [ ] S13. With an unknown body or a bad identity checksum MOTOR_ENABLE never goes high, HIPS and WHEELS commands get ERR_UNSUPPORTED_BODY, and JOINT_MOVE still works.
- [ ] S14. Each fault latches, blocks motion, is reported in STATE and STATUS, and clears only by FAULT_CLEAR under its condition; bits 8 to 10 never clear.
- [ ] S15. The state equals the table of section 12 in every tick, and each change sends STATE_CHANGE.
- [ ] S16. STATE is sent every 10 ms and SENSORS every 100 ms while the link is up and not at all while it is down; the per-id `seq` counters go up by one.
- [ ] S17. DEV_HIP_MOVE is refused without a development build and jumper; SIM_INPUT is refused outside the host build.
- [ ] S18. No dynamic memory; no message, field or sequence of messages changes a limit.
- [ ] S19. Without the jumper no commanded N1 to H3 point is ever outside the envelope except inside a spine-owned posture sequence (TUCK, PREEN_LEFT, PREEN_RIGHT, KNOCK) or R17's return from one; check C14 and the per-tick guard act as section 8.12 says.
- [ ] S20. Every wheel deceleration is at most 2000 mm/s2 (1800 in slope mode); emergency stops reach it in the first tick, planned stops ramp over 200 ms, end-of-move and TRAVEL_CAP slowing uses 600 mm/s2; no neck or head gesture starts during an emergency stop (C13).
- [ ] S21. Above 150 mm/s only while FLOOR_CONFIRMED and not in an arc or slope mode; losing it brings the speed to 150 mm/s at 2000 mm/s2.
- [ ] S22. R10 and R11 need two consecutive readings 10 ms apart; R24 (slope) fires after 500 ms over 7 deg and clears after 500 ms under 6 deg.
- [ ] S23. KNOCK follows the profile of section 8.7: N1 at most 10 deg/s over the last 11 deg, torque cap 13.6 %, never more than 3 deg past contact or past 73 deg; real firmware refuses it (ERR_DEV_ONLY) while `rules.knock_enabled` is 0 unless the jumper is fitted.
- [ ] S24. The host build passes every `scenario` vector (section 16.1), and its boot lasts 300 ms.
- [ ] S25. Wheels move only in STAND (ERR_POSTURE otherwise); reverse is a straight retrace within the allowance (ERR_REVERSE_NOT_RETRACE otherwise); arcs are capped at 30 deg/s with no boost (sections 8.5, 8.6, 13.4).
- [ ] S26. Slope mode starts on the first reading of 2 deg or more and ends after 500 ms under 1.5 deg, with the caps of section 13.3; TALL is refused and a TALL robot is lowered to STAND.
- [ ] S27. Six cliff sensors; a side-row trip sets CLIFF_BOW and CLIFF_STERN (reason CLIFF_SIDE); a stale sensor counts as no reading after 20 ms and raises CLIFF_SENSOR 50 ms later; readings run on the 10 ms time base.
- [ ] S28. The host build sends SIM_STATUS every 10 ms while the link is up and honours SIM_INPUT `stalled` and `cliff_stale`; real firmware never sends an id from 0xF0.

Brain (`bodyd`):

- [ ] B1. Opens the device raw, sends 0x00 then HELLO 2.1, repeats HELLO every 250 ms (also while it gets ERR_STATE), refuses to run on ERR_VERSION, and on a 27-byte HELLO_ACK (a 2.0 spine) stops HELLO and heartbeats and refuses to run (section 5.3).
- [ ] B2. Sends HEARTBEAT every 50 ms from a path that stops if the motion loop hangs; never lets the gap reach 80 ms in normal running.
- [ ] B3. Uses the two `seq` counters of section 6.1, waits 50 ms, retries twice with the same bytes, keeps at most one retried command outstanding, and never retries a command after sending STOP.
- [ ] B4. On three failed attempts stops the heartbeat and starts again with HELLO.
- [ ] B5. Only local behaviours send LEASE and RENEW; no model tool call can renew or hold a lease (section 11.2).
- [ ] B6. Sets DOCK_APPROACH and LEAVE_DOCK only from its own behaviours or an owner request, never from a model request alone.
- [ ] B7. Treats ACK as "started", waits for MOTION_END for the outcome, and on a gap in EVENT `seq` sends GET_STATUS.
- [ ] B8. Tolerates unknown enum values and bits from the spine, and unknown message ids (drops them).
- [ ] B9. Reads the limits after HELLO, checks `limits_crc32` and `limits_ext_crc32`, takes no motion lease when either differs, and shows the limits the spine reports, not its own copy.
- [ ] B10. Accepts a serial device path and `tcp://host:port` (default port 27182).
- [ ] B11. Never sends a JOINT_MOVE whose end point is outside the envelope (checks with the same integer test), and uses POSTURE TUCK, PREEN_LEFT, PREEN_RIGHT and SIT for the spine-owned postures.
- [ ] B12. Treats ERR_OUT_OF_ENVELOPE, ERR_BUSY with detail 0x80, REFLEX SLOPE and MOTION_END OUT_OF_ENVELOPE as normal outcomes, not link errors; likewise ERR_POSTURE on a wheel command, ERR_REVERSE_NOT_RETRACE, REFLEX SLOPE_MODE and CLIFF_SIDE and MOTION_END RETRACE_LIMIT.
- [ ] B13. Never asks for wheels outside STAND, never sends a reversing arc, and only reverses straight back within the allowance it tracks from the spine's MOTION_END and SIM_STATUS-equivalent rules (section 13.4).

### 16.1 Behaviour scenarios

The `scenario` vectors are scripts for the host build. Each names a `setup` (defined in
`vectors.json` `scenario_setups`), a list of `steps` the client sends at given times, the
frames it must see in order inside time windows (`expect`), and frames it must see an exact number of
times (`counts`). The rules for reading them are in `scenario_rules`. Windows allow for the 5 ms
tick, the 20 ms answer time and localhost TCP; they are not hardware timings.

The scenarios pin down I-1 to I-8 (section 19), the revision B rules (the envelope refusals and
the per-tick guard, preen and the way back, the knock profile, the slope rule, two-reading cliff
timing, no neck gesture during an emergency stop, floor confirmation lost at 180 mm/s, and the
planned-stop ramp) and the revision C rules (`scn_c_*`: wheels refused in TALL, reverse as retrace,
arc caps, slope mode and its lowering of TALL, the side cliff row, stale readings, a stalled joint,
the knock torque cap seen in SIM_STATUS, and an old brain at HELLO). Their windows are computed from
`limits.json` by `gen_vectors.py`. They have not been run: this package has no host build. A firmware builder runs
them against the host build and reports each as passed, failed or not run.

## 17. Decisions and open points

The spec fixes: USB serial, framed and checksummed; 20 Hz heartbeat and 100 Hz state; a brain-alive
line; intent frames with an expiry of at most 250 ms; the 2 s lease that only `bodyd`'s local
behaviours renew; 100 ms heartbeat loss and sitting within 1.5 s; the limit table; body type codes
0x01 and 0x02. Everything else in this document is a decision made here. The numeric ones are listed
with their reasons in `limits.json` under `decisions`; the gaps and inconsistencies found in the spec
are in `SPEC_ISSUES.md`. The main protocol decisions:

1. COBS framing with a 0x00 delimiter and CRC-16/CCITT-FALSE; 120-byte payload limit; little-endian
   integers only.
2. Two timers on the wire for the spec's two expiry rules: LEASE (2 s) and the per-motion intent
   (250 ms) refreshed by RENEW.
3. JOINT_MOVE for the neck, head and tail is an intent frame (a clamped target with a duration and
   an expiry), not a "raw joint target". Raw targets in the spec's sense are the hips here, behind
   DEV_HIP_MOVE, and Wade's legs, which this version does not address.
4. Wade: recognised, never driven. The spec routes Wade commands through the spine to the gait
   controller in the pelvis; that hop needs its own messages and a major or minor version step.
5. One-entry duplicate cache with stop-and-wait, instead of a sliding window.
6. The state is derived from inputs each tick instead of being stepped by events, so two
   implementations cannot disagree about a missing edge.
7. Lights are on this link; eyes are not (spec: speculum strips "brain via spine", eyes "local").
   The ten pattern names are derived from the spec's expression table, which says "10 named patterns"
   without listing them. How each pattern animates is left to the firmware.
8. The crest position is not on this link: the eye boards report it to the brain directly.
9. SIM_INPUT and the host-build rules of section 18, so that reflexes can be tested over the wire.

10. Revision B: the envelope test in integers (section 8.12), spine-owned postures, the knock
    profile, the slope rule, braking kinds, the identity memory layout (17.1), and the answers to
    I-1 to I-8 (section 19).
11. Revision C (protocol 2.1, section 5.1): a minor step with `proto_minor_min` set to 1; LIMITS_EXT and
    `limits_ext_crc32` (9.5); the side cliff row sets both row bits (13.5); SLOPE_MODE is a status
    bit, bit 17 (14.2); a wheel command inside the start settle is delayed, not refused (7.3);
    SIM_STATUS in a new host-only id range. Bench-gated and founder-default values are named
    constants in `limits.json` `rules` with a `decisions` entry each: `rules.knock_enabled` = 0,
    `rules.backoff_no_allowance_enabled` = 0.

Open, for the hardware bring-up: the GPIO pins of the brain-alive line; the records after the identity
header (17.1); how "wheel load gone" is measured; how knock contact is sensed on the real servo
(section 8.7 assumes a 1 deg lag); USB latency
under load (the 20 ms answer time has not been measured on a Pi); and heartbeat jitter. The spec's
100 ms loss limit with a 50 ms period forgives one late heartbeat and no more. A Python process on
Linux can pause for longer than 50 ms, and each such pause would sit the robot. The heartbeat
sender probably needs a real-time thread or a small native helper; measure before relying on it.

### 17.1 Identity memory layout

The keel interface lists what the identity memory holds (body type, hardware revision, serial number,
pack types, calibration, CRC-32) but not the bytes. The layout below is the spec's firmware proposal
(`realtime_controller.identity_chip_layout_proposed`, read by `gen_limits.py` into `limits.json`
`identity_chip`). It is not part of the keel interface until the lead approves it. The memory answers
at I2C address 0x50.

| Bytes | Content |
|---|---|
| 0 to 1 | Magic: ASCII `R` `B` (0x52 0x42) |
| 2 | Layout version: 1 |
| 3 | Body type: 0x01 Glide, 0x02 Wade |
| 4 | Hardware revision |
| 5 to 12 | Serial number, 8 bytes, reported as `body_serial` in that order |
| 13 to 16 | CRC-32 (ISO-HDLC, as zlib) of bytes 0 to 12, low byte first |
| 17 to 19 | Reserved, 0 |
| 20 onward | Pack and calibration records, each ending in its own CRC-32; their format is not fixed yet and the spine does not need them to report the body |

The spine reads it once in BOOT and reports in HELLO_ACK:

| Case | `identity_status` | `body_type` |
|---|---|---|
| BODY_PRESENT not grounded (memory not read) | NOT_PRESENT | 0 |
| No answer at 0x50, or fewer than 17 bytes read | READ_ERROR | 255 |
| Wrong magic, layout version not 1, or CRC wrong | BAD_CHECKSUM | 255 |
| Good header, body type not 0x01 or 0x02 | UNKNOWN_TYPE | 255 |
| Otherwise | OK | Byte 3 |

`body_hw_rev` and `body_serial` are 0 unless the status is OK. `ref_codec.identity_parse` is the
reference and the `identity` vectors pin each case.

## 18. Host build

The host build is the spine firmware compiled for Linux, for tests and the simulator. It must behave
as this document says in every respect that does not need hardware, plus:

1. It listens on TCP, `127.0.0.1`, port 27182 unless told otherwise, and serves one client. A second
   connection while one is open is closed at once. When the client disconnects the link is lost
   (R17) and the next client starts with HELLO.
2. Command line: `--port N` (default 27182); `--body glide|wade|none|unknown` (default `glide`;
   `unknown` behaves as a chip with a bad checksum); `--dev-jumper` (sets DEV_JUMPER; the host build
   always reports DEV_BUILD and HOST_BUILD). `reset_reason` is HOST_BUILD.
3. It runs in real time: one tick every 5 ms of wall-clock time. It accepts the TCP connection at
   once and stays in BOOT for exactly `host_boot_ms` = 300 ms after it starts; HELLO in that time gets
   ACK ERR_STATE (section 19, I-8).
4. The plant is ideal: a joint's measured position equals its commanded position; the wheels have
   exactly the commanded speed; odometry integrates it; torso pitch equals the pitch commanded for
   the pose plus `pitch_err_cdeg`; roll equals `roll_err_cdeg`. The slope rule (R24) and the tilt rule
   (R13), and slope mode (R25), all read these errors. Since the measured position always equals the commanded one, knock
   contact (section 8.7) is taken to happen when N1's command reaches the knock pose's N1 (72.00 deg);
   the press then runs to 73.00 deg.
4a. The six cliff sensors give a reading in every tick where `t_ms` (time since start) is a multiple of 10.
   Depth frames come at the same instants. FLOOR_CONFIRMED holds while the last two frames show
   `depth_floor_mm` of at least `floor_confirm_mm` (65535 = no floor seen). The knock surface check
   (C12) passes when `depth_floor_mm` is at least `knock_surface_min_mm` and not 65535; the host build
   does not model the reach.
5. Sensors start as: no switch active, every cliff sensor reading the flat-floor distance for the
   pose (the trigger distance less `cliff_drop_mm`, rounded to whole mm), floor ahead 1000 mm (so
   FLOOR_CONFIRMED is set), battery 11800 mV and 76 %, every servo at 30 C.
6. SIM_INPUT replaces all simulated inputs at once and is accepted in every state except BOOT, with
   or without the link. `inputs` bits: 0 BUMPER_LEFT, 1 BUMPER_RIGHT, 2 TOUCH_BACK, 3 GRIP_LEFT,
   4 GRIP_RIGHT, 5 HATCH_OPEN, 6 STOP_BUTTON, 7 DOCK_POWER, 8 LOW_ACCELERATION, 9 WHEEL_LOAD_GONE,
   10 BRAIN_ALIVE_LOW (the host build then does act on the line), 11 BODY_REMOVED (BODY_PRESENT
   changes: fault BODY_CHANGED), 12 SERVO_BUS_SILENT, 13 WHEEL_BUS_SILENT. `cliff_mm[6]`: 0 = flat
   floor, 1 to 254 = that reading, 255 = no reading. `stalled` (new in 2.1, bit = joint N1 to HR):
   that joint's simulated servo reports its cap with a frozen position, so R4 makes it limp after
   `stall_ms`. `cliff_stale` (new in 2.1, `cliff_sensors` bits): that sensor's reading counter stops
   advancing (section 13.5). The other fields are the values to report. The vector
   `sim_input_defaults` holds the starting values.
6a. When a SIM_INPUT takes effect (section 19, I-11): a tick reads its inputs first and handles the
   commands received since the last tick after that, so the cliff readings and depth values a
   SIM_INPUT sets are first read at the first sampling instant of item 4a that is not earlier than the
   tick after the one that handled it. A controller that stands in for the host build (the brain's
   virtual controller) follows the same rule for cliff and depth values; it may apply the other
   inputs up to one tick sooner.
7. Real firmware answers SIM_INPUT with ERR_DEV_ONLY.
8. While the link is up the host build sends SIM_STATUS (0xF0) every 10 ms: the torque and current
   cap in force per joint, the light pattern shown and its time left, the kind of wheel stop running
   (`stop_kind`), the deceleration in use, the wheel rules in force (`sim_status_flags`: SLOPE_MODE,
   RETRACE_ACTIVE, BACKOFF, WHEEL_HOLD, SETTLE) and the retrace allowance. It lets the tests see what
   the ideal plant hides (scenarios `scn_c_sim_status_knock_cap`, `scn_c_reverse_is_retrace`). A brain
   ignores it; real firmware never sends it.
9. The knock runs in the host build whatever `rules.knock_enabled` says.

## 19. Rulings on the integration questions I-1 to I-11

`integration/PROTOCOL_ISSUES.md` found eight places where two correct readings of protocol 1.0 gave
different frames. Each is settled here; this text is binding for protocols 2.0 and 2.1, and the `scenario`
vectors named in brackets test it (section 16.1). Where two readings were equally safe, the one
that is simpler to build and test the same way on both controllers was chosen.

**I-1 STATE_CHANGE reason.** The `reason` of a STATE_CHANGE is the reason of the highest-priority
cause that acted in that computation of the state, in the row order of section 13.2 (R21 first, then
R23, R4, R19, R14, R17, R10, R11, R12, R13, R24, R15, R16, R18, R5, R22, R7, R8, R9). A motion that
ends normally gives its MOTION_END reason (for example DONE when the last motion ends and the state
goes from MOVING to READY). A change caused by an accepted command (a motion starting, HALT, STOP,
FAULT_CLEAR, HELLO) gives NONE. The state is recomputed right after each accepted command, so a
command's response always comes before the STATE_CHANGE it causes. Example: a battery that is both
LOW and CRITICAL in one tick gives FAULT_RAISED, REFLEX BATTERY, one BATTERY_STEP (CRITICAL) and one
STATE_CHANGE READY to FAULT with reason FAULT (`scn_i1_halt_ends_move_reason_none`,
`scn_i1_two_causes_one_tick`).

**I-2 The end of a sit.** A commanded sit (POSTURE SIT) and a reflex sit end in the tick MOTOR_ENABLE
goes low, `motor_enable_off_after_sit_ms` = 200 ms after the hips arrive, not when the hips arrive.
MOTION_END is sent then, and HIPS and WHEELS stay in `active_mask` (and busy, for a reflex sit) until
then. Worst case (section 11.1): 1300 ms (hips seated at 1058 ms), inside the 1500 ms deadline
(`scn_i2_commanded_sit_ends_with_motors_off`, `scn_i2_reflex_sit_busy_until_motors_off`).

**I-3 Odometry during posture changes.** The wheel motion the spine makes during a sit, stand or
tall change, to keep the tyre contact in place, is not odometry: it does not move `odom_x_mm`,
`odom_y_mm` or the heading, and it is not in any MOTION_END `a` or `b`
(`scn_i3_posture_change_leaves_odometry`).

**I-4 Travel cap.** "Never exceeds", measured at standstill. A WHEEL_VELOCITY run plans its stop at
`wheel_accel_mm_s2` = 600 mm/s2 so that the body comes to rest with at most `travel_per_command_mm`
= 1000 mm of path since the run began. Frames during that slowing are accepted and refresh the intent
but cannot raise the speed. MOTION_END TRAVEL_CAP is sent at rest; `a` is measured then
(`scn_i4_travel_cap_never_exceeded`).

**I-5 Cliff REFLEX events.** R10 and R11 send one EVENT REFLEX per row reason in the tick the row's
inhibit bit sets, also when seated (then `mask` 0). When rows set in the same tick for the same
reason, one REFLEX covers them: `a` = every sensor that meets the condition in that tick, `b` = the
largest reading. No REFLEX is sent while a bit stays set (`scn_i5_cliff_while_seated`,
`scn_i5_both_rows_one_tick`).

**I-6 MOTION_END `a` for an abandoned posture change.** `a` = the posture STATE reports in that tick,
after the tick's actions. For a stand abandoned on intent or lease expiry the reflex sit is then
running, so `a` = TRANSITION (4) (`scn_i6_abandoned_stand_reports_transition`).

**I-7 Which joint.** FAULT_RAISED `b` is the joint index when exactly one joint is concerned, and -1
otherwise (for example the whole servo bus silent). For the hottest joint (REFLEX THERMAL `a`,
THERMAL_STEP `mask`), ties go to the lowest joint index (`scn_i7_servo_bus_silent_whole_bus`,
`scn_i7_thermal_tie_lowest_index`).

**I-8 Boot.** The brain repeats HELLO every `hello_retry_ms` = 250 ms for as long as it gets ACK
ERR_STATE or no answer. The host build accepts the TCP connection at once and stays in BOOT for
exactly `host_boot_ms` = 300 ms; the real spine takes at most `boot_max_ms` = 2000 ms
(`scn_i8_hello_during_boot`).

The three questions below (I-9 to I-11) came from the revision B integration run and were written
down in round 7 (2026-12-19) as both controllers, the C++ host build and the brain's virtual
controller, already behave; no message, field, figure or limit changed. The tests named in brackets
check them (firmware ctest, the differential test of `integration/diff/`).

**I-9 A wheel motion that takes over a running one.** The part of the old wheel motion that the new
one does not keep is first brought to rest, or to the part the new one keeps, at no more than the
brake rate (`wheel_brake_mm_s2` = 2000 mm/s2, 1800 in slope mode); the new motion then speeds up at
no more than `wheel_accel_mm_s2` = 600 mm/s2. MOTION_END `a` and `b` of the new motion count from the
tick it was accepted, so they include the run-out of the old one (about 1.3 deg of an old turn at the
full rate) (firmware `integ_opposite_turn_brakes_first_then_turns`,
`integ_straight_superseded_by_turn_or_reversal`; differential `b_opposite_turn_supersedes`).

**I-10 STATE wheel speed in the tick a stop ends.** "At rest" for MOTION_END is judged on the
commanded speed. STATE `wheel_v_mm_s` in that tick may still show the speed read at the start of the
tick (at most one tick of planned slowing, 600 mm/s2 x 5 ms = 3 mm/s); the next STATE shows 0. A
client checks rest on a STATE after the MOTION_END (section 10.1; differential
`i4_travel_cap_at_standstill`).

**I-11 When a SIM_INPUT takes effect (host build).** The cliff and depth values of a SIM_INPUT are
first read at the first 10 ms sampling instant that is not earlier than the tick after the one that
handled it (section 18, item 6a; differential `b_no_floor_bow_while_driving`,
`b_cliff_two_readings`).
