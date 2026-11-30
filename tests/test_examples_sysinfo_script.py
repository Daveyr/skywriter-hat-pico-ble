"""Source pins for the Raspberry Pi cross-check script (hardware round 9).

The round's H4 test — the case's endgame discriminator — seats the
Skywriter on its native platform with this repo's stock Python driver and
reads the sensor's own health byte. The round's report asked for the
instrument: `examples/test.py` predates the P3.30 sysinfo surface and does
NOT print it, so the cross-check needs the small sysinfo-printing script.
These pins keep it pointing at the health byte (not just the events) and
carrying the honest "values update only when frames arrive" warning, so
the verdict line the hardware loop reads is the one the report specifies.
"""
import pathlib

SCRIPT = (pathlib.Path(__file__).resolve().parents[1]
          / "examples" / "sysinfo_test.py")


def script_source():
    return SCRIPT.read_text()


def test_cross_check_script_prints_sysinfo_with_every_event():
    """Every dispatched event family prints `skywriter.sysinfo` (the P3.30
    module state — the raw SystemInfo byte of the frame the event came
    from), so a capture line always answers the report's question:
    `clip=0` on the Pi convicts the Pico-side setup, `clip=1` (or no
    output at all while exercising the sensor) convicts the board."""
    src = script_source()
    assert "skywriter.sysinfo" in src, (
        "the script must read the driver's sysinfo module state")
    for decorator in ("@skywriter.move()", "@skywriter.touch()",
                      "@skywriter.tap()", "@skywriter.double_tap()",
                      "@skywriter.airwheel()", "@skywriter.flick()",
                      "@skywriter.circle()"):
        assert decorator in src, f"missing handler {decorator}"


def test_cross_check_script_decodes_the_health_bits():
    """The verdict is about the two health bits, so the script prints them
    DECODED (bit 4 EnvironmentalNoise, bit 5 Clipping) via the driver's
    own named constants — not just a bare hex byte the bench reader must
    translate."""
    src = script_source()
    assert "SW_SYS_NOISE" in src and "SW_SYS_CLIPPING" in src, (
        "the script must decode the noise and clipping bits through the "
        "driver's named constants")


def test_cross_check_script_warns_that_values_need_frames():
    """The honest gap the report itself states: `skywriter.sysinfo`
    updates only when the sensor sends frames, so the script must say so
    (a silent console while exercising the sensor is itself the 'dead on
    the Pi' verdict, not a broken script) — and it must warn against the
    one forbidden tool (`firmware/update.py` reflashes the sensor's own
    firmware and is the brick-risk path)."""
    src = script_source()
    assert "frames arrive" in src, (
        "the banner must say values update only when frames arrive")
    assert "firmware/update.py" in src, (
        "the banner must warn never to run firmware/update.py for this "
        "test")
