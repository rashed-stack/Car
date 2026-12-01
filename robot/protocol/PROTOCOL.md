# Risha spine link, protocol 1.0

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
  `reflex`, `poses`).
- `vectors.json` holds 163 golden frames and streams; `ref_codec.py` is the reference codec.
- Nothing here has been run on hardware. Section 17 lists what the spec left open and what was decided.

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
   sends part of a frame: if its transmit buffer has no room for a whole frame, it drops the frame.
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

**HELLO, seq 1, protocol 1.0** (vector `hello_v1_0`):

| Step | Bytes (hex) |
|---|---|
| id, seq, payload (`proto_major` 1, `proto_minor` 0) | `01 01 01 00` |
| CRC-16 of those four bytes | 0xF675 |
| Raw frame, CRC low byte first | `01 01 01 00 75 F6` |
| Cut at the zero: pieces `01 01 01` and `75 F6` | |
| Stuffed: code 04, piece, code 03, piece | `04 01 01 01 03 75 F6` |
| On the wire, with delimiter | `04 01 01 01 03 75 F6 00` |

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

The protocol version is `major.minor`, now 1.0. Within one major version a later minor version may
only add message ids, enum values and bits in positions that were unused. It never changes the
payload of an existing message. Different major versions do not talk to each other.

### 5.2 Exchange

1. The brain raises the brain-alive line, sends one 0x00, then HELLO with the version it implements.
2. The spine answers within `ack_deadline_ms` = 20 ms:
   - in BOOT: ACK with result ERR_STATE (section 7.3, check C1);
   - otherwise HELLO_ACK.
3. The brain repeats HELLO every `hello_retry_ms` = 250 ms until a HELLO_ACK arrives. HELLO is the
   only command retried without limit.

HELLO_ACK always carries the full report, whatever its `result`:

| Field | Content |
|---|---|
| `result` | OK: the link is now up. ERR_VERSION: the major versions differ; the link stays down. ERR_NO_LINK: the brain-alive line is low; the link stays down |
| `proto_major`, `proto_minor` | The version the spine implements |
| `fw_major`, `fw_minor`, `fw_patch` | Firmware version |
| `build_flags` | DEV_BUILD, DEV_JUMPER (jumper fitted, read at boot), HOST_BUILD |
| `body_type` | From the keel identity chip, read once in BOOT: 0 NONE, 1 GLIDE, 2 WADE, 255 UNKNOWN |
| `identity_status` | OK; NOT_PRESENT (the BODY_PRESENT pin is not grounded: `body_type` 0); READ_ERROR (no answer from the memory at I2C 0x50), BAD_CHECKSUM, UNKNOWN_TYPE (checksum good, type code not 0x01 or 0x02): `body_type` 255 for these three |
| `body_hw_rev`, `body_serial` | From the chip; zero unless `identity_status` is OK |
| `limits_crc32` | Checksum of the limit table in force (section 9.3) |
| `uptime_ms`, `reset_reason` | Time since the spine booted, and why it booted |

When the link comes up the spine: clears its duplicate cache (section 6.3); sets the counters of
STATE, SENSORS, EVENT and LOG to 0; starts the heartbeat timer as if a HEARTBEAT had just arrived;
starts sending STATE and SENSORS.

A HELLO that arrives while the link is up is a restart: the spine first does everything it does for
a lost link (section 13, row R17, reason LINK_LOST), then answers and brings the link up again. The
reflex sit keeps running; until it ends, commands for the hips and wheels get ERR_BUSY.

After HELLO_ACK OK the brain should read the limits (GET_JOINT_LIMITS for joints 0 to 7, then
GET_MOTION_LIMITS) and check them against `limits_crc32`.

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
  STATUS, JOINT_LIMITS or MOTION_LIMITS), or an ACK carrying an error result. HEARTBEAT gets none.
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

- its catalogue entry has `retry: true`, and it is not HELLO, GET_STATUS, GET_JOINT_LIMITS or
  GET_MOTION_LIMITS (those four are always executed afresh);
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
| 0x11 | ERR_VERSION | Only in HELLO_ACK: major versions differ | - |
| 0x12 | ERR_RANGE | A field is outside its catalogue range, or a cross-field rule is broken | 1-based index of the first offending field |
| 0x13 | ERR_STATE | The command is not accepted in this state | The state (enum `state`) |
| 0x14 | ERR_INHIBIT | An inhibit condition blocks this command | The inhibit bits that block it |
| 0x15 | ERR_NO_LEASE | A resource the command needs has no lease | The resources without a lease |
| 0x16 | ERR_BUSY | A reflex sequence holds a resource the command needs | The resources held |
| 0x17 | ERR_UNSUPPORTED_BODY | The identified body cannot do this | `body_type` |
| 0x18 | ERR_DEV_ONLY | Needs a development build with the jumper fitted (DEV_HIP_MOVE), or the host build (SIM_INPUT) | 0 |
| 0x19 | ERR_FAULT_ACTIVE | A latched fault blocks this command; for FAULT_CLEAR, some named faults could not be cleared | The latched fault bits; for FAULT_CLEAR, the named bits still latched |
| 0x1A | ERR_POSTURE | Wrong posture for this command | The posture (enum `posture`) |
| 0x1B | ERR_NO_SURFACE | KNOCK: the depth sensor shows no surface in reach | The depth reading in mm (65535 = none) |
| 0x1C | ERR_BAD_LENGTH | Wrong payload length | The payload length received |
| 0x1D | ERR_UNKNOWN_ID | The id is not a brain-to-spine message | 0 |
| 0x1E | ERR_INTERNAL | The spine could not process the command | 0 |

### 7.2 `detail` for OK_CLAMPED

| Command | Bit field | Bits |
|---|---|---|
| JOINT_MOVE | `clamp_detail_joints` | 0 to 5: that joint's target was moved to its soft limit. 8 DURATION: the move takes longer than asked because of a speed cap |
| WHEEL_MOVE, WHEEL_VELOCITY | `clamp_detail_wheels` | 0 SPEED: the speed asked is above the cap in force for that direction. 1 YAW_RATE: the turn rate asked is above the cap in force |
| DEV_HIP_MOVE | `clamp_detail_hips` | 0 LEFT, 1 RIGHT: target moved to the soft limit. 8 DURATION |

No other command returns OK_CLAMPED. Caps can fall while a motion runs (floor no longer confirmed,
thermal step SLOW); the spine then applies the lower cap without a message.

### 7.3 The order of checks on a command

After the frame checks of section 3.5 and the duplicate rule of section 6.3, the spine applies these
checks in this order and answers with the first that fails. A refused command changes nothing: it
starts no motion, refreshes no intent and resets no timer.

| # | Check | Result |
|---|---|---|
| C1 | State is BOOT and the command is not GET_STATUS | ERR_STATE, detail 0 |
| C2 | `needs_link` is true and the link is down | ERR_NO_LINK |
| C3 | A field is out of range, or a cross-field rule of section 8 is broken | ERR_RANGE |
| C4 | DEV_HIP_MOVE without DEV_BUILD and DEV_JUMPER; SIM_INPUT outside the host build | ERR_DEV_ONLY |
| C5 | The command needs a GLIDE body (column "Needs GLIDE" below) and `body_type` is not GLIDE | ERR_UNSUPPORTED_BODY |
| C6 | Motion command and any fault is latched | ERR_FAULT_ACTIVE |
| C7 | LEASE and the state is not READY, MOVING or DOCKED | ERR_STATE |
| C8 | Motion command and a blocking inhibit bit is set (table below) | ERR_INHIBIT |
| C9 | Motion command in the wrong posture (table below) | ERR_POSTURE |
| C10 | Motion command and a needed resource has no unexpired lease | ERR_NO_LEASE |
| C11 | Motion command and a needed resource is held by a reflex sequence | ERR_BUSY |
| C12 | KNOCK and the floor confirmed ahead by the depth sensor is not available or under `knock_surface_min_mm` = 150 mm | ERR_NO_SURFACE |

"Motion command" means JOINT_MOVE, POSTURE, WHEEL_MOVE, WHEEL_VELOCITY, KNOCK and DEV_HIP_MOVE.

| Command | Resources it uses (C11) | Leases it needs (C10) | Needs GLIDE (C5) | Blocking inhibit bits (C8) | Posture (C9) |
|---|---|---|---|---|---|
| JOINT_MOVE | The joints in `mask` | The same | no | HELD | any |
| POSTURE SIT | HIPS, WHEELS | none | no | HELD | any |
| POSTURE STAND, TALL | HIPS, WHEELS | HIPS, WHEELS | yes | HELD, TILT, BACK_TOUCH, HATCH_OPEN, THERMAL_SIT; BATTERY_LOW unless flag DOCK_APPROACH; ON_PAD unless flag LEAVE_DOCK | any |
| POSTURE TUCK | HIPS, WHEELS, N1, N2, H1, H2, H3 | N1, N2, H1, H2, H3 | no | HELD | any |
| WHEEL_MOVE, WHEEL_VELOCITY | WHEELS | WHEELS | yes | HELD, TILT, BACK_TOUCH, HATCH_OPEN, THERMAL_SIT; BATTERY_LOW unless flag DOCK_APPROACH; ON_PAD unless flag LEAVE_DOCK; and by direction: forward (distance > 0 or v > 0) is blocked by CLIFF_BOW and BUMPER; reverse (distance < 0 or v < 0) and any turn (turn or yaw rate not 0) are blocked by CLIFF_STERN | STAND or TALL |
| KNOCK | N1, N2, H1, H2, H3 | The same | no | HELD | SIT |
| DEV_HIP_MOVE | HIPS, WHEELS | HIPS, WHEELS | yes | HELD, TILT, BACK_TOUCH, HATCH_OPEN, THERMAL_SIT, BATTERY_LOW, ON_PAD | any |

On a body that is not GLIDE the posture is always SIT (or TUCK), POSTURE SIT succeeds at once, and
POSTURE TUCK moves the neck only.

What each state lets through (a summary of the checks above; "checks" means C3 to C12 decide):

| Command | BOOT | SAFE_SIT | READY, MOVING | DOCKED | HELD | FAULT, ESTOP |
|---|---|---|---|---|---|---|
| GET_STATUS | answered | answered | answered | answered | answered | answered |
| HELLO, GET_JOINT_LIMITS, GET_MOTION_LIMITS, SIM_INPUT | ERR_STATE | answered | answered | answered | answered | answered |
| STOP | ERR_STATE | OK | OK | OK | OK | OK |
| HEARTBEAT | ignored | ignored | resets the timer | resets the timer | resets the timer if the link is up | resets the timer if the link is up |
| LEASE | ERR_STATE | ERR_NO_LINK | checks | checks | ERR_STATE | ERR_STATE |
| RENEW, HALT, LIGHTS, FAULT_CLEAR | ERR_STATE | ERR_NO_LINK | checks | checks | checks if the link is up | checks if the link is up |
| Motion commands | ERR_STATE | ERR_NO_LINK | checks | checks (ON_PAD) | ERR_INHIBIT (HELD) | ERR_FAULT_ACTIVE |

(In HELD, FAULT and ESTOP the link may be up or down; when it is down, C2 answers ERR_NO_LINK first.)

## 8. Message catalogue and what each command does

| Id | Name | Direction | Payload bytes | Response | Needs link | Retried |
|---|---|---|---|---|---|---|
| 0x01 | HELLO | brain to spine | 2 | HELLO_ACK | no | yes |
| 0x02 | HEARTBEAT | brain to spine | 0 | - | yes | no |
| 0x03 | GET_STATUS | brain to spine | 0 | STATUS | no | yes |
| 0x04 | GET_JOINT_LIMITS | brain to spine | 1 | JOINT_LIMITS | no | yes |
| 0x05 | GET_MOTION_LIMITS | brain to spine | 0 | MOTION_LIMITS | no | yes |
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
| 0x70 | SIM_INPUT | brain to spine | 16 | ACK | no | yes |
| 0x80 | ACK | spine to brain | 4 | - | - | - |
| 0x81 | HELLO_ACK | spine to brain | 27 | - | - | - |
| 0x82 | STATUS | spine to brain | 48 | - | - | - |
| 0x83 | JOINT_LIMITS | spine to brain | 18 | - | - | - |
| 0x84 | MOTION_LIMITS | spine to brain | 52 | - | - | - |
| 0xA0 | STATE | spine to brain | 47 | - | - | - |
| 0xA1 | SENSORS | spine to brain | 35 | - | - | - |
| 0xA2 | EVENT | spine to brain | 13 | - | - | - |
| 0xA3 | LOG | spine to brain | 1 to 101 | - | - | - |

Id ranges: 0x01 to 0x0F link and queries; 0x10 to 0x1F commands; 0x70 to 0x7F host-build and
development messages; 0x80 to 0x8F responses; 0xA0 to 0xAF unsolicited. Brain-to-spine ids are below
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
- A motion ends early, with the reason shown, on: intent expiry (INTENT_EXPIRED), lease expiry
  (LEASE_EXPIRED), HALT (HALTED), STOP (STOPPED), a lost link (LINK_LOST), a fault (FAULT or ESTOP)
  or a reflex (the reflex's reason).
- How a resource stops when its motion ends early: a joint stops within one tick and holds its
  commanded position; the wheels brake at `wheel_brake_mm_s2` = 2000 mm/s2 and then hold zero speed;
  the hips are covered in section 8.4.
- A joint with no motion running holds its last commanded position within its torque or current cap.
- At thermal step SLOW every joint speed cap, the hip pose rate, the wheel speed caps and the yaw
  rate cap are multiplied by `thermal_slow_pct` / 100 = 0.5. Reflex sits are not slowed.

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
   command finish at T as usual.

The 60 deg/s head limit while a person is speaking is a `bodyd` rule; the spine does not know about speech.

### 8.4 POSTURE

`pose` SIT, STAND, TALL or TUCK; `flags` DOCK_APPROACH (bit 0), LEAVE_DOCK (bit 1); `ttl_ms`.

Hip targets come from `poses.hips`: sit -10.10 deg, stand 13.50 deg, tall 33.00 deg (the spec's
35.00 deg lies outside the soft range; see `SPEC_ISSUES.md`).

- **STAND, TALL**: the spine raises MOTOR_ENABLE if it is low, waits until both hip servos and both
  hub motors answer (at most 500 ms; otherwise fault SERVO_BUS or WHEEL_BUS), then moves both hips
  together at `hip_pose_rate_cdps` = 29.50 deg/s (0.8 s from sit to stand) to the target, controlling
  the wheels as the change needs. Going from SIT to TALL does not pause at the stand angle.
- **SIT**: the wheels brake to rest, the hips move to the sit angle at the same rate, and
  `motor_enable_off_after_sit_ms` = 200 ms later MOTOR_ENABLE goes low.
- **TUCK**: the SIT sequence if not seated, then N1, N2, H1, H2, H3 move to `poses.tuck_cdeg` in a
  straight line at their speed caps.
- STAND, TALL and SIT never move a core joint. If WORLD_HOLD is running, it keeps the head level
  through the change.
- MOTION_END for a posture command has `a` = the posture reached.
- If the intent or the lease on HIPS or WHEELS runs out during a change to STAND or TALL, the spine
  abandons the change and runs a reflex sit (MOTION_END reason INTENT_EXPIRED or LEASE_EXPIRED). A
  change to SIT, once started, needs no renewal.
- HALT with HIPS during a change: the hips stop and hold where they are.

Posture reported in STATE and STATUS:

| Value | When |
|---|---|
| SIT | MOTOR_ENABLE is low, or the hips are within `hip_pose_tolerance_cdeg` = 3.00 deg of the sit angle and no posture sequence is running. Always, on a body that is not GLIDE |
| STAND, TALL | The hips are within the tolerance of that angle and no posture sequence is running |
| TUCK | A POSTURE TUCK has finished, until the next accepted motion command or reflex that uses N1, N2 or H1 |
| TRANSITION | A posture sequence or a reflex sit is running |
| UNKNOWN | None of the above (for example after HALT in mid-change, or after DEV_HIP_MOVE) |

While MOTOR_ENABLE is low the hip servos have no power and `joint_pos_cdeg` for HL and HR is 32767.

### 8.5 WHEEL_MOVE

Turn in place by `turn_cdeg`, then drive straight by `distance_mm` (either may be 0).

- Speed: `speed_mm_s` is clamped to the cap in force for the direction of travel: forward
  `wheel_speed_fwd_mm_s` = 200, or `wheel_speed_fwd_confirmed_mm_s` = 350 while the depth sensor
  confirms at least `floor_confirm_mm` = 300 mm of floor ahead (`io` bit FLOOR_CONFIRMED); reverse
  `wheel_speed_rev_mm_s` = 100. `yaw_rate_dps` is clamped to `yaw_rate_dps` = 90.
- Acceleration: neither wheel's rim speed changes faster than `wheel_accel_mm_s2` = 600 mm/s2, in
  the turn and in the straight, speeding up and in the planned slowing at the end.
- The path of the body centre in one command cannot exceed `travel_per_command_mm` = 1000 mm: the
  field range already prevents it.
- MOTION_END: `a` = distance covered along the heading in mm (signed), `b` = heading change in
  cdeg (signed), measured. Both are reported whatever the reason, so the caller always learns how far
  the robot got and why it stopped.
- When no wheel motion is running and the posture is STAND, TALL or UNKNOWN, the hub motors hold
  zero speed.

### 8.6 WHEEL_VELOCITY

A velocity set-point for `bodyd`'s local navigation behaviours. The first accepted frame while no
wheel motion is running starts a run; each later accepted frame replaces the set-point and sets the
intent to its own `ttl_ms`. `v_mm_s` and `yaw_rate_cdps` are clamped to the caps in force, and the
acceleration rule of section 8.5 applies.

The run ends when its intent or lease runs out, on HALT, STOP, a reflex, or when the path of the
body centre since the run began reaches `travel_per_command_mm` (reason TRAVEL_CAP: brake and wait).
A set-point of zero does not end the run. MOTION_END carries `cmd_seq` = the `seq` of the frame that
started the run, `a` = signed distance along the path in mm, `b` = net heading change in cdeg.

A refused WHEEL_VELOCITY frame (for example ERR_INHIBIT because a cliff bit has set) leaves the run
as it was and does not refresh its intent.

### 8.7 KNOCK

Only when seated. Sequence: N1, N2, H1, H2, H3 move in a straight line at their speed caps to
`poses.knock_cdeg` with N2 `poses.knock_lift_cdeg` = 15.00 deg short; then for each tap N2 goes down
to the knock angle in half of `knock_tap_period_ms` = 400 ms and back up in the other half; then all
five joints return to `poses.neck_rest_cdeg`. The tip force is bounded by the servo torque caps, not
by this sequence. MOTION_END has `a` = taps completed.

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

### 8.11 GET_STATUS, GET_JOINT_LIMITS, GET_MOTION_LIMITS

Answered in every state except BOOT (GET_STATUS also in BOOT), with or without the link. STATUS
repeats the state, posture, inhibit and fault bits of STATE and adds: body identity, battery, `io`,
the thermal step and hottest servo, the last fault and last reflex since boot, the receive error
count, and the time left on every lease and intent. In BOOT, STATUS has state BOOT, inhibit bit
BOOTING, `body_type` 0 and `identity_status` NOT_PRESENT until the identity has been read.

## 9. Limits

### 9.1 The limit table

`limits.json` is generated from `design/spec.json` by `gen_limits.py` and compiled into the spine. It
holds, with the unit in every key name: per joint the hard range, the soft range (hard range less
2 degrees), the speed cap, the torque or current cap and the temperature ladder; the wheel speed,
acceleration, braking and yaw caps (also grouped per mode in `wheel_modes`); lease, intent and
heartbeat times; cliff trigger distances per sensor row and pose; tilt and battery thresholds; the
named poses; and the timing decisions of this protocol (`link`, `reflex`).

The identity chip selects which joints exist; it never changes a number:

| `body_type` | Joints present | MOTOR_ENABLE | HIPS and WHEELS commands |
|---|---|---|---|
| GLIDE (1) | 0 to 7 | Raised by the spine when a posture needs it | Accepted |
| NONE (0), UNKNOWN (255) | 0 to 5 | Stays low | ERR_UNSUPPORTED_BODY |
| WADE (2) | 0 to 5 | Stays low in protocol 1.x | ERR_UNSUPPORTED_BODY |

Wade is recognised and reported, but protocol 1.x does not drive it (section 17).

### 9.2 Reading the limits back

GET_JOINT_LIMITS (one joint) returns JOINT_LIMITS, GET_MOTION_LIMITS returns MOTION_LIMITS. Every
field of both has the same name as its key in `limits.json` (`joints[i]` and `motion`), so a spine
fills them straight from the table and a brain can show them as they are. For a joint the body does
not have, `present` is 0 and every other field except `joint` is 0. The vectors
`joint_limits_*_glide` and `motion_limits` are the exact payloads a conforming spine returns for the
current table.

### 9.3 Limit-table checksum

`limits_crc32` in HELLO_ACK is CRC-32 (ISO-HDLC, the one in zlib: reflected polynomial 0xEDB88320,
initial value 0xFFFFFFFF, final XOR 0xFFFFFFFF, check value of `123456789` 0xCBF43926) over 196
bytes: the JOINT_LIMITS payloads for joints 0 to 7 in order (18 bytes each, as the spine would
report them for the identified body), followed by the MOTION_LIMITS payload (52 bytes).

For the current `limits.json`: Glide 0x9BA889B9; any body without hips (none, unknown, Wade)
0x76DA83AB. `ref_codec.limits_crc32(limits, body_type)` computes it.

### 9.4 The brain can never raise a limit

- No message writes a limit. The spine's table changes only with its firmware.
- A command field cannot express a value above the table: the catalogue ranges are generated from
  `limits.json`, and a value outside its range is refused (ERR_RANGE), never accepted.
- Inside the range the spine only ever reduces: targets to the soft range, speeds to the cap in
  force. The cap in force can be lower than the table (thermal step SLOW, floor not confirmed), never
  higher.
- A lease or an intent cannot be longer than the table allows, and nothing the brain sends extends
  a heartbeat deadline.
- Development messages do not lift a limit either: DEV_HIP_MOVE is clamped like any other move.

## 10. Telemetry and events

Unsolicited frames are sent only while the link is up.

### 10.1 STATE: every `state_period_ms` = 10 ms (100 Hz)

State, posture, inhibit bits, fault bits, `active_mask` (resources with a motion or a reflex
sequence running), `lease_mask` (resources with an unexpired lease), the eight joint positions
(32767 = not available), body speed and turn rate, odometry since boot (not reset by HELLO), torso
pitch and roll, and `hb_age_ms`, the age of the last HEARTBEAT.

### 10.2 SENSORS: every `sensors_period_ms` = 100 ms (10 Hz)

Battery voltage, current and charge, pack temperature, servo temperatures and loads, the four cliff
readings (bow left, bow right, stern left, stern right), the floor confirmed ahead, `io` and the
thermal step.

`io` bits: 0 BUMPER_LEFT, 1 BUMPER_RIGHT, 2 TOUCH_BACK, 3 GRIP_LEFT, 4 GRIP_RIGHT, 5 HATCH_OPEN,
6 STOP_BUTTON (pressed), 7 DOCK_POWER (pad voltage on the belly contacts), 8 CHARGING,
9 FLOOR_CONFIRMED, 10 BRAIN_ALIVE_LINE (high), 11 MOTOR_ENABLE (driven high), 12 NECK_RAIL_ON,
13 SMALL_SERVO_RAIL_ON, 14 BODY_PRESENT, 15 DEV_JUMPER.

### 10.3 EVENT: when something happens

Fields: `t_ms`, `event`, `reason`, `mask`, `cmd_id`, `cmd_seq`, `a`, `b`. `cmd_id` and `cmd_seq` are
0 except in MOTION_END.

| `event` | Sent when | `reason` | `mask` | `a` | `b` |
|---|---|---|---|---|---|
| 1 MOTION_END | Resources of an accepted motion command have ended (section 8.1). `cmd_id`, `cmd_seq` name the command | DONE, SUPERSEDED, INTENT_EXPIRED, LEASE_EXPIRED, HALTED, STOPPED, LINK_LOST, TRAVEL_CAP, FAULT, ESTOP, or a reflex reason | The resources that ended | WHEEL_MOVE, WHEEL_VELOCITY: distance in mm. POSTURE: posture reached. KNOCK: taps done. Otherwise 0 | WHEEL_MOVE, WHEEL_VELOCITY: heading change in cdeg. Otherwise 0 |
| 2 REFLEX | A reflex of section 13.2 fired | CLIFF, NO_FLOOR, BUMPER, TILT, HELD, BACK_TOUCH, HATCH, BATTERY, THERMAL, IDLE | The resources it stopped or took | CLIFF, NO_FLOOR: sensors involved (`cliff_sensors` bits). BUMPER: `bumpers` bits. TILT: pitch error in cdeg. HELD: `held_cause` bits. BATTERY: charge in percent. THERMAL: index of the hottest joint. Otherwise 0 | CLIFF: largest reading in mm. TILT: roll error in cdeg. BATTERY: pack voltage in mV. THERMAL: its temperature in C. Otherwise 0 |
| 3 FAULT_RAISED | A fault bit latched | FAULT, or ESTOP for the stop button | The resources it stopped | Fault bit number | Joint index, or -1 |
| 4 FAULT_CLEARED | FAULT_CLEAR cleared something | NONE | 0 | The fault bits cleared | 0 |
| 5 STATE_CHANGE | The state changed (section 12) | The reason of the cause, or NONE | 0 | Old state | New state |
| 6 THERMAL_STEP | The thermal step changed | THERMAL | The resource of the hottest joint | New step (enum `thermal_step`) | Hottest servo temperature in C |
| 7 BATTERY_STEP | The battery step changed | BATTERY | 0 | New step (enum `battery_step`) | Pack voltage in mV |
| 8 LINK_LOST | The link was lost (the frame is sent although the link is now down; nothing follows it) | LINK_LOST (heartbeat, restart, closed connection) or BRAIN_ALIVE_LINE | 0xFF | Age of the last HEARTBEAT in ms | 0 |

When one cause produces several events they are sent in this order: MOTION_END, then REFLEX or
FAULT_RAISED or LINK_LOST, then THERMAL_STEP or BATTERY_STEP, then STATE_CHANGE.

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
  between two heartbeats under 80 ms. HEARTBEAT has no payload and no response.
- Only a valid HEARTBEAT frame resets the timer. No other message does: a brain that still sends
  commands but no heartbeats is lost. A HEARTBEAT that arrives while the link is down is ignored,
  with no answer.
- The link is lost when any of these is true: 100 ms have passed since the last HEARTBEAT; the
  brain-alive line has been low for `brain_alive_low_ms` = 20 ms; a HELLO arrives; (host build) the
  TCP connection closes.
- On loss the spine does row R17 of section 13.2. The link stays down until the next HELLO.
- Timing the spine must meet, measured from the tick in which the loss is detected: the wheels start
  braking and the core joints start toward rest in that tick; the robot is seated within
  `brain_lost_sit_ms` = 1500 ms. With the numbers in `limits.json` the worst case (350 mm/s, tall
  pose) is `worst_case_reflex_sit_ms` = 1133 ms.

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
- When the intent runs out the motion ends with reason INTENT_EXPIRED and stops as in section 8.1.
- `bodyd` should send RENEW at twice the rate the intent needs (every 100 ms for a 250 ms intent),
  so that one lost frame does not stop a motion.

### 11.4 Example: `go` 60 cm forward at 200 mm/s (about 3.4 s)

| Time (ms) | Brain sends | Spine |
|---|---|---|
| 0 | LEASE mask HIPS+WHEELS (0xC0), 2000 ms | ACK OK. Leases end at 2000 |
| 5 | WHEEL_MOVE 600 mm, 200 mm/s, ttl 250 | ACK OK. Motion starts; intent ends at 255 |
| 100, 200, ... | RENEW mask WHEELS, ttl 250 (from the local behaviour that watches the move) | ACK OK each time; intent moves on |
| 1000, 2000, 3000 | LEASE mask HIPS+WHEELS, 2000 ms (the same local behaviour, if it still wants the move) | ACK OK; lease moves on |
| about 3400 | | EVENT MOTION_END, reason DONE, `a` = 600, `b` = 0 |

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
state). Entering a state never starts a motion by itself; the actions belong to the cause.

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

1. The wheels brake at `wheel_brake_mm_s2` = 2000 mm/s2 to rest.
2. The hips move to the sit angle at `hip_reflex_sit_dps` = 45 deg/s. This rate is not reduced by the
   thermal step.
3. `motor_enable_off_after_sit_ms` = 200 ms after the hips arrive, MOTOR_ENABLE goes low.

While it runs, HIPS and WHEELS are in `active_mask`, the posture reads TRANSITION and commands that
use HIPS or WHEELS get ERR_BUSY. It cannot be halted or superseded. If the robot is already seated
(MOTOR_ENABLE low) or the body is not GLIDE, it does nothing. While inhibit bit HELD is set the hips
do not move: the sit is remembered and runs when HELD clears.

### 13.2 Reflex table

"Abort" means: end the running motions on the resources named, with MOTION_END and the row's reason,
and revoke their leases. Persistence times are continuous time with the condition true.

| # | Condition | The spine does | Reason, inhibit bit | Ends when |
|---|---|---|---|---|
| R1 | A joint target is outside the soft range (hard range less 2 deg) | Clamps it | - | - |
| R2 | A motion would exceed a joint speed cap (N1, N2 150; H1 300; H2, H3 240; T1 400; hips 90 deg/s) | Caps the speed | - | - |
| R3 | Always | Programs each servo's torque or current cap: N1, N2 50 % of stall; hips 60 %, and 25 % while retracting; H1, H2, H3, T1 600 mA. Written at boot and after every rail power-up | - | - |
| R4 | A servo is at its cap and its position changes by less than 0.5 deg for `stall_ms` = 100 ms | That joint goes limp. Fault SERVO_STALL | FAULT | FAULT_CLEAR |
| R5 | Hottest servo at or above 55 / 62 / 68 C | 55: thermal step SLOW, caps halved (section 8.1). 62: step SIT: abort HIPS and WHEELS, sit. 68: step CUT: torque off for that servo, fault SERVO_OVERTEMP. EVENT THERMAL_STEP at each change | THERMAL; THERMAL_SLOW, THERMAL_SIT | A step is left when the hottest servo is `thermal_hysteresis_C` = 3 C below its threshold |
| R6 | A wheel command asks for more than a cap | Clamps speed, acceleration and yaw rate (sections 8.5, 8.6) | - | - |
| R7 | A velocity run has covered `travel_per_command_mm` = 1000 mm | Abort WHEELS (brake, wait) | TRAVEL_CAP | - |
| R8 | An intent has run out | That motion ends (section 11.3) | INTENT_EXPIRED | - |
| R9 | A lease has run out under a running motion | That motion ends (section 11.2) | LEASE_EXPIRED | - |
| R10 | GLIDE: a cliff sensor reads more than the trigger distance for its row and the pose (`cliff_trigger_dmm`: bow 44.0 / 68.4 / 90.1 mm, stern 44.0 / 41.8 / 39.8 mm for sit / stand / tall) for `cliff_persist_ms` = 10 ms | Sets the row's bit. In the tick the bit sets, if the posture is not SIT or TUCK: abort HIPS and WHEELS, brake, back off (below), sit. While the bit stays set it blocks commands as in section 7.3 and nothing more | CLIFF; CLIFF_BOW or CLIFF_STERN | The bit clears as soon as both sensors of the row read under the trigger |
| R11 | GLIDE: a cliff sensor returns no reading (glass, gloss black) for 10 ms | As R10 | NO_FLOOR; CLIFF_BOW or CLIFF_STERN | As R10 |
| R12 | A bumper is pressed | Sets the bit. If the wheels are driving forward: abort WHEELS (brake; no sit) | BUMPER; BUMPER | Both bumpers released |
| R13 | Torso pitch differs from the pitch commanded for the pose (`poses.body_pitch_cdeg`: 0 / 7.00 / 13.30 deg), or roll differs from 0, by more than `tilt_limit_cdeg` = 15.00 deg for `tilt_persist_ms` = 100 ms. Not evaluated while HELD | Abort HIPS and WHEELS, sit | TILT; TILT | Inside the limit for `tilt_clear_ms` = 1000 ms |
| R14 | Measured acceleration under `pickup_accel_mg` = 0.5 g for `pickup_persist_ms` = 60 ms, or wheel load gone while standing, or a grip touched | Abort everything. Wheels off (no torque). N1 and N2 limited to `neck_soft_torque_permille` = 15 % of stall. Hips hold. While the bit is set the spine drives no joint anywhere: sits, and R17's move to rest, wait until it clears | HELD; HELD | All causes gone for `held_clear_ms` = 1000 ms. Then: neck caps restored, joints hold where they are, a deferred sit runs |
| R15 | The back touch zone is touched | Abort HIPS and WHEELS, sit | BACK_TOUCH; BACK_TOUCH | Released |
| R16 | The battery hatch switch opens | Abort HIPS and WHEELS, sit | HATCH; HATCH_OPEN | Closed |
| R17 | The link is lost (section 11.1) | EVENT LINK_LOST. Abort everything (reason LINK_LOST). Wheels brake. All six core joints go to `poses.neck_rest_cdeg` at their speed caps. Sit. Lights off. Telemetry stops | LINK_LOST or BRAIN_ALIVE_LINE; NO_LINK | The next HELLO answered OK |
| R18 | Charge at or under `battery_dock_only_pct` = 15 %, or voltage at or under `battery_sit_mV` = 10200 mV, for `battery_persist_ms` = 1000 ms | Battery step LOW. Abort HIPS and WHEELS and sit, unless the running wheel or posture motion carries flag DOCK_APPROACH. From then on only commands with DOCK_APPROACH may stand or drive | BATTERY; BATTERY_LOW | Charge at or over `battery_low_clear_pct` = 20 % and voltage over 10200 mV, or DOCK_POWER present |
| R19 | Voltage at or under `battery_rails_off_mV` = 9600 mV for 1000 ms | Battery step CRITICAL. Fault BATTERY_CRITICAL: MOTOR_ENABLE low, both core servo rails off. (The pack's own protection opens at 9000 mV; that is not the spine.) | FAULT | FAULT_CLEAR, section 14.1 |
| R20 | The body is not recognised or its checksum is bad (`identity_status` not OK) | MOTOR_ENABLE stays low. The core works as a seated talker | -; BODY_UNKNOWN | Reset with a good body |
| R21 | The stop button is pressed. The button itself opens MOTOR_ENABLE and both core servo rail gates; no firmware is in that path | Fault STOP_BUTTON: abort everything, drive MOTOR_ENABLE and both rail switches off so that releasing the button does not restore power | ESTOP; ESTOP | FAULT_CLEAR with the button released |
| R22 | The posture is not SIT or TUCK and neither HIPS nor WHEELS has had a motion running for `idle_sit_s` = 20 s | Sit | IDLE | - |
| R23 | A servo, a hub motor, the inertial sensor or a cliff sensor stops answering for `servo_silent_fault_ms` = 50 ms | The matching fault (section 14.1): abort everything, sit | FAULT | FAULT_CLEAR |

Back-off after a cliff stop (R10, R11): only if the wheels were moving toward the row that
triggered. After braking, drive the other way at up to `wheel_speed_rev_mm_s`, for at most
`cliff_backoff_mm` = 20 mm, stopping early when the row reads floor again or the other row
triggers. If both rows have triggered there is no back-off. Then sit.

Cliff trigger distance while the posture is TRANSITION or UNKNOWN: interpolated in a straight line
on the mean hip angle between the two nearest named poses, and held at the end values beyond them.
The tilt reference pitch is interpolated the same way.

When several rows fire in the same tick they are handled in the order R21, R23/R4/R19, R14, R17,
R10/R11, R12, R13, R15, R16, R18, R5, R22, R7, R8, R9. Every one sends its events; a sit asked for
twice runs once.

Every REFLEX row (R10 to R16, R18, R5 at step SIT, R22) sends EVENT REFLEX after its MOTION_END
events. R17 sends EVENT LINK_LOST instead; fault rows send FAULT_RAISED.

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
| 3 | SERVO_BUS | A servo that should be present has not answered for 50 ms while its rail is on | - | Every such servo answers |
| 4 | WHEEL_BUS | A hub motor has not answered for 50 ms while MOTOR_ENABLE has been high for over 500 ms | - | MOTOR_ENABLE is low, or both answer |
| 5 | IMU | The inertial sensor has not answered for 50 ms | - | It answers |
| 6 | CLIFF_SENSOR | GLIDE: a cliff sensor or its multiplexer has not answered for 50 ms (different from "no reading", R11) | - | All four answer |
| 7 | BATTERY_CRITICAL | R19 | Rails off; no sit | Voltage over `battery_sit_mV`, or DOCK_POWER present. Then as for bit 0 |
| 8 | BODY_CHANGED | The BODY_PRESENT pin changed after boot | MOTOR_ENABLE low at once | Never; reset the spine |
| 9 | SELF_TEST | The boot self-test failed | - | Never; reset the spine |
| 10 | INTERNAL | The control loop overran by more than two ticks, or an internal check failed | - | Never; reset the spine |

### 14.2 Inhibit bits (`inhibit`)

Inhibit bits are live conditions, not latches. Which command each one blocks is in section 7.3.

| Bit | Name | Set while |
|---|---|---|
| 0 | NO_LINK | The link is down |
| 1 | BODY_UNKNOWN | `identity_status` is not OK (R20) |
| 2 | BATTERY_LOW | R18 |
| 3 | ON_PAD | `io` bit DOCK_POWER is set |
| 4 | CLIFF_BOW | R10 or R11 on a bow sensor |
| 5 | CLIFF_STERN | R10 or R11 on a stern sensor |
| 6 | BUMPER | A bumper is pressed |
| 7 | TILT | R13 |
| 8 | BACK_TOUCH | R15 |
| 9 | HATCH_OPEN | R16 |
| 10 | THERMAL_SLOW | Thermal step is SLOW or higher |
| 11 | THERMAL_SIT | Thermal step is SIT or higher |
| 12 | HELD | R14 |
| 13 | FAULT | Any fault bit other than STOP_BUTTON is latched |
| 14 | ESTOP | Fault bit STOP_BUTTON is latched |
| 15 | BOOTING | The state is BOOT |

## 15. The 16 body tools and this link

| Body tool | On this link | Notes |
|---|---|---|
| `look` | LEASE (H1, H2, H3), JOINT_MOVE, RENEW | WORLD_HOLD for steady gaze. The 60 deg/s limit while a person speaks is applied by `bodyd` through `duration_ms` |
| `express` | LEASE, JOINT_MOVE (a stream of short moves from the gesture engine), LIGHTS | Eyes and sound go elsewhere |
| `posture` | LEASE (HIPS, WHEELS; plus neck and head for tuck), POSTURE, RENEW | `bodyd` sets LEAVE_DOCK only when the owner asked |
| `go` | LEASE (HIPS, WHEELS), WHEEL_MOVE, RENEW; result from MOTION_END | `pace` slow or normal is mapped to `speed_mm_s` by `bodyd`; the spec gives no figure for slow |
| `go_to` | LEASE, WHEEL_VELOCITY stream from the navigation behaviour | DOCK_APPROACH for the pad |
| `knock` | LEASE (N1, N2, H1, H2, H3), KNOCK, RENEW | |
| `play` | LEASE, JOINT_MOVE stream | Clips cannot command the wheels: `bodyd` never maps a clip to POSTURE or WHEEL_* |
| `stop` | STOP | Always allowed |
| `light` | LIGHTS | |
| `task` | LEASE (T1), JOINT_MOVE on T1 for the tail tick | |
| `status` | GET_STATUS, the latest STATE and SENSORS, GET_JOINT_LIMITS, GET_MOTION_LIMITS | Crest position, mode and unlock state come from other parts of `bodyd` |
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
- [ ] K8. Limits come from `limits.json`; `limits_crc32` for Glide is 0x9BA889B9 and without hips 0x76DA83AB for the current file.

Spine:

- [ ] S1. Answers every command within 20 ms, with the response named in the catalogue or an ACK with an error result; HEARTBEAT gets no answer.
- [ ] S2. Applies the frame checks in the order of section 3.5 and the command checks in the order of section 7.3; a refused command changes nothing.
- [ ] S3. A repeated command (same id, `seq` and payload, within 500 ms) gets the stored response and is not executed twice (try it with LEASE and WHEEL_MOVE); the same bytes after 500 ms, or with another payload, are executed.
- [ ] S4. HELLO_ACK reports protocol, firmware, build flags, body type, identity status and `limits_crc32`; a HELLO with another major version gets ERR_VERSION and the link stays down.
- [ ] S5. JOINT_LIMITS for joints 0 to 7 and MOTION_LIMITS equal the vectors `joint_limits_*_glide` and `motion_limits` apart from `seq`.
- [ ] S6. No motion command is accepted without the link, without a lease on each needed resource, with a fault latched, or with a blocking inhibit bit set.
- [ ] S7. With heartbeats stopped the wheels start braking within 105 ms of the last HEARTBEAT and the robot is seated within 1500 ms of detection, from 350 mm/s in the tall pose.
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

Brain (`bodyd`):

- [ ] B1. Opens the device raw, sends 0x00 then HELLO, repeats HELLO every 250 ms, and refuses to run on ERR_VERSION.
- [ ] B2. Sends HEARTBEAT every 50 ms from a path that stops if the motion loop hangs; never lets the gap reach 80 ms in normal running.
- [ ] B3. Uses the two `seq` counters of section 6.1, waits 50 ms, retries twice with the same bytes, keeps at most one retried command outstanding, and never retries a command after sending STOP.
- [ ] B4. On three failed attempts stops the heartbeat and starts again with HELLO.
- [ ] B5. Only local behaviours send LEASE and RENEW; no model tool call can renew or hold a lease (section 11.2).
- [ ] B6. Sets DOCK_APPROACH and LEAVE_DOCK only from its own behaviours or an owner request, never from a model request alone.
- [ ] B7. Treats ACK as "started", waits for MOTION_END for the outcome, and on a gap in EVENT `seq` sends GET_STATUS.
- [ ] B8. Tolerates unknown enum values and bits from the spine, and unknown message ids (drops them).
- [ ] B9. Reads the limits after HELLO, checks `limits_crc32`, and shows the limits the spine reports, not its own copy.
- [ ] B10. Accepts a serial device path and `tcp://host:port` (default port 27182).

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

Open, for the hardware bring-up: the GPIO pins of the brain-alive line; the layout of the identity
memory (the spec lists its contents, not the bytes); how "wheel load gone" is measured; USB latency
under load (the 20 ms answer time has not been measured on a Pi); and heartbeat jitter. The spec's
100 ms loss limit with a 50 ms period forgives one late heartbeat and no more. A Python process on
Linux can pause for longer than 50 ms, and each such pause would sit the robot. The heartbeat
sender probably needs a real-time thread or a small native helper; measure before relying on it.

## 18. Host build

The host build is the spine firmware compiled for Linux, for tests and the simulator. It must behave
as this document says in every respect that does not need hardware, plus:

1. It listens on TCP, `127.0.0.1`, port 27182 unless told otherwise, and serves one client. A second
   connection while one is open is closed at once. When the client disconnects the link is lost
   (R17) and the next client starts with HELLO.
2. Command line: `--port N` (default 27182); `--body glide|wade|none|unknown` (default `glide`;
   `unknown` behaves as a chip with a bad checksum); `--dev-jumper` (sets DEV_JUMPER; the host build
   always reports DEV_BUILD and HOST_BUILD). `reset_reason` is HOST_BUILD.
3. It runs in real time: one tick every 5 ms of wall-clock time.
4. The plant is ideal: a joint's measured position equals its commanded position; the wheels have
   exactly the commanded speed; odometry integrates it; torso pitch equals the pitch commanded for
   the pose plus `pitch_err_cdeg`; roll equals `roll_err_cdeg`.
5. Sensors start as: no switch active, every cliff sensor reading the flat-floor distance for the
   pose (the trigger distance less `cliff_drop_mm`, rounded to whole mm), floor ahead 1000 mm (so
   FLOOR_CONFIRMED is set), battery 11800 mV and 76 %, every servo at 30 C.
6. SIM_INPUT replaces all simulated inputs at once and is accepted in every state except BOOT, with
   or without the link. `inputs` bits: 0 BUMPER_LEFT, 1 BUMPER_RIGHT, 2 TOUCH_BACK, 3 GRIP_LEFT,
   4 GRIP_RIGHT, 5 HATCH_OPEN, 6 STOP_BUTTON, 7 DOCK_POWER, 8 LOW_ACCELERATION, 9 WHEEL_LOAD_GONE,
   10 BRAIN_ALIVE_LOW (the host build then does act on the line), 11 BODY_REMOVED (BODY_PRESENT
   changes: fault BODY_CHANGED), 12 SERVO_BUS_SILENT, 13 WHEEL_BUS_SILENT. `cliff_mm[4]`: 0 = flat
   floor, 1 to 254 = that reading, 255 = no reading. The other fields are the values to report. The
   vector `sim_input_defaults` holds the starting values.
7. Real firmware answers SIM_INPUT with ERR_DEV_ONLY.
