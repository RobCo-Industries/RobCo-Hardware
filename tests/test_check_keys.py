import os
import re

import pytest

import check_keys as ck
from conftest import ROOT, real_kbd_layout

REAL_KEYS = os.path.join(ROOT, "terminal-keyboard", "spec", "keys.yaml")
REAL_SPEC = os.path.join(ROOT, "terminal-keyboard", "spec", "SPEC.md")
# Set ROBCO_KBD_LAYOUT to the real file to check the key map against it.
REAL_LAYOUT = real_kbd_layout()

# Four keys of a library text, with their positions, legends as written in C,
# widths and block rows.
FOUR = [
    (1, 0, 0, '` ~', "1", 1),
    (2, 0, 1, "1 !", "1", 1),
    (12, 1, 1, "Q", "1", 2),
    (13, 1, 2, "W", "1", 2),
]
LINE_55 = '    K(55, "\\\\ |",   KBD_CHAR(\'\\\\\'),           KBD_CHAR(\'|\'),            KBD_NONE) \\'
LINE_63 = '    K(63, "\' \\"",   KBD_CHAR(\'\\\'\'),           KBD_CHAR(\'"\'),            KBD_NONE) \\'


def lib_text(keys=FOUR, rows=2, cols=9, lamp=9, lines=None, board=True):
    """A library text: one K() line per key and the kbd_terminal board."""
    out = ["#define KBD_TERMINAL_KEYS(K) \\"]
    if lines is None:
        lines = [f'    K({k:2d}, "{legend}", KBD_CHAR(0), KBD_NONE, KBD_NONE) \\' for k, _, _, legend, _, _ in keys]
    out += lines
    out.append("    /* end of the list */")
    out += LIB_TABLES
    if board:
        out += ["", "const kbd_board_t kbd_terminal = {", "    .layout = kbd_terminal_layout,",
                f"    .rows = {rows},", f"    .cols = {cols},", f"    .lamp_col = {lamp},", "};"]
    out += LIB_LEGENDS
    return "\n".join(out) + "\n"


# The key table and the legend array, each built from the list, as in the library.
LIB_TABLES = [
    "#define KBD_TERMINAL_ENTRY(n, legend, b, s, l) [(n) - 1] = { (b), (s), (l) },",
    "#define KBD_TERMINAL_LEGEND(n, legend, b, s, l) [(n) - 1] = legend,",
    "const kbd_key_t kbd_terminal_layout[KBD_KEYS] = {", "    KBD_TERMINAL_KEYS(KBD_TERMINAL_ENTRY)", "};",
]
LIB_LEGENDS = ["static const char *const kbd_terminal_legends[KBD_KEYS] = {",
               "    KBD_TERMINAL_KEYS(KBD_TERMINAL_LEGEND)", "};"]


def two_tables(first, second):
    """A library text with two key lists, each in its own table; the board names the second."""
    text = lib_text(first)
    other = ["#define OTHER_KEYS(K) \\"]
    other += [f'    K({k:2d}, "{legend}", KBD_CHAR(0), KBD_NONE, KBD_NONE) \\' for k, _, _, legend, _, _ in second]
    other += ["    /* end */", "const kbd_key_t other_layout[KBD_KEYS] = {",
              "    OTHER_KEYS(KBD_TERMINAL_ENTRY)", "};", "static const char *const other_legends[KBD_KEYS] = {",
              "    OTHER_KEYS(KBD_TERMINAL_LEGEND)", "};", ""]
    text = text.replace("const kbd_board_t", "\n".join(other) + "const kbd_board_t")
    return text.replace(".layout = kbd_terminal_layout", ".layout = other_layout")


def keys_text(keys=FOUR, rows=2, cols=9, lamp=9, units="2", gaps="[0, 0]", drop=()):
    """A keys.yaml text. A key's legend is written between double quotes as given."""
    out = ["# A test key map.", "board: test", "layout: kbd_terminal", f"rows: {rows}", f"cols: {cols}",
           f"lamp_col: {lamp}", f"block_units: {units}", f"block_gaps: {gaps}", "keys:"]
    for k, r, c, legend, w, br in keys:
        fields = [("key", k), ("row", r), ("col", c), ("legend", f'"{legend}"' if legend is not None else None),
                  ("width", w), ("block_row", br)]
        first = True
        for name, val in fields:
            if val is None or (k, name) in drop:
                continue
            out.append(("  - " if first else "    ") + f"{name}: {val}")
            first = False
    return "\n".join(out) + "\n"


def replace(keys, key, **change):
    names = ("key", "row", "col", "legend", "width", "block_row")
    out = []
    for entry in keys:
        if entry[0] == key:
            entry = tuple(change.get(n, v) for n, v in zip(names, entry))
        out.append(entry)
    return out


def run(tmp_path, keys, lib=None):
    kp = tmp_path / "keys.yaml"
    kp.write_text(keys, encoding="utf-8")
    lp = None
    if lib is not None:
        lp = tmp_path / "kbd_terminal.c"
        lp.write_text(lib, encoding="utf-8")
        lp = str(lp)
    return ck.run(str(kp), lp)


def texts(problems):
    return [p.text for p in problems]


def cli(tmp_path, capsys, keys, lib=None):
    kp = tmp_path / "keys.yaml"
    kp.write_text(keys, encoding="utf-8")
    args = ["--keys", str(kp)]
    if lib is not None:
        lp = tmp_path / "kbd_terminal.c"
        lp.write_text(lib, encoding="utf-8")
        args += ["--layout", str(lp)]
    code = ck.main(args)
    out, err = capsys.readouterr()
    return code, out, err, str(kp)


def test_equal_maps_pass(tmp_path, capsys):
    code, out, err, path = cli(tmp_path, capsys, keys_text(), lib_text())
    assert (code, err) == (0, "")
    assert out == f"check_keys: {path}: 4 keys, no difference with the library's layout\n"
    code, out, err, path = cli(tmp_path, capsys, keys_text())
    assert (code, err) == (0, "")
    assert out == f"check_keys: {path}: 4 keys, checked alone\n"


def test_wrong_legend_fails(tmp_path):
    code, problems = run(tmp_path, keys_text(replace(FOUR, 12, legend="DEL")), lib_text())
    assert code == ck.WRONG_LEGEND == 20
    assert texts(problems) == ["key 12: the library's legend is 'Q', keys.yaml says 'DEL'"]


def test_escaped_legends_compare_equal(tmp_path):
    keys = [(55, 5, 4, "\\\\ |", "1", 1), (63, 6, 2, "' \\\"", "1", 1)]
    lib = lib_text(rows=8, lines=[LINE_55, LINE_63])
    k = keys_text(keys, rows=8, units="2", gaps="[0]")
    assert run(tmp_path, k, lib) == (ck.OK, [])
    entries = ck.load_keys(str(tmp_path / "keys.yaml")).keys
    assert [e.legend for e in entries] == ["\\ |", "' \""]
    assert ck.parse_layout(lib, "kbd_terminal")[0] == {55: "\\ |", 63: "' \""}
    # One side decodes \\ and the other spells a lone backslash: they differ.
    bad = keys_text([(55, 5, 4, "\\\\\\\\ |", "1", 1), keys[1]], rows=8, units="2", gaps="[0]")
    code, problems = run(tmp_path, bad, lib)
    assert code == ck.WRONG_LEGEND
    assert texts(problems) == ["key 55: the library's legend is '\\ |', keys.yaml says '\\\\ |'"]
    # A backslash before another character is bad input, in either file.
    for legend in ("\\n", "a\\x"):
        k = keys_text([(55, 5, 4, legend, "1", None)], rows=8, units="2", gaps="[0]")
        try:
            run(tmp_path, k)
        except ck.InputError as exc:
            assert "escape" in str(exc)
        else:
            raise AssertionError("an unknown escape was accepted: " + legend)
    k = keys_text([(55, 5, 4, "a", "1", None)], rows=8, units="2", gaps="[0]")
    try:
        run(tmp_path, k, lib_text([(55, 5, 4, "\\t", "1", None)], rows=8))
    except ck.InputError as exc:
        assert "escape" in str(exc)
    else:
        raise AssertionError("an unknown escape in the library was accepted")


def test_legend_with_a_hash_is_read_whole(tmp_path):
    keys = replace(FOUR, 2, legend="3 #")
    run(tmp_path, keys_text(keys))
    entries = ck.load_keys(str(tmp_path / "keys.yaml")).keys
    assert entries[1].legend == "3 #"
    assert ck.parse_layout(lib_text(keys), "kbd_terminal")[0][2] == "3 #"
    assert run(tmp_path, keys_text(keys), lib_text(keys)) == (ck.OK, [])


def test_missing_and_extra_key_fail(tmp_path):
    code, problems = run(tmp_path, keys_text(FOUR[:3]), lib_text())
    assert code == ck.MISSING_KEY == 21
    assert texts(problems)[0] == "key 13 ('W'): in the library's layout, missing from keys.yaml"
    extra = FOUR + [(14, 1, 3, "E", "1", None)]
    code, problems = run(tmp_path, keys_text(extra), lib_text())
    assert code == ck.MISSING_KEY
    assert texts(problems) == ["key 14 ('E'): in keys.yaml, not in the library's layout"]


def test_row_and_column_must_give_the_key_number(tmp_path):
    code, problems = run(tmp_path, keys_text(replace(FOUR, 12, col=2)))
    assert code == ck.WRONG_POSITION == 22
    assert texts(problems) == ["key 12 ('Q'): row 1 and column 2 give key 13",
                               "row 1, column 2 holds key 12 ('Q') and key 13 ('W')"]
    assert [p.code for p in problems] == [22, ck.SHARED_POSITION]
    assert ck.SHARED_POSITION == 23


def test_matrix_must_follow_the_library(tmp_path):
    code, problems = run(tmp_path, keys_text(rows=1), lib_text())
    assert code == ck.WRONG_MATRIX == 24
    assert "rows: the library's kbd_terminal has 2, keys.yaml says 1" in texts(problems)
    code, problems = run(tmp_path, keys_text(cols=8, lamp=9), lib_text())
    assert code == ck.WRONG_MATRIX
    assert texts(problems) == ["cols: the library's kbd_terminal has 9, keys.yaml says 8"]
    code, problems = run(tmp_path, keys_text(cols=8, lamp=8), lib_text(cols=8))
    assert code == ck.WRONG_MATRIX
    assert texts(problems) == ["lamp_col: the library's kbd_terminal has 9, keys.yaml says 8"]
    outside = sorted(FOUR + [(10, 0, 9, "X", "1", None)])
    code, problems = run(tmp_path, keys_text(outside))
    assert code == ck.WRONG_MATRIX
    assert texts(problems) == ["key 10 ('X'): column 9 is outside the matrix of 2 rows and 9 columns"]
    low = FOUR + [(21, 2, 0, "LOCK", "1", None)]
    code, problems = run(tmp_path, keys_text(low))
    assert texts(problems) == ["key 21 ('LOCK'): row 2 is outside the matrix of 2 rows and 9 columns"]
    code, problems = run(tmp_path, keys_text(lamp=8))
    assert code == ck.WRONG_MATRIX
    assert texts(problems) == ["lamp column 8 is inside the matrix of 9 columns"]
    code, problems = run(tmp_path, keys_text(lamp=10))
    assert texts(problems) == ["lamp column 10 is past the chip's 10 columns"]
    code, problems = run(tmp_path, keys_text(rows=9))
    assert texts(problems) == ["rows: 9 is more than the chip's 8 rows"]
    code, problems = run(tmp_path, keys_text(cols=11, lamp=9))
    assert "cols: 11 is more than the chip's 10 columns" in texts(problems)


def test_widths_add_up_in_each_block_row(tmp_path):
    code, problems = run(tmp_path, keys_text(replace(FOUR, 13, width="3")))
    assert code == ck.WRONG_WIDTH == 25
    assert texts(problems) == ["key 13 ('W'): width 3 is no key width",
                               "block row 2: the widths and the gap add up to 4, not 2"]
    code, problems = run(tmp_path, keys_text(replace(FOUR, 2, width="1.5")))
    assert texts(problems) == ["block row 1: the widths and the gap add up to 2.5, not 2"]
    code, problems = run(tmp_path, keys_text(gaps="[0, 0, 0]"))
    assert texts(problems) == ["block row 3 has no key"]
    # A row with its gap passes: 1 + 2.25 and 1 + 1 + 1.25 both make 3.25.
    keys = replace(FOUR, 2, width="2.25")
    assert run(tmp_path, keys_text(keys, units="3.25", gaps="[0, 1.25]")) == (ck.OK, [])


def test_lowest_code_wins(tmp_path):
    keys = replace(replace(FOUR, 12, legend="DEL"), 13, width="3")
    code, problems = run(tmp_path, keys_text(keys), lib_text())
    assert code == ck.WRONG_LEGEND
    assert sorted(p.code for p in problems) == [20, 25, 25]


def _bad(tmp_path, keys, lib=None):
    try:
        run(tmp_path, keys, lib)
    except ck.InputError as exc:
        return str(exc)
    raise AssertionError("bad input was accepted")


def test_bad_input_is_exit_code_2(tmp_path, capsys):
    assert "listed twice" in _bad(tmp_path, keys_text(FOUR + [FOUR[3]]))
    assert "no 'width'" in _bad(tmp_path, keys_text(drop=[(12, "width")]))
    assert "double quotes" in _bad(tmp_path, keys_text().replace('"Q"', "Q"))
    assert "no number" in _bad(tmp_path, keys_text(replace(FOUR, 12, row="one")))
    assert "no number" in _bad(tmp_path, keys_text(replace(FOUR, 12, width="-1")))
    assert "rising order" in _bad(tmp_path, keys_text([FOUR[1], FOUR[0]] + FOUR[2:]))
    assert "outside 1 to 80" in _bad(tmp_path, keys_text(FOUR + [(81, 8, 0, "Z", "1", None)]))
    assert "listed twice" in _bad(tmp_path, keys_text(), lib_text(FOUR + [FOUR[3]]))
    assert "block_row 3" in _bad(tmp_path, keys_text(replace(FOUR, 12, block_row=3)))
    two = lib_text(lines=['    K( 1, "` ~", KBD_NONE, KBD_NONE, KBD_NONE) K( 2, "1 !", KBD_NONE, KBD_NONE, KBD_NONE) \\'])
    assert "two keys on one line" in _bad(tmp_path, keys_text(), two)
    assert "kbd_terminal" in _bad(tmp_path, keys_text(), lib_text(board=False))
    assert "no key line" in _bad(tmp_path, keys_text(), lib_text(lines=[]))
    assert "form" in _bad(tmp_path, keys_text(), lib_text(lines=["    K(1, Q, KBD_NONE) \\"]))
    assert ".lamp_col" in _bad(tmp_path, keys_text(), lib_text().replace("    .lamp_col = 9,\n", ""))
    code, out, err, _ = cli(tmp_path, capsys, keys_text(FOUR + [FOUR[3]]))
    assert code == 2 and out == ""
    assert err.startswith("check_keys: error: ")
    assert ck.main(["--keys", str(tmp_path / "missing.yaml")]) == 2


# The widths and block rows of the terminal keyboard, written out by hand.
REAL_WIDTHS = {45: "2", 47: "2", 48: "2", 49: "2", 56: "2", 11: "1.5", 55: "1.5", 21: "1.75",
               31: "2.25", 64: "2.25", 73: "2.75", 65: "1.25", 66: "1.25", 74: "1.25", 75: "1.25",
               76: "1.25", 77: "1.25", 67: "6.25"}
REAL_BLOCK_ROWS = {
    1: [1, 2, 3, 4, 5, 6, 7, 8, 9, 41, 42, 43, 44, 45],
    2: [11, 12, 13, 14, 15, 16, 17, 18, 19, 51, 52, 53, 54, 55],
    3: [21, 22, 23, 24, 25, 26, 27, 28, 29, 61, 62, 63, 64],
    4: [31, 32, 33, 34, 35, 36, 37, 38, 39, 71, 72, 73],
    5: [65, 66, 67, 74, 75, 76, 77],
}


def test_real_key_map_alone():
    assert ck.run(REAL_KEYS, None) == (ck.OK, [])
    km = ck.load_keys(REAL_KEYS)
    assert len(km.keys) == 65
    assert (km.rows, km.cols, km.lamp_col) == (8, 9, 9)
    assert {e.key: e.width for e in km.keys} == {
        e.key: ck.Decimal(REAL_WIDTHS.get(e.key, "1")) for e in km.keys}
    rows = {}
    for e in km.keys:
        if e.block_row is not None:
            rows.setdefault(e.block_row, []).append(e.key)
    assert rows == REAL_BLOCK_ROWS
    assert sorted(e.key for e in km.keys if e.block_row is None) == [46, 47, 48, 49, 56]


def test_real_key_map_against_the_library():
    if not os.path.exists(REAL_LAYOUT):
        # CI sets ROBCO_REQUIRE_KBD_LAYOUT=1: a missing file fails there.
        if os.environ.get("ROBCO_REQUIRE_KBD_LAYOUT") == "1":
            pytest.fail("kbd_terminal.c not found at " + REAL_LAYOUT)
        pytest.skip("set ROBCO_KBD_LAYOUT or check out RobCo-Core next to this repository")
    assert ck.run(REAL_KEYS, REAL_LAYOUT) == (ck.OK, [])


def test_spec_counts_follow_the_key_map():
    text = open(REAL_SPEC, encoding="utf-8").read()
    section = text.split("## 7. Bill of materials", 1)[1].split("\n## ", 1)[0]
    count = len(ck.load_keys(REAL_KEYS).keys)
    for first in ("SW1", "D1"):
        rows = [l for l in section.splitlines() if re.match(r"\|\s*" + first + r"\b", l)]
        assert len(rows) == 1, first
        assert rows[0].split("|")[2].strip() == str(count), rows[0]


def test_board_naming_another_table_is_bad_input(tmp_path):
    lib = lib_text().replace(".layout = kbd_terminal_layout", ".layout = spare_layout")
    assert "spare_layout" in _bad(tmp_path, keys_text(), lib)
    lib = lib_text().replace("    .layout = kbd_terminal_layout,\n", "")
    assert ".layout" in _bad(tmp_path, keys_text(), lib)


def test_the_board_s_table_is_the_one_compared(tmp_path):
    second = replace(FOUR, 12, legend="DEL")
    code, problems = run(tmp_path, keys_text(), two_tables(FOUR, second))
    assert code == ck.WRONG_LEGEND
    assert texts(problems) == ["key 12: the library's legend is 'DEL', keys.yaml says 'Q'"]
    assert run(tmp_path, keys_text(second), two_tables(FOUR, second)) == (ck.OK, [])


def test_no_board_initializer_is_bad_input(tmp_path):
    assert "kbd_terminal" in _bad(tmp_path, keys_text(), lib_text(board=False))
    lib = lib_text().replace("const kbd_board_t kbd_terminal = {", "extern const kbd_board_t kbd_terminal;\nint x = {")
    assert "kbd_terminal" in _bad(tmp_path, keys_text(), lib)


def test_legends_must_come_from_the_same_list(tmp_path):
    lib = lib_text().replace("KBD_TERMINAL_KEYS(KBD_TERMINAL_LEGEND)", "SPARE_KEYS(KBD_TERMINAL_LEGEND)")
    assert "legend" in _bad(tmp_path, keys_text(), lib)
    lib = lib_text().replace("[(n) - 1] = legend,", "[(n) - 1] = \"?\",")
    assert "legend" in _bad(tmp_path, keys_text(), lib)


UNRELATED_STRINGS = ["static const char *const kbd_terminal_names[2] = {", '    "one", "two",', "};", ""]


def test_unrelated_string_array_before_the_legends_is_skipped(tmp_path):
    lib = lib_text().replace("static const char *const kbd_terminal_legends",
                             "\n".join(UNRELATED_STRINGS) + "static const char *const kbd_terminal_legends")
    assert run(tmp_path, keys_text(), lib) == (ck.OK, [])


def test_unrelated_string_array_after_the_legends_is_skipped(tmp_path):
    lib = lib_text() + "\n".join(UNRELATED_STRINGS) + "extern const char *const kbd_terminal_names[2];\n"
    assert run(tmp_path, keys_text(), lib) == (ck.OK, [])


def test_unrelated_key_table_is_skipped(tmp_path):
    spare = ["const kbd_key_t spare_layout[KBD_KEYS] = {", "    [0] = { KBD_NONE, KBD_NONE, KBD_NONE },", "};", ""]
    lib = lib_text().replace("const kbd_board_t", "\n".join(spare) + "const kbd_board_t")
    assert run(tmp_path, keys_text(), lib) == (ck.OK, [])


def test_unrelated_board_is_skipped(tmp_path):
    spare = ["const kbd_board_t kbd_spare = {", "    .layout = spare_layout,", "    .rows = 1,", "};", ""]
    lib = lib_text() + "\n".join(spare)
    assert run(tmp_path, keys_text(), lib) == (ck.OK, [])


def test_legend_array_must_be_found_once(tmp_path):
    lib = lib_text().replace("\n".join(LIB_LEGENDS), "\n".join(UNRELATED_STRINGS))
    assert "no legend array" in _bad(tmp_path, keys_text(), lib)
    twice = "\n".join(LIB_LEGENDS).replace("kbd_terminal_legends", "kbd_terminal_legends_2")
    assert "more than one legend array" in _bad(tmp_path, keys_text(), lib_text() + twice + "\n")


def test_real_library_names_the_compared_table():
    if not os.path.exists(REAL_LAYOUT):
        pytest.skip("set ROBCO_KBD_LAYOUT or check out RobCo-Core next to this repository")
    text = open(REAL_LAYOUT, encoding="utf-8").read()
    legends, board = ck.parse_layout(text, "kbd_terminal")
    assert len(legends) == 65 and board == {"rows": 8, "cols": 9, "lamp_col": 9}
