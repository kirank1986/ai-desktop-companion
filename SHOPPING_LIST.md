# Chitty — Shopping List (ESP32-S3 only)

Prices are only given where they are already on record. Nothing here is
priced by guessing. The Raspberry Pi parts list was removed on 2026-12-28
— do not buy a Pi Zero 2 W, microSD card, USB mic, OTG adapter, Pi Camera
Module 3, CSI cable, or the Pi HAT PCB for this project.

## Already in hand

| Part | Status |
| --- | --- |
| ESP32-S3 DevKitC-1 N16R8 board | In hand, delivered 25 Dec 2026 (Evelta order #222646, ₹1,097.40 COD, settled) |
| External antenna (WROOM-1U IPEX) | Should be in the Evelta box — check it is there; Wi-Fi needs it |
| USB-C cable (data-capable) | In hand — must be data-capable, not charge-only, for flashing + power |
| 400-point breadboard | In hand, delivered 28 Dec 2026. 30 rows — the ESP32 board is wide and leaves only 1–2 rows free each side |
| Breadboard jumper wires | In hand, ordered with the breadboard |

## Arriving 29 Dec 2026 (Amazon, Pay Later — already ordered)

These were ordered 28 Dec 2026 (Pay Later total ₹2,350, due 5 Jan 2027).
They are shared between the smart speaker and Chitty.

| Part | Price on record |
| --- | --- |
| INMP441 mic module | ₹304 (order 404-9654634-0009147) |
| MAX98357A amp module | ₹399 (part of the ₹1,888 order) |
| SG90 servos ×3 (pan, tilt, 1 spare) | In the ₹1,888 order (per-servo price not in the mail) |
| Woofer speaker, 50 mm, 4 Ω, 5 W | In the ₹1,888 order |
| 0.96" OLED display SSD1306 I2C | In the ₹1,888 order |
| Soldering kit + one unnamed item | In the ₹1,888 / ₹158 orders |

Note: the speaker is the 50 mm, 5 W, 4 Ω woofer. It is electrically fine
on the 3 W MAX98357A (the amp can only deliver 3 W; the speaker has
headroom) and it goes in the base, not the head.

## Still to buy — the only extra spend

| Part | Price | Why |
| --- | --- | --- |
| 5 V / 3 A power supply (USB-C, or 5 V barrel + cable) | ~₹350 (estimate, not re-verified for this build) | Board + amp + 2 servos together exceed what a laptop USB port can safely give |
| 10k resistor (amp SD pull-up to 3V3) | Unknown (pennies; may already be in the soldering kit — check) | Keeps the amp on during boot, before the code drives GPIO13 high |
| 470 µF electrolytic capacitor (servo rail decoupling) | Unknown | Across the servo 5 V/GND, close to the servos |
| 830-point breadboard MB102 (only if the 400-point gets cramped) | ₹69 (price from the cancelled Robocraze order 416494 list, 24 Dec 2026) | Only if wiring gets cramped when OLED + servos are added |

**Total extra cost: ~₹350–450** (power supply, plus pennies for the
resistor/capacitor). Everything else is already in hand or arriving 29 Dec.

## NOT needed any more (Pi version — do not buy)

Pi Zero 2 W WH (~₹2,700), microSD 32 GB (~₹350), USB desktop mic (~₹199),
USB OTG adapter (~₹100), Pi Camera Module 3 (~₹3,299), CSI cable (~₹200),
HAT PCB (~₹576 + assembly). Saving vs the Pi v1 build (~₹5,900): roughly
₹3,500–4,000, mostly the Pi board itself.
