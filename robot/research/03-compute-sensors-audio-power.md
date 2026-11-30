# 03. Compute, sensors, audio and power: the electronics stack

Research date: 2026-11-30. Prices are as seen on that date, in USD unless stated, single-unit retail unless stated.

**How this was checked.** Web search worked. Direct page fetches worked only for code.claude.com and github.com; raspberrypi.com, sparkfun.com, tomshardware.com, cnx-software.com, phoronix.com and others were blocked (DNS) in this session, so most prices and specs below come from search-result summaries of the cited pages, not a full read. Markers: **(unverified)** = could not confirm online; **(memory)** = model knowledge, not re-checked; **(est.)** = my engineering estimate. Servo power figures are placeholders until the actuator brief fixes them.

**Fact-check pass (2026-11-30, second reviewer).** Web search was not available in this pass (the session's search budget was used up) and page fetches worked only for code.claude.com, platform.claude.com, github.com and raw.githubusercontent.com. pcworld.com, raspberrypi.com and huggingface.co failed to resolve, and no other vendor or news site was tried after that. Claims about Claude, licences and open-source projects were re-read at the primary source. Hardware prices and cloud-speech prices and latencies could not be opened and are now marked **(unverified)**. The full list is in the Verification log at the end.

## 1. Headline findings

1. **The Claude harness sets the compute floor: 4 GB RAM, 64-bit ARM Linux.** Claude Code (the binary the Agent SDK runs) lists "4 GB+ RAM, x64 or ARM64 processor" and ships native linux-arm64 and linux-arm64-musl builds (confirmed on Anthropic's setup page). Anthropic's Agent SDK hosting guide separately gives "1 GiB RAM, 5 GiB disk, and 1 CPU per agent" as a starting point for a freshly started instance and warns that memory grows with session length, so 4 GB is the published requirement, not a measured footprint. Microduck runs on a Rockchip RK3566 (Radxa Zero 3W); its RAM size is not stated in the Microduck repository, so the 1 GB figure in the first draft is **(unverified)**. Any board under 4 GB is below the published requirement. A Raspberry Pi 5 or Compute Module 5 with 4 GB or more meets it.
2. **RAM is now the most expensive part of the robot (2026 prices unverified).** News reports say the 2026 memory shortage took the Pi 5 16 GB from $120 to $385 and the 8 GB from $80 to somewhere between $130 and $180 (sources conflict). Jetson Orin Nano Super is reported to have gone from $249 to $399. None of the 2026 prices could be opened at a primary source in either pass. The 4 GB versus 8 GB choice is worth roughly $45-95 of BOM **(unverified)**.
3. **No on-board GPU or NPU is needed.** The brain is in the cloud. A Hailo LLM HAT is slower than the Pi's own CPU for LLMs (confirmed in Jeff Geerling's test), and a Jetson draws 7-25 W. Spend that money on audio.
4. **Audio is solved by a dedicated voice DSP, with one open problem.** The XMOS XVF3800 (about $50 as a ReSpeaker board, price **unverified**; Reachy Mini's hardware sheet confirms it uses this part) handles echo cancellation and beamforming. It does not cancel servo noise; that needs mechanical design and motion-aware software.
5. **Expect roughly 1.0-2.0 s from end of speech to first spoken audio (estimate, not measured)** with cloud STT, Claude and cloud TTS. Claude Haiku 5.5 thinks by default, so voice turns need low effort or thinking turned off (section 3.6). The robot must acknowledge within 200 ms with eyes, a head tilt or a chirp.
6. **Wake-word licensing is a trap.** openWakeWord's pretrained models are non-commercial (CC BY-NC-SA 4.0, confirmed). Picovoice staff confirmed that free-tier Porcupine keys are disabled on 2026-06-30 and that no non-commercial tier is planned. Train our own model.
7. **Runtime is 1.3-2.6 h of continuous walking, 3.5-7 h mixed use** on a 36-72 Wh pack (estimate; the arithmetic was rechecked, the servo watts are assumptions). The robot should live on its dock.
8. **Connecting to the owner's Claude account is restricted, and an API key does not bring the owner's connectors.** Anthropic's docs say third-party products may not offer claude.ai login without prior approval, and that claude.ai connectors load only under a claude.ai subscription login, not under an API key. This decides the provisioning design; see section 7.

## 2. Compute

| Option | Price (date seen) | Idle / peak power | Real-time on device | Verdict |
|---|---|---|---|---|
| Raspberry Pi 5 4 GB | $85 (Oct 2026 table) **(unverified)** | about 3 W / 9-12 W | Wake word, VAD, Moonshine STT, Piper TTS, face tracking, 50 Hz walking policy | Minimum for the harness |
| Raspberry Pi 5 8 GB | $130-180 **(unverified, sources conflict)**: news reports give $175-180 for Nov 2026, one Oct table showed $130, and the URL of Raspberry Pi's own price post in the source list names only 16 GB products (page not opened) | same | same, with headroom | **Prototype choice** |
| Raspberry Pi 5 16 GB | $385 (Nov 2026) **(unverified)** | same | same | Not worth it |
| Compute Module 5 | from $67.50 (2 GB Lite, Jul 2026); 8 GB + 16 GB eMMC + Wi-Fi $200 at SparkFun (date unclear); 16 GB $375-380 (Nov 2026). All CM5 prices **(unverified)** | similar to Pi 5 **(unverified)** | same as Pi 5 | **Product choice** |
| AI HAT+ (Hailo-8L 13 TOPS / Hailo-8 26 TOPS) | $70 / $110 MSRP (2024); 26 TOPS $132 retail | about 2.5 W active | Detection and pose at 30+ fps **(memory)** | Optional, vision only |
| AI HAT+ 2 (Hailo-10H, 8 GB own RAM) | $130 at launch (2026-01-15, confirmed); product page now reportedly $200 **(unverified)** | Hailo chip runs at a maximum of 3 W (confirmed, Geerling); 2.5 W typical and 1.2 W idle (one source, **unverified**) | 1.5-3B LLMs, Whisper-base, VLMs; "the Pi's built-in CPU trounces the Hailo 10H" on LLMs, close only on Qwen2.5 Coder 1.5B (Geerling, confirmed) | Skip |
| Jetson Orin Nano Super dev kit | $399 (was $249; Jul 2026) **(unverified)**. Successor Orin Nano 2 is unpriced, due H1 2027, 15-40 W reported **(unverified)** | about 4-6 W idle **(forum reports)** / 25 W | Llama 3.2 3B at 43 tok/s (NVIDIA figure) | Too hot and heavy on-board |
| RK3588 boards (Rock 5B+, Orange Pi 5 family) | Rock 5B+ 8 GB $129.99 list but sold out, about $251 street; Orange Pi 5 Plus 16 GB about $355; Orange Pi 5B 16 GB $312 (Apr 2026) | 3.6 W idle (2022 Rock 5B test) / 12-15 W **(memory)** | whisper.cpp tiny/base/small at RTF 0.10/0.16/0.47; 6 TOPS NPU | Viable cost-down path, weaker software support |
| Arduino UNO Q 4 GB (Qualcomm QRB2210 + STM32) | $79 (from 2026-07-06) | not found | Quad A53: wake word and VAD only **(est.)** | Interesting dual-brain layout, CPU too weak |
| Qualcomm RB3 Gen 2, Rubik Pi 3 | not found **(unverified)**; about $399-599 and $99 at launch **(memory)** | n/a | n/a | Not evaluated |

RTF = real-time factor, processing time divided by audio duration; below 1 is faster than real time.

**Thermals.** The Pi 5 SoC throttles near 85 C **(memory)** and can draw 10 W. Inside a closed plastic body it needs a heat spreader to a vent or a small fan. Put compute and any fan in the body and the microphones in the head.

**Realtime co-processor.** Linux must never be in the safety loop. Use a microcontroller for the servo bus, IMU sampling (200 Hz or more), battery monitoring, cliff stop, power sequencing and a heartbeat watchdog that makes the robot go limp softly if Linux stops talking for 100 ms.

| MCU | Price | Strengths | Use |
|---|---|---|---|
| ESP32-S3-WROOM-1-N16R8 | $3.71 volume, $5.61 qty 1 (LCSC) | Wi-Fi/BLE, native USB, capacitive touch pins, runs microWakeWord | Expression, touch, BLE provisioning, sleep-mode wake word |
| RP2350 | about $1 chip, Pico 2 $5 **(memory)** | PIO gives exact half-duplex servo-bus timing, no radio | Motion and safety MCU |
| STM32G4/H5 | $4-10 **(memory)** | Best timers, CAN-FD | Only if actuators move to CAN |

## 3. Audio

### 3.1 Microphone array and echo cancellation

Acoustic echo cancellation (AEC) subtracts the robot's own speaker output from the microphone signal, so the robot can hear a person interrupt it (barge-in).

| Option | Price | Notes |
|---|---|---|
| ReSpeaker XVF3800 USB 4-mic array | $49.99 USB-only, $54.50 with XIAO ESP32-S3 (Seeed pre-order, 2025) **(unverified)** | Seeed's GitHub page confirms a 4-mic circular array on the XMOS XVF3800 with AEC, AGC, direction of arrival, beamforming, VAD, noise suppression and 360-degree pickup to 5 m. 16 kHz, de-reverb and the 25 dB figure are **(unverified)** |
| reSpeaker Flex XVF3800 (Circular-4 or Linear-4) | $49.90-52.52 (2026) **(unverified)** | Same DSP; core board and mic board joined by flex cable, built for robot heads. **Prototype choice** |
| XVF3800 chip + 4 MEMS mics on our PCB | $10-15 **(est., unverified)** | Product path |
| ReSpeaker Lite, Home Assistant Voice PE (XMOS XU316, 2 mics) | about $25-70 **(memory)** | Weaker far-field |
| Raw I2S mics + software AEC (WebRTC AEC3 via PipeWire) | $2-6 | Cheapest, worst far-field, clock sync is fragile |

Reachy Mini is the reference. Its hardware sheet (confirmed in the pollen-robotics/reachy_mini repository) lists a Raspberry Pi CM4 with 4 GB RAM and 16 GB flash (CM4104016), a 4-mic PDM MEMS array "based on Seeed Studio's reSpeaker XMOS XVF3800", a "5W @4Ohms" speaker, a Camera Module 3 Wide and a 12.8 Wh LiFePO4 battery (2000 mAh, 6.4 V) in a 1.475 kg robot. Three further points come from pages that could not be opened in the fact-check pass and are **(unverified)**: that AEC is always on inside the mic chip, that Seeed says the ReSpeaker and XMOS teams had to tune AEC and noise reduction for motor noise, and that a community dataset (Reachy RENS) exists to train motor-noise suppressors. Treat servo noise as unsolved.

Engineering rules:

- **Play all audio through the DSP** so the reference is sample-aligned (USB or the I2S left channel).
- **Keep speaker and mics in one rigid part.** XMOS documents that the filter re-converges when the acoustic path changes **(unverified: xmos.com could not be opened; this is normal behaviour for any adaptive echo canceller)**, so a head that turns relative to the speaker degrades cancellation.
- **Keep the speaker linear.** Distortion is not in the reference and cannot be cancelled. Use a limiter and a sealed chamber.
- **Servo noise is not in the reference either.** Use rubber mic boots, quiet gearing, and software that limits large moves while listening.
- **Fallback barge-in:** while speaking, accept only the wake word or a head touch.

### 3.2 Speaker and amplifier

A 32-40 mm, 4-ohm, 3-5 W driver in a sealed chamber of 30 cc or more. Prototype amp: MAX98357A I2S class-D, 3.2 W **(memory)**. Product: a smart amp with DSP limiter and speaker protection such as TAS2563 or TAS5805M, $2-4 **(memory)**.

### 3.3 Wake word, VAD and turn detection

| Component | Status |
|---|---|
| openWakeWord | Code Apache-2.0, **pretrained models CC BY-NC-SA 4.0** (confirmed in the README: "due to the inclusion of datasets with unknown or restrictive licensing"). 80 ms frames; targets under 5% false reject and under 0.5 false accepts per hour; a Pi 3 core runs 15-20 models (all confirmed). Train a custom model from synthetic speech |
| microWakeWord | README confirms inference every 30 ms and that "training a usable model requires a lot of experimentation". The README says only "certain microcontrollers"; ESP32-S3 support is from ESPHome **(memory)**. Lets the wake word work while Linux sleeps |
| Porcupine | Picovoice staff confirmed on GitHub (issue 1574, 2026-05-25) that free-tier AccessKeys are disabled on 2026-06-30, that "the SDK does not run without a valid key", and that no non-commercial tier is planned. Paid plans reported from $6,000 per year **(unverified, third-party report)** |
| Silero VAD | Small, open, CPU-trivial **(memory)** |
| Smart Turn (Pipecat), now v3.2 | Semantic end-of-turn model, BSD 2-clause, 8 MB int8 CPU build, 23 languages. The README says it "runs in as little as 10ms on some CPUs, and under 100ms on most cloud instances" and about 65 ms on a standard Pipecat Cloud instance. The v3 blog figures in the first draft (12.6-15.2 ms on large cloud CPUs, 59.8 ms on a small ARM instance) were not re-opened **(unverified)**; expect 50-100 ms on a Pi 5 **(est.)** |

### 3.4 On-device speech

| Model | Pi 5 result | Notes |
|---|---|---|
| Moonshine v2 streaming (Feb 2026, MIT) | Tiny 237 ms at 12.00% WER; Small 527 ms at 7.84% WER; Medium 802 ms at 6.65% WER (confirmed in the project's own table; latency is the average time from when the library decides the user stopped talking to delivery of the final transcript) | Best local STT. The project says the Pi 5 column was "last taken before the build-optimization fix" and reads pessimistically. Licence: code and models are MIT "in every language and at every size", except legacy non-streaming models for languages other than English, which stay under the non-commercial Moonshine Community License; ship only the streaming models |
| Whisper tiny/base | About real time; small is slower than real time | Not streaming |
| Parakeet TDT 0.6B v2 (sherpa-onnx int8) | RTF 0.21 (one blog); v3 not measured | Chunked, not streaming |
| Piper TTS | RTF about 0.19 (unnamed benchmark) | Fast, plain voice; the maintained repository (OHF-Voice/piper1-gpl) is GPL-3.0 (confirmed), so shipping it in a closed product needs a licence review; voice models carry their own licences |
| Kokoro-82M TTS | No sourced real-time figure; a rival vendor's test claims 7 s to first audio | Better voice, slow to start |
| Pocket TTS, Supertonic-3, Gradium Phonon | Phonon claims 38 ms on Pi 5 (vendor); others laptop-only | Benchmark before choosing |

### 3.5 Cloud speech

| Provider | Latency | Price |
|---|---|---|
| Deepgram Flux (STT with built-in end-of-turn) | End-of-turn about 260 ms median; p90 1 s, p95 1.5 s **(unverified)** | $0.0077/min **(unverified)** |
| Deepgram Nova-3 streaming | 337-402 ms p50 measured in pipelines **(unverified)** | $0.0077/min list; $0.0048 promo reported **(unverified)** |
| AssemblyAI streaming | Final transcript 307 ms median after speech end (vendor) | not confirmed |
| ElevenLabs Scribe v2 Realtime | about 150 ms (vendor) | $0.22-0.39/hour (sources conflict) |
| ElevenLabs Flash v2.5 (TTS) | 75 ms model time (vendor); 130 ms p50, 220 ms p95 in one community test **(unverified)** | about $50 per 1M characters (reports range $40-60) **(unverified)** |
| Cartesia Sonic-3 (TTS) | 166 ms median with network (Vapi); about 190 ms (Cartesia changelog) **(unverified)** | $11-50 per 1M characters by plan (sources conflict) |
| Deepgram Aura-2 (TTS) | not found | $30 per 1M characters **(unverified)** |
| Inworld TTS-1.5 Mini / Max | p90 under 130 / 250 ms (vendor) | $5 / $10 per 1M characters |

No vendor page in this table could be opened in the fact-check pass. The Deepgram and ElevenLabs list prices match what the reviewer remembers from early 2026, but treat every row as unverified and read the vendor's pricing page before modelling unit economics.

I found no public Anthropic speech-to-speech API, so we chain STT, Claude and TTS ourselves. The fact-check pass confirmed this against the Claude Platform documentation index on 2026-11-30: no page covers voice, audio, speech or realtime input or output. One hour of conversation costs roughly $0.46 for STT plus $0.10-0.90 for TTS (about 18,000 characters spoken); the arithmetic is right if the unverified list prices are. Claude Haiku 5.5 costs $0.10 input / $0.50 output per million tokens (confirmed on Anthropic's pricing page, 2026-11-30), but only for requests whose prompt is up to 100,000 tokens. A request with a longer prompt pays $0.50 / $2.50. Cache reads cost $0.01 per million tokens. Haiku 5.5 also uses the newer tokenizer, which produces about 30% more tokens for the same text than Haiku 4.5. At these prices the LLM is cheaper per hour than STT for plain conversation **(est.)**, provided each request stays under 100,000 prompt tokens. A long-running Agent SDK session that grows past that threshold pays five times as much per request, so cap or compact the conversation context.

### 3.6 Latency budget, end of user speech to first audio out

| Stage | Budget | Basis |
|---|---|---|
| End-of-turn decision | 250-500 ms | Flux median 260 ms, or silence timer plus Smart Turn |
| Final transcript | 0-100 ms more | Streaming STT already has partials |
| Claude first token, then first sentence | 600-1,000 ms **(unverified)** | Third-party time-to-first-token figures for Haiku 4.5 of 0.6-1.0 s (page not opened in the fact-check pass); Haiku 5.5 **unverified**, measure it. First token is not first sentence: add about 100-300 ms to generate a speakable clause **(est.)** |
| TTS first audio | 130-250 ms **(unverified)** | Cartesia, ElevenLabs figures from third-party tests |
| Playback buffering | 40-100 ms | USB audio and jitter buffer **(est.)** |
| **Total** | **about 1.0-2.0 s (est., not measured)** | Target p50 under 1.2 s, p95 under 2.0 s |

**Haiku 5.5 thinks by default.** Anthropic's migration guide (bundled API reference, cached 2026-11-03) says Claude Haiku 5.5 runs adaptive thinking when a request does not set `thinking`, with a default effort of `medium`, where Haiku 4.5 did not think unless asked. Thinking happens before the first text token, so an untuned Haiku 5.5 call can be slower to first word than the Haiku 4.5 figures above. For voice turns, set `output_config.effort` to `low`, or send `thinking: {"type": "disabled"}` (accepted at effort `low`, `medium` and `high`), then measure first-token time on our own traffic before fixing the budget.

The full Agent SDK loop (tools, skills, connectors) is slower than this. Use a fast streaming reply for conversation and let agent tasks run in the background while the robot narrates.

## 4. Vision and sensing

| Part | Price | Notes | Verdict |
|---|---|---|---|
| Camera Module 3 Wide (IMX708, 12 MP, autofocus, 120 degree) | $35 list (2025); $38-45 retail | Reachy Mini uses it | **Use** |
| AI Camera (IMX500) | $70 launch **(memory)**; $90 at SparkFun | On-sensor detection, near-zero host load | Option instead of an NPU |
| Global Shutter Camera | about $50 **(memory)** | Needs a bulky lens | Skip |
| OAK-D Lite | $149 list at launch (2021); current price not found | 61 g, 4-4.5 W | Too big and hungry |
| VL53L8CX 8x8 ToF | $24.95 Pololu carrier; chip 4.27 GBP at 3,600 units, 10.10 SGD single (RS) | 4 m, 285 cm in daylight | **Use**, angled forward and down for obstacles and table edges |
| VL53L9CX (54x42 zones, 5 cm-9 m, 100 fps) | price not found | Mass production from July 2026 | Product candidate |
| RPLIDAR C1 / LD19 class 2D LiDAR | $69-80 / $69-104 | 110 g, 1.15 W (C1) | Skip: weight, noise, breaks the silhouette |
| BNO085 IMU | $29.50 Adafruit; BNO086 chip $13.40, 16-week lead time | On-chip fusion, single source | Prototype |
| BMI088 / ICM-42688-P / ICM-45686 | $3-8 **(memory)**; ICM-42688-P still listed as in production | Raw 6-axis for walking policies | Product |
| Capacitive touch | about $0 | ESP32-S3 touch pins behind the shell | Head and back pats |
| Cliff sensors | $1-4 each **(memory)** | Single-zone ToF or IR under the toes, read by the safety MCU | Use two |

**Privacy hardware.** A physical eyelid that covers the lens, and a switch that cuts microphone power with an LED wired to the same rail so software cannot fake it. The ReSpeaker board's mute button appears firmware-controlled **(unverified)**; do not rely on it.

## 5. Face and expression

| Part | Price | Notes |
|---|---|---|
| GC9A01 1.28 in round IPS, 240x240, SPI | $2.10-2.80 at 100 units; $7-11 single | Cheap, visible backlight glow |
| Round AMOLED 1.43 in, 466x466 (Waveshare ESP32-S3 board) | $26.99-31.99 | True black, wide angle. **Prototype eyes** |
| Round AMOLED 1.75 in, 466x466 | $29.99-39.99 | Larger eye |
| Bare 1.43 in AMOLED panel | $8-12 at volume **(unverified)** | Product |

Render the eyes on a microcontroller and send only gaze, lid and emotion commands from Linux, so the eyes never stutter when the main computer is busy. Add SK6812 RGBW LEDs for cheeks. Use 2-4 g micro servos ($2-5, **memory**) for brows, antennae or tail sparingly: every servo near the microphones adds noise.

## 6. Power

**Cells** (18650batterystore.com, Nov 2026): Molicel P30B 18650, 3.0 Ah, 30 A, $5.99-8.99 ($5.65 at 100); Samsung 50S 21700, 5.0 Ah, 25 A, $9.99; Molicel P50B 21700, 5.0 Ah, 60 A, $11.99 ($7.50 at 1,000). About 47 g per 18650 and 70 g per 21700 **(memory)**.

**Pack voltage follows the servos.** Small 6-8.4 V bus servos run directly from 2S, with no conversion loss. Use 3S only if the actuator brief picks 12 V servos. Microduck is said to run about 1 hour on a 2S NP-F550 camera battery (16-19 Wh, **memory**), which would imply 16-19 W average and match the budget below. This cross-check is **(unverified)**: the Microduck repository pages read in the fact-check pass give an RK3566 (Radxa Zero 3W), fifteen servos, a 50 Hz control loop, about 25 cm and 800 g, but no battery type or runtime. One confirmed reference point: Reachy Mini, a 1.475 kg desk robot that does not walk, ships with a 12.8 Wh LiFePO4 pack.

**Charging and protection.** TI BQ25792 (1-4 cell buck-boost, 5 A, $1.79 at LCSC) or BQ25798 (adds a second input, ideal for USB-C plus dock contacts) with a USB-PD sink controller. Prototype shortcut: an IP2368 100 W USB-C module ($6-25). Product pack: fuel gauge and protector in one, BQ40Z50 class **(memory)**.

**Dock.** A nest with two large spring contacts feeding the charger's second input at 12-20 V, and a printed marker for camera alignment. The robot sits with servos off. Qi wireless adds heat and cost for no gain. Precise docking on legs is hard, so v1 should also ask to be put on its perch.

**Power budget** (watts; servo rows assumed):

| Load | Proto idle | Proto talking | Proto walking | Product idle | Product talking | Product walking |
|---|---|---|---|---|---|---|
| Main computer | 3.0 | 4.5 | 6.0 | 2.5 | 4.0 | 5.5 |
| Mic array | 0.5 | 0.5 | 0.5 | 0.4 | 0.4 | 0.4 |
| Camera | 0.2 | 1.0 | 1.0 | 0.2 | 0.9 | 0.9 |
| Eyes | 0.6 | 0.8 | 0.8 | 0.2 | 0.3 | 0.3 |
| MCUs | 0.25 | 0.3 | 0.3 | 0.25 | 0.3 | 0.35 |
| ToF and IMU | 0.1 | 0.35 | 0.65 | 0.1 | 0.35 | 0.65 |
| Amp and speaker | 0.05 | 0.8 | 0.3 | 0.05 | 0.8 | 0.3 |
| LEDs | 0.1 | 0.3 | 0.3 | 0.1 | 0.3 | 0.3 |
| Regulator loss (10-12%) | 0.65 | 1.15 | 1.35 | 0.4 | 0.85 | 1.0 |
| Servos | 1.0 | 4.0 | 15.0 | 1.0 | 4.0 | 15.0 |
| **Total** | **6.5** | **13.7** | **26.2** | **5.2** | **12.2** | **24.7** |

Peaks reach 55-65 W during servo bursts, about 10 A on a nearly empty 2S pack, within one P30B or 50S cell's rating.

**Runtime** (90% usable; mixed = 60% idle, 30% talking, 10% walking):

| Pack | Energy | Cell mass | Idle | Talking | Walking | Mixed |
|---|---|---|---|---|---|---|
| Prototype: 2S2P 18650 P30B | 43 Wh | 190 g | 6.0 h | 2.8 h | 1.5 h | 3.7 h |
| Product A: 2S1P 21700 | 36 Wh | 140 g | 6.2 h | 2.7 h | 1.3 h | 3.5 h |
| Product B: 2S2P 21700 | 72 Wh | 280 g | 12.5 h | 5.3 h | 2.6 h | 7.0 h |

## 7. Connectivity

- **Wi-Fi.** Pi 5 and CM5 radios are Wi-Fi 5 (802.11ac) plus Bluetooth 5 **(memory)**, not Wi-Fi 6. Voice needs under 100 kbps each way, so Wi-Fi 5 is enough. For Wi-Fi 6, add an ESP32-C5 (dual-band, 4.68 GBP at Mouser UK) or an M.2 card.
- **BLE provisioning.** The phone app sends Wi-Fi credentials over BLE to the ESP32-S3 or the Pi. It must not carry a Claude account token (corrected from the first draft): Anthropic's legal page says developers "may not collect, store, or intermediate Claude.ai credentials or session tokens" and that sign-in to a Claude account "must complete through Anthropic's own flow".
- **Claude account and billing (confirmed on Anthropic's docs, 2026-11-30; get this agreed with Anthropic before building).** The Agent SDK overview says: "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK." That leaves three routes.
  1. **API key (the documented route).** Either the owner's own Claude Console key or our key under the Commercial Terms. Cost is per token. The owner's claude.ai connectors do not come with it: the MCP docs say connectors "are fetched only when your active authentication method is a claude.ai subscription login" and are not loaded under `ANTHROPIC_API_KEY` or a `claude setup-token` token. MCP servers and skills configured locally on the robot still work.
  2. **Unmodified Claude Code, owner signs in.** Anthropic allows preinstalling Claude Code in a product if we accept the Commercial Terms, do not modify the binary, do not remove or restrict any built-in sign-in method, and do not "pay for, resell, or intermediate Claude usage" for our users. The owner then signs in with their own subscription and gets their connectors. Claude Code needs a paid plan (Pro, Max, Ultra, Team, Enterprise) or a Console account; the free plan is excluded. The login expires and the owner must renew it ("Using Claude Code doesn't extend the login"), so a robot left alone will eventually stop until someone signs in again. We may say the product "runs Claude Code" in plain text but may not use the Claude Code or Anthropic names or logos in our product, feature or company name.
  3. **Written approval from Anthropic** to offer claude.ai login in a product built on the Agent SDK. The stated goal (Agent SDK harness plus the owner's Claude account and connectors) needs this route or route 2. Whether a robot that drives the unmodified binary from our own software counts as route 2 or as "an agent built on the Agent SDK" is a legal question the docs do not settle **(unverified)**; ask Anthropic sales in writing.
- **LTE.** A Quectel EG25-G card is 82 GBP at RS UK. Skip in v1; use a phone hotspot.
- **Smart home.** Do not build a Matter controller. Home Assistant has an MCP Server integration (in Home Assistant since release 2025.2, endpoint `/api/mcp`, OAuth 2.0 with PKCE) that Claude Code adds with two commands, `claude mcp add --transport http home-assistant <url>` and then `claude mcp login home-assistant` with a browser sign-in (corrected from "one command"). Its Matter engine moved to matter.js with Matter Server app 9.0 (Matter 1.5.1, post dated 2026-06-23, confirmed). An ESP32-C6 (4.16 GBP, Wi-Fi 6 on 2.4 GHz plus Thread) in the dock could become a Thread border router later.

## 8. Recommended prototype stack

| Item | Part | Price |
|---|---|---|
| Computer | Raspberry Pi 5 8 GB, active cooler, 64 GB storage | $130-180 **(unverified)** + $17 **(memory)** |
| Co-processor | ESP32-S3 dev board | $15 **(memory)** |
| Microphones | reSpeaker Flex XVF3800 Circular-4, USB | $52 |
| Speaker | 4-ohm 3-5 W driver, MAX98357A if needed | $10 **(memory)** |
| Camera | Camera Module 3 Wide | $40 |
| Depth | Pololu VL53L8CX carrier | $25 |
| IMU | Adafruit BNO085 | $29.50 |
| Eyes | 2 x Waveshare ESP32-S3 AMOLED 1.43 in | $60 |
| LEDs, touch pads | SK6812, copper tape | $5 |
| Battery | 4 x Molicel P30B plus 2S BMS | $30 |
| Charging and rails | IP2368 USB-C module, 5.1 V 5 A buck | $30 **(est.)** |
| **Total** | electronics only, no servos or structure | **about $445-495 (unverified prices)** |

Optional: AI HAT+ 13 TOPS ($70) if CPU vision proves too slow.

## 9. Recommended product stack

Estimated at 1,000-5,000 units; several lines unverified.

| Item | Part | Unit cost |
|---|---|---|
| Computer | CM5, Wi-Fi, eMMC: 4 GB (about $95-110, **unverified**) or 8 GB ($200 retail seen, **unverified**) | $95-200 |
| Motion and safety MCU | RP2350 or STM32G4 | $1.50-5 |
| Expression MCU | ESP32-S3-WROOM-1 | $3.71 |
| Voice | XVF3800 + 4 MEMS mics | $10-15 **(est.)** |
| Amp and speaker | Smart amp, sealed 36 mm driver | $5-8 **(est.)** |
| Camera | IMX708 wide module | $25-35 |
| Depth and cliff | VL53L8CX (later VL53L9CX) + 2 single-zone ToF | $8-15 |
| IMU | BMI088 or ICM-45686 | $3-8 |
| Eyes | 2 bare AMOLED 1.43 in, or 2 GC9A01 | $16-24, or $5 |
| Battery | 2S1P or 2S2P 21700 with gauge | $25-45 |
| Charger | BQ25798 + PD sink | $5-8 |
| Dock | Contact nest + 45 W USB-C adapter | $15-25 |
| PCBs, connectors, assembly | | $30-50 **(est.)** |
| **Total** | electronics only | **about $230-440** |

Power budget and runtime: see the product columns and rows in section 6.

## 10. What this means for our design

1. **Run the harness on the robot, on a CM5.** The robot then works without our servers, which the market brief showed is what kills companion robots. Settle the account and licensing route in section 7 with Anthropic first, because it decides whether the owner's connectors are available at all.
2. **Measure memory early.** Build on 8 GB, log the real footprint of harness, speech and vision, and ship 4 GB if it fits in 3 GB. Anthropic's hosting guide says agent memory grows with session length and recommends capping session length or recycling the subprocess, so measure after hours of use, not at start-up. The saving is about $45-95 of BOM **(unverified prices)**, roughly $120-250 at retail.
3. **Three processors.** Linux for the agent, one MCU with authority over motion and safety, one for eyes, touch and provisioning.
4. **Design the head around audio.** Mic array and speaker in one rigid part, servos and fans far from mics. Budget engineering time for servo noise; nobody sells a fix.
5. **Hide latency with character.** An instant blink, tilt and chirp, then speech about a second later.
6. **Own the wake word and the voice.** Train a custom wake model for the Pi and the ESP32-S3. Use a designed cloud voice, with a small offline voice as fallback.
7. **The dock is part of the product.** At 5-6 W idle the robot lasts half a day off it at best.
8. **Leave out** Jetson, the Hailo LLM HAT, stereo depth cameras, spinning LiDAR and LTE.
9. **Privacy in hardware:** an eyelid shutter and a mic power switch with a hardwired LED.
10. **Smart home through Home Assistant's MCP server,** not our own Matter stack.

## Sources

Compute and pricing
- https://www.techradar.com/pro/raspberry-pi-5-price-hike-means-the-16gb-model-now-costs-three-times-what-it-did-at-launch-and-of-course-the-global-ram-shortage-is-to-blame
- https://pcworld.com/article/3275871/ouch-the-raspberry-pi-5-just-hit-an-eye-watering-385.html
- https://phoronix.com/news/Raspberry-Pi-5-16GB-385
- https://hwbusters.com/news/raspberry-pi-5-16gb-price-jumps-to-385-and-the-extra-8gb-now-costs-more-than-a-whole-8gb-board/
- https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year
- https://raspberrypi.com/news/price-rises-for-some-16gb-raspberry-pi-products/
- https://raspberrypi.com/products/compute-module-5
- https://www.sparkfun.com/raspberry-pi-compute-module-5-16gb-wireless-8gb-ram.html
- https://www.tomshardware.com/reviews/raspberry-pi-5
- https://bret.dk/how-to-power-the-raspberry-pi-5-a-complete-guide
- https://raspberry.tips/en/faq/raspberry-pi-power-consumption-update-2026-all-models-compared
- https://raspberrypi.com/products/ai-hat-plus-2
- https://www.raspberrypi.com/news/introducing-the-raspberry-pi-ai-hat-plus-2-generative-ai-on-raspberry-pi/
- https://jeffgeerling.com/blog/2026/raspberry-pi-ai-hat-2
- https://heise.de/-11136612
- https://techcrunch.com/2024/10/24/raspberry-pi-releases-more-ai-focused-add-ons
- https://www.sparkfun.com/raspberry-pi-ai-hat-26-tops.html
- https://www.notebookcheck.net/Nvidia-quietly-increases-Jetson-prices-by-up-to-101.1348323.0.html
- https://cnx-software.com/2026/07/22/nvidia-increases-the-price-of-jetson-modules-and-devkits-by-up-to-101
- https://nvidianews.nvidia.com/news/nvidia-announces-jetson-orin-nano-2-robotics-computer-to-redefine-entry-level-edge-ai
- https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules
- https://forums.developer.nvidia.com/t/jetson-orin-nano-8gb-lowest-theoretical-operating-power-consumption/348662
- https://www.cnx-software.com/2026/04/28/what-a-difference-two-years-make-comparing-sbc-prices-in-2024-and-2026/
- https://turingpi.com/whisper-cpp-piper-tts-arm64-turing-pi-rk3588/
- https://github.com/geerlingguy/sbc-reviews/issues/3
- https://blog.arduino.cc/2026/06/26/a-heads-up-on-the-arduino-uno-q-board-pricing-straight-from-marcello-majonchi/
- https://www.lcsc.com/product-image/C2913202.html
- https://code.claude.com/docs/en/setup (fetched)
- https://code.claude.com/docs/en/agent-sdk/overview (fetched)
- https://cnx-software.com/2026/08/28/microduck-a-duck-like-biped-robot-designed-for-physical-ai-experimentation-and-fun

Audio
- https://www.cnx-software.com/2025/07/29/respeaker-xmos-xvf3800-4-mic-array-board-features-esp32-s3-module-works-over-usb/
- https://www.robotshop.com/products/respeaker-flex-xvf3800-circular-4-ai-powered-microphone-array-for-robotics-embedded-applications
- https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/
- https://xmos.com/documentation/XM-014888-PC-3/html/doc/datasheet/03_audio_pipeline.html
- https://wiki.seeedstudio.com/reachymini_platforms_reachy_mini_hardware/
- https://huggingface.co/blog/pollen-robotics/reachy-mini-media-stack
- https://www.seeedstudio.com/blog/reachy-mini-respeaker-voice-ai-robotics/
- https://huggingface.co/datasets/TwinPeaksTownie/Reachy_RENS
- https://github.com/dscripka/openWakeWord (fetched)
- https://github.com/kahrendt/microWakeWord (fetched)
- https://community.home-assistant.io/t/fyi-picovoice-confirmed-free-tier-accesskeys-will-stop-working-after-june-30-2026/1012744
- https://www.activepieces.com/blog/picovoice-pricing-2026-free-foundation-enterprise
- https://www.daily.co/blog/announcing-smart-turn-v3-with-cpu-inference-in-just-12ms/
- https://arxiv.org/abs/2602.12241
- https://github.com/moonshine-ai/moonshine (fetched)
- https://www.mintlify.com/moonshine-ai/moonshine/models/benchmarks
- https://hashnode-hub.vercel.app/posts/68262037cbfffe5887227bb0
- https://www.promptquorum.com/power-local-llm/best-local-tts-raspberry-pi
- https://github.com/kyutai-labs/pocket-tts
- https://gradium.ai/blog/release-phonon-open-weight
- https://deepgram.com/pricing
- https://deepgram.com/flux
- https://developers.cloudflare.com/workers-ai/models/flux/
- https://usagepricing.com/blueprint/deepgram
- https://elevenlabs.io/pricing/api
- https://elevenlabs.io/docs/overview/models.mdx
- https://humannessindex.vapi.ai/models/cartesia-sonic-3
- https://www.eesel.ai/blog/cartesia-sonic-3-pricing
- https://inworld.ai/resources/tts-api-pricing-comparison
- https://www.assemblyai.com/blog/real-time-stt-latency-benchmarks-voice-agents
- https://telnyx.com/resources/voice-ai-latency-benchmark
- https://artificialanalysis.ai/models/claude-4-5-haiku/providers
- https://dev.to/kunal_d6a8fea2309e1571ee7/5-llm-apis-tested-for-latency-real-data-2026-3e4o
- https://techcrunch.com/2026/07/23/anthropic-updates-claude-voice-mode-with-more-capable-models/

Vision, sensing, face
- https://raspberrypi.com/products/camera-module-3
- https://www.sparkfun.com/raspberry-pi-camera-module-3-wide-angle.html
- https://www.sparkfun.com/catalog/product/view/id/7712
- https://docs.luxonis.com/hardware/products/OAK-D%20Lite
- https://www.pololu.com/product/3419/specs
- https://uk.rs-online.com/web/p/proximity-sensor-ics/2695190
- https://www.st.com/vl53l9cx
- https://www.cnx-software.com/2026/06/22/st-vl53l9cx-direct-time-of-flight-3d-lidar-supports-5cm-to-9m-range-2-3k-zones-resolution/
- https://www.dfrobot.com/product-2803.html
- https://waveshare.com/RPLIDAR-C1.htm
- https://waveshare.com/dtof-lidar-ld19.htm
- https://www.adafruit.com/product/4754
- https://www.digikey.com/en/products/detail/ceva-technologies-inc/BNO086/14114190
- https://invensense.tdk.com/products/icm-42688-p/
- https://www.waveshare.com/product/esp32-related/displays/amoled.htm
- https://electronics.alibaba.com/product/gc9a01-display

Power and connectivity
- https://www.18650batterystore.com/products/molicel-p30b-18650-3000mah-36a-battery
- https://www.18650batterystore.com/products/molicel-21700-p50b-5000mah-50a-battery
- https://www.lcsc.com/product-detail/C2862876.html
- https://www.ti.com/product/BQ25798
- https://www.walmart.com/ip/5799421375
- https://www.mouser.co.uk/en/c/embedded-solutions/wireless-rf-modules/multiprotocol-modules/?q=esp32
- https://uk.rs-online.com/web/p/rf-modules/2069158
- https://home-assistant.io/integrations/mcp_server/
- https://www.home-assistant.io/blog/2026/06/23/the-matter-upgrade-youve-been-waiting-for/

Added in the fact-check pass (all fetched 2026-11-30)
- https://code.claude.com/docs/en/setup
- https://code.claude.com/docs/en/agent-sdk/overview
- https://code.claude.com/docs/en/agent-sdk/quickstart
- https://code.claude.com/docs/en/agent-sdk/hosting
- https://code.claude.com/docs/en/legal-and-compliance
- https://code.claude.com/docs/en/authentication
- https://code.claude.com/docs/en/mcp
- https://platform.claude.com/docs/en/about-claude/pricing
- https://platform.claude.com/llms.txt
- https://github.com/dscripka/openWakeWord
- https://github.com/kahrendt/microWakeWord
- https://github.com/Picovoice/porcupine/issues/1574
- https://github.com/moonshine-ai/moonshine
- https://raw.githubusercontent.com/moonshine-ai/moonshine/main/docs/moonshine-vs-whisper.md
- https://raw.githubusercontent.com/moonshine-ai/moonshine/main/docs/using/benchmarks.md
- https://github.com/pipecat-ai/smart-turn
- https://github.com/OHF-Voice/piper1-gpl
- https://raw.githubusercontent.com/pollen-robotics/reachy_mini/main/docs/source/platforms/reachy_mini/hardware.md
- https://github.com/pollen-robotics/microduck
- https://raw.githubusercontent.com/pollen-robotics/microduck/main/docs/faq.md
- https://github.com/respeaker/reSpeaker_XVF3800_USB_4MIC_ARRAY
- https://raw.githubusercontent.com/geerlingguy/jeffgeerling-com/master/content/blog/2026/01/raspberry-pi-ai-hat-2/index.md
- https://github.com/home-assistant/home-assistant.io/blob/current/source/_integrations/mcp_server.markdown
- https://github.com/home-assistant/home-assistant.io/blob/current/source/_posts/2026-06-23-the-matter-upgrade-youve-been-waiting-for.markdown

## Verification log

Second-reviewer fact check, 2026-11-30. Status meanings: **confirmed** = read at a primary source in this pass; **corrected** = the brief was wrong or incomplete and the text above was changed; **unverifiable** = the source could not be opened in this pass, so the claim rests on the first researcher's search-result summaries and is marked (unverified) above.

Limits of this pass: web search was not available (session search budget used up). Page fetches worked for code.claude.com, platform.claude.com, github.com and raw.githubusercontent.com only. pcworld.com, raspberrypi.com and huggingface.co did not resolve, and no further vendor or news hosts were tried. To finish the check, these hosts need to be reachable: raspberrypi.com, pcworld.com, notebookcheck.net, cnx-software.com, seeedstudio.com, xmos.com, huggingface.co, deepgram.com, elevenlabs.io, cartesia.ai, humannessindex.vapi.ai, artificialanalysis.ai, community.home-assistant.io, 18650batterystore.com.

| # | Claim | Status | What was found | Source |
|---|---|---|---|---|
| 1 | Claude Code needs 4 GB+ RAM, x64 or ARM64, and ships a native linux-arm64 build | confirmed | "Hardware: 4 GB+ RAM, x64 or ARM64 processor". npm platforms include `linux-arm64` and `linux-arm64-musl`. Supported Linux: Ubuntu 20.04+, Debian 10+, Alpine 3.19+. Added nuance: the Agent SDK hosting guide gives 1 GiB RAM, 5 GiB disk and 1 CPU per agent as a starting point and says memory grows with session length | https://code.claude.com/docs/en/setup ; https://code.claude.com/docs/en/agent-sdk/hosting |
| 2 | Third-party products, including Agent SDK agents, may not offer claude.ai login or rate limits unless previously approved; API key is the documented route | confirmed | Quoted verbatim in the Agent SDK overview and quickstart. The legal page adds that developers may not route requests through Free, Pro, Max or Ultra credentials for their users | https://code.claude.com/docs/en/agent-sdk/overview ; https://code.claude.com/docs/en/legal-and-compliance |
| 3 | Section 7: the phone app sends "an account token" over BLE; fallback is the owner signing in to the unmodified binary | corrected | Relaying a Claude account token is prohibited ("may not collect, store, or intermediate Claude.ai credentials or session tokens"). Preinstalling unmodified Claude Code is allowed under conditions (Commercial Terms, binary unmodified, no sign-in method removed, no paying for or reselling usage, naming limits). claude.ai connectors load only under a claude.ai subscription login, not under an API key or a setup-token. Subscription logins expire and must be renewed by the owner. Section 7 rewritten, headline 8 added | https://code.claude.com/docs/en/legal-and-compliance ; https://code.claude.com/docs/en/mcp ; https://code.claude.com/docs/en/authentication |
| 4 | Pi 5 prices after the November 2026 rise (16 GB $385, 8 GB $175-180 or $130, 4 GB $85); CM5 16 GB $375-380, 8 GB wireless eMMC $200 | unverifiable | pcworld.com and raspberrypi.com did not resolve. The brief's own sources conflict on the 8 GB price, and the URL of the official post names only 16 GB products. Launch prices ($120, $80) match the reviewer's memory. 8 GB is now carried as $130-180 and the 4 GB versus 8 GB saving as $45-95 | not opened: https://raspberrypi.com/news/price-rises-for-some-16gb-raspberry-pi-products/ |
| 5 | Jetson Orin Nano Super dev kit rose from $249 to $399 in July 2026; Orin Nano 2 unpriced, due H1 2027 | unverifiable | Not opened. $249 launch price and the 7, 15 and 25 W modes match the reviewer's memory; the 2026 rise and the successor are after that memory and unchecked. Low impact: the brief recommends against Jetson | not opened: https://www.notebookcheck.net/Nvidia-quietly-increases-Jetson-prices-by-up-to-101.1348323.0.html |
| 6 | AI HAT+ 2 (Hailo-10H, 8 GB RAM) launched at $130 in January 2026; Geerling found the Pi 5 CPU faster on most LLMs; Hailo capped near 3 W | confirmed | Post dated 2026-01-15: "$130 AI HAT+ 2", Hailo 10H, 8 GB LPDDR4X, "runs at a maximum of 3W", Pi SoC allowed 10 W, "the Pi's built-in CPU trounces the Hailo 10H", close only on Qwen2.5 Coder 1.5B | https://raw.githubusercontent.com/geerlingguy/jeffgeerling-com/master/content/blog/2026/01/raspberry-pi-ai-hat-2/index.md |
| 7 | AI HAT+ 2 product page now shows $200 | unverifiable | raspberrypi.com did not resolve | not opened |
| 8 | Reachy Mini uses the XVF3800 with a 5 W 4-ohm speaker and has a Pi CM4 inside | confirmed | CM4104016 (Wi-Fi, 4 GB RAM, 16 GB flash); 4 PDM MEMS mics "based on Seeed Studio's reSpeaker XMOS XVF3800"; "5W @4Ohms Speaker"; Camera Module 3 Wide; LiFePO4 2000 mAh, 6.4 V, 12.8 Wh; 1.475 kg | https://raw.githubusercontent.com/pollen-robotics/reachy_mini/main/docs/source/platforms/reachy_mini/hardware.md |
| 9 | ReSpeaker XVF3800 costs about $50; AEC always on in Reachy Mini; XVF3800 needs the playback reference over USB or I2S and re-converges when the acoustic path changes | unverifiable | seeedstudio.com and xmos.com not opened; huggingface.co did not resolve. Seeed's GitHub page confirms only the feature list (4-mic array, AEC, AGC, DoA, beamforming, VAD, noise suppression, 5 m). The reference-signal and re-convergence points are standard for adaptive echo cancellers | https://github.com/respeaker/reSpeaker_XVF3800_USB_4MIC_ARRAY |
| 10 | Seeed says the ReSpeaker and XMOS teams tuned AEC and noise reduction for Reachy Mini motor noise; a community motor-noise dataset exists; no off-the-shelf fix | unverifiable | seeedstudio.com not opened, huggingface.co did not resolve. The design conclusion (treat servo noise as unsolved) is the conservative one and stands | not opened |
| 11 | openWakeWord: code Apache-2.0, pretrained models CC BY-NC-SA 4.0; targets under 5% false rejects and under 0.5 false accepts per hour | confirmed | README matches on every point, including 80 ms frames, 15-20 models on one Pi 3 core, and 100% synthetic training speech | https://github.com/dscripka/openWakeWord |
| 12 | Picovoice free-tier Porcupine keys stop working after 2026-06-30, no non-commercial tier planned | confirmed | Picovoice member reply on 2026-05-25: "After Free Tier AccessKeys are disabled on June 30, 2026, features using those keys will stop working", "The SDK does not run without a valid key", "There is no non-commercial tier planned." The $6,000 per year paid price was not found at any primary source and stays unverified | https://github.com/Picovoice/porcupine/issues/1574 |
| 13 | Moonshine v2 streaming on Pi 5: Small 527 ms at 7.84% WER, Medium 802 ms at 6.65% WER, end of phrase to text; MIT; Pi figures predate an optimisation | confirmed | Project table and benchmark notes match exactly. Two details fixed in the text: Tiny Streaming is 237 ms at 12.00% WER (no 210 ms figure in the repository), and the MIT licence excludes legacy non-streaming models for languages other than English (non-commercial Moonshine Community License) | https://raw.githubusercontent.com/moonshine-ai/moonshine/main/docs/moonshine-vs-whisper.md ; https://raw.githubusercontent.com/moonshine-ai/moonshine/main/docs/using/benchmarks.md ; https://github.com/moonshine-ai/moonshine |
| 14 | Deepgram Flux and Nova-3 at $0.0077 per minute; Flux end-of-turn about 260 ms median, p90 1 s, p95 1.5 s; Aura-2 $0.030 per 1,000 characters | unverifiable | deepgram.com not opened. List prices match the reviewer's memory from early 2026 | not opened: https://deepgram.com/pricing |
| 15 | Cartesia Sonic-3 166 ms median (Vapi), about 190 ms (Cartesia); ElevenLabs Flash v2.5 75 ms model time, 130 ms p50, about $50 per million characters | unverifiable | No vendor or benchmark page opened | not opened |
| 16 | About 1.0-2.0 s end of speech to first audio; Haiku 4.5 first token 0.6-1.0 s; Haiku 5.5 unknown | corrected | The total is a sum of unverified stage figures, now labelled an estimate. artificialanalysis.ai not opened. Added: Haiku 5.5 runs adaptive thinking by default at medium effort, which delays the first text token unless effort is lowered or thinking is disabled; first token is not first sentence | Anthropic migration guide in the bundled API reference (cached 2026-11-03) |
| 17 | Claude Haiku 5.5 costs $0.10 / $0.50 per million tokens, making the LLM the smallest cost | corrected | Price confirmed live, but it applies to prompts up to 100,000 tokens; above that it is $0.50 / $2.50. Cache reads $0.01. Newer tokenizer produces about 30% more tokens than Haiku 4.5 | https://platform.claude.com/docs/en/about-claude/pricing |
| 18 | No public Anthropic speech-to-speech API | confirmed | The Claude Platform documentation index lists no voice, audio, speech or realtime page | https://platform.claude.com/llms.txt |
| 19 | Power budget (5-6.5 W idle, 12-14 W talking, 25-26 W walking) and runtimes (36 Wh: 1.3 h walking, 3.5 h mixed; 72 Wh: 2.6 h and 7 h), cross-checked against Microduck's 1 hour on an NP-F550 | unverifiable | Every column total and every runtime was recomputed and is arithmetically correct, including pack energy and cell mass. The inputs are assumptions (servo draw 1, 4 and 15 W). The Microduck cross-check could not be confirmed: its repository pages state RK3566, 15 servos, 50 Hz, about 25 cm and 800 g, but no battery or runtime | https://github.com/pollen-robotics/microduck |
| 20 | Home Assistant MCP Server is added to Claude Code "with one command"; Matter moved to matter.js (Matter 1.5.1, June 2026) | corrected | Two commands: `claude mcp add --transport http home-assistant <url>` then `claude mcp login home-assistant`. In Home Assistant since 2025.2, OAuth 2.0 with PKCE. Matter claim confirmed: Matter Server app 9.0 on matter.js, Matter 1.5.1, post dated 2026-06-23 | https://github.com/home-assistant/home-assistant.io/blob/current/source/_integrations/mcp_server.markdown ; https://github.com/home-assistant/home-assistant.io/blob/current/source/_posts/2026-06-23-the-matter-upgrade-youve-been-waiting-for.markdown |
| 21 | Smart Turn v3: 12.6-15.2 ms on large cloud CPUs, 59.8 ms on a small ARM instance | corrected | The current release is v3.2 (BSD 2-clause, 8 MB int8 CPU build, 23 languages). The README says "as little as 10ms on some CPUs, and under 100ms on most cloud instances" and about 65 ms on a standard Pipecat Cloud instance. The exact v3 blog figures were not re-opened | https://github.com/pipecat-ai/smart-turn |
| 22 | Piper TTS is now GPL-3; microWakeWord infers every 30 ms and is hard to train | confirmed | OHF-Voice/piper1-gpl is GPL-3.0. microWakeWord README: "performs inferences every 30 ms", "Training a usable model requires a lot of experimentation" | https://github.com/OHF-Voice/piper1-gpl ; https://github.com/kahrendt/microWakeWord |
