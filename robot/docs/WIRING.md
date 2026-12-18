# Wiring: the harness in words and tables

**What this means for you.**
- Risha has one battery, in the undercarriage, and five power rails. A hardware stop button and a "motor enable" line decide whether anything can move.
- Three small computers talk over seven data links. The robot computer never drives a motor directly; the safety controller (the spine) does.
- The duck and its undercarriage meet at one 14-pin connector in the keel. Any undercarriage that speaks this connector can carry the duck.
- Eight wires run up the neck to the head. The privacy switches act inside the head, so no privacy wire runs through the neck.
- Revision B changed four things here: the electronic fuse now guards only the robot computer's branch; the charger tells the spine when pad power is present; the keel connector's pin positions are written down (to be checked against a real connector); and the body's identity chip keeps its CRC-32 checksum, so the first firmware must change.
- Revision C adds two things here: **six cliff sensors** on the keel I2C multiplexer (two at the bow, two at the stern, one on an outrigger bracket on each side; this is what makes the robot 204 mm wide), and a plain statement of what the stop button does to the wheels: it cuts the hub motors' power, so a moving robot coasts to a stop with no brake (open decision 38). The wiring itself is unchanged. The safety timing the harness must support: at most 55 ms from an edge to the brake, and brain lost to seated in at most 1,400 ms.
- The whole robot: parts USD 1,376.84 against a USD 1,580 first-unit budget; 38 founder decisions open, each with a decide-by week ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)), and the safe answer to each is already built.
- This page is for briefing the electronics hire. The detailed drawings and firmware are in [drawings/](../drawings/), [protocol/](../protocol/) and [firmware/](../firmware/).

Source: [spec.json](../design/spec.json) `electronics`, `keel_interface`, `power`, `safety_limits`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 6.9 and 7.

## 1. Power path in words

1. The **L pack** (3S lithium-ion, 9.0-12.6 V, 54 Wh) sits in the Glide undercarriage. Its voltage, VBAT, goes up through keel pins 1-2, fused at 7.5 A in the undercarriage, to the core.
2. In the core, VBAT feeds three converters: 5V1_PI for the robot computer, 5V_LOGIC for the head and sensors, and 5V_SERVO for the four small servos. An **e-fuse guards the robot computer's branch only** (revision B wording; revision A drew one input e-fuse ahead of all three).
3. The **two neck servos** (N1, N2) run straight from VBAT through a switch controlled by the spine, in series with the stop button.
4. The **5V_SERVO** rail to the head and tail servos (H1, H2, H3, T1) also goes through a spine-controlled switch in series with the stop button.
5. In the undercarriage, a **rail switch** feeds the hip servos and the 18 V boost for the hub motors. It closes only while MOTOR_ENABLE is high. MOTOR_ENABLE is driven only by the spine and is broken by the stop button.
6. **Charging:** the pad's 15 V arrives at the belly contacts and goes up keel pin 5 (DOCK_IN) to the charger in the core. The USB-C port at the stern also feeds the charger. The charger sends current back down VBAT to the pack. Its power-good line goes to spine GPIO 7 (DOCK_POWER), so the spine knows it is on the pad (revision B).
7. **Hold-up:** 0.33 F of supercapacitors on the Glide board store about 10 J, enough for one sit if the pack is pulled while standing.
8. **Stop-button sense (revision B):** a second contact on the same button goes to spine GPIO 19 (low while pressed). It is not in the power path; it latches a STOP_BUTTON fault so that releasing the button does not restore motion until a fault-clear command. With MOTOR_ENABLE open the hub motors' drives are unpowered and give no braking: the wheels coast (revision C states this; open decision 38).

## 2. Rails and fuses

| Rail | Volts | Amps | Feeds | Switched by |
|---|---|---|---|---|
| VBAT | 9.0-12.6 | (7.5 A fuse toward the core) | N1, N2, hip servos (through the undercarriage rail switch), converters | 7.5 A fuse in the undercarriage |
| 5V1_PI | 5.1 | 5 | Robot computer | Pi-branch e-fuse; otherwise always on with VBAT |
| 5V_LOGIC | 5.0 | 3 | Audio, eyes, head hub, sensors, LEDs (microphone board and camera through the crest switches) | Crest switches inside the head |
| 5V_SERVO | 5.0 | 3 | H1, H2, H3, T1 | Spine-controlled switch in series with the stop button |
| Neck-servo rail (VBAT) | 9.0-12.6 | | N1, N2 | Spine-controlled switch in series with the stop button |
| Undercarriage rail (VBAT) | 9.0-12.6 | | HL, HR hips; 18 V boost | Rail switch closed only while MOTOR_ENABLE is high |
| 18V_DRIVE | 18.0 | 2.5 | Hub motors DL, DR | Boost stage in Glide, enabled only by MOTOR_ENABLE |
| DOCK_IN | 15 | 3 | Charger | Pad e-fuse; contacts dead until the magnet and identity check pass |

Brief 06 notes the hub motor may run straight from the pack (listings give 9-28 V or 11-22 V; sources conflict). If the week-1 bench shows it runs correctly at 9.0 V, the 18 V boost could be removed. Until then the spec's 18 V rail stands.

Current: the core draws at most about 5.5 A from VBAT for a moment (computer at full load, both neck servos and all four small servos at their caps) and under 1.5 A on average. That is why the keel fuse is 7.5 A; the audit found an earlier 5 A fuse was too small.

## 3. Buses

| Bus | Type | Rate | Devices |
|---|---|---|---|
| Brain to spine | USB serial: COBS framing, CRC-16/CCITT-FALSE per frame, sequence numbers, answer within 20 ms, 50 ms time-out, two retries; plus a hardware brain-alive line (active high; 20 ms low means brain lost) | 20 Hz heartbeat, 100 Hz state, 10 Hz sensor summary | Robot computer, RP2350 spine |
| Servo bus A | Feetech serial, half duplex, pack voltage | 1 Mbps, 100 Hz, return delay zero | N1, N2 in the core; HL, HR through the keel |
| Servo bus B | Dynamixel protocol 2.0, 5 V | 1 Mbps, 100 Hz, return delay zero | H1, H2, H3, T1 |
| Undercarriage serial | UART through keel pins 7 and 8 | 115,200 baud (unverified for the hub motor) | Glide: both hub motors. Wade: the gait controller |
| Spine I2C | I2C, 400 kHz | 100 Hz polling | Inertial sensor, depth sensor, battery monitor, touch controller |
| Keel I2C | I2C, 400 kHz, keel pins 10 and 11 | 100 Hz polling (cliff sensors read every 10 ms) | Identity memory, six VL6180X-class cliff sensors (revision C; was four) behind a TCA9548A multiplexer, GPIO expander (bumpers, hatch; bit 3 reserved) |
| Head USB | USB 2.0 through the neck to a 4-port hub | High speed | Microphone board, camera, left eye, right eye |

Three processor types: the robot computer (brain), the RP2350 spine (a second one in the Wade pelvis), and the ESP32-S3 on each prototype eye board, built with no radio code (the production eye driver is an RP2350-class chip with no radio). Three actuator protocols: Feetech, Dynamixel, hub-motor serial. One radio: the computer's Wi-Fi. No Bluetooth.

## 4. Connectors

| Connector | Type | Where |
|---|---|---|
| Keel | 14-way Micro-Fit 3.0 class, two rows of seven (current rating from memory, unverified; no pin carries more than 5 A) | Keel plane, window centred at x = 0, y = +26 mm; pin positions in section 5 |
| Neck trunk | 8-way locking wire-to-board, at the torso and at the head hub | Through the collar, both clutches and the hollow H1 horn, with a service loop at each joint |
| Battery cartridge | XT30-class power pair plus a 3-way signal (thermistor, pack-type resistor) | Inner end of the battery tunnel |
| USB-C | Receptacle: power-delivery sink and USB 2.0 service | Stern, under the tail |
| Belly contacts | Two sprung leaf contacts, 32 mm apart | Belly at (-4, 0) and (-36, 0) mm |
| Servo leads | Feetech 3-pin and Dynamixel JST 3-pin, daisy-chained | Each joint |

## 5. The keel pin table

| Pin | Name | Direction | Detail |
|---|---|---|---|
| 1 | VBAT | Undercarriage to core | Pack voltage, 9.0-12.6 V, fused at 7.5 A in the undercarriage |
| 2 | VBAT | Undercarriage to core | Second pin |
| 3 | GND | Both | |
| 4 | GND | Both | |
| 5 | DOCK_IN | Undercarriage to core | 15 V from the charging contacts to the charger in the core, 3 A |
| 6 | BUS_A | Both | Feetech servo data, half duplex, 1 Mbps (Glide hips) |
| 7 | UC_TX | Core to undercarriage | Serial to the undercarriage: hub motor bus on Glide, gait controller on Wade |
| 8 | UC_RX | Undercarriage to core | Serial return |
| 9 | MOTOR_ENABLE | Core to undercarriage | Driven only by the spine and broken by the stop button; pulled low in the undercarriage; low removes power from every undercarriage actuator |
| 10 | I2C_SCL | Core to undercarriage | Identity memory, cliff sensors, GPIO expander |
| 11 | I2C_SDA | Both | |
| 12 | BODY_PRESENT | Undercarriage to core | Tied to ground in the undercarriage |
| 13 | 3V3_AUX | Core to undercarriage | 300 mA for the identity memory and sensors |
| 14 | PACK_NTC | Undercarriage to core | Pack thermistor |

**Pin positions (revision B addition, pending a check against a real connector).** Seen from below the core plate, x forward: pitch 3.0 mm, two rows 3.0 mm apart. Row 1 (inboard, y = +24.5 mm) carries pins 1 to 7 from front to back, starting with pin 1 at (9.0, 24.5) mm; row 2 (outboard, y = +27.5 mm) carries pins 8 to 14 from front to back, pin 8 at (9.0, 27.5) mm. The 18 x 3 mm pin field sits inside the 24 x 12 mm window. The 3.0 mm pitch is from memory: check it against a real Micro-Fit 3.0 housing and header before the keel plates are cut. Revision A named the pins but not their positions, so this is an addition to the published keel interface and needs approval ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md), decision 13).

**Identity chip.** An I2C memory at address 0x50 in each undercarriage holds the body type (0x01 Glide, 0x02 Wade), hardware revision, serial number, allowed pack types and charge current, calibration, and a CRC-32 checksum. The limit tables live in the spine's own firmware; the chip only selects one. Unknown type or bad checksum: MOTOR_ENABLE stays low and the duck works as a seated talker. The legs (Wade) are recognised but never driven until their own controller protocol exists. Revision B keeps CRC-32, exactly as revision A published it. The first firmware used a CRC-16 layout and must change to the proposed CRC-32 layout (spec `realtime_controller.identity_chip_layout_proposed`: a 13-byte header with its CRC-32 in bytes 13-16, then records from byte 20, each ending in its own CRC-32).

**Mechanical.** Two 6061 aluminium plates (core 96 x 64 x 4 mm with four tapped M4 holes; undercarriage 96 x 64 x 3 mm). Bolt pattern 80 x 50 mm, four M4 x 10 captive screws at 2.0 N-m, two 4 mm steel dowels (round hole at x = +30, slot at x = -30). Connector window 24 x 12 mm.

## 6. The cable through the neck

| Conductor | Purpose |
|---|---|
| 5V_LOGIC | Head hub, microphone board, camera, eyes, LEDs |
| 5V_SERVO | H1, H2, H3 (head servos) |
| GND | Return |
| GND | Return |
| DXL_DATA | Dynamixel bus B data |
| USB_D+ | Head USB |
| USB_D- | Head USB |
| SHIELD | USB shield |

Eight conductors, 400 mm long, through +/-150 degrees of yaw. 22 AWG silicone wire for power, shielded twisted pair for USB. About 0.13 V drop at 2 A (estimate). It is tested on a flex rig from week 3: 20,000 cycles through +/-150 degrees before the head is closed. Fallbacks (risk register): a service loop at each joint, a split hub, or the camera moved to the chest.

## 7. Block diagram in words (spec `electronics.block_diagram`)

- Pad (15 V, dead until magnet and identity check) to belly contacts to DOCK_IN (keel pin 5) to the charger in the core. The USB-C port at the stern also feeds the charger. Charger power-good line to spine GPIO 7 (DOCK_POWER).
- Charger to and from VBAT (keel pins 1-2) to and from the L pack (7.5 A fuse toward the core; thermistor on pin 14).
- VBAT to the Pi-branch e-fuse to the 5V1_PI converter to the robot computer (the e-fuse guards this branch only).
- VBAT to 5V_LOGIC converter to head hub, microphone board (through the crest switch), camera (through the crest switch), amplifier, eyes, sensors, LEDs.
- VBAT to 5V_SERVO converter to a spine-controlled switch, in series with the stop button, to H1, H2, H3, T1 (bus B).
- VBAT to a spine-controlled switch, in series with the stop button, to N1, N2 (bus A).
- Pack to the undercarriage rail switch (closed only while MOTOR_ENABLE is high) to hips HL, HR (bus A through keel pin 6).
- Pack to the same rail switch to the 18 V boost to hub motors DL, DR (serial through keel pins 7-8).
- Robot computer USB to the spine, plus one hardware brain-alive line.
- Robot computer USB through the neck to the head hub to microphone board, camera, left eye, right eye.
- Spine I2C to inertial sensor, depth sensor, battery monitor, touch controller; keel I2C to identity memory, cliff sensors (multiplexer), GPIO expander (bumpers, hatch; bit 3 reserved).
- Microphone board output to amplifier to speaker; left eye controller to filtered PWM chimes to the amplifier.

## 8. Bring-up order

From the twelve-week plan ([BUILD_GUIDE.md](BUILD_GUIDE.md) sections 3 and 5):

| Step | Week | What is powered | Check before moving on |
|---|---|---|---|
| 1 | 1 | Robot computer alone | It boots; the agent runs; a "hello" body tool toggles an LED |
| 2 | 1 | Servos one at a time on a bench supply with the set-up adapters | IDs, baud rate, return delay zero |
| 3 | 1 | Hub motor on the bench at 18 V (and 9.0, 10.8, 12.6 V without boost, per brief 06) | Gate G0 figures |
| 4 | 2 | Spine on the mule: bus A and bus B at 100 Hz, limit table, heartbeat, limp; cliff sensors and the stop-button sense contact | Heartbeat loss stops motion; edge-to-brake time measured on the mule; stop button latches until fault-clear |
| 4b | 2 | Neck rig: N1, N2 on bus A, H1, H2, H3 on bus B | The spine refuses a target outside the neck and head safe range; no contact inside it ([BUILD_GUIDE.md](BUILD_GUIDE.md), section 6.1) |
| 5 | 3 | Head: 5V_LOGIC, head USB hub, microphone board, camera, eyes; crest switches | Crest flat removes microphone and camera from the USB list |
| 6 | 4 | Power board on the bench supply, then on the pack; all converters | Rail voltages; power table; low-battery sag test |
| 7 | 5 | Pad and DOCK_IN: magnet check, identity check, e-fuse | Contacts dead until both checks pass; seated charging |
| 8 | 6 | Undercarriage: identity chip, keel I2C, cliff sensors, MOTOR_ENABLE, rail switch, 18 V boost, hub motor bus | Unknown chip or bad CRC-32 keeps MOTOR_ENABLE low; stop button opens all motor rails |
| 9 | 9 | Everything, with faults injected | Every row of the safety table |
