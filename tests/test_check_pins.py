import os

import pytest

import check_pins as cp
from conftest import FIXTURES, ROOT, real_board_support

NET = os.path.join(FIXTURES, "toy.net")
SPEC = os.path.join(FIXTURES, "board_support.md")
TOY_PINS = os.path.join(ROOT, "toy", "spec", "pins.yaml")
# Set ROBCO_BOARD_SUPPORT to the real file to check the toy against it.
REAL_SPEC = real_board_support()


def toy_yaml(**override):
    """The toy pins.yaml, with some pin entries replaced: {pin: (name, net, use)}."""
    pins = {1: ("5V", "+5V", "power"), 2: ("GND", "GND", "ground"), 3: ("GPIO25", "SIG", "toy LED")}
    pins.update({int(k[1:]): v for k, v in override.items()})
    lines = ["board: toy", "connector: J1", "header: generic", "pins:"]
    for num, val in sorted(pins.items()):
        if val is None:
            continue
        name, net, use = val
        lines += [f"  - pin: {num}", f"    name: {name}", f"    net: {net}", f"    use: {use}"]
    return "\n".join(lines) + "\n"


def pi40_yaml(drop=(), change=None):
    """A full 40-pin map that matches the fixture software table."""
    uses = cp.parse_board_support(open(SPEC, encoding="utf-8").read())
    change = change or {}
    lines = ["board: hat", "connector: J1", "header: pi40", "pins:"]
    for pin, name in sorted(cp.PI40.items()):
        if pin in drop:
            continue
        gpio = int(name[4:]) if name.startswith("GPIO") else None
        use = uses[gpio][0][0] if gpio in uses else "none"
        name, use = change.get(pin, (name, use))
        net = name if gpio is not None else {"5V": "+5V", "3V3": "+3V3"}.get(name, name)
        lines += [f"  - pin: {pin}", f"    name: {name}", f"    net: {net}", f"    use: {use}"]
    return "\n".join(lines) + "\n"


def run(tmp_path, yaml_text, net=None, spec=None):
    path = tmp_path / "pins.yaml"
    path.write_text(yaml_text, encoding="utf-8")
    return cp.run(str(path), net, spec)


def test_toy_passes_both_checks():
    assert cp.run(TOY_PINS, NET, SPEC) == (cp.OK, [])


def test_toy_against_real_board_support():
    if not os.path.exists(REAL_SPEC):
        # CI sets ROBCO_REQUIRE_BOARD_SUPPORT=1: a missing file fails there.
        if os.environ.get("ROBCO_REQUIRE_BOARD_SUPPORT") == "1":
            pytest.fail("BOARD_SUPPORT.md not found at " + REAL_SPEC)
        pytest.skip("set ROBCO_BOARD_SUPPORT or check out RobCo-Core next to this repository")
    assert cp.run(TOY_PINS, NET, REAL_SPEC) == (cp.OK, [])


def test_wrong_net_fails(tmp_path):
    code, problems = run(tmp_path, toy_yaml(p3=("GPIO25", "LED_A", "toy LED")), net=NET)
    assert code == cp.WRONG_NET == 10
    assert problems[0].text == "J1 pin 3: netlist has net 'SIG', pins.yaml says 'LED_A'"


def test_pin_missing_from_netlist_fails(tmp_path):
    code, problems = run(tmp_path, toy_yaml(p4=("GPIO4", "X", "x")), net=NET)
    assert code == cp.MISSING_PIN == 11
    assert "J1 pin 4: in pins.yaml but not in the netlist" in problems[0].text


def test_pin_missing_from_yaml_fails(tmp_path):
    code, problems = run(tmp_path, toy_yaml(p3=None), net=NET)
    assert code == cp.MISSING_PIN
    assert problems[0].text == "J1 pin 3: net 'SIG' in the netlist but not in pins.yaml"


def test_pi40_map_passes(tmp_path):
    assert run(tmp_path, pi40_yaml(), spec=SPEC) == (cp.OK, [])


def test_software_pin_under_another_name_fails(tmp_path):
    code, problems = run(tmp_path, pi40_yaml(change={8: ("GPIO14", "console TX")}), spec=SPEC)
    assert code == cp.WRONG_USE == 12
    assert problems[0].text == "GPIO14 (pin 8): the software uses it as 'PL011 TXD', pins.yaml says 'console TX'"


def test_wrong_use_on_generic_header_fails(tmp_path):
    code, _ = run(tmp_path, toy_yaml(p3=("GPIO26", "SIG", "toy LED")), spec=SPEC)
    assert code == cp.WRONG_USE


def test_software_pin_missing_fails(tmp_path):
    code, problems = run(tmp_path, pi40_yaml(drop=(3,)), spec=SPEC)
    assert code == cp.MISSING_USE == 13
    assert problems[0].text == "GPIO2: used by the software as 'I2C SDA' (Pins), missing from pins.yaml"


def test_ignored_source_is_skipped(tmp_path):
    text = pi40_yaml(drop=(29,)).replace("header: pi40", "header: pi40\nignore_sources: [Input example]")
    assert run(tmp_path, text, spec=SPEC) == (cp.OK, [])


def test_ignored_source_for_one_pin_only(tmp_path):
    # GPIO 5 (pin 29) and GPIO 27 (pin 13) are Input example pins.
    text = pi40_yaml(drop=(29, 13)).replace("header: pi40", "header: pi40\nignore_sources: [Input example:GPIO5]")
    code, problems = run(tmp_path, text, spec=SPEC)
    assert code == cp.MISSING_USE
    assert [p.text.split(":")[0] for p in problems] == ["GPIO27"]
    text = pi40_yaml(drop=(29, 13)).replace(
        "header: pi40", "header: pi40\nignore_sources: [Input example:GPIO5, Input example:GPIO27]")
    assert run(tmp_path, text, spec=SPEC) == (cp.OK, [])


def test_wrong_pi_name_fails(tmp_path):
    code, problems = run(tmp_path, pi40_yaml(change={7: ("GPIO5", "none")}), spec=SPEC)
    assert cp.WRONG_NAME in {p.code for p in problems}
    assert "pin 7: named 'GPIO5', the Pi has 'GPIO4' there" in [p.text for p in problems]


def test_lowest_code_wins(tmp_path):
    text = toy_yaml(p3=("GPIO26", "LED_A", "toy LED"))
    code, problems = run(tmp_path, text, net=NET, spec=SPEC)
    assert sorted(p.code for p in problems) == [10, 12]
    assert code == 10


def test_parse_board_support_table_shapes():
    uses = cp.parse_board_support(open(SPEC, encoding="utf-8").read())
    assert uses[14] == [("PL011 TXD", "Pins")]
    assert uses[3] == [("I2C SCL", "Pins")]
    assert uses[11][0] == ("SPI0 SCLK", "Pins")
    assert uses[18] == [("Audio channel 1", "Audio channels")]
    assert uses[27] == [("BACK", "Input example")]
    assert 34 not in uses and 40 not in uses  # not on the header
    assert 21 not in uses  # outside the Pins section


def test_parse_spi_display_table():
    uses = cp.parse_board_support(open(SPEC, encoding="utf-8").read())
    assert uses[25] == [("TFT D/C", "SPI display")]
    assert uses[4] == [("TFT RESET", "SPI display")]
    assert uses[8] == [("SPI0 CE0", "Pins"), ("TFT CS", "SPI display")]
    assert uses[9] == [("SPI0 MISO", "Pins"), ("TFT SDO", "SPI display")]
    assert uses[11] == [("SPI0 SCLK", "Pins"), ("TFT SCK", "SPI display")]
    assert 3 in uses and ("TFT LED", "SPI display") not in sum(uses.values(), [])


def test_display_pin_with_another_use_fails(tmp_path):
    code, problems = run(tmp_path, pi40_yaml(change={22: ("GPIO25", "ARM")}), spec=SPEC)
    assert code == cp.WRONG_USE
    assert problems[0].text == "GPIO25 (pin 22): the software uses it as 'TFT D/C', pins.yaml says 'ARM'"
    text = pi40_yaml(change={22: ("GPIO25", "ARM")}).replace(
        "header: pi40", "header: pi40\nignore_sources: [SPI display:GPIO25]")
    assert run(tmp_path, text, spec=SPEC) == (cp.OK, [])


def test_spi_pin_may_carry_either_name(tmp_path):
    assert run(tmp_path, pi40_yaml(change={24: ("GPIO8", "TFT CS")}), spec=SPEC) == (cp.OK, [])


def test_gpio_list():
    assert cp._gpio_list("GPIO 34 to 36, 48") == [34, 35, 36, 48]
    assert cp._gpio_list("GPIO 18 at ALT5") == [18]
    assert cp._gpio_list("None, mono") == []


def test_cli_exit_codes(tmp_path, capsys):
    assert cp.main(["--pins", TOY_PINS, "--netlist", NET, "--board-support", SPEC]) == 0
    bad = tmp_path / "pins.yaml"
    bad.write_text(toy_yaml(p3=("GPIO25", "LED_A", "toy LED")), encoding="utf-8")
    assert cp.main(["--pins", str(bad), "--netlist", NET]) == 10
    assert "[10] J1 pin 3" in capsys.readouterr().err
    bad.write_text("pins:\n  - pin: 1\n", encoding="utf-8")
    assert cp.main(["--pins", str(bad), "--netlist", NET]) == 2
    assert cp.main(["--pins", str(tmp_path / "missing.yaml"), "--netlist", NET]) == 2


PINS_HEAD = "| Pins | Function | Set by |\n|---|---|---|\n"
SPI_ROW = "| GPIO 7, 8, 9, 10, 11 | SPI0 CE1, CE0, MISO, MOSI, SCLK at ALT0 | `spi_init()` |\n"
HOLO_ROW = ("| GPIO 7, 12, 13, 20, 21 | Holotape slot: CS as a plain output, card detect, write protect, "
            "`HOLO_BUS`, `HOLO_PWR`. GPIO 9's pull-down off. | `holo_init()` |\n")


def pins_doc(*tables):
    """A BOARD_SUPPORT.md text whose Pins section holds the given tables."""
    return "# Board support\n\n## Pins\n\n" + "\n".join(tables) + "\n## Next\n"


def test_labelled_row_has_its_own_source():
    uses = cp.parse_board_support(pins_doc(PINS_HEAD + SPI_ROW + HOLO_ROW))
    assert uses[7] == [("SPI0 CE1", "Pins"), ("CS as a plain output", "Holotape slot")]
    assert uses[12] == [("card detect", "Holotape slot")]
    assert uses[13] == [("write protect", "Holotape slot")]
    assert uses[20] == [("HOLO_BUS", "Holotape slot")]
    assert uses[21] == [("HOLO_PWR", "Holotape slot")]


def test_labelled_row_with_another_item_count():
    row = "| GPIO 5, 6, 12 | Spare pair: left, right. A note. | none |\n"
    uses = cp.parse_board_support(pins_doc(PINS_HEAD + row))
    assert uses[5] == uses[6] == uses[12] == [("left, right", "Spare pair")]


def test_labelled_row_can_be_ignored(tmp_path):
    spec = tmp_path / "board_support.md"
    spec.write_text(open(SPEC, encoding="utf-8").read().replace(
        "| GPIO 34 to 39", HOLO_ROW + "| GPIO 34 to 39"), encoding="utf-8")
    base = pi40_yaml(change={7: ("GPIO4", "TFT RESET"), 26: ("GPIO7", "SPI0 CE1"), 32: ("GPIO12", "free"),
                             33: ("GPIO13", "write protect"), 38: ("GPIO20", "HOLO_BUS"),
                             40: ("GPIO21", "HOLO_PWR")})
    code, problems = run(tmp_path, base, spec=str(spec))
    assert code == cp.WRONG_USE
    assert [p.text for p in problems] == [
        "GPIO12 (pin 32): the software uses it as 'card detect', pins.yaml says 'free'"]
    text = base.replace("header: pi40", "header: pi40\nignore_sources: [Holotape slot]")
    assert run(tmp_path, text, spec=str(spec)) == (cp.OK, [])


def test_plain_rows_keep_their_result():
    uses = cp.parse_board_support(open(SPEC, encoding="utf-8").read())
    assert uses == {
        2: [("I2C SDA", "Pins")],
        3: [("I2C SCL", "Pins")],
        4: [("TFT RESET", "SPI display")],
        5: [("UP", "Input example")],
        7: [("SPI0 CE1", "Pins")],
        8: [("SPI0 CE0", "Pins"), ("TFT CS", "SPI display")],
        9: [("SPI0 MISO", "Pins"), ("TFT SDO", "SPI display")],
        10: [("SPI0 MOSI", "Pins"), ("TFT SDI", "SPI display")],
        11: [("SPI0 SCLK", "Pins"), ("TFT SCK", "SPI display")],
        14: [("PL011 TXD", "Pins")],
        15: [("PL011 RXD", "Pins")],
        18: [("Audio channel 1", "Audio channels")],
        25: [("TFT D/C", "SPI display")],
        26: [("SELECT", "Input example")],
        27: [("BACK", "Input example")],
    }


def test_yaml_subset():
    data = cp.parse_pins_yaml("a: 1  # c\nb: 'x y'\nl: [p, q]\npins:\n  - pin: 2\n    net: +5V\n")
    assert data == {"a": 1, "b": "x y", "l": ["p", "q"], "pins": [{"pin": 2, "net": "+5V"}]}
    with pytest.raises(cp.InputError):
        cp.parse_pins_yaml("  - pin: 1\n")


# ---------------------------------------------------------------------------
# The Pip-Boy controls table and the I2C expander

CONTROLS = """| Control | Signal | Pin |
|---|---|---|
| List knob | A | GPIO 23 |
| List knob | B | GPIO 24 |
| List knob | Push | GPIO 16 |
| Submenu wheel | A | GPIO 17 |
| Submenu wheel | B | GPIO 27 |
| Radio tuner | A | GPIO 5 |
| Radio tuner | B | GPIO 6 |
| Volume wheel | A | GPIO 22 |
| Volume wheel | B | GPIO 26 |
| Mode selector | Position 0, STAT | Expander bit 0 |
| Mode selector | Position 1, INV | Expander bit 1 |
| Mode selector | Position 2, DATA | Expander bit 2 |
| Mode selector | Position 3, MAP | Expander bit 3 |
| Mode selector | Position 4, RADIO | Expander bit 4 |
| Flashlight button | Press | Expander bit 5 |
| Power button | Press | Expander bit 6 |
| Spare | | Expander bit 7 |
"""
SELECTOR_WIRING = """| Bits 0 to 4 | When | What Pip-OS reads |
|---|---|---|
| One bit 0 and four bits 1 | The selector rests in GPIO 9 | That position |
"""
INPUTS = """| Input | Pin | Input | Pin |
|---|---|---|---|
| UP | GPIO 5 | BACK | GPIO 27 |
| DOWN | GPIO 6 | Dial A | GPIO 23 |
| LEFT | GPIO 17 | Dial B | GPIO 24 |
| RIGHT | GPIO 22 | Dial push | GPIO 16 |
| SELECT | GPIO 26 | | |
"""
KNOBS = """| Knob | Signal | Pin |
|---|---|---|
| Volume knob | A | GPIO 23 |
| Volume knob | B | GPIO 24 |
| Brightness knob | A | GPIO 16 |
| Brightness knob | B | GPIO 19 |
"""
KNOB_USES = {23: "Volume knob A", 24: "Volume knob B", 16: "Brightness knob A", 19: "Brightness knob B"}
KNOB_PINS = {23: 16, 24: 18, 16: 36, 19: 35}
"""Header pin of each knob GPIO."""
ADDRESS_NOTE = "\n- The expander is one PCA9554 at the I2C address `0x20`, driven by `gpiox.h`.\n"
BIT_USES = ["Mode selector Position 0, STAT", "Mode selector Position 1, INV", "Mode selector Position 2, DATA",
            "Mode selector Position 3, MAP", "Mode selector Position 4, RADIO", "Flashlight button Press",
            "Power button Press", "Spare"]


def controls_spec(tmp_path, controls=CONTROLS):
    """The fixture file with the controls table added to its Pins section."""
    text = open(SPEC, encoding="utf-8").read().replace("### SPI display", controls + ADDRESS_NOTE + "\n### SPI display")
    path = tmp_path / "board_support.md"
    path.write_text(text, encoding="utf-8")
    return str(path)


def expander_yaml(base, bits=range(8), uses=None, address="0x20", ref="U6", nets=None):
    uses = uses or {}
    nets = nets or {}
    lines = [f"expander: {ref}", f"expander_address: {address}", "expander_pins:"]
    for b in bits:
        lines += [f"  - bit: {b}", f"    net: {nets.get(b, f'XP{b}')}", f"    use: {uses.get(b, BIT_USES[b])}",
                  "    source: BOARD_SUPPORT.md Pip-Boy controls"]
    return base + "\n".join(lines) + "\n"


def controls_pi40(drop=(), **kw):
    """A pi40 map that follows the controls table: input example ignored."""
    base = pi40_yaml(drop=drop).replace("header: pi40", "header: pi40\nignore_sources: [Input example]")
    uses = {23: "List knob A", 24: "List knob B", 16: "List knob Push", 17: "Submenu wheel A",
            27: "Submenu wheel B", 5: "Radio tuner A", 6: "Radio tuner B", 22: "Volume wheel A", 26: "Volume wheel B"}
    out = []
    gpio = None
    for line in base.splitlines():
        m = line.strip()
        if m.startswith("name: GPIO"):
            gpio = int(m[len("name: GPIO"):])
        if m.startswith("use: ") and gpio in uses:
            line = f"    use: {uses[gpio]}"
        out.append(line)
    return "\n".join(out) + "\n"


def test_control_table_gpio_uses(tmp_path):
    uses = cp.parse_board_support(pins_doc(INPUTS, CONTROLS))
    assert uses[23] == [("Dial A", "Input example"), ("List knob A", "Pip-Boy controls")]
    assert uses[24] == [("Dial B", "Input example"), ("List knob B", "Pip-Boy controls")]
    assert uses[16] == [("Dial push", "Input example"), ("List knob Push", "Pip-Boy controls")]
    assert uses[17] == [("LEFT", "Input example"), ("Submenu wheel A", "Pip-Boy controls")]
    assert uses[27] == [("BACK", "Input example"), ("Submenu wheel B", "Pip-Boy controls")]
    assert uses[5] == [("UP", "Input example"), ("Radio tuner A", "Pip-Boy controls")]
    assert uses[6] == [("DOWN", "Input example"), ("Radio tuner B", "Pip-Boy controls")]
    assert uses[22] == [("RIGHT", "Input example"), ("Volume wheel A", "Pip-Boy controls")]
    assert uses[26] == [("SELECT", "Input example"), ("Volume wheel B", "Pip-Boy controls")]
    assert sum(1 for v in uses.values() for _, s in v if s == "Pip-Boy controls") == 9


def test_control_table_expander_uses():
    bits = cp.parse_expander_uses(pins_doc(INPUTS, CONTROLS))
    assert bits == {b: [(u, "Pip-Boy controls")] for b, u in enumerate(BIT_USES)}
    assert cp.parse_expander_uses(open(SPEC, encoding="utf-8").read()) == {}


def test_selector_wiring_table_is_skipped():
    with_wiring = pins_doc(INPUTS, CONTROLS, SELECTOR_WIRING)
    assert cp.parse_board_support(with_wiring) == cp.parse_board_support(pins_doc(INPUTS, CONTROLS))
    assert cp.parse_expander_uses(with_wiring) == cp.parse_expander_uses(pins_doc(INPUTS, CONTROLS))


def refused(tmp_path, controls, needle):
    spec = controls_spec(tmp_path, controls)
    with pytest.raises(cp.InputError) as err:
        cp.parse_board_support(open(spec, encoding="utf-8").read())
    assert needle in str(err.value)
    with pytest.raises(cp.InputError):
        cp.parse_expander_uses(open(spec, encoding="utf-8").read())
    pins = tmp_path / "pins.yaml"
    pins.write_text(pi40_yaml(), encoding="utf-8")
    assert cp.main(["--pins", str(pins), "--board-support", spec]) == cp.USAGE


def test_control_table_refuses_half_an_encoder(tmp_path):
    refused(tmp_path, CONTROLS.replace("| Radio tuner | B | GPIO 6 |\n", ""), "Radio tuner")
    refused(tmp_path, CONTROLS.replace("| Radio tuner | A | GPIO 5 |\n", ""), "Radio tuner")


def test_control_table_refuses_a_selector_with_a_gap(tmp_path):
    refused(tmp_path, CONTROLS.replace("Position 2, DATA", "Position 3, DATA"), "Mode selector")
    refused(tmp_path, CONTROLS.replace("| Mode selector | Position 2, DATA | Expander bit 2 |\n", "")
            .replace("Position 3, MAP", "Position 2, MAP").replace("Position 4, RADIO", "Position 3, RADIO")
            .replace("| Spare | | Expander bit 7 |", "| Spare | | Expander bit 2 |"), "Mode selector")


def test_control_table_refuses_a_pin_named_twice(tmp_path):
    refused(tmp_path, CONTROLS.replace("| List knob | Push | GPIO 16 |", "| List knob | Push | GPIO 23 |"), "GPIO 23")
    refused(tmp_path, CONTROLS.replace("| Spare | | Expander bit 7 |", "| Spare | | Expander bit 6 |"),
            "Expander bit 6")
    refused(tmp_path, CONTROLS.replace("| Spare | | Expander bit 7 |", "| Spare | | Expander bit 8 |"),
            "Expander bit 8")



def test_control_table_refuses_a_position_named_twice(tmp_path):
    refused(tmp_path, CONTROLS.replace("| Spare | | Expander bit 7 |", "| Mode selector | Position 0, X | GPIO 9 |"),
            "names Position 0 twice")


def test_expander_keys_come_together(tmp_path):
    full = expander_yaml(toy_yaml())
    path = tmp_path / "pins.yaml"
    for key in ("expander", "expander_address", "expander_pins"):
        kept = [ln for ln in full.splitlines()
                if not ln.startswith(("expander", "  ", "    ")) or ln.startswith(key + ":")
                or (key == "expander_pins" and ln.startswith(" "))]
        path.write_text("\n".join(kept) + "\n", encoding="utf-8")
        with pytest.raises(cp.InputError):
            cp.load_pins(str(path))
    for bad in (full.replace("bit: 7", "bit: 8"), full.replace("bit: 7", "bit: 6"),
                full.replace("0x20", "0x30"), full.replace("    use: Spare\n", "")):
        path.write_text(bad, encoding="utf-8")
        with pytest.raises(cp.InputError):
            cp.load_pins(str(path))
        assert cp.main(["--pins", str(path), "--board-support", SPEC]) == cp.USAGE
    path.write_text(full, encoding="utf-8")
    pm = cp.load_pins(str(path))
    assert (pm.expander, pm.expander_address) == ("U6", 0x20)
    assert [(e.bit, e.net, e.use) for e in pm.expander_pins][5] == (5, "XP5", "Flashlight button Press")
    assert cp.load_pins(TOY_PINS).expander is None


def test_expander_bit_with_another_use_fails(tmp_path):
    spec = controls_spec(tmp_path)
    text = expander_yaml(controls_pi40(), uses={5: "light"})
    code, problems = run(tmp_path, text, spec=spec)
    assert code == cp.WRONG_USE
    assert [p.text for p in problems] == [
        "U6 bit 5: the software uses it as 'Flashlight button Press', pins.yaml says 'light'"]
    assert run(tmp_path, expander_yaml(pi40_yaml(), uses={5: "light"}).replace(
        "header: pi40", "header: pi40\nignore_sources: [Pip-Boy controls]"), spec=spec) == (cp.OK, [])
    assert run(tmp_path, expander_yaml(controls_pi40()), spec=spec) == (cp.OK, [])


def test_expander_bit_missing_fails_on_pi40(tmp_path):
    spec = controls_spec(tmp_path)
    code, problems = run(tmp_path, expander_yaml(controls_pi40(), bits=[0, 1, 2, 3, 4, 6, 7]), spec=spec)
    assert code == cp.MISSING_USE
    assert [p.text for p in problems] == [
        "expander bit 5: used by the software as 'Flashlight button Press' (Pip-Boy controls), missing from pins.yaml"]
    code, problems = run(tmp_path, controls_pi40(), spec=spec)
    assert code == cp.MISSING_USE
    assert len(problems) == 8 and all(p.text.startswith(f"expander bit {b}:") for b, p in enumerate(problems))
    # A generic header lists what it carries: a missing bit is fine there.
    assert cp.run(TOY_PINS, None, spec) == (cp.OK, [])


def test_either_wiring_name_needs_its_table(tmp_path):
    spec = controls_spec(tmp_path)
    full_inputs = open(SPEC, encoding="utf-8").read().replace(
        "| SELECT | GPIO 26 | | |", "| SELECT | GPIO 26 | Dial A | GPIO 23 |")
    spec_path = tmp_path / "board_support.md"
    spec_path.write_text(full_inputs.replace("### SPI display", CONTROLS + ADDRESS_NOTE + "\n### SPI display"), encoding="utf-8")
    spec = str(spec_path)
    # Input example wiring, controls ignored: 'List knob A' is wrong.
    text = expander_yaml(pi40_yaml(change={16: ("GPIO23", "List knob A")}).replace(
        "header: pi40", "header: pi40\nignore_sources: [Pip-Boy controls]"))
    code, problems = run(tmp_path, text, spec=spec)
    assert code == cp.WRONG_USE
    assert problems[0].text == "GPIO23 (pin 16): the software uses it as 'Dial A', pins.yaml says 'List knob A'"
    # Controls wiring, input example ignored: 'Dial A' is wrong.
    text = expander_yaml(controls_pi40()).replace("use: List knob A", "use: Dial A")
    code, problems = run(tmp_path, text, spec=spec)
    assert code == cp.WRONG_USE
    assert problems[0].text == "GPIO23 (pin 16): the software uses it as 'List knob A', pins.yaml says 'Dial A'"



def test_a_board_takes_one_wiring(tmp_path):
    full_inputs = open(SPEC, encoding="utf-8").read().replace(
        "| SELECT | GPIO 26 | | |", "| SELECT | GPIO 26 | Dial A | GPIO 23 |")
    spec_path = tmp_path / "board_support.md"
    spec_path.write_text(full_inputs.replace("### SPI display", CONTROLS + ADDRESS_NOTE + "\n### SPI display"), encoding="utf-8")
    spec = str(spec_path)
    # GPIO 5 from the controls, GPIO 23 from the input example: neither wiring.
    mixed = expander_yaml(pi40_yaml(change={29: ("GPIO5", "Radio tuner A"), 16: ("GPIO23", "Dial A")}))
    path = tmp_path / "pins.yaml"
    path.write_text(mixed, encoding="utf-8")
    with pytest.raises(cp.InputError) as err:
        cp.run(str(path), None, spec)
    for needle in ("Input example", "Pip-Boy controls", "ignore_sources"):
        assert needle in str(err.value)
    assert cp.main(["--pins", str(path), "--board-support", spec]) == cp.USAGE
    # With one wiring chosen, the other half of the mix is a wrong use.
    code, problems = run(tmp_path, mixed.replace("header: pi40", "header: pi40\nignore_sources: [Input example]"),
                         spec=spec)
    assert code == cp.WRONG_USE
    # Neither table ignored on a map that has no control use at all.
    path.write_text(pi40_yaml(), encoding="utf-8")
    assert cp.main(["--pins", str(path), "--board-support", spec]) == cp.USAGE
    # Both ignored is a board that follows neither wiring.
    both = pi40_yaml().replace("header: pi40", "header: pi40\nignore_sources: [Input example, Pip-Boy controls]")
    assert run(tmp_path, both, spec=spec)[0] != cp.USAGE
    # Without a controls table, nothing to choose.
    assert run(tmp_path, pi40_yaml(), spec=SPEC) == (cp.OK, [])


EXP_NET_HEAD = """(export (version "E")
  (components
    (comp (ref "J1") (value "h"))
    (comp (ref "U6") (value "PCA9554")))
  (nets
"""


def exp_netlist(port=None, straps=("GND", "GND", "GND"), extra=""):
    """A netlist with J1 pin 3 on SIG and U6 with the given port nets {pin: net}."""
    port = port if port is not None else {p: f"/XP{i}" for i, p in enumerate(cp.EXPANDER_PORT_PINS)}
    by_net = {}
    for pin, net in port.items():
        by_net.setdefault(net, []).append(pin)
    for pin, net in zip(("1", "2", "3"), straps):
        by_net.setdefault(net, []).append(pin)
    by_net.setdefault("unconnected-(U6-INT-Pad13)", []).append("13")
    nets = ['    (net (code "1") (name "/SIG") (node (ref "J1") (pin "3")))',
            '    (net (code "2") (name "+5V") (node (ref "J1") (pin "1")))',
            '    (net (code "3") (name "GND") (node (ref "J1") (pin "2")))'] if "GND" not in by_net else [
            '    (net (code "1") (name "/SIG") (node (ref "J1") (pin "3")))',
            '    (net (code "2") (name "+5V") (node (ref "J1") (pin "1")))']
    for n, (net, pins) in enumerate(sorted(by_net.items()), start=10):
        nodes = " ".join(f'(node (ref "U6") (pin "{p}"))' for p in pins)
        if net == "GND":
            nodes = '(node (ref "J1") (pin "2")) ' + nodes
        nets.append(f'    (net (code "{n}") (name "{net}") {nodes})')
    return EXP_NET_HEAD + "\n".join(nets) + extra + "))\n"


def run_net(tmp_path, yaml_text, net_text):
    path = tmp_path / "x.net"
    path.write_text(net_text, encoding="utf-8")
    return run(tmp_path, yaml_text, net=str(path))


def test_expander_net_follows_the_netlist(tmp_path):
    text = expander_yaml(toy_yaml())
    assert run_net(tmp_path, text, exp_netlist()) == (cp.OK, [])
    code, problems = run_net(tmp_path, text.replace("net: XP3", "net: B"), exp_netlist())
    assert code == cp.WRONG_NET
    assert [p.text for p in problems] == ["U6 bit 3 (pin 7): netlist has net 'XP3', pins.yaml says 'B'"]
    port = {p: f"/XP{i}" for i, p in enumerate(cp.EXPANDER_PORT_PINS) if i != 3}
    code, problems = run_net(tmp_path, text, exp_netlist(port))
    assert code == cp.MISSING_PIN
    assert [p.text for p in problems] == ["U6 bit 3 (pin 7): in pins.yaml but open in the netlist"]
    code, problems = run_net(tmp_path, expander_yaml(toy_yaml(), bits=range(7)), exp_netlist())
    assert code == cp.MISSING_PIN
    assert [p.text for p in problems] == ["U6 bit 7 (pin 12): net 'XP7' in the netlist but not in pins.yaml"]
    code, problems = run_net(tmp_path, expander_yaml(toy_yaml(), ref="U9"), exp_netlist())
    assert (code, [p.text for p in problems]) == (cp.MISSING_PIN, ["expander U9 is not in the netlist"])
    local = {p: (f"/Controls/MODE_{i}" if i < 5 else f"/XP{i}") for i, p in enumerate(cp.EXPANDER_PORT_PINS)}
    mode = expander_yaml(toy_yaml(), nets={i: f"MODE_{i}" for i in range(5)})
    assert run_net(tmp_path, mode, exp_netlist(local)) == (cp.OK, [])


def test_expander_address_follows_the_straps(tmp_path):
    text = expander_yaml(toy_yaml())
    code, problems = run_net(tmp_path, text, exp_netlist(straps=("+3V3", "GND", "GND")))
    assert code == cp.WRONG_ADDRESS == 15
    assert [p.text for p in problems] == ["U6: address pins give 0x21, pins.yaml says 0x20"]
    assert run_net(tmp_path, text.replace("0x20", "0x21"), exp_netlist(straps=("+3V3", "GND", "GND"))) == (cp.OK, [])
    code, problems = run_net(tmp_path, text, exp_netlist(straps=("GND", "/X", "GND")))
    assert code == cp.WRONG_ADDRESS
    assert [p.text for p in problems] == ["U6 pin 2 (A1): on net 'X', not on GND or +3V3"]
    code, problems = run_net(tmp_path, text.replace("0x20", "0x38"), exp_netlist())
    assert (code, [p.text for p in problems]) == (cp.WRONG_ADDRESS, ["U6: address pins give 0x20, pins.yaml says 0x38"])


def test_expander_address_follows_the_part(tmp_path):
    text = expander_yaml(toy_yaml())
    a_part = exp_netlist().replace('(value "PCA9554")', '(value "TCA9554A")')
    assert run_net(tmp_path, text.replace("0x20", "0x38"), a_part) == (cp.OK, [])
    code, problems = run_net(tmp_path, text, a_part)
    assert (code, [p.text for p in problems]) == (cp.WRONG_ADDRESS, ["U6: address pins give 0x38, pins.yaml says 0x20"])


def test_expander_address_follows_the_software(tmp_path):
    spec = controls_spec(tmp_path)
    assert cp.parse_controls_address(open(spec, encoding="utf-8").read()) == 0x20
    takes = expander_yaml(toy_yaml().replace("header: generic", "header: generic\nignore_sources: [Input example, SPI display]"),
                          address="0x21")
    path = tmp_path / "x.net"
    path.write_text(exp_netlist(straps=("+3V3", "GND", "GND")), encoding="utf-8")
    code, problems = run(tmp_path, takes, net=str(path), spec=spec)
    assert (code, [p.text for p in problems]) == (cp.WRONG_ADDRESS, [
        "U6: pins.yaml says 0x21, the software (Pip-Boy controls) uses 0x20"])
    # A board that ignores the controls keeps its own address.
    skips = takes.replace("SPI display]", "SPI display, Pip-Boy controls]")
    assert run(tmp_path, skips, net=str(path), spec=spec) == (cp.OK, [])


def test_controls_without_an_address_are_refused(tmp_path):
    spec = controls_spec(tmp_path)
    text = open(spec, encoding="utf-8").read().replace("I2C address `0x20`", "address 0x20")
    with pytest.raises(cp.InputError) as err:
        cp.parse_controls_address(text)
    assert "I2C address" in str(err.value)
    open(spec, "w", encoding="utf-8").write(text)
    pins = tmp_path / "pins.yaml"
    pins.write_text(expander_yaml(controls_pi40()), encoding="utf-8")
    assert cp.main(["--pins", str(pins), "--board-support", spec]) == cp.USAGE
    # The address of another section does not count.
    elsewhere = text.replace("# Board support (test fixture)", "# Board support (test fixture)\n\nI2C address `0x20`.")
    with pytest.raises(cp.InputError):
        cp.parse_controls_address(elsewhere)
    assert cp.parse_controls_address(open(SPEC, encoding="utf-8").read()) is None


def test_expander_of_an_unknown_part_fails(tmp_path):
    text = expander_yaml(toy_yaml())
    other = exp_netlist().replace('(value "PCA9554")', '(value "MCP23008")')
    code, problems = run_net(tmp_path, text, other)
    assert (code, [p.text for p in problems]) == (cp.WRONG_ADDRESS, ["U6: part 'MCP23008' has no known I2C address"])


def test_two_lines_on_one_net_fail(tmp_path):
    code, problems = run(tmp_path, toy_yaml(p4=("GPIO4", "SIG", "x")))
    assert code == cp.SHARED_NET == 16
    assert [p.text for p in problems] == ["net 'SIG' is on GPIO25 (pin 3) and on GPIO4 (pin 4)"]
    code, problems = run(tmp_path, expander_yaml(toy_yaml(), nets={2: "SIG"}))
    assert (code, [p.text for p in problems]) == (cp.SHARED_NET, ["net 'SIG' is on GPIO25 (pin 3) and on U6 bit 2"])
    code, problems = run(tmp_path, expander_yaml(toy_yaml(), nets={2: "GND"}))
    assert (code, [p.text for p in problems]) == (cp.SHARED_NET, ["U6 bit 2: net 'GND' is a rail"])
    assert run(tmp_path, toy_yaml(p4=("GPIO4", "NC", "none"), p5=("GPIO5", "NC", "none"))) == (cp.OK, [])


def test_two_lines_on_one_hierarchical_net_fail(tmp_path):
    # pins.yaml names the header pin by its full net and the expander bit by its leaf.
    text = expander_yaml(toy_yaml(p3=("GPIO25", "/Controls/SIG", "toy LED")), nets={2: "SIG"})
    port = {p: ("/Controls/SIG" if i == 2 else f"/XP{i}") for i, p in enumerate(cp.EXPANDER_PORT_PINS)}
    # One KiCad net joins J1 pin 3 and U6 pin 6.
    net = exp_netlist(port).replace('    (net (code "1") (name "/SIG") (node (ref "J1") (pin "3")))\n', "").replace(
        '(name "/Controls/SIG") ', '(name "/Controls/SIG") (node (ref "J1") (pin "3")) ')
    code, problems = run_net(tmp_path, text, net)
    assert (code, [p.text for p in problems]) == (
        cp.SHARED_NET, ["net '/Controls/SIG' is on GPIO25 (pin 3) and on U6 bit 2"])
    # The netlist joins the two lines even when pins.yaml names the bit's net wrong.
    code, problems = run_net(tmp_path, text.replace("net: SIG", "net: OTHER"), net)
    assert "net '/Controls/SIG' is on GPIO25 (pin 3) and on U6 bit 2" in [p.text for p in problems]
    # Without a netlist, the leaf of an expander net meets the header net.
    code, problems = run(tmp_path, text)
    assert (code, [p.text for p in problems]) == (
        cp.SHARED_NET, ["net '/Controls/SIG' is on GPIO25 (pin 3) and on U6 bit 2"])
    # Two sheets may each have a local net of one name on the header.
    assert run(tmp_path, toy_yaml(p3=("GPIO25", "/A/SIG", "toy LED"), p4=("GPIO4", "/B/SIG", "x"))) == (cp.OK, [])


def test_real_board_support_has_the_controls():
    if not os.path.exists(REAL_SPEC):
        if os.environ.get("ROBCO_REQUIRE_BOARD_SUPPORT") == "1":
            pytest.fail("BOARD_SUPPORT.md not found at " + REAL_SPEC)
        pytest.skip("set ROBCO_BOARD_SUPPORT or check out RobCo-Core next to this repository")
    text = open(REAL_SPEC, encoding="utf-8").read()
    assert ("List knob A", "Pip-Boy controls") in cp.parse_board_support(text)[23]
    assert cp.parse_expander_uses(text)[5] == [("Flashlight button Press", "Pip-Boy controls")]
    assert cp.parse_controls_address(text) == 0x20


# ---------------------------------------------------------------------------
# The terminal knobs table


def knob_spec(tmp_path, knobs=KNOBS, dials=False):
    """The fixture file with the knob table, and with the dial rows of the input example if asked."""
    text = open(SPEC, encoding="utf-8").read()
    if dials:
        text = text.replace("| SELECT | GPIO 26 | | |", "| SELECT | GPIO 26 | Dial A | GPIO 23 |\n"
                            "| | | Dial B | GPIO 24 |\n| | | Dial push | GPIO 16 |")
    path = tmp_path / "board_support.md"
    path.write_text(text.replace("### SPI display", knobs + "\n### SPI display"), encoding="utf-8")
    return str(path)


def knob_pi40(uses=None):
    """A pi40 map with the knob uses, or the uses given as {gpio: use}."""
    uses = KNOB_USES if uses is None else uses
    return pi40_yaml(change={KNOB_PINS[g]: (f"GPIO{g}", u) for g, u in uses.items()})


def test_knob_table_gpio_uses():
    uses = cp.parse_board_support(pins_doc(INPUTS, KNOBS, CONTROLS))
    assert uses[23] == [("Dial A", "Input example"), ("Volume knob A", "Terminal knobs"),
                        ("List knob A", "Pip-Boy controls")]
    assert uses[24] == [("Dial B", "Input example"), ("Volume knob B", "Terminal knobs"),
                        ("List knob B", "Pip-Boy controls")]
    assert uses[16] == [("Dial push", "Input example"), ("Brightness knob A", "Terminal knobs"),
                        ("List knob Push", "Pip-Boy controls")]
    assert uses[19] == [("Brightness knob B", "Terminal knobs")]
    assert sum(1 for v in uses.values() for _, s in v if s == "Terminal knobs") == 4
    assert cp.parse_expander_uses(pins_doc(INPUTS, KNOBS, CONTROLS)) == cp.parse_expander_uses(
        pins_doc(INPUTS, CONTROLS))


def knob_refused(tmp_path, knobs, needle):
    spec = knob_spec(tmp_path, knobs)
    with pytest.raises(cp.InputError) as err:
        cp.parse_board_support(open(spec, encoding="utf-8").read())
    assert needle in str(err.value)
    pins = tmp_path / "pins.yaml"
    pins.write_text(knob_pi40(), encoding="utf-8")
    assert cp.main(["--pins", str(pins), "--board-support", spec]) == cp.USAGE


def test_knob_table_refuses_half_a_knob(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Brightness knob | B | GPIO 19 |\n", ""), "Brightness knob")
    knob_refused(tmp_path, KNOBS.replace("| Volume knob | A | GPIO 23 |\n", ""), "Volume knob")


def test_knob_table_refuses_another_signal(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Volume knob | B | GPIO 24 |\n",
                                         "| Volume knob | B | GPIO 24 |\n| Volume knob | C | GPIO 5 |\n"),
                 "signal C")


def test_knob_table_refuses_two_a_rows(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Volume knob | B | GPIO 24 |\n",
                                         "| Volume knob | B | GPIO 24 |\n| Volume knob | A | GPIO 5 |\n"),
                 "two rows of signal A")


def test_knob_table_refuses_a_only(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Volume knob | B | GPIO 24 |\n", ""), "no signal B")


def test_knob_table_refuses_a_and_b_on_one_pin(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Volume knob | B | GPIO 24 |", "| Volume knob | B | GPIO 23 |"),
                 "GPIO 23")


def test_knob_table_takes_two_good_knobs():
    uses = cp.parse_board_support(pins_doc(KNOBS))
    assert [u for g in (23, 24, 16, 19) for u in uses[g]] == [
        (KNOB_USES[g], "Terminal knobs") for g in (23, 24, 16, 19)]


def test_knob_table_refuses_a_pin_named_twice(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Brightness knob | B | GPIO 19 |", "| Brightness knob | B | GPIO 23 |"),
                 "GPIO 23")


def test_knob_table_refuses_an_expander_pin(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Brightness knob | B | GPIO 19 |", "| Brightness knob | B | Expander bit 3 |"),
                 "Expander bit 3")


def test_knob_pin_with_another_use_fails(tmp_path):
    spec = knob_spec(tmp_path)
    assert run(tmp_path, knob_pi40(), spec=spec) == (cp.OK, [])
    free = knob_pi40({**KNOB_USES, 19: "free"})
    code, problems = run(tmp_path, free, spec=spec)
    assert code == cp.WRONG_USE
    assert [p.text for p in problems] == [
        "GPIO19 (pin 35): the software uses it as 'Brightness knob B', pins.yaml says 'free'"]
    skips = free.replace("header: pi40", "header: pi40\nignore_sources: [Terminal knobs]")
    assert run(tmp_path, skips, spec=spec) == (cp.OK, [])


def with_ignores(text, *ignores):
    return text.replace("header: pi40", f"header: pi40\nignore_sources: [{', '.join(ignores)}]")


DIAL_23_24 = ("Input example:GPIO23", "Input example:GPIO24")


def test_knob_and_dial_share_two_pins(tmp_path):
    spec = knob_spec(tmp_path, dials=True)
    # Neither table ignored on a shared pin: the board must choose.
    for use in ("Dial A", "Volume knob A"):
        path = tmp_path / "pins.yaml"
        path.write_text(with_ignores(knob_pi40({**KNOB_USES, 23: use}), "Input example:GPIO16",
                                     "Input example:GPIO24"), encoding="utf-8")
        with pytest.raises(cp.InputError) as err:
            cp.run(str(path), None, spec)
        for needle in ("GPIO23", "Terminal knobs", "Input example", "ignore_sources"):
            assert needle in str(err.value)
        assert cp.main(["--pins", str(path), "--board-support", spec]) == cp.USAGE
    ignored = "header: pi40\nignore_sources: [Input example:GPIO16, Input example:GPIO23, Input example:GPIO24]"
    code, problems = run(tmp_path, knob_pi40({**KNOB_USES, 23: "Dial A"}).replace("header: pi40", ignored),
                         spec=spec)
    assert code == cp.WRONG_USE
    assert [p.text for p in problems] == [
        "GPIO23 (pin 16): the software uses it as 'Volume knob A', pins.yaml says 'Dial A'"]
    assert run(tmp_path, knob_pi40().replace("header: pi40", ignored), spec=spec) == (cp.OK, [])


def test_dial_push_on_a_knob_pin_is_refused(tmp_path):
    spec = knob_spec(tmp_path, dials=True)
    path = tmp_path / "pins.yaml"
    path.write_text(with_ignores(knob_pi40({**KNOB_USES, 16: "Dial push"}), *DIAL_23_24), encoding="utf-8")
    with pytest.raises(cp.InputError) as err:
        cp.run(str(path), None, spec)
    assert "GPIO16" in str(err.value) and "Brightness knob A" in str(err.value)
    assert cp.main(["--pins", str(path), "--board-support", spec]) == cp.USAGE


def test_knob_pin_with_the_dial_ignored_passes(tmp_path):
    spec = knob_spec(tmp_path, dials=True)
    text = with_ignores(knob_pi40(), "Input example:GPIO16", *DIAL_23_24)
    assert run(tmp_path, text, spec=spec) == (cp.OK, [])


def test_knob_pin_ignored_takes_the_other_use(tmp_path):
    spec = knob_spec(tmp_path, dials=True)
    text = with_ignores(knob_pi40({**KNOB_USES, 16: "Dial push"}), "Terminal knobs:GPIO16", *DIAL_23_24)
    assert run(tmp_path, text, spec=spec) == (cp.OK, [])


def test_knob_table_refuses_a_gpio_off_the_header(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Brightness knob | B | GPIO 19 |", "| Brightness knob | B | GPIO 29 |"),
                 "GPIO 29")


def test_knob_table_judges_duplicates_by_number(tmp_path):
    knob_refused(tmp_path, KNOBS.replace("| Brightness knob | B | GPIO 19 |", "| Brightness knob | B | GPIO 023 |"),
                 "GPIO 023")


def test_real_board_support_has_the_terminal_knobs():
    if not os.path.exists(REAL_SPEC):
        if os.environ.get("ROBCO_REQUIRE_BOARD_SUPPORT") == "1":
            pytest.fail("BOARD_SUPPORT.md not found at " + REAL_SPEC)
        pytest.skip("set ROBCO_BOARD_SUPPORT or check out RobCo-Core next to this repository")
    uses = cp.parse_board_support(open(REAL_SPEC, encoding="utf-8").read())
    assert ("Volume knob A", "Terminal knobs") in uses[23]
    assert ("Brightness knob B", "Terminal knobs") in uses[19]


def test_toy2_expander_against_its_netlist(tmp_path):
    import shutil
    import subprocess
    cli = ""
    for path in (os.environ.get("KICAD_CLI", ""), "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
                 shutil.which("kicad-cli") or ""):
        if path and os.path.exists(path):
            cli = path
            break
    if not cli:
        pytest.skip("no kicad-cli")
    out = str(tmp_path / "toy2.net")
    subprocess.run([cli, "sch", "export", "netlist", "-o", out, os.path.join(ROOT, "toy2", "kicad", "toy2.kicad_sch")],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pins = os.path.join(ROOT, "toy2", "spec", "pins.yaml")
    assert cp.load_pins(pins).expander == "U1"
    assert cp.run(pins, out, None) == (cp.OK, [])
