"""Netlist tests for pipboy-holotape, the motorized holotape deck daughterboard.
They also check its 18-pin FFC pinout against pipboy-carrier J7.

Runs under pytest, or alone with Python 3.9+.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from typing import Dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import netlist  # noqa: E402

BOARD = os.path.join(ROOT, "pipboy-holotape")
SCH = os.path.join(BOARD, "kicad", "pipboy-holotape.kicad_sch")
CARRIER_SCH = os.path.join(ROOT, "pipboy-carrier", "kicad", "pipboy-carrier.kicad_sch")


class Skip(Exception):
    pass


_CACHE: Dict[str, object] = {}


def _find_kicad_cli() -> str | None:
    env = os.environ.get("KICAD_CLI")
    if env and os.path.isfile(env):
        return env
    found = shutil.which("kicad-cli")
    if found:
        return found
    mac = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    return mac if os.path.isfile(mac) else None


def nl() -> netlist.Netlist:
    if "nl" in _CACHE:
        return _CACHE["nl"]  # type: ignore[return-value]
    path = os.environ.get("ROBCO_NETLIST")
    if path and os.path.isfile(path):
        obj = netlist.load(path)
        _CACHE["nl"] = obj
        return obj
    cli = _find_kicad_cli()
    if not cli or not os.path.isfile(SCH):
        raise Skip("no ROBCO_NETLIST and no kicad-cli available")
    tmp = tempfile.mkdtemp(prefix="pipboy-holotape-nl-")
    out = os.path.join(tmp, "netlist.net")
    subprocess.run([cli, "sch", "export", "netlist", "--output", out, SCH], check=True)
    obj = netlist.load(out)
    _CACHE["nl"] = obj
    return obj


def short(name: str) -> str:
    return name.rsplit("/", 1)[-1]


def net_of(ref: str, pin: str) -> str:
    return nl().pin_net()[(ref, pin)]


def test_ffc_pinout_and_pogo_interface_wiring():
    want_ffc = {
        "1": "SD_3V3", "2": "SD_3V3", "3": "GND", "4": "SD_CLK", "5": "GND",
        "6": "SD_CMD", "7": "SD_DAT0", "8": "SD_DAT1", "9": "GND",
        "10": "SD_DAT2", "11": "SD_DAT3", "12": "HOLO_CD", "13": "HOLO_WP", "14": "GND",
        "15": "VSYS", "16": "HOLO_MOT_IN1", "17": "HOLO_MOT_IN2", "18": "HOLO_LED",
    }
    for pin, expected in want_ffc.items():
        assert short(net_of("J1", pin)) == expected, f"J1 pin {pin} expected {expected}"

    want_pogo = {
        "1": "GND", "2": "SD_3V3", "3": "SD_DAT2", "4": "SD_DAT3",
        "5": "SD_CMD", "6": "GND", "7": "SD_CLK", "8": "GND",
        "9": "SD_DAT0", "10": "SD_DAT1", "11": "HOLO_CD_RET", "12": "HOLO_WP",
    }
    for pin, expected in want_pogo.items():
        assert short(net_of("J2", pin)) == expected, f"J2 pogo pin {pin} expected {expected}"

    # Series door-detect switch SW1 gates HOLO_CD <-> HOLO_CD_RET (last-mate / first-break)
    assert short(net_of("SW1", "1")) == "HOLO_CD"
    assert short(net_of("SW1", "2")) == "HOLO_CD_RET"


def test_esd_and_pullups_on_switched_sd_3v3_only():
    for ref in ("R1", "R2", "R3", "R4", "R5"):
        assert nl().components[ref].value == "47k"
        assert short(net_of(ref, "1")) == "SD_3V3"
    assert short(net_of("U1", "5")) == "SD_3V3" and short(net_of("U1", "2")) == "GND"
    assert short(net_of("U2", "5")) == "SD_3V3" and short(net_of("U2", "2")) == "GND"
    assert {short(net_of("U1", p)) for p in ("1", "3", "4", "6")} == {"SD_CLK", "SD_CMD", "SD_DAT0", "SD_DAT1"}
    assert {short(net_of("U2", p)) for p in ("1", "3")} == {"SD_DAT2", "SD_DAT3"}
    # Zero unswitched +3V3 rail anywhere on the holotape deck (VSYS feeds DRV8837 only)
    for net in nl().nets:
        assert short(net) not in ("+3V3", "+5V", "VBUS_5V", "VBAT", "VDD_BAT"), f"unexpected rail {net}"


def test_reel_motor_drv8837_and_optical_led():
    # DRV8837 powered from VSYS, ~SLEEP tied to switched SD_3V3 (<120 nA sleep when idle)
    assert nl().components["U3"].value == "DRV8837"
    assert short(net_of("U3", "1")) == "VSYS" and short(net_of("U3", "8")) == "VSYS"
    assert short(net_of("U3", "4")) == "GND" and short(net_of("U3", "9")) == "GND"
    assert short(net_of("U3", "7")) == "SD_3V3"
    assert short(net_of("R7", "1")) == "SD_3V3" and short(net_of("R7", "2")) == "GND"
    assert short(net_of("U3", "6")) == "HOLO_MOT_IN1"
    assert short(net_of("U3", "5")) == "HOLO_MOT_IN2"
    # Motor outputs + EMI snubber cap C5 across OUT1/OUT2 -> J3 JST-PH header
    assert short(net_of("U3", "2")) == short(net_of("J3", "1")) == short(net_of("C5", "1"))
    assert short(net_of("U3", "3")) == short(net_of("J3", "2")) == short(net_of("C5", "2"))
    # Optical read-head LED: HOLO_LED -> R6 330R -> D1 -> GND
    assert short(net_of("R6", "1")) == "HOLO_LED"
    assert short(net_of("R6", "2")) == short(net_of("D1", "2"))
    assert short(net_of("D1", "1")) == "GND"


def test_ffc_pinout_matches_pipboy_carrier_j7_one_to_one():
    cli = _find_kicad_cli()
    if not cli or not os.path.isfile(CARRIER_SCH):
        return
    tmp = tempfile.mkdtemp(prefix="pipboy-carrier-cross-")
    out = os.path.join(tmp, "carrier.net")
    subprocess.run([cli, "sch", "export", "netlist", "--output", out, CARRIER_SCH], check=True)
    carrier = netlist.load(out)
    carrier_pins = carrier.pin_net()
    for p in range(1, 19):
        pin = str(p)
        deck_net = short(net_of("J1", pin))
        carrier_net = short(carrier_pins[("J7", pin)])
        assert deck_net == carrier_net, f"FFC pin {pin} mismatch: deck={deck_net} vs carrier={carrier_net}"


def _run_alone() -> int:
    failed = 0
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Skip as exc:
            print(f"skip  {name}: {exc}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {name}: {exc}")
    print(f"test_pipboy_holotape: {len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


try:
    import pytest

    @pytest.fixture(autouse=True)
    def _skip_without_netlist():
        try:
            nl()
        except Skip as exc:
            pytest.skip(str(exc))
except ImportError:
    pass


if __name__ == "__main__":
    sys.exit(_run_alone())
