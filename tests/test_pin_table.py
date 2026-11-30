"""The pin table in a spec equals the one generated from its pins.yaml."""

import os

import pytest

import check_pins as cp
import gen_pin_table as gpt
from conftest import ROOT, real_board_support

TC = os.path.join(ROOT, "terminal-controller", "spec")
PINS = os.path.join(TC, "pins.yaml")
DOC = os.path.join(TC, "SPEC.md")
PB = os.path.join(ROOT, "pipboy-hat", "spec")
PB_PINS = os.path.join(PB, "pins.yaml")
PB_DOC = os.path.join(PB, "SPEC.md")
REAL_SPEC = real_board_support()


def test_spec_table_matches_pins_yaml():
    assert gpt.main(["--check", PINS, DOC]) == 0


def test_changed_pin_fails_the_check(tmp_path):
    text = open(PINS, encoding="utf-8").read().replace("net: BTN_UP", "net: BTN_DOWN", 1)
    bad = tmp_path / "pins.yaml"
    bad.write_text(text, encoding="utf-8")
    assert gpt.main(["--check", str(bad), DOC]) == 1


def test_write_then_check(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# x\n\n<!-- pin-table:start -->\nold\n<!-- pin-table:end -->\n\ntail\n", encoding="utf-8")
    assert gpt.main(["--check", PINS, str(doc)]) == 1
    assert gpt.main([PINS, str(doc)]) == 0
    text = doc.read_text(encoding="utf-8")
    assert "old" not in text and text.endswith("<!-- pin-table:end -->\n\ntail\n")
    assert "| 40 | GPIO 21 | `GPIO21` |" in text
    assert gpt.main(["--check", PINS, str(doc)]) == 0


def test_missing_markers_fail(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# no markers\n", encoding="utf-8")
    assert gpt.main(["--check", PINS, str(doc)]) == 2


def test_not_connected_and_pipe_cells():
    body = gpt.table("pins:\n  - pin: 19\n    net: NC\n    use: a|b\n    source: s\n")
    assert body.splitlines()[2] == "| 19 |  | not connected | a\\|b (s) |  |  |"


def test_terminal_controller_map_is_complete():
    pm = cp.load_pins(PINS)
    assert pm.header == "pi40" and sorted(e.pin for e in pm.pins) == list(range(1, 41))
    assert cp.check_software(pm, {}) == []  # every name matches the Pi pin


def test_terminal_controller_carries_the_knobs():
    pm = cp.load_pins(PINS)
    by_gpio = {e.gpio: e for e in pm.pins if e.gpio is not None}
    knobs = {23: "Volume knob A", 24: "Volume knob B", 16: "Brightness knob A", 19: "Brightness knob B"}
    assert {g: (by_gpio[g].use, by_gpio[g].net) for g in knobs} == {g: (u, f"GPIO{g}") for g, u in knobs.items()}
    for g in (16, 23, 24):
        assert f"Input example:GPIO{g}" in pm.ignore


def test_terminal_controller_against_real_board_support():
    if not os.path.exists(REAL_SPEC):
        if os.environ.get("ROBCO_REQUIRE_BOARD_SUPPORT") == "1":
            pytest.fail("BOARD_SUPPORT.md not found at " + REAL_SPEC)
        pytest.skip("set ROBCO_BOARD_SUPPORT or check out RobCo-Core next to this repository")
    assert cp.run(PINS, None, REAL_SPEC) == (cp.OK, [])


def test_pipboy_table_matches_pins_yaml():
    assert gpt.main(["--check", PB_PINS, PB_DOC]) == 0


def test_pipboy_changed_pin_fails_the_check(tmp_path):
    text = open(PB_PINS, encoding="utf-8").read().replace("net: TFT_DC", "net: TFT_RESET", 1)
    bad = tmp_path / "pins.yaml"
    bad.write_text(text, encoding="utf-8")
    assert gpt.main(["--check", str(bad), PB_DOC]) == 1


def test_pipboy_map_is_complete_and_ignores_the_input_example_and_the_knobs():
    pm = cp.load_pins(PB_PINS)
    assert pm.header == "pi40" and sorted(e.pin for e in pm.pins) == list(range(1, 41))
    assert pm.ignore == ["Input example", "Terminal knobs"]
    assert cp.check_software(pm, {}) == []
    assert (pm.expander, pm.expander_address) == ("U6", 0x20)
    assert sorted(x.bit for x in pm.expander_pins) == list(range(8))
    assert {e.gpio: e.net for e in pm.pins}[23] == "LIST_A"


def test_pipboy_against_real_board_support():
    if not os.path.exists(REAL_SPEC):
        if os.environ.get("ROBCO_REQUIRE_BOARD_SUPPORT") == "1":
            pytest.fail("BOARD_SUPPORT.md not found at " + REAL_SPEC)
        pytest.skip("set ROBCO_BOARD_SUPPORT or check out RobCo-Core next to this repository")
    assert cp.run(PB_PINS, None, REAL_SPEC) == (cp.OK, [])
    uses = cp.parse_board_support(open(REAL_SPEC, encoding="utf-8").read())
    by_gpio = {e.gpio: e for e in cp.load_pins(PB_PINS).pins if e.gpio is not None}
    # The display defaults reach the panel socket.
    assert ("TFT D/C", "SPI display") in uses[25] and by_gpio[25].net == "TFT_DC"
    assert ("TFT RESET", "SPI display") in uses[4] and by_gpio[4].net == "TFT_RESET"


TOY2_PINS = os.path.join(ROOT, "toy2", "spec", "pins.yaml")
EXP_MARKERS = "<!-- expander-table:start -->\nold\n<!-- expander-table:end -->\n"


def test_expander_table_written_and_checked(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# x\n\n<!-- pin-table:start -->\n<!-- pin-table:end -->\n\n" + EXP_MARKERS + "\ntail\n",
                   encoding="utf-8")
    assert gpt.main(["--check", TOY2_PINS, str(doc)]) == 1
    assert gpt.main([TOY2_PINS, str(doc)]) == 0
    text = doc.read_text(encoding="utf-8")
    assert "old" not in text and text.endswith("<!-- expander-table:end -->\n\ntail\n")
    assert "| Bit | Chip pin | Net | Software use (source) | This board connects | Status |" in text
    assert "| 4 | 9 | `X0.4` | toy output 4 (toy test circuit) |  |  |" in text
    assert gpt.main(["--check", TOY2_PINS, str(doc)]) == 0


def test_expander_table_needs_block_and_markers(tmp_path, capsys):
    doc = tmp_path / "doc.md"
    doc.write_text("<!-- pin-table:start -->\n<!-- pin-table:end -->\n", encoding="utf-8")
    for args in (["--check", TOY2_PINS, str(doc)], [TOY2_PINS, str(doc)]):
        assert gpt.main(args) == 2
        assert "expander" in capsys.readouterr().err
    doc.write_text("<!-- pin-table:start -->\n<!-- pin-table:end -->\n" + EXP_MARKERS, encoding="utf-8")
    for args in (["--check", PINS, str(doc)], [PINS, str(doc)]):
        assert gpt.main(args) == 2
        assert "no expander" in capsys.readouterr().err


def test_expander_bit_out_of_range_is_bad_input(tmp_path, capsys):
    pins = tmp_path / "pins.yaml"
    pins.write_text(open(TOY2_PINS, encoding="utf-8").read().replace("bit: 7", "bit: 8"), encoding="utf-8")
    doc = tmp_path / "doc.md"
    doc.write_text("<!-- pin-table:start -->\n<!-- pin-table:end -->\n" + EXP_MARKERS, encoding="utf-8")
    for args in (["--check", str(pins), str(doc)], [str(pins), str(doc)]):
        assert gpt.main(args) == 2
        assert "expander bit '8' is not 0 to 7" in capsys.readouterr().err


@pytest.mark.parametrize("line", ["expander: U1\n", "expander_address: 0x20\n"])
def test_expander_missing_key_is_bad_input(tmp_path, capsys, line):
    pins = tmp_path / "pins.yaml"
    pins.write_text(open(TOY2_PINS, encoding="utf-8").read().replace(line, ""), encoding="utf-8")
    doc = tmp_path / "doc.md"
    doc.write_text("<!-- pin-table:start -->\n<!-- pin-table:end -->\n", encoding="utf-8")
    missing = line.split(":")[0]
    for args in (["--check", str(pins), str(doc)], [str(pins), str(doc)]):
        assert gpt.main(args) == 2
        assert f"the expander needs all three keys, missing {missing}" in capsys.readouterr().err
