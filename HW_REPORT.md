# HW_REPORT.md — hardware rounds 8 & 9 (2026-11-28 / 2026-11-30): the ladder's last rung fails, the west zone clears its name, and a clean bench supply changes nothing

(Round 9 — the bench supply test — is appended below; the loop
consumes both rounds together on its next start. Findings F29–F31
are round 8; F32–F33 are round 9.)


Run by a person on the host (not by the loop). Build: the P3.32
vendor-canonical rung `cal=disable_afa` (calibration command
Argument0 = 0x3F, mask = 0x3F — six bits: the five self-tuning
features PLUS bit 5, tuning triggered by AFA, the adaptive filter),
flashed with

```bash
SKYWRITER_EVENT_TRACE=1 SKYWRITER_CAL_DISABLE_AFA=1 \
  ./pico-arduino/flash.sh pico-arduino/SkywriterController
```

followed by forget + re-pair (the standing reflash caveat). Bench
unchanged: free-air mount on the non-conductive mat, supply verified
3.3 V at the sensor's own pins (round 6, F21). Findings continue the
ledger's F-numbering (F25–F28 were round 7; F29–F31 are this round).

The round ran the three tests of the `READY_FOR_HW` marker's list, in
order: T1 (the 0x3F rung), T2 (the boot power-cycle probe) and T3
(the west-zone fingertip rerun).

## F29 — T1 FAIL: the vendor-canonical disable also clips from the
first boot frame; the code-side ladder is EXHAUSTED

Fresh power cycle. Boot line and every health line name the variant
(`cal=disable_afa` — the gate check passed; the right build was
flashed). The first health line (uptime 2 s, no hand near, the boot
frame the only one received):

```
SKYSTATE health uptime_ms=2000 ... frames sensor=1 ... sysinfo=0xA0
noise=0 clip=1 events pos=0 ...
```

The palm hold then happened WITHIN the captured window (uptime
2–24 s) and produced ZERO frames — `ts_low` stayed at 1, every event
counter stayed at 0, nothing reached the laptop.

Verdict per the marker's criteria: **FAIL** — clip=1 on every frame
from the first boot frame onward. Every calibration combination the
vendor documents has now been measured failing on this bench (legacy
all-on, all five off, idle-only off, the vendor's own six-bit
disable). The code-side calibration ladder is exhausted; the
damaged-board hypothesis stands, and the F24 Raspberry Pi
cross-check (blocked: no Pi to hand) is the only remaining
discriminator — with ONE new code-side lever still untried (the AFE
receive gain, P3.33 in the ledger; see the next-steps list below).

## F30 — T2 Outcome B: three more fresh boots, none clean

Method (new, recorded in AGENTS.md as a gotcha): the serial monitor
has no auto-reconnect, and power-cycling the board makes the USB
serial port vanish — so the monitor was run inside a restart loop
logging to a file (`while true; do arduino-cli monitor … | tee -a
/tmp/t2_boot_log.txt; sleep 1; done`), started before the power
cycles. The monitor reconnects ~2 s after power-on, so each boot's
first captured line is uptime 4 s, not 2 s — harmless, because that
line's `frames sensor=1` proves only the boot frame exists at that
point, so its health byte IS the boot frame's verdict:

```
SKYSTATE health uptime_ms=4000 ... frames sensor=1 ... sysinfo=0xA0
noise=0 clip=1 ...
```

All three boots identical: the boot frame carries `clip=1`. That is
now **eight boots across rounds 6–8** without a single healthy
`sysinfo=0x80` first reading. Outcome B — the boot-intermittency
hypothesis weakens further and the damaged-board conclusion
strengthens.

## F31 — T3 PASS: the west zone works; round 6's west anomaly was
finger placement, not hardware

Small-fingertip touches on the west edge, with the per-event trace
lines live on the monitor. All three families decoded correctly:

```
SKYTRACE touch code=8  zone=west family=tap
SKYTRACE touch code=3  zone=west family=doubletap
SKYTRACE touch code=13 zone=west family=hold
```

(`zone=west` lines dominated the block; occasional `zone=center`
interleaves are the known touch-channel spillover, not a fault.)
PASS per the marker's criteria — and it reshapes the case honestly:
the touch channel and all five electrodes are demonstrably healthy,
so the fault is confined to the position channel (PositionValid has
never been set in any frame on any build) and the Clipping bit. Also
noted: every live touch frame still carried `sys=0xA0 clip=1` — the
sensor reports its receivers as overloaded even while successfully
detecting touches.

Incidental: the west-touch block's totals include exactly ONE
`other` frame (`other=1`, all-zero snapshot, full 26-byte read,
`other_read=26`) — a data point for the ledger's framing question
(the "padding on an empty read" possibility), not a new fault.

## What the round opened next (verified against the vendor's
documentation before accepting the ideas)

- **The sensor's receive gain is runtime-settable.** The readable
  chip datasheet (`datasheets/Datasheet.pdf` §4.4) shows each of the
  five receive channels as: signal-matching offset stage →
  programmable gain amplifier → dedicated ADC; the interface guide's
  Set_Runtime_Parameter carries an Analog Front End (AFE) category;
  Microchip's own Aurea tool exists for exactly this
  parameterisation. Neither driver has EVER set gain — both send
  the identical four-command bring-up — so the sensor runs factory
  AFE defaults everywhere. A gain-reduction experiment is the
  strongest remaining code-side lever: opened as work item P3.33 in
  the ledger.
- **The Bluetooth-aliasing idea is physically dead.** The datasheet
  records that the sensor auto-hops its transmit carrier over
  44–115 kHz, choosing the quietest frequency — 2.4 GHz radio cannot
  alias into that. The radio's only plausible path is conducted
  noise on the 3V3 rail, which the first test below isolates for
  free. The BLE-off serial-only build is CONDITIONAL on that test
  showing a change.
- **The transfer (TS) line idea is refuted by existing counters.**
  `ts_low=1` per boot, ~40 across a whole palm descent — the line
  idles as an input between frames; the ~200,000 polls per second
  are silent pin reads inside the Pico. No test warranted.

## Next steps (the next hardware session's tests, cost-ordered)

1. **Bench 3.3 V supply for the sensor — free, no code, no
   reflash.** Power the sensor's VCC from a bench 3.3 V supply
   (current-limited, common GROUND with the Pico — the sensor bus
   needs the shared ground), with only the sensor's bus, transfer
   and reset lines crossing over. This isolates the Pico's regulator
   AND every radio current spike in one move. Judge over 2–3 fresh
   boots with the monitor restart-loop; hover while watching for a
   live `clip=0`.
   - **Branch:** bench supply CLEARS clip → rail noise confirmed →
     add a 100 nF ceramic across the sensor's VCC/GND (not a
     picofarad part — this front end works at ~100 kHz) and retry on
     the Pico's rail; the BLE-off serial-only build then becomes
     worth building to name the culprit (radio vs Pico regulator).
     Bench supply changes NOTHING → rail and radio eliminated
     together; skip the BLE-off build.
2. **AFE gain-reduction experiment build (P3.33)** once the software
   loop lands it — the same flash-and-judge pattern as the
   calibration rungs, with the health line's `clip=` as the
   calibration instrument (step the gain down until clip clears,
   then watch for position).
3. **The Raspberry Pi cross-check (F24)** remains the endgame
   discriminator — still blocked until a Pi is available.

Methodology for every test above: judge over **multiple boots**, not
one — the 2026-11-24 boot's ~4 minutes of working position on this
same bench (radio running) means any permanent always-on fault must
explain how position ever worked, so the true fault, if real, is
marginal or intermittent. And the instant a live `clip=0` appears:
hover immediately on that boot and record whether position flows.

---

# Hardware round 9 (2026-11-30): the bench 3.3 V supply test (H1)

Run by a person at the bench. Build unchanged from round 8 — the
`cal=disable_afa` variant, no reflash, no re-pairing (power cycles
do not break the pairing). The ONE change: the sensor's VCC moved
from the Pico's 3V3 to a bench power supply (3.3 V, 120 mA
current limit, common ground with the Pico — the sensor bus needs
the shared ground). The Pico itself stayed on its own on-board
regulator, so the test isolates exactly the plan's H1 form: the
Pico's regulator AND the radio's current spikes are out of the
sensor's supply path. Findings F32–F33.

## F32 — H1 FAIL on boot evidence: a clean bench supply does not
clear the Clipping bit

Nine fresh boots across two capture sessions (the monitor
restart-loop method, AGENTS.md's gotcha), including several full
boot captures straight from the `sensor_ok` line. Every single
boot: the FIRST data frame reports `sysinfo=0xA0 noise=0 clip=1`
(`frames sensor=1` at the first captured line proves the verdict
belongs to the boot frame). No clean `sysinfo=0x80` on any boot —
that is now **seventeen boots across rounds 6–9** without one
healthy reading.

## F33 — H1 FAIL on live evidence: palm hovers on bench power
produce zero frames

Slow palm descents and hovers, up and down, on every connection
while the monitor captured: the counters never moved — `frames
sensor=1`, `ts_low=1`, every event counter frozen at 0. Zero frames
during the hovers, and no live `clip=0` ever appeared; the health
lines carried the boot frame's 0xA0 throughout.

## Verdict and the branch it forces

With the sensor running on a clean external supply, its behaviour
is IDENTICAL in every respect to the Pico-rail behaviour.
**Conducted rail noise is eliminated** — and with it the radio's
only plausible coupling path. Per the marker's branch logic, **H2
is skipped entirely** (no 100 nF capacitor test, no BLE-off
serial-only build: both were conditional on H1 showing a change).
The sensor's supply, mounting, baseline drift, calibration in all
four vendor combinations, the transfer line, radio coupling and
now the power rail itself are ALL eliminated.

What remains is exactly two suspects:
- **H3 — the AFE receive gain** (work item P3.33, already queued in
  the ledger): the one software lever no driver has ever touched;
  needs the inner loop to land the experiment build.
- **H4 — the board itself**, decided by the Raspberry Pi
  cross-check (F24, unblocked in progress — the human moves to the
  Pi next, 2026-11-30). Honest reading of the direction: clipping
  from the first frame of every boot, on a clean supply, with the
  touch electrodes proven healthy, increasingly resembles a fault
  inside the sensor's own front end or its stored parameters —
  the Pi test convicts or acquits.

## Next steps

1. **H4 — the Raspberry Pi cross-check (now the active test):**
   seat the sensor on its native platform with this repo's
   original Python driver (`library/` — the stock Pimoroni driver
   carrying the P3.30 health-byte instrument, `skywriter.sysinfo`,
   printed per event). Wiring (BCM numbering, from the driver's own
   constants `SW_RESET_PIN = 17`, `SW_XFER_PIN = 27`): sensor VCC
   → Pi pin 1 (3V3), GND → Pi pin 6, SDA → Pi pin 3, SCL → Pi pin
   5, TRFR → Pi pin 13 (GPIO 27), RESET → Pi pin 11 (GPIO 17) —
   all six within the first 13 header pins, the same positions the
   original HAT used, so any larger 40-pin Pi works with the sensor
   on wires instead of seated on top. The sensor's INTERNAL
   firmware is NOT touched (never run `firmware/update.py` for
   this test — it reflashes the sensor over the bus and is the
   brick-risk path). Reading: hover/touch exercises with the
   sysinfo printed per frame — `sysinfo=0x80/0x81 clip=0` on the
   Pi → OUR Pico-side setup is at fault; `sysinfo=0xA0 clip=1` or
   dead on the Pi too → the board is damaged and the case closes
   with that verdict. Note: `examples/test.py` predates the
   sysinfo surface and does NOT print it — the cross-check needs
   the small sysinfo-printing script (or a `move`/`touch` handler
   printing `skywriter.sysinfo`, which updates only when frames
   arrive, so exercise the sensor while it runs).
2. **H3 — the AFE gain build (P3.33)** when the inner loop next
   runs: the last software rung, and potentially a WORKAROUND even
   if the board is marginal (reduced gain may stop the ADCs
   saturating and let position through).
3. After the cross-check, whichever way it goes, the verdict gets
   recorded as the case's conclusion in the ledger.
