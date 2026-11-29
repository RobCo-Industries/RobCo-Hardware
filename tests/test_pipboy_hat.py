"""Netlist checks of the Pip-Boy HAT that ERC cannot make.

The tests read the netlist that `kicad-cli sch export netlist` writes from the
committed schematic, and compare it with pipboy-hat/spec/SPEC.md: the BOM,
every signal net that reaches the Pi, the 5 V input path, the rails, the
backlight switch, the clock's battery jumper, the unfitted pull-ups, the
display socket's pin order, the serial header, the holotape slot and the
controls with their port expander.

Parts that stay off the board, the display module DS1 and the speaker LS1,
are not in the netlist. The tests read them from the schematic files.

The netlist comes from ROBCO_NETLIST when set (tools/build.sh check sets it),
else from kicad-cli when one is found. Without either the tests are skipped.

Runs under pytest, or alone with any Python 3.9 (KiCad's has no pytest):
    python3 tests/test_pipboy_hat.py
"""

from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Set, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import netlist  # noqa: E402
import sexp  # noqa: E402

BOARD = os.path.join(ROOT, "pipboy-hat")
SPEC = os.path.join(BOARD, "spec", "SPEC.md")
SCH = os.path.join(BOARD, "kicad", "pipboy-hat.kicad_sch")

# Values are compared for these designator prefixes. Connectors, switches,
# jumpers, test points and holes carry a function name as value.
VALUE_PREFIXES = ("R", "RV", "C", "U", "Q", "D", "DS", "F", "Y", "BT", "M", "LS")
OFF_BOARD = {"DS1", "LS1"}

# (Pi-side net, J1 pin, series resistor, capacitor, its value, fitted, header and its pin), spec section 3.
INPUTS = [
    ("LIST_A", "16", "R40", "C40", "10n", True, ("J5", "1")),
    ("LIST_B", "18", "R41", "C41", "10n", True, ("J5", "3")),
    ("SUB_A", "11", "R42", "C42", "10n", True, ("J8", "1")),
    ("SUB_B", "13", "R43", "C43", "10n", True, ("J8", "3")),
    ("TUNE_A", "29", "R44", "C44", "10n", True, ("J9", "1")),
    ("TUNE_B", "31", "R45", "C45", "10n", True, ("J9", "3")),
    ("VOL_A", "15", "R46", "C46", "10n", True, ("J10", "1")),
    ("VOL_B", "37", "R47", "C47", "10n", True, ("J10", "3")),
    ("LIST_PUSH", "36", "R48", "C48", "100n", False, ("J5", "4")),
]

# Expander bit: (U6 pin, net, header pin or test point, RN1 pin).
EXPANDER = [
    (4, "MODE_0", ("J11", "2"), "2"),
    (5, "MODE_1", ("J11", "3"), "3"),
    (6, "MODE_2", ("J11", "4"), "4"),
    (7, "MODE_3", ("J11", "5"), "5"),
    (9, "MODE_4", ("J11", "6"), "6"),
    (10, "BTN_LIGHT", ("J12", "1"), "7"),
    (11, "BTN_POWER", ("J12", "3"), "8"),
    (12, "XP7", ("TP12", "1"), "9"),
]
U6_PINS = {"1": "A0", "2": "A1", "3": "A2", "4": "P0", "5": "P1", "6": "P2", "7": "P3", "8": "GND",
           "9": "P4", "10": "P5", "11": "P6", "12": "P7", "13": "~{INT}", "14": "SCL", "15": "SDA", "16": "VDD"}

# Every other net that reaches a Pi signal pin, with its exact pin set.
PI_NETS = {
    "TFT_CS": {("J1", "24"), ("J2", "3")},
    "TFT_RESET": {("J1", "7"), ("J2", "4")},
    "TFT_DC": {("J1", "22"), ("J2", "5")},
    "SPI_MOSI": {("J1", "19"), ("J2", "6"), ("U4", "5")},
    "SPI_MISO": {("J1", "21"), ("R57", "2"), ("R53", "2"), ("JP3", "1")},
    "SPI_SCLK": {("J1", "23"), ("R24", "1"), ("U4", "2")},
    "HOLO_CS": {("J1", "26"), ("U4", "9"), ("U4", "12")},
    "HOLO_BUS": {("J1", "38"), ("U4", "1"), ("U4", "4"), ("U4", "10"), ("U4", "13"), ("R63", "1")},
    "HOLO_PWR": {("J1", "40"), ("R65", "1"), ("R64", "1")},
    "HOLO_CD": {("J1", "32"), ("J7", "CP"), ("R58", "2"), ("R71", "1")},
    "HOLO_WP": {("J1", "33"), ("J7", "WP"), ("R59", "2")},
    "TFT_BL": {("J1", "35"), ("R20", "2"), ("R21", "1")},
    "AUDIO_PWM": {("J1", "12"), ("R30", "1")},
    "UART_TX": {("J1", "8"), ("J4", "5")},
    "UART_RX": {("J1", "10"), ("J4", "4")},
    "I2C_SDA": {("J1", "3"), ("U1", "5"), ("R10", "2"), ("TP4", "1"), ("U6", "15")},
    "I2C_SCL": {("J1", "5"), ("U1", "6"), ("R11", "2"), ("TP5", "1"), ("U6", "14")},
    "ID_SD": {("J1", "27"), ("U2", "5"), ("R12", "2")},
    "ID_SC": {("J1", "28"), ("U2", "6"), ("R13", "2")},
}
PI_OPEN = ()


class Skip(Exception):
    pass


_NL = None
_LIBPARTS = None


def _kicad_cli() -> str:
    for path in (os.environ.get("KICAD_CLI", ""), "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
                 shutil.which("kicad-cli") or ""):
        if path and os.path.exists(path):
            return path
    return ""


def _netlist_text() -> str:
    path = os.environ.get("ROBCO_NETLIST", "")
    if path:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    cli = _kicad_cli()
    if not cli:
        raise Skip("no netlist: set ROBCO_NETLIST or install kicad-cli")
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "pb.net")
        subprocess.run([cli, "sch", "export", "netlist", "-o", out, SCH], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(out, encoding="utf-8") as fh:
            return fh.read()


def nl() -> netlist.Netlist:
    global _NL, _LIBPARTS
    if _NL is None:
        text = _netlist_text()
        _NL = netlist.parse(text)
        _LIBPARTS = {}
        for lp in sexp.children(sexp.child(sexp.parse(text), "libparts") or [], "libpart"):
            key = f"{sexp.value(lp, 'lib')}:{sexp.value(lp, 'part')}"
            pins = sexp.child(lp, "pins") or []
            _LIBPARTS[key] = {sexp.value(p, "num"): sexp.value(p, "name") for p in sexp.children(pins, "pin")}
    return _NL


def pin_names(ref: str) -> Dict[str, str]:
    """{pin number: pin name} of a part, from the netlist's library parts."""
    nl()
    return _LIBPARTS[parts()[ref].part]


def pin_of(ref: str, name: str) -> str:
    hits = [num for num, n in pin_names(ref).items() if n == name]
    assert len(hits) == 1, f"{ref}: pin named {name}: {hits}"
    return hits[0]


def net_of(ref: str, pin: str) -> str:
    return nl().pin_net()[(ref, pin)]


def short(name: str) -> str:
    return name.split("/")[-1]


def nodes(net: str) -> Set[Tuple[str, str]]:
    """The pins on a net, by its short name: `I2C_SDA`, `+3V3`, or a local `BL_PB`."""
    hits = [n for n in nl().nets if n == net or n.split("/")[-1] == net]
    assert len(hits) == 1, f"net {net}: found {hits}"
    return set(nl().nets[hits[0]])


def is_open(ref: str, pin: str) -> bool:
    net = net_of(ref, pin)
    return net.startswith("unconnected-") and nodes(net) == {(ref, pin)}


# ---------------------------------------------------------------------------
# Parts: the netlist, plus the parts that stay off the board


class _Part:
    def __init__(self, ref: str, value: str, dnp: bool, footprint: str):
        self.ref, self.value, self.dnp, self.footprint = ref, value, dnp, footprint


def off_board() -> Dict[str, _Part]:
    """Parts in the BOM but not on the board, read from the schematic files."""
    out = {}
    for path in glob.glob(os.path.join(BOARD, "kicad", "*.kicad_sch")):
        with open(path, encoding="utf-8") as fh:
            tree = sexp.parse(fh.read())
        for sym in sexp.children(tree, "symbol"):
            if str(sexp.value(sym, "on_board")) != "no" or str(sexp.value(sym, "in_bom")) != "yes":
                continue
            props = {p[1]: p[2] for p in sexp.children(sym, "property")}
            out[props["Reference"]] = _Part(props["Reference"], props["Value"],
                                            str(sexp.value(sym, "dnp")) == "yes", props["Footprint"])
    return out


def parts() -> Dict[str, object]:
    out: Dict[str, object] = {r: c for r, c in nl().components.items() if not r.startswith("#")}
    out.update(off_board())
    return out


# ---------------------------------------------------------------------------
# The BOM table of SPEC.md section 7


def expand(cell: str) -> List[str]:
    """'R40 to R48, C1' to ['R40', ..., 'R48', 'C1']."""
    out: List[str] = []
    for part in cell.split(","):
        part = part.strip()
        m = re.fullmatch(r"([A-Z]+)(\d+) to ([A-Z]+)(\d+)", part)
        if m:
            out += [f"{m.group(1)}{k}" for k in range(int(m.group(2)), int(m.group(4)) + 1)]
        elif part:
            out.append(part)
    return out


def spec_bom() -> List[dict]:
    text = open(SPEC, encoding="utf-8").read()
    section = text.split("## 7. Bill of materials", 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[0] in ("Designator", "") or set(cells[0]) <= set("-"):
            continue
        refs = expand(cells[0])
        notes = cells[4].lower()
        unfitted = set(refs) if notes.startswith("not fitted") else \
            {r for r in refs if f"{r.lower()} not fitted" in notes}
        rows.append({"refs": refs, "qty": int(cells[1]), "value": cells[2], "unfitted": unfitted})
    return rows


def _norm(text: str) -> str:
    text = text.lower().replace("kohm", "k").replace("ohm", "").replace("uf", "u").replace("nf", "n")
    return re.sub(r"\s+", "", text)


def _r_value(token: str) -> str:
    """'4k7' to '4.7k', '3k9' to '3.9k'; other tokens unchanged."""
    m = re.fullmatch(r"(\d+)k(\d+)", token)
    return f"{m.group(1)}.{m.group(2)}k" if m else token


def value_matches(sch_value: str, spec_value: str) -> bool:
    """Each part of the schematic value, split on '/' and ',', is in the spec value."""
    spec = _norm(spec_value)
    for t in re.split(r"[/,]", sch_value):
        if _norm(" ".join(_r_value(p) for p in t.strip().lower().split())) not in spec:
            return False
    return True


def test_bom_designators_match_the_spec():
    rows = spec_bom()
    listed = [r for row in rows for r in row["refs"]]
    assert len(listed) == len(set(listed)), "a designator is listed twice in the spec BOM"
    for row in rows:
        assert row["qty"] == len(row["refs"]), f"spec BOM row {row['refs']}: quantity {row['qty']}"
    have = set(parts())
    assert sorted(have - set(listed)) == [], "on the schematic, not in the spec BOM"
    assert sorted(set(listed) - have) == [], "in the spec BOM, not on the schematic"


def test_bom_fitted_parts_and_values_match_the_spec():
    comps = parts()
    for row in spec_bom():
        for ref in row["refs"]:
            c = comps[ref]
            assert c.dnp == (ref in row["unfitted"]), f"{ref}: dnp={c.dnp}, spec says fitted={ref not in row['unfitted']}"
            prefix = re.match(r"[A-Z]+", ref).group(0)
            if prefix in VALUE_PREFIXES:
                assert value_matches(c.value, row["value"]), f"{ref}: value '{c.value}' not in '{row['value']}'"


def test_every_board_part_has_a_footprint_and_only_ds1_and_ls1_stay_off():
    off = off_board()
    assert set(off) == OFF_BOARD
    assert all(not p.footprint and not p.dnp for p in off.values()), "DS1 and LS1: bought, no footprint"
    assert "DS1" not in nl().components and "LS1" not in nl().components
    missing = sorted(r for r, c in nl().components.items() if not r.startswith("#") and not c.footprint)
    assert missing == [], f"parts on the board without a footprint: {missing}"


# ---------------------------------------------------------------------------
# Signal nets that reach the Pi


def test_each_control_line_reaches_its_pin_resistor_capacitor_and_header():
    comps = parts()
    for net, pin, rs, cs, cval, fitted, hdr in INPUTS:
        assert nodes(net) == {("J1", pin), (rs, "1"), (cs, "1")}, net
        assert nodes(f"{net}_SW") == {(rs, "2"), hdr}, f"{net}_SW"
        assert net_of(cs, "2") == "GND", f"{cs} to GND"
        assert comps[rs].value == "1k" and not comps[rs].dnp, rs
        assert comps[cs].value == cval, f"{cs}: {comps[cs].value}"
        assert comps[cs].dnp == (not fitted), f"{cs}: dnp={comps[cs].dnp}"


def test_control_headers_carry_ground():
    for ref, pin in (("J5", "2"), ("J5", "5"), ("J8", "2"), ("J9", "2"), ("J10", "2"), ("J11", "1"),
                     ("J12", "2"), ("J12", "4")):
        assert net_of(ref, pin) == "GND", f"{ref} pin {pin} on {net_of(ref, pin)}"


def test_expander_part_and_pins_by_number():
    u6 = parts()["U6"]
    assert (u6.value, u6.footprint) == ("TCA9554DWR", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm")
    assert u6.part == "Interface_Expansion:TCA9554DW", u6.part
    assert pin_names("U6") == U6_PINS, pin_names("U6")
    for pin, net in (("8", "GND"), ("16", "+3V3"), ("14", "I2C_SCL"), ("15", "I2C_SDA"), ("13", "XINT")):
        assert short(net_of("U6", pin)) == net, f"U6 pin {pin} on {net_of('U6', pin)}, want {net}"
    for pin, net, _, _ in EXPANDER:
        assert short(net_of("U6", str(pin))) == net, f"U6 pin {pin} on {net_of('U6', str(pin))}, want {net}"
    c49 = parts()["C49"]
    assert c49.value == "100n" and not c49.dnp
    assert net_of("C49", "1") == "+3V3" and net_of("C49", "2") == "GND"


def test_expander_address_is_0x20():
    for pin in ("1", "2", "3"):
        assert net_of("U6", pin) == "GND", f"U6 pin {pin} on {net_of('U6', pin)}"


def test_expander_lines_carry_only_their_parts():
    for pin, net, other, rn in EXPANDER:
        assert nodes(net) == {("U6", str(pin)), ("RN1", rn), other}, net


def test_expander_pull_ups_are_fitted():
    rn1 = parts()["RN1"]
    assert not rn1.dnp and rn1.value == "10k x 8, bussed"
    assert rn1.footprint == "Resistor_THT:R_Array_SIP9" and rn1.part == "Device:R_Network08"
    assert net_of("RN1", "1") == "+3V3"


def test_expander_interrupt_reaches_no_pi_pin():
    assert nodes("XINT") == {("U6", "13"), ("TP11", "1"), ("R49", "2")}
    r49 = parts()["R49"]
    assert r49.value == "10k" and r49.dnp
    assert net_of("R49", "1") == "+3V3"


def test_no_expander_line_reaches_a_pi_pin():
    for net in [row[1] for row in EXPANDER] + ["XINT"]:
        assert not any(ref == "J1" for ref, _ in nodes(net)), net


def test_display_backlight_audio_serial_and_i2c_nets():
    for net, want in PI_NETS.items():
        assert nodes(net) == want, net
    assert nodes("SPI_SCK_J") == {("R24", "2"), ("J2", "7")}
    for pin in PI_OPEN:
        assert is_open("J1", pin), f"J1 pin {pin} must stay open"


def test_every_pi_signal_net_is_checked():
    """No net reaches a J1 signal pin without an exact pin set above."""
    checked = set(PI_NETS) | {row[0] for row in INPUTS}
    j1 = {net for (ref, _), net in nl().pin_net().items() if ref == "J1"}
    signals = {short(n) for n in j1 if n not in ("+5V", "+3V3", "GND") and not n.startswith("unconnected-")}
    assert signals == checked, sorted(signals ^ checked)


def test_f1_uses_the_larger_fuse_outline():
    assert parts()["F1"].footprint == "RobCo:Fuse_PTC_Radial_W10.0mm_T3.5mm_P5.10mm"


def test_m1_pins_map_to_seven_distinct_pads():
    m1 = parts()["M1"]
    assert m1.footprint == "RobCo:PAM8302A_Module_In1x05_P2.54mm_Out1x02_P3.50mm"
    pins = {p for (r, p) in nl().pin_net() if r == "M1"}
    path = os.path.join(ROOT, "lib", "RobCo.pretty", m1.footprint.split(":", 1)[1] + ".kicad_mod")
    with open(path, encoding="utf-8") as fh:
        pads = [c[1] for c in sexp.children(sexp.parse(fh.read()), "pad")]
    assert len(pins) == 7 and len(set(pads)) == len(pads) == 7 and pins == set(pads)


def test_no_part_ties_plus_5v_to_a_pi_signal():
    j1 = {pin: net for (ref, pin), net in nl().pin_net().items() if ref == "J1"}
    assert sorted(p for p, n in j1.items() if n == "+5V") == ["2", "4"]
    signals = {n for n in j1.values() if n not in ("+5V", "+3V3", "GND") and not n.startswith("unconnected-")}
    assert "+5V" not in signals
    by_ref: Dict[str, Set[str]] = {}
    for n, pins in nl().nets.items():
        for ref, _ in pins:
            by_ref.setdefault(ref, set()).add(n)
    bridges = sorted(r for r, ns in by_ref.items() if r != "J1" and "+5V" in ns and ns & signals)
    assert bridges == [], f"parts between +5V and a Pi signal: {bridges}"


# ---------------------------------------------------------------------------
# Power


def test_power_path_in_order():
    assert parts()["Q3"].part == "RobCo:Q_PMOS_GSD_SOT23"
    d, s, g = pin_of("Q3", "D"), pin_of("Q3", "S"), pin_of("Q3", "G")
    assert (d, s, g) == ("3", "2", "1"), "SOT-23 pads: 1 gate, 2 source, 3 drain"
    assert nodes("V_EXT") == {("J3", "1"), ("F1", "1")}
    assert net_of("J3", "2") == "GND"
    assert nodes("V_F") == {("F1", "2"), ("Q3", d)}, "the drain faces the fuse"
    assert net_of("Q3", s) == "+5V", "the source is +5V"
    assert nodes("RP_G") == {("Q3", g), ("R1", "1"), ("D2", pin_of("D2", "A"))}
    assert net_of("R1", "2") == "GND"
    assert net_of("D2", pin_of("D2", "K")) == "+5V", "zener cathode on the source"
    assert net_of("D1", pin_of("D1", "K")) == "+5V" and net_of("D1", pin_of("D1", "A")) == "GND"


def test_rails_carry_only_the_stated_parts():
    assert nodes("+5V") == {("J1", "2"), ("J1", "4"), ("Q3", "2"), ("D2", "1"), ("D1", "1"), ("M1", "1"),
                            ("C32", "1"), ("C33", "1"), ("TP2", "1"), ("U3", "2"), ("C50", "1")}
    assert ("U4", "14") not in nodes("+3V3"), "U4 runs from SD_3V3; U5 from +3V3 on purpose"
    assert nodes("+3V3") == {("J1", "1"), ("J1", "17"), ("J2", "1"), ("C1", "1"), ("C2", "1"),
                             ("Q1", pin_of("Q1", "E")), ("R20", "1"), ("R23", "1"), ("U1", "8"), ("C10", "1"),
                             ("U2", "8"), ("C11", "1"), ("R10", "1"), ("R11", "1"), ("R12", "1"), ("R13", "1"),
                             ("R14", "1"), ("R15", "1"), ("TP1", "1"),
                             ("R53", "1"), ("R58", "1"), ("R59", "1"), ("R70", "1"), ("U5", "5"),
                             ("C56", "1"), ("U6", "16"), ("C49", "1"), ("RN1", "1"), ("R49", "1")}


# ---------------------------------------------------------------------------
# Backlight, clock, pull-ups, display socket, serial


def test_backlight_switch_as_the_spec_sums_assume():
    comps = parts()
    assert (comps["Q1"].value, comps["Q2"].value) == ("BC327-25", "2N3904")
    b1, e1, c1 = pin_of("Q1", "B"), pin_of("Q1", "E"), pin_of("Q1", "C")
    b2, e2, c2 = pin_of("Q2", "B"), pin_of("Q2", "E"), pin_of("Q2", "C")
    assert net_of("Q1", e1) == "+3V3"
    assert nodes("TFT_LED") == {("Q1", c1), ("J2", "8"), ("TP7", "1")}
    assert nodes("BL_PB") == {("Q1", b1), ("R22", "1"), ("R23", "2")}
    assert net_of("R23", "1") == "+3V3", "R23 from base to emitter"
    assert nodes(short(net_of("Q2", c2))) == {("Q2", c2), ("R22", "2")}
    assert net_of("Q2", e2) == "GND"
    assert nodes("BL_NB") == {("Q2", b2), ("R21", "2")}
    assert net_of("R20", "1") == "+3V3" and short(net_of("R20", "2")) == "TFT_BL"
    assert not comps["R20"].dnp, "the default-on pull-up is fitted"
    values = {r: comps[r].value for r in ("R20", "R21", "R22", "R23")}
    assert values == {"R20": "4k7", "R21": "4k7", "R22": "470", "R23": "10k"}, values


def test_clock_battery_jumper():
    assert nodes("VBAT") == {("U1", "3"), ("BT1", "1"), ("JP1", "2")}
    assert net_of("JP1", "1") == "GND" and net_of("BT1", "2") == "GND"
    assert parts()["JP1"].part == "Jumper:SolderJumper_2_Open", "JP1 is open by default"
    assert nodes("SQW") == {("U1", "7"), ("R15", "2"), ("TP8", "1")}


def test_unfitted_pull_ups():
    comps = parts()
    want = {"R10": ("4k7", "I2C_SDA"), "R11": ("4k7", "I2C_SCL"), "R12": ("3k9", "ID_SD"),
            "R13": ("3k9", "ID_SC"), "R14": ("1k", "EE_WP"), "R15": ("10k", "SQW")}
    for ref, (value, net) in want.items():
        assert comps[ref].dnp, f"{ref} is not fitted"
        assert comps[ref].value == value, f"{ref}: {comps[ref].value}"
        assert net_of(ref, "1") == "+3V3" and short(net_of(ref, "2")) == net, ref
    assert nodes("EE_WP") == {("U2", "7"), ("R14", "2"), ("JP2", "2")}
    assert net_of("JP2", "1") == "GND"


def spec_socket() -> List[Tuple[str, str, str]]:
    """[(J2 pin, module pin, net)] from the module header table of spec section 4.1."""
    text = open(SPEC, encoding="utf-8").read()
    section = text.split("### 4.1 Display", 1)[1].split("\n### ", 1)[0]
    rows = re.findall(r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \|", section, re.M)
    assert [int(r[0]) for r in rows] == list(range(1, 15)), rows
    return [(p, m.replace(" ", ""), n.strip("`")) for p, m, n in rows]


def test_display_socket_follows_the_spec_pin_order():
    names = pin_names("J2")
    for pin, module_pin, net in spec_socket():
        assert names[pin] == module_pin, f"J2 pin {pin} is {names[pin]}, spec says {module_pin}"
        if net == "not connected":
            assert is_open("J2", pin), f"J2 pin {pin} must stay open"
        else:
            assert short(net_of("J2", pin)) == net, f"J2 pin {pin} on {net_of('J2', pin)}, spec says {net}"


def test_serial_header_keeps_vcc_open():
    assert net_of("J4", "1") == "GND"
    for pin in ("2", "3", "6"):
        assert is_open("J4", pin), f"J4 pin {pin} must stay open"
    assert short(net_of("J4", "4")) == "UART_RX" and short(net_of("J4", "5")) == "UART_TX"


# ---------------------------------------------------------------------------
# Holotape slot, spec section 4.12


# J7 pin: (pin name, card-side net, series resistor, buffer net, buffer pin).
J7_SPI = {
    "1": ("DAT3/CS", "SD_CS", "R56", "BUF_CS", ("U4", "8")),
    "2": ("CMD/DI", "SD_DI", "R55", "BUF_DI", ("U4", "6")),
    "5": ("CLK", "SD_CLK", "R54", "BUF_CLK", ("U4", "3")),
}
SOIC14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"


def test_holotape_socket_footprint_and_card_pins():
    assert parts()["J7"].footprint == "Connector_Card:SD_Hirose_DM1AA_SF_PEJ82"
    names = pin_names("J7")
    for pin, (name, net, ref, buf, (u, upin)) in J7_SPI.items():
        assert names[pin] == name, f"J7 pin {pin} is {names[pin]}, want {name}"
        assert ("J7", pin) in nodes(net) and (ref, "2") in nodes(net), net
        assert nodes(buf) == {(u, upin), (ref, "1")}, buf
        assert parts()[ref].value == "33" and not parts()[ref].dnp, ref
    assert names["7"] == "DAT0/DO"
    assert net_of("J7", "3") == "GND" and net_of("J7", "6") == "GND"
    assert net_of("J7", "SW") == "GND" and net_of("J7", "SH") == "GND"


def test_holotape_buffer_pins_by_number():
    u4, u5 = parts()["U4"], parts()["U5"]
    assert (u4.value, u4.footprint) == ("74LVC126A", SOIC14)
    assert (u5.value, u5.footprint) == ("74LVC1G125", "Package_TO_SOT_SMD:SOT-23-5")
    want4 = {"1": "HOLO_BUS", "2": "SPI_SCLK", "3": "BUF_CLK", "4": "HOLO_BUS", "5": "SPI_MOSI",
             "6": "BUF_DI", "7": "GND", "8": "BUF_CS", "9": "HOLO_CS", "10": "HOLO_BUS",
             "11": "BUF_OE", "12": "HOLO_CS", "13": "HOLO_BUS", "14": "SD_3V3"}
    for pin, net in want4.items():
        assert short(net_of("U4", pin)) == net, f"U4 pin {pin} on {net_of('U4', pin)}, want {net}"
    want5 = {"1": "BUF_OE", "2": "SD_DO", "3": "GND", "4": "BUF_DO", "5": "+3V3"}
    for pin, net in want5.items():
        assert short(net_of("U5", pin)) == net, f"U5 pin {pin} on {net_of('U5', pin)}, want {net}"
    assert nodes("BUF_DO") == {("U5", "4"), ("R57", "1")}
    assert short(net_of("R57", "2")) == "SPI_MISO" and parts()["R57"].value == "33"


def test_no_card_pin_reaches_a_pi_pin_except_through_the_buffer():
    j1 = {short(n) for (r, _), n in nl().pin_net().items() if r == "J1"}
    for (ref, pin), net in nl().pin_net().items():
        if ref == "J7":
            assert short(net) not in j1 - {"GND", "+3V3"} or pin in ("CP", "WP"), f"J7 pin {pin} on {net}"
    # Card-side nets carry only card-side parts.
    allowed = {"J7", "U4", "U5", "R50", "R51", "R52", "R54", "R55", "R56", "R60", "R61", "R62", "D3"}
    for net in ("SD_CS", "SD_DI", "SD_CLK", "SD_DO", "SD_DAT1", "SD_DAT2"):
        assert {r for r, _ in nodes(net)} <= allowed, net


def test_tft_cs_stays_on_gpio8_and_off_the_card():
    assert nodes("TFT_CS") == {("J1", "24"), ("J2", "3")}
    assert short(net_of("J1", "26")) == "HOLO_CS"
    for ref, pin in nodes("TFT_CS"):
        assert ref not in ("U4", "U5", "J7")


def test_holotape_pull_ups():
    comps = parts()
    want = {"R50": ("10k", "SD_3V3", "SD_CS"), "R60": ("47k", "SD_3V3", "SD_DI"),
            "R61": ("47k", "SD_3V3", "SD_CLK"), "R62": ("47k", "SD_3V3", "SD_DO"),
            "R51": ("47k", "SD_3V3", "SD_DAT1"), "R52": ("47k", "SD_3V3", "SD_DAT2"),
            "R53": ("4k7", "+3V3", "SPI_MISO"),
            "R58": ("10k", "+3V3", "HOLO_CD"), "R59": ("10k", "+3V3", "HOLO_WP"),
            "R70": ("10k", "+3V3", "BUF_OE")}
    for ref, (value, rail, net) in want.items():
        assert comps[ref].value == value and not comps[ref].dnp, f"{ref}: {comps[ref].value}"
        assert short(net_of(ref, "1")) == rail and short(net_of(ref, "2")) == net, ref
    assert nodes("SD_DAT1") == {("J7", "8"), ("R51", "2")}
    assert nodes("SD_DAT2") == {("J7", "9"), ("R52", "2")}


def test_holotape_enables_default_off():
    comps = parts()
    for ref, net in (("R63", "HOLO_BUS"), ("R64", "HOLO_PWR")):
        assert comps[ref].value == "100k" and not comps[ref].dnp, ref
        assert short(net_of(ref, "1")) == net and net_of(ref, "2") == "GND", f"{ref} pulls {net} down"
    # No pull-up of any kind on the two enables.
    for net in ("HOLO_BUS", "HOLO_PWR"):
        assert {r for r, _ in nodes(net)} <= {"J1", "U4", "R63", "R64", "R65"}, net


def test_miso_reaches_the_buffer_and_not_the_display_socket():
    miso = nodes("SPI_MISO")
    assert not any(ref == "J2" for ref, _ in miso), "J2 must not sit on SPI_MISO"
    assert nodes("TFT_SDO") == {("J2", "9"), ("JP3", "2")}
    assert parts()["JP3"].part == "Jumper:SolderJumper_2_Open", "JP3 is open by default"


def test_holotape_select_detect_and_protect_pins():
    j1 = {pin: short(net) for (ref, pin), net in nl().pin_net().items() if ref == "J1"}
    assert (j1["26"], j1["32"], j1["33"]) == ("HOLO_CS", "HOLO_CD", "HOLO_WP"), "CE1, GPIO 12, GPIO 13"
    assert (j1["38"], j1["40"]) == ("HOLO_BUS", "HOLO_PWR"), "GPIO 20, GPIO 21"
    assert net_of("J7", "CP") == net_of("J1", "32") and net_of("J7", "WP") == net_of("J1", "33")
    assert pin_names("J7")["CP"] == "CD" and pin_names("J7")["WP"] == "WP"


def test_holotape_supply_path_in_order():
    comps = parts()
    assert comps["U3"].value == "MCP1700-3302E/TO"
    assert comps["U3"].footprint == "Package_TO_SOT_THT:TO-92_Inline"
    assert (pin_of("U3", "GND"), pin_of("U3", "VI"), pin_of("U3", "VO")) == ("1", "2", "3")
    assert net_of("U3", "2") == "+5V" and net_of("U3", "1") == "GND"
    assert nodes("SD_LDO") == {("U3", "3"), ("C51", "1"), ("C52", "1"), ("TP10", "1"), ("Q4", "2"),
                               ("R66", "1")}
    assert comps["Q4"].part == "RobCo:Q_PMOS_GSD_SOT23" and comps["Q4"].footprint == "Package_TO_SOT_SMD:SOT-23"
    assert (pin_of("Q4", "G"), pin_of("Q4", "S"), pin_of("Q4", "D")) == ("1", "2", "3")
    assert nodes("SD_3V3") == {("Q4", "3"), ("J7", "4"), ("C53", "1"), ("C57", "1"), ("C54", "1"),
                               ("C55", "1"), ("R68", "1"), ("TP9", "1"), ("U4", "14"), ("D3", "5"), ("R50", "1"), ("R51", "1"), ("R52", "1"),
                               ("R60", "1"), ("R61", "1"), ("R62", "1")}
    assert nodes("HOLO_G") == {("Q4", "1"), ("R66", "2"), ("C54", "2"), ("R67", "1")}
    q5 = comps["Q5"]
    assert (q5.value, q5.footprint) == ("2N3904", "Package_TO_SOT_THT:TO-92_Inline")
    assert nodes("HOLO_SW") == {("R67", "2"), ("Q5", pin_of("Q5", "C"))}
    assert nodes("HOLO_B") == {("R65", "2"), ("R69", "1"), ("Q5", "2"), ("Q6", "3")}
    assert net_of("Q5", "1") == "GND" and net_of("R68", "2") == "GND" and net_of("R69", "2") == "GND"
    values = {r: comps[r].value for r in ("R64", "R65", "R66", "R67", "R68", "R69", "R70", "R71")}
    assert values == {"R64": "100k", "R65": "22k", "R66": "100k", "R67": "22k", "R68": "1k",
                      "R69": "10k", "R70": "10k", "R71": "100k"}, values


def test_holotape_capacitors_values_ratings_polarity():
    comps = parts()
    want = {"C50": ("10u 16V", "Device:C", "+5V"), "C51": ("10u 10V", "Device:C", "SD_LDO"),
            "C52": ("100u 10V", "Device:C_Polarized", "SD_LDO"), "C53": ("100n", "Device:C", "SD_3V3"),
            "C54": ("22n", "Device:C", "SD_3V3"), "C55": ("100n", "Device:C", "SD_3V3"),
            "C56": ("100n", "Device:C", "+3V3"), "C57": ("4.7u 10V", "Device:C", "SD_3V3")}
    for ref, (value, lib, top) in want.items():
        c = comps[ref]
        assert (c.value, c.part) == (value, lib), f"{ref}: {c.value} {c.part}"
        assert short(net_of(ref, "1")) == top, f"{ref} pin 1 on {net_of(ref, '1')}"
        if ref != "C54":
            assert net_of(ref, "2") == "GND", f"{ref} pin 2 to GND"
    assert comps["C52"].footprint == "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"


def test_holotape_esd_footprint_not_fitted():
    d3 = parts()["D3"]
    assert d3.dnp and d3.value == "USBLC6-4SC6" and d3.footprint == "Package_TO_SOT_SMD:SOT-23-6"
    want = {"1": "SD_CLK", "2": "GND", "3": "SD_DI", "4": "SD_CS", "5": "SD_3V3", "6": "SD_DO"}
    for pin, net in want.items():
        assert short(net_of("D3", pin)) == net, f"D3 pin {pin}"


def test_holotape_card_bus_nets_exact():
    assert nodes("SD_DO") == {("J7", "7"), ("U5", "2"), ("R62", "2"), ("D3", "6")}
    assert nodes("SD_CS") == {("J7", "1"), ("R56", "2"), ("R50", "2"), ("D3", "4")}
    assert nodes("SD_DI") == {("J7", "2"), ("R55", "2"), ("R60", "2"), ("D3", "3")}
    assert nodes("SD_CLK") == {("J7", "5"), ("R54", "2"), ("R61", "2"), ("D3", "1")}


def test_holotape_transistors_by_pin_number():
    for ref in ("Q5", "Q6"):
        q = parts()[ref]
        assert (q.value, q.footprint) == ("2N3904", "Package_TO_SOT_THT:TO-92_Inline"), ref
        assert pin_names(ref) == {"1": "E", "2": "B", "3": "C"}, f"{ref}: {pin_names(ref)}"
    assert (short(net_of("Q5", "3")), short(net_of("Q5", "2")), net_of("Q5", "1")) == ("HOLO_SW", "HOLO_B", "GND")
    assert (short(net_of("Q6", "3")), short(net_of("Q6", "2")), net_of("Q6", "1")) == ("HOLO_B", "CD_B", "GND")


def test_holotape_detect_and_protect_carry_only_their_parts():
    assert nodes("HOLO_CD") == {("J1", "32"), ("J7", "CP"), ("R58", "2"), ("R71", "1")}
    assert nodes("HOLO_WP") == {("J1", "33"), ("J7", "WP"), ("R59", "2")}


def test_card_detect_interlock_holds_q5_off():
    # Card out: HOLO_CD high through R58, R71 drives Q6, Q6 shorts the Q5 base.
    assert nodes("CD_B") == {("R71", "2"), ("Q6", "2")}
    assert short(net_of("Q6", "3")) == short(net_of("Q5", "2")) == "HOLO_B"
    assert parts()["R71"].value == "100k" and not parts()["Q6"].dnp


def test_q5_turn_on_threshold_window():
    # Threshold = Vbe x (1 + R65 / R69), Vbe 0.55 V hot to 0.75 V cold (to verify).
    k = {"22k": 22e3, "10k": 10e3, "4.7k": 4.7e3, "4k7": 4.7e3, "33k": 33e3, "47k": 47e3}
    r65, r69 = k[parts()["R65"].value], k[parts()["R69"].value]
    lo, hi = 0.55 * (1 + r65 / r69), 0.75 * (1 + r65 / r69)
    assert 3.0 - hi >= 0.55, f"margin to a 3.0 V high in the cold corner: {3.0 - hi:.2f} V"
    assert lo - 0.4 >= 1.3, f"margin over the Pi's 0.4 V low: {lo - 0.4:.2f} V"


def test_u4_is_the_126_with_active_high_enables():
    # A 125 inverts every enable: the bus is on at idle and U5 drives MISO
    # through every display transfer.
    u4 = parts()["U4"]
    assert u4.value == "74LVC126A", u4.value
    assert u4.part.endswith("126") and "125" not in u4.part, u4.part


def test_u5_is_the_1g125_with_an_active_low_enable():
    u5 = parts()["U5"]
    assert u5.value == "74LVC1G125", u5.value
    assert u5.part.endswith("1G125"), u5.part


def test_miso_driver_enabled_only_with_holo_bus_and_powered_from_the_pi_rail():
    assert net_of("U5", "5") == "+3V3", "U5 runs from +3V3: MISO never above the Pi's rail"
    assert nodes("BUF_OE") == {("U4", "11"), ("U5", "1"), ("R70", "2")}
    assert short(net_of("U4", "13")) == "HOLO_BUS" and short(net_of("U4", "12")) == "HOLO_CS"
    assert net_of("R70", "1") == "+3V3"


def test_no_card_pin_on_5v_or_on_the_pi_3v3():
    for (ref, pin), net in nl().pin_net().items():
        if ref == "J7":
            assert short(net) not in ("+5V", "+3V3"), f"J7 pin {pin} on {net}"


# ---------------------------------------------------------------------------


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
    print(f"test_pipboy_hat: {len(tests) - failed} passed, {failed} failed")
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
