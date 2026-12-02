"""Netlist & physical mating-alignment checks for pipboy-cartridge.

Verifies the passive 44 x 35.5 mm T-shaped microSD-to-ENIG-gold-pad holotape cartridge:
  - 12-pin gold pad strip J1 matches pipboy-holotape J2 pogo header 1-to-1
  - MicroSD socket J2 (Hirose DM3AT) wires 4-bit SDIO + DET_A/DET_B card detect
  - Bottom-tongue write-protect lever detector switch SW1 toggles HOLO_WP to GND
  - Zero active ICs and zero unswitched power rails
  - Physical pad coordinates in pipboy-cartridge.kicad_pcb (bottom) match
    pipboy-holotape.kicad_pcb (top) Pin 1..12 without mirroring inversion
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import netlist  # noqa: E402

SCH = os.path.join(ROOT, "pipboy-cartridge", "kicad", "pipboy-cartridge.kicad_sch")
PCB = os.path.join(ROOT, "pipboy-cartridge", "kicad", "pipboy-cartridge.kicad_pcb")
DECK_SCH = os.path.join(ROOT, "pipboy-holotape", "kicad", "pipboy-holotape.kicad_sch")
DECK_PCB = os.path.join(ROOT, "pipboy-holotape", "kicad", "pipboy-holotape.kicad_pcb")
_CACHE: dict[str, netlist.Netlist] = {}


class Skip(Exception):
    pass


def _find_kicad_cli() -> str | None:
    for path in (
        os.environ.get("KICAD_CLI"),
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
        shutil.which("kicad-cli"),
    ):
        if path and os.path.isfile(path):
            return path
    return None


def nl() -> netlist.Netlist:
    if "nl" in _CACHE:
        return _CACHE["nl"]
    path = os.environ.get("ROBCO_NETLIST")
    if path and os.path.isfile(path):
        obj = netlist.load(path)
        _CACHE["nl"] = obj
        return obj
    cli = _find_kicad_cli()
    if not cli or not os.path.isfile(SCH):
        raise Skip("no ROBCO_NETLIST and no kicad-cli available")
    tmp = tempfile.mkdtemp(prefix="pipboy-cartridge-nl-")
    out = os.path.join(tmp, "netlist.net")
    subprocess.run([cli, "sch", "export", "netlist", "--output", out, SCH], check=True)
    obj = netlist.load(out)
    _CACHE["nl"] = obj
    return obj


def short(name: str) -> str:
    return name.rsplit("/", 1)[-1]


def net_of(ref: str, pin: str) -> str:
    return nl().pin_net()[(ref, pin)]


def test_microsd_and_gold_pad_wiring():
    want_pads = {
        "1": "GND", "2": "SD_3V3", "3": "SD_DAT2", "4": "SD_DAT3",
        "5": "SD_CMD", "6": "GND", "7": "SD_CLK", "8": "GND",
        "9": "SD_DAT0", "10": "SD_DAT1", "11": "HOLO_CD_RET", "12": "HOLO_WP",
    }
    for pin, expected in want_pads.items():
        assert short(net_of("J1", pin)) == expected, f"J1 gold pad {pin} expected {expected}"

    # Hirose DM3AT microSD pins + card-detect switch
    assert short(net_of("J2", "1")) == "SD_DAT2"
    assert short(net_of("J2", "2")) == "SD_DAT3"
    assert short(net_of("J2", "3")) == "SD_CMD"
    assert short(net_of("J2", "4")) == "SD_3V3"
    assert short(net_of("J2", "5")) == "SD_CLK"
    assert short(net_of("J2", "6")) == "GND"
    assert short(net_of("J2", "7")) == "SD_DAT0"
    assert short(net_of("J2", "8")) == "SD_DAT1"
    assert short(net_of("J2", "9")) == "GND"
    assert short(net_of("J2", "10")) == "HOLO_CD_RET"
    assert short(net_of("J2", "SH")) == "GND"

    # Local decoupling + write-protect lever detector switch
    assert short(net_of("C1", "1")) == "SD_3V3" and short(net_of("C1", "2")) == "GND"
    assert nl().components["SW1"].value == "SPVT110101"
    assert short(net_of("SW1", "2")) == "HOLO_WP" and short(net_of("SW1", "1")) == "GND"

    # Passive cartridge: no active ICs and no unswitched rails
    assert not any(ref.startswith("U") for ref in nl().components)
    for net in nl().nets:
        assert short(net) not in ("+3V3", "+5V", "VSYS", "VBAT", "VBUS_5V", "VDD_BAT")


def test_gold_pads_match_pipboy_holotape_pogo_one_to_one():
    cli = _find_kicad_cli()
    if not cli or not os.path.isfile(DECK_SCH):
        return
    tmp = tempfile.mkdtemp(prefix="pipboy-holotape-cross-")
    out = os.path.join(tmp, "deck.net")
    subprocess.run([cli, "sch", "export", "netlist", "--output", out, DECK_SCH], check=True)
    deck = netlist.load(out)
    deck_pins = deck.pin_net()
    for p in range(1, 13):
        pin = str(p)
        cart_net = short(net_of("J1", pin))
        deck_net = short(deck_pins[("J2", pin)])
        assert cart_net == deck_net, f"Pogo pin {pin} mismatch: cartridge={cart_net} vs deck={deck_net}"


def test_physical_mating_pin_order_not_mirrored():
    """Verify cartridge J1 (bottom) and deck J2 (top) both run Pin 1 -> Pin 12 left-to-right in top view."""
    if not (os.path.isfile(PCB) and os.path.isfile(DECK_PCB)):
        return
    try:
        import pcbnew  # type: ignore
    except ImportError:
        return

    def pin_x_offsets(pcb_path: str, ref: str) -> list[float]:
        b = pcbnew.LoadBoard(pcb_path)
        fp = b.FindFootprintByReference(ref)
        cx = pcbnew.ToMM(fp.GetPosition().x)
        by_num = {pad.GetNumber(): round(pcbnew.ToMM(pad.GetPosition().x) - cx, 2)
                  for pad in fp.Pads() if pad.GetNumber().isdigit()}
        return [by_num[str(i)] for i in range(1, 13)]

    deck_xs = pin_x_offsets(DECK_PCB, "J2")
    cart_xs = pin_x_offsets(PCB, "J1")
    assert deck_xs == cart_xs, f"Physical pin X offsets differ (mirroring bug!): deck={deck_xs} vs cart={cart_xs}"
    assert deck_xs[0] == -11.0 and deck_xs[-1] == 11.0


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
    print(f"test_pipboy_cartridge: {len(tests) - failed} passed, {failed} failed")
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
