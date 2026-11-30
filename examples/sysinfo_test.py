#!/usr/bin/env python

"""sysinfo_test.py — the Raspberry Pi cross-check instrument (2026-11-30).

Hardware round 9's H4 test (the clipping case's endgame discriminator):
seat the Skywriter on its native platform — a Raspberry Pi running this
repo's stock Python driver, the same sensor with the same wiring
positions the original HAT used — and read the sensor's OWN health byte
per event. The verdict the round defined:

  sysinfo=0x80/0x81 with clip=0 on the Pi
      -> the Pico-side setup is at fault (the case reopens there);
  sysinfo=0xA0 with clip=1, or no output at all while you exercise the
  sensor
      -> the board itself is damaged, and the case closes with that
         verdict.

IMPORTANT, before you run it:
  * The health byte (``skywriter.sysinfo``, the driver's P3.30 surface)
    updates ONLY when the sensor sends frames — a still hand sends
    nothing. Exercise the sensor the WHOLE time the script runs: hover a
    flat open palm slowly at 2-10 cm, sweep it side to side, make slow
    circles, and touch each edge in turn. A silent console while you do
    that is itself the "dead on the Pi too" branch of the verdict.
  * NEVER run ``firmware/update.py`` for this test — it reflashes the
    sensor's own internal firmware over the bus and is the brick-risk
    path. This test only ever READS.
  * Wiring and the full procedure are in ``fix_plan.md``'s round-9
    entry (BCM numbering: VCC -> pin 1, GND -> pin 6, SDA -> pin 3,
    SCL -> pin 5, TRFR -> pin 13, RESET -> pin 11).

Run it from this folder (the library must be importable), as root for
the I2C (Inter-Integrated Circuit) bus access:

  cd examples && sudo python3 sysinfo_test.py
"""

import signal

import skywriter


def describe():
    """One health reading as text: the raw byte plus its bits decoded."""
    byte = skywriter.sysinfo
    flags = []
    if byte & skywriter.SW_SYS_POSITION:
        flags.append('position-valid')
    if byte & skywriter.SW_SYS_AIRWHEEL:
        flags.append('airwheel-valid')
    if byte & skywriter.SW_SYS_NOISE:
        flags.append('ENVIRONMENTAL-NOISE')
    if byte & skywriter.SW_SYS_CLIPPING:
        flags.append('CLIPPING')
    if byte & skywriter.SW_SYS_DSP_RUNNING:
        flags.append('dsp-running')
    return 'sysinfo=0x{:02X} {}'.format(byte, ' '.join(flags) if flags else 'no flags set')


@skywriter.move()
def move(x, y, z):
    print('move   x={} y={} z={} | {}'.format(x, y, z, describe()))


@skywriter.touch()
def touch(position):
    print('touch  position={} | {}'.format(position, describe()))


@skywriter.tap()
def tap(position):
    print('tap    position={} | {}'.format(position, describe()))


@skywriter.double_tap()
def double_tap(position):
    print('dtap   position={} | {}'.format(position, describe()))


@skywriter.airwheel()
def airwheel(delta):
    print('wheel  delta={} | {}'.format(delta, describe()))


@skywriter.flick()
def flick(start, finish):
    print('flick  {}->{} | {}'.format(start, finish, describe()))


@skywriter.circle()
def circle(direction):
    print('circle direction={} | {}'.format(direction, describe()))


print(__doc__)
print('Watching for sensor events — exercise the sensor (the health byte')
print('updates only when frames arrive). Ctrl-C to stop.')
signal.pause()
