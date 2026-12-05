# HW_REPORT.md — hardware round 10 (2026-12-05): the cross-check delivers its verdict — the board is damaged

Run by a person on a **Raspberry Pi 2** (fresh Raspbian OS — Debian 13
"trixie", Python 3.13). This is the F24 cross-check the case has been
waiting for since round 6: the sensor's NATIVE platform, this repo's
STOCK Python driver (the original Pimoroni code carrying the P3.30
health-byte surface), and the loop's ready-made instrument
`examples/sysinfo_test.py`. The sensor's internal firmware was never
touched (`firmware/update.py` was not run — this test only reads).
Findings F34–F35.

## Bench notes (for reproduction)

- Wiring (BCM numbering, the original HAT's own positions): sensor
  VCC → Pi pin 1 (3V3), GND → pin 6, SDA → pin 3, SCL → pin 5,
  TRFR → pin 13 (GPIO 27), RESET → pin 11 (GPIO 17) — the sensor on
  wires rather than seated on top; every connection within the first
  13 header pins, identical on the larger 40-pin boards.
- `i2cdetect -y 1` lists the sensor at address **42** — wiring
  verified, the sensor answering on the Pi's bus.
- Fresh-trixie prerequisites: `sudo apt install python3-smbus
  python3-setuptools python3-rpi.gpio` — Python 3.13 has REMOVED
  `distutils` and no longer bundles `setuptools`, so the driver's
  `setup.py` fails with the two tracebacks until the apt packages
  land; install RPi.GPIO from apt (the driver's old inline advice to
  `pip install RPi.GPIO` is the fragile source-build path on new
  images). Then `cd library && sudo python3 setup.py install`, or
  the zero-install form: `sudo PYTHONPATH=$PWD/library python3
  examples/sysinfo_test.py` from the repo root.
- Repo-copy dating gotcha: the current work lives on the `loop-2`
  branch — the Pi's clone predated 2026-11-30 (no
  `examples/sysinfo_test.py`, no driver `sysinfo` surface) until
  `git fetch && git checkout loop-2`.

## F34 — THE VERDICT: clipping on every frame and a dead position
channel on the sensor's native platform — the board is damaged

The instrument's capture, while the sensor was exercised with
touches, taps and deliberate slow hovers at 2–10 cm:

```
touch  position=center | sysinfo=0xA0 CLIPPING dsp-running
tap    position=center | sysinfo=0xA0 CLIPPING dsp-running
touch  position=north  | sysinfo=0xA0 CLIPPING dsp-running
touch  position=west   | sysinfo=0xA0 CLIPPING dsp-running
...
touch  position=east   | sysinfo=0xA0 CLIPPING dsp-running
```

- Touch, tap and double-tap events fired and the zones decoded
  CORRECTLY (centre, north, west, east all named in the capture) —
  the touch channel and all five electrodes healthy on the Pi too,
  matching the Pico bench's T3 PASS.
- **Every frame's health byte: `sysinfo=0xA0` — the Clipping bit set,
  the sensor's own report that its receivers are saturated.**
  Identical to every Pico capture since round 5.
- **Zero move/position events despite the hover attempts** — no
  `move` line at all, PositionValid never set. The pointer channel
  does not exist on the Pi either.

Per the verdict the round-9 report defined in advance:
`sysinfo=0xA0 clip=1 on the Pi too → the board is damaged; the
project's sensor needs replacing`. **The case closes with that
verdict.** The Pico-side setup is formally eliminated: different host
(Pi 2 vs Pico W), different driver (stock Python vs the Arduino
sketch), different power (the Pi's own 3V3), and no Bluetooth radio
involved anywhere — the same fault signature. The one common factor
in every capture since the case opened is the board itself.

The elimination chain, closed end to end: supply voltage (F21),
mounting/environment (F20), baseline drift (F23), calibration in all
four vendor combinations (F25–F29), the transfer line (the
counters), radio coupling (the sensor's own 44–115 kHz auto-hopping
carrier), the power rail (F32/F33) — and now the host platform itself
(F34). The damage is confined to the sensor's internal receive front
end; the touch electrodes and zone decoding are healthy on BOTH
platforms (F31, F34).

The 2026-11-24 anomaly (~4 minutes of working position on the Pico
bench — the only counter-evidence ever recorded) closes as a footnote
consistent with the verdict: a marginal, intermittent front end that
briefly held its operating point — never once reproduced in the
seventeen-plus boots that followed on either platform.

## F35 — the EnvironmentalNoise bit's first-ever observation (a
bench note, not a verdict-changer)

During active touching, some Pi frames read `sysinfo=0xB0` — the
EnvironmentalNoise bit set for the FIRST time in the whole case
(every Pico capture read `noise=0`). Plausibly the Pi 2 bench's
noisier electrical environment while a hand is in contact. It does
not change the verdict — Clipping is present in every frame including
the quiet `0xA0` ones — but it is recorded for completeness: the
noise bit CAN fire on this board, so the earlier "noise bit always
0" observations were about the Pico bench, not a dead bit.

## What this means / next steps

1. **Replacement sensor required** — the case's conclusion,
   recorded in the ledger with this round. The Pi 2 bench is worth
   keeping intact as the reference platform: it can capture a
   healthy board's `sysinfo=0x80` for comparison when the
   replacement arrives.
2. **When a replacement Skywriter arrives**: rerun the acceptance
   suite (P4.0) on the Pico bench — everything around the sensor is
   proven good (the BLE HID chain end-to-end, the touch mapping, the
   zone orientation, the once-per-link connect behaviour) — and
   capture the healthy reference on the Pi 2 with the same
   instrument, on the same wiring, for the case file's before/after.
3. **Optional, while waiting**: the AFE receive-level experiment
   (P3.33's build) on the damaged board — runtime-only, zero risk.
   Its `SKYSTATE afe_rxatt` read-back line would show whether the
   five stored per-electrode values are wild (corrupt stored
   parameters) or sane (broken analogue hardware), completing the
   case file's root-cause detail; and a reduced receive level might
   briefly make the damaged board's position work as a stopgap.
4. The remaining open software items (W9 the loop-harness overlap
   guard, P3.34 the comments-only labelling tidy-up) are unaffected
   by this verdict and stay queued for the next inner-loop run.
