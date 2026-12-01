# 06. Actuator and price spot-check (1 December 2026)

**What this is.** After the master specification was audited, web search became available again. The project lead re-checked the figures the audit called the weakest: the motors the design rests on, and the prices and dates used for competitors and the computer.

**What it is not.** These are search-result summaries of manufacturer product pages and reseller listings. No page was opened in full and no datasheet was read. Treat every figure below as "corroborated by listings", which is stronger than "from memory" and weaker than "measured on our bench". The bench gate in weeks 1 and 2 (G0) still decides.

## What this means for the design

1. **The wheel motor looks better than the spec assumed.** Listings for the Waveshare DDSM210 give a rated torque of 0.25 N-m and a locked-rotor torque of 0.85 N-m. The spec assumed 0.2 N-m rated and used 0.25 N-m as a placeholder for peak. On these figures the motor clears both bench-gate minimums (0.10 N-m continuous, 0.25 N-m for two seconds) with room to spare.
2. **Two wheel-motor figures need attention at the bench.** Listed mass is about 260 g against 250 g in the spec, which is exactly the gate maximum and adds about 20 g to the robot. Listed noise is at most 48 dB(A) on the product page (40 dB(A) at one reseller) under unstated conditions, against our gate of 35 dB(A) at 1 m at 0.2 m/s. Noise is now the most likely reason for this motor to fail the gate.
3. **The 18 V boost stage may be unnecessary, or may be necessary.** Listings give a rated voltage of 14.4 V and a speed constant of 14 rpm/V. One Waveshare table gives an operating range of 11 to 22 V; one reseller gives 9 to 28 V. Gliding at 0.35 m/s needs about 93 rpm. If the motor runs correctly down to 9 V, it could run straight from the 3S pack and the boost stage could be removed (less cost, mass and heat). If its floor is 11 V, the boost stage stays. Add this measurement to gate G0.
4. **The leg servo figures in the spec match the listings.** STS3250: 50 kgf-cm (4.90 N-m) stall at 12 V, 16 kgf-cm (1.57 N-m) rated, 74.5 g, about 75 rpm. The spec used 4.9, 1.6 and 74.5. The supply range is still listed as 6 to 12 V, so the question of running it from a full 3S pack at 12.6 V stays open for the bench.
5. **The neck and hip servo figures match.** STS3215 (12 V version): 30 kgf-cm (2.94 N-m) stall, 10 kgf-cm (0.98 N-m) rated, 55 g, about 45 rpm. Listings disagree on the supply range (4 to 14 V at two resellers, 6 to 12.6 V at Waveshare); both cover a 3S pack.
6. **The head servo is confirmed at the maker's manual.** Dynamixel XL330-M288: 0.52 N-m stall at 5.0 V and 1.47 A (ROBOTIS e-Manual). ROBOTIS's US store showed USD 27.49, which is the figure in the parts list.
7. **No change is needed to the computer price.** Reports put the Raspberry Pi 5 8 GB at USD 175 after the April 2026 increase, with one table showing USD 130. The parts list uses USD 155, inside that range. Buy early: memory prices rose three times in 2026.
8. **The main competitor is later than first reported.** Microduck pre-orders opened on 27 August 2026 at USD 399 (EUR 340) before tax and shipping, first targeted for delivery before Christmas 2026. A later report says current pre-orders will not ship until after April 2027. Reachy Mini is USD 399 (Lite) and USD 499 (Wireless), up from USD 299 and USD 449 at launch.

## Figures

| Item | Spec assumption | Listings found | Agreement |
|---|---|---|---|
| DDSM210 rated torque | 0.2 N-m (memory) | 0.25 N-m at 14.4 V | Better than assumed |
| DDSM210 locked-rotor torque | not known (placeholder 0.25 N-m) | 0.85 N-m | Better than assumed |
| DDSM210 speed | about 210 rpm no-load at 18 V | 210 +/- 10 rpm no-load and 98 rpm rated at 14.4 V; 14 rpm/V | Consistent; faster at 18 V |
| DDSM210 mass | 250 g | 260 g (one page says 240 g) | 10 g heavier each |
| DDSM210 supply | 12 to 24 V (memory) | rated 14.4 V; 11 to 22 V (Waveshare table); 9 to 28 V (reseller) | Sources conflict |
| DDSM210 rated current | not stated | 0.5 A (product page) or 1.1 A (wiki) | Sources conflict |
| DDSM210 noise | gate: 35 dB(A) at 1 m at 0.2 m/s | at most 48 dB(A) (product page), at most 40 dB(A) (reseller), conditions unstated | Open risk |
| DDSM210 interface | serial bus (unverified) | UART, 12-bit encoder | Consistent |
| DDSM210 wheel diameter | 72 mm | not returned by the search | Still unverified |
| STS3250 stall torque at 12 V | 4.9 N-m | 50 kgf-cm (4.90 N-m), short-duration peak | Agrees |
| STS3250 rated torque | 1.6 N-m | 16 kgf-cm (1.57 N-m) | Agrees |
| STS3250 mass and size | 74.5 g | 74.5 +/- 1 g; 45.22 x 24.72 x 35 mm | Agrees |
| STS3250 speed | about 75 rpm | 0.133 s per 60 degrees (about 75 rpm) | Agrees |
| STS3250 stall current | not stated | 4.2 A at 12 V | New |
| STS3250 supply range | 6 to 12 V (unverified) | 6 to 12 V | Still open against 12.6 V |
| STS3215 (12 V) stall torque | 2.94 N-m | 30 kgf-cm | Agrees |
| STS3215 rated torque | 1.0 N-m | 10 kgf-cm (0.98 N-m) | Agrees |
| STS3215 mass and speed | 55 g, 45 rpm | 55 +/- 1 g; 0.222 s per 60 degrees (about 45 rpm) | Agrees |
| STS3215 stall current | not stated | 2.7 A | New |
| XL330-M288-T stall torque | 0.52 N-m at 5 V | 0.52 N-m at 5.0 V, 1.47 A (maker's manual) | Agrees |
| XL330-M288-T price | USD 27.49 | USD 27.49 at ROBOTIS US (sold out when checked) | Agrees |
| Raspberry Pi 5 8 GB | USD 155 (range 130 to 180) | USD 175 (most reports); USD 130 (one table) | Inside the range |
| Microduck | USD 399, pre-orders August 2026, shipping about December 2026 | USD 399; pre-orders 27 August 2026; later report: after April 2027 | Price agrees; date slipped |
| Reachy Mini | USD 399 / 499 (unverified) | USD 399 Lite, USD 499 Wireless | Agrees |

## Suggested follow-up

- Add to bench gate G0: wheel-motor behaviour at 9.0, 10.8 and 12.6 V without the boost stage, and noise at 1 m at 0.2 m/s.
- When gate G0 has run, replace the placeholder torque figures in `robot/design/spec.json` with the measured ones and re-run `robot/design/budgets.py`.
- The variant matters for the Feetech servos: the STS3215 is sold with different gear materials under several sub-codes, and the STS3250 as C001 and C002. Order by exact sub-code and record it.

## Sources

Search-result summaries, 1 December 2026:

- Waveshare DDSM210: https://www.waveshare.com/ddsm210.htm and https://waveshare.com/wiki/DDSM210 ; reseller listing https://thepihut.com/products/ddsm210-direct-drive-servo-motor
- Feetech STS3250: https://openelab.io/products/feetech-sts3250-c001-ttl-servo ; https://openelab.io/products/feetech-sts3250-c002-servo-12v ; https://rcdrone.top/products/feetech-sts3250-servo-motor ; https://evelta.com/st-3250-c002-12v-50kg-cm-1-345-dual-axis-ttl-serial-servo-hollow-cup-motor-with-magnetic-encoder/
- Feetech STS3215: https://robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215 ; https://www.dfrobot.com/product-2962.html ; https://www.waveshare.com/st3215-servo.htm ; https://servodatabase.com/servo/feetech/sts3215
- Dynamixel XL330-M288: https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/ ; https://robotis.us/dynamixel-xl330-m288-t
- Raspberry Pi prices: https://raspberrypi.com/news/more-memory-driven-price-rises ; https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year ; https://www.theregister.com/2026/02/02/raspberry_pi_ram_shortage_price_hike/
- Microduck: https://pollen-robotics.com/microduck/blog/introducing-microduck/ ; https://www.engadget.com/2245407/huggingface-and-pollen-robotics-opn-pre-orders-for-the-399-microduck/ ; https://thenextweb.com/news/hugging-face-microduck-399-open-source-robot
- Reachy Mini: https://huggingface.co/blog/reachy-mini ; https://pollen-robotics.com/reachy-mini/buy/
