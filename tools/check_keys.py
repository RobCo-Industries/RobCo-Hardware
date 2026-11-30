#!/usr/bin/env python3
"""Check a keyboard board's key map, alone and against the software's layout.

    check_keys.py --keys <board>/spec/keys.yaml [--layout <RobCo-Core>/src/lib/kbd_terminal.c]

`keys.yaml` gives the matrix the board wires, `rows`, `cols` and `lamp_col`,
the main block of keys, `block_units` and `block_gaps`, and one entry per key
under `keys`: `key`, `row`, `col`, `legend`, `width` and, for a key of the
main block, `block_row`. A comment is a whole line that starts with `#`. A
legend stands in double quotes, with the two escapes `\\\\` and `\\"`.

The check always reads the key map alone:
- the chip's key number rule: `key = row * 10 + col + 1`,
- no two keys on one row and column,
- each key inside the matrix of `rows` and `cols`, `rows` at most the chip's
  8 and `cols` at most its 10, and the lamp column at or past `cols` and at
  most 9, the chip's last column,
- each width one of the stock key footprint widths, each block row with at
  least one key, and the widths of each block row plus its gap equal to
  `block_units`, added up exactly.

With `--layout` it also reads the library's layout file. The board is
`const kbd_board_t <layout> = { ... }`, with `.layout`, `.rows`, `.cols` and
`.lamp_col`. `.layout` names the key table the keyboard uses. That table must
be `const kbd_key_t <table>[...] = { <LIST>(<ENTRY>) };`, and the check reads
the keys of that list only: the `#define <LIST>(K)` line and the continued
lines after it. Each of those lines that starts with `K(` holds one key:
`K(<number>, "<legend>", ...)`. The legend array is the one array of
`char *const` built as `{ <LIST>(<LEGEND>) }` from the same list, with a
macro that stores each key's legend at its number minus 1. The check skips
any other table, board, array or macro of the file. So
what the check compares is what the board uses. The check compares the keys,
their legends and the three numbers. Both sides
decode the two escapes before they compare. It reads nothing else of a key
line: what a key sends is the software's business.

Exit codes. With several kinds of difference, the lowest code wins.
    0   no difference
    2   bad arguments or unreadable input: a missing file, field or top-level
        key, a legend not in double quotes or with another escape, a number
        that is no number, a key out of 1 to 80, listed twice or out of
        rising order, a block_row with no gap in block_gaps, a library line
        that starts with K( and does not hold one key, a library with no key
        line, or without its board or one of the board's four fields, a
        board whose .layout names no table built from one key list, or a
        list with no legend array built from it
    20  a key has another legend than the library's
    21  a key is in one of keys.yaml and the library and not in the other
    22  a key's row and column do not give its number
    23  two keys sit on one row and column
    24  a key outside the matrix, a lamp column inside it or past the chip,
        a matrix larger than the chip, or rows, cols or lamp_col other than
        the library's board
    25  a width that is no key width, a block row with no key, or a block
        row whose widths and gap do not add up to block_units

Runs on Python 3.9 or later, with the standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

OK = 0
USAGE = 2
WRONG_LEGEND = 20
MISSING_KEY = 21
WRONG_POSITION = 22
SHARED_POSITION = 23
WRONG_MATRIX = 24
WRONG_WIDTH = 25

# The TCA8418 scans at most 8 rows and 10 columns. The key of row r and
# column c has the number r * 10 + c + 1, from 1 to 80, as in RobCo-Core
# include/robco/kbd.h. The 10 is the chip's count of column pins.
CHIP_ROWS = 8
CHIP_COLS = 10
CHIP_KEYS = CHIP_ROWS * CHIP_COLS

# Key widths in key units: those of the stock KiCad footprints
# Button_Switch_Keyboard:SW_Cherry_MX_<w>u_PCB and _Plate.
KEY_WIDTHS = tuple(Decimal(w) for w in ("1.00", "1.25", "1.50", "1.75", "2.00", "2.25", "2.75", "6.25"))

TOP_KEYS = ("board", "layout", "rows", "cols", "lamp_col", "block_units", "block_gaps", "keys")
KEY_FIELDS = ("key", "row", "col", "legend", "width")
OPTIONAL_FIELDS = ("block_row",)

INT = re.compile(r"\d+")
DECIMAL = re.compile(r"\d+(?:\.\d+)?")
QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')
# The form of one key line, as the library's own tool test reads it.
KEY_LINE = re.compile(r'^\s*K\(\s*(\d+),\s*"((?:[^"\\]|\\.)*)",[^\n]*\)\s*\\$')


class Problem:
    def __init__(self, code: int, text: str):
        self.code = code
        self.text = text

    def __repr__(self) -> str:
        return f"Problem({self.code}, {self.text!r})"


class InputError(Exception):
    pass


def decode_legend(text: str, where: str) -> str:
    """Decode the two escapes \\\\ and \\". Any other backslash is bad input."""
    out = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            nxt = text[i + 1] if i + 1 < len(text) else ""
            if nxt not in ("\\", '"'):
                raise InputError(f"{where}: legend {text!r} holds an escape other than \\\\ and \\\"")
            out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _int(text: str, where: str) -> int:
    if not INT.fullmatch(text):
        raise InputError(f"{where}: {text!r} is no number")
    return int(text)


def _decimal(text: str, where: str) -> Decimal:
    if not DECIMAL.fullmatch(text):
        raise InputError(f"{where}: {text!r} is no number")
    return Decimal(text)


def _show(d: Decimal) -> str:
    return format(d.normalize(), "f")


# ---------------------------------------------------------------------------
# keys.yaml: a small YAML subset of its own. No comment follows a value,
# because a legend may hold "#".


class KeyEntry:
    def __init__(self, key: int, row: int, col: int, legend: str, width: Decimal, block_row: Optional[int]):
        self.key, self.row, self.col, self.legend = key, row, col, legend
        self.width, self.block_row = width, block_row

    def name(self) -> str:
        return f"key {self.key} ('{self.legend}')"


class KeyMap:
    def __init__(self, layout: str, rows: int, cols: int, lamp_col: int, block_units: Decimal,
                 block_gaps: List[Decimal], keys: List[KeyEntry]):
        self.layout, self.rows, self.cols, self.lamp_col = layout, rows, cols, lamp_col
        self.block_units, self.block_gaps, self.keys = block_units, block_gaps, keys


def _split(body: str, where: str) -> Tuple[str, str]:
    key, sep, val = body.partition(":")
    if not sep or not key.strip():
        raise InputError(f"{where}: expected 'key: value'")
    return key.strip(), val.strip()


def parse_keys_yaml(text: str, path: str) -> Tuple[Dict[str, str], List[Dict[str, Tuple[int, str]]]]:
    """Top-level raw values and the raw fields of each key entry, with their line numbers."""
    top: Dict[str, str] = {}
    entries: List[Dict[str, Tuple[int, str]]] = []
    in_keys = False
    current: Optional[Dict[str, Tuple[int, str]]] = None
    for n, raw in enumerate(text.splitlines(), start=1):
        where = f"{path}: line {n}"
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if "\t" in raw:
            raise InputError(f"{where}: tab character")
        indent = len(raw) - len(raw.lstrip())
        body = raw.strip()
        if indent == 0:
            key, val = _split(body, where)
            if key not in TOP_KEYS:
                raise InputError(f"{where}: unknown top-level key '{key}'")
            if key in top:
                raise InputError(f"{where}: '{key}' is given twice")
            top[key] = val
            in_keys = key == "keys"
            if in_keys and val:
                raise InputError(f"{where}: 'keys' takes a list on the lines below it")
            current = None
            continue
        if not in_keys:
            raise InputError(f"{where}: unexpected indent")
        if body.startswith("- "):
            current = {}
            entries.append(current)
            body = body[2:].strip()
        elif body == "-":
            raise InputError(f"{where}: empty list item")
        if current is None:
            raise InputError(f"{where}: list item expected")
        field, val = _split(body, where)
        if field not in KEY_FIELDS + OPTIONAL_FIELDS:
            raise InputError(f"{where}: unknown field '{field}'")
        if field in current:
            raise InputError(f"{where}: '{field}' is given twice in one entry")
        current[field] = (n, val)
    return top, entries


def load_keys(path: str) -> KeyMap:
    with open(path, encoding="utf-8") as fh:
        top, raw_entries = parse_keys_yaml(fh.read(), path)
    for key in TOP_KEYS:
        if key not in top:
            raise InputError(f"{path}: missing '{key}'")
    layout = top["layout"]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", layout):
        raise InputError(f"{path}: layout {layout!r} is no C name")
    rows = _int(top["rows"], f"{path}: rows")
    cols = _int(top["cols"], f"{path}: cols")
    lamp_col = _int(top["lamp_col"], f"{path}: lamp_col")
    block_units = _decimal(top["block_units"], f"{path}: block_units")
    gaps_text = top["block_gaps"]
    if not (gaps_text.startswith("[") and gaps_text.endswith("]")):
        raise InputError(f"{path}: block_gaps must be a list such as [0, 1.25]")
    inner = gaps_text[1:-1].strip()
    if not inner:
        raise InputError(f"{path}: block_gaps is empty")
    block_gaps = [_decimal(x.strip(), f"{path}: block_gaps") for x in inner.split(",")]
    if not raw_entries:
        raise InputError(f"{path}: 'keys' lists no key")
    keys: List[KeyEntry] = []
    seen = set()
    for raw in raw_entries:
        first = min(n for n, _ in raw.values())
        where = f"{path}: line {first}"
        for field in KEY_FIELDS:
            if field not in raw:
                raise InputError(f"{where}: a key entry has no '{field}'")
        key = _int(raw["key"][1], f"{where}: key")
        if not 1 <= key <= CHIP_KEYS:
            raise InputError(f"{where}: key {key} is outside 1 to {CHIP_KEYS}")
        if key in seen:
            raise InputError(f"{where}: key {key} is listed twice")
        if keys and key < keys[-1].key:
            raise InputError(f"{where}: key {key} comes after key {keys[-1].key}: list the keys in rising order")
        seen.add(key)
        row = _int(raw["row"][1], f"{where}: row")
        col = _int(raw["col"][1], f"{where}: col")
        m = QUOTED.fullmatch(raw["legend"][1])
        if not m:
            raise InputError(f"{where}: the legend of key {key} must stand in double quotes, "
                             "with the escapes \\\\ and \\\" only")
        legend = decode_legend(m.group(1), f"{where}: key {key}")
        width = _decimal(raw["width"][1], f"{where}: width")
        block_row = None
        if "block_row" in raw:
            block_row = _int(raw["block_row"][1], f"{where}: block_row")
            if not 1 <= block_row <= len(block_gaps):
                raise InputError(f"{where}: block_row {block_row} of key {key} has no gap in block_gaps, "
                                 f"which lists rows 1 to {len(block_gaps)}")
        keys.append(KeyEntry(key, row, col, legend, width, block_row))
    return KeyMap(layout, rows, cols, lamp_col, block_units, block_gaps, keys)


# ---------------------------------------------------------------------------
# The library's layout file.


C_NAME = r"[A-Za-z_][A-Za-z0-9_]*"


def _array_list(text: str, ctype: str, name: str, what: str) -> Tuple[str, str]:
    """The list macro and the entry macro an array is built from: `<ctype> <name>[...] = { LIST(ENTRY) };`."""
    decls = re.findall(r"\b" + ctype + r"\s+" + re.escape(name) + r"\s*\[[^\]]*\]\s*=\s*\{(.*?)\};", text, re.S)
    if len(decls) != 1:
        found = "no" if not decls else "more than one"
        raise InputError(f"the layout file has {found} {what} '{name}' with an initializer")
    m = re.fullmatch(r"\s*(" + C_NAME + r")\s*\(\s*(" + C_NAME + r")\s*\)\s*", decls[0])
    if not m:
        raise InputError(f"the {what} '{name}' is not built as {{ <LIST>(<ENTRY>) }} from one key list")
    return m.group(1), m.group(2)


def _macro(text: str, name: str) -> Tuple[List[str], str]:
    """The parameters and the body of a one-line `#define NAME(a, b, ...) body`."""
    found = re.findall(r"^[ \t]*#[ \t]*define[ \t]+" + re.escape(name) + r"\(([^)]*)\)[ \t]*(.*)$", text, re.M)
    if len(found) != 1:
        raise InputError(f"the layout file defines the macro {name} {'no' if not found else 'more than one'} time")
    return [p.strip() for p in found[0][0].split(",")], found[0][1].strip()


def parse_layout(text: str, layout: str) -> Tuple[Dict[int, str], Dict[str, int]]:
    """The legend of each key number, and the board's rows, cols and lamp_col.

    The keys are those of the list the board's own table is built from, and
    the legends must come from that same list."""
    boards = re.findall(r"const\s+kbd_board_t\s+" + re.escape(layout) + r"\s*=\s*\{(.*?)\};", text, re.S)
    if len(boards) != 1:
        found = "no" if not boards else "more than one"
        raise InputError(f"the layout file has {found} 'const kbd_board_t {layout} = {{'")
    fields: Dict[str, str] = {}
    for field in ("layout", "rows", "cols", "lamp_col"):
        found = re.findall(r"\.\s*" + field + r"\s*=\s*([^,}\s]+)\s*[,}]", boards[0])
        if len(found) != 1:
            raise InputError(f"the board {layout} gives .{field} {'no' if not found else 'more than one'} time")
        fields[field] = found[0]
    table = fields["layout"]
    if not re.fullmatch(C_NAME, table):
        raise InputError(f"the board {layout}: .layout {table!r} is no table name")
    key_list, _ = _array_list(text, "kbd_key_t", table, "key table")
    # The legends: an array built from the same list, with a macro that stores
    # each key's legend at index key - 1. An array of strings built otherwise
    # is none of the check's business.
    users = []
    for body in re.findall(r"\bchar\s*\*\s*const\s+" + C_NAME + r"\s*\[[^\]]*\]\s*=\s*\{(.*?)\};", text, re.S):
        m = re.fullmatch(r"\s*(" + C_NAME + r")\s*\(\s*(" + C_NAME + r")\s*\)\s*", body)
        if m and m.group(1) == key_list:
            users.append(m.group(2))
    if len(users) != 1:
        raise InputError(f"the layout file has {'no' if not users else 'more than one'} legend array "
                         f"built from {key_list}, the list of the board's table {table}")
    params, body = _macro(text, users[0])
    if len(params) < 2 or re.sub(r"\s", "", body) != f"[({params[0]})-1]={params[1]},":
        raise InputError(f"the legend macro {users[0]} does not store each key's legend at its number minus 1")
    # The key lines of that list: its #define and the continued lines after it.
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines)
              if re.match(r"\s*#\s*define\s+" + re.escape(key_list) + r"\(\s*" + C_NAME + r"\s*\)", line)]
    if len(starts) != 1:
        raise InputError(f"the layout file defines the key list {key_list} {'no' if not starts else 'more than one'} time")
    legends: Dict[int, str] = {}
    i = starts[0]
    while lines[i].rstrip().endswith("\\") and i + 1 < len(lines):
        i += 1
        line = lines[i]
        if not line.lstrip().startswith("K("):
            continue
        where = f"layout line {i + 1}"
        if line.count("K(") != 1:
            raise InputError(f"{where}: two keys on one line")
        m = KEY_LINE.match(line)
        if not m:
            raise InputError(f"{where}: not in the form K(<number>, \"<legend>\", ...) \\")
        key = int(m.group(1))
        if not 1 <= key <= CHIP_KEYS:
            raise InputError(f"{where}: key {key} is outside 1 to {CHIP_KEYS}")
        if key in legends:
            raise InputError(f"{where}: key {key} is listed twice")
        legends[key] = decode_legend(m.group(2), f"{where}: key {key}")
    if not legends:
        raise InputError(f"the key list {key_list} has no key line")
    board = {f: _int(fields[f], f"the board {layout}: .{f}") for f in ("rows", "cols", "lamp_col")}
    return legends, board


# ---------------------------------------------------------------------------
# Checks.


def check_alone(km: KeyMap) -> List[Problem]:
    problems: List[Problem] = []
    if km.rows > CHIP_ROWS:
        problems.append(Problem(WRONG_MATRIX, f"rows: {km.rows} is more than the chip's {CHIP_ROWS} rows"))
    if km.cols > CHIP_COLS:
        problems.append(Problem(WRONG_MATRIX, f"cols: {km.cols} is more than the chip's {CHIP_COLS} columns"))
    if km.lamp_col < km.cols:
        problems.append(Problem(WRONG_MATRIX, f"lamp column {km.lamp_col} is inside the matrix of {km.cols} columns"))
    elif km.lamp_col >= CHIP_COLS:
        problems.append(Problem(WRONG_MATRIX, f"lamp column {km.lamp_col} is past the chip's {CHIP_COLS} columns"))
    matrix = f"the matrix of {km.rows} rows and {km.cols} columns"
    held: Dict[Tuple[int, int], KeyEntry] = {}
    for e in km.keys:
        number = e.row * CHIP_COLS + e.col + 1
        if number != e.key:
            problems.append(Problem(WRONG_POSITION, f"{e.name()}: row {e.row} and column {e.col} give key {number}"))
        if (e.row, e.col) in held:
            other = held[(e.row, e.col)]
            problems.append(Problem(SHARED_POSITION, f"row {e.row}, column {e.col} holds {other.name()} and {e.name()}"))
        else:
            held[(e.row, e.col)] = e
        if e.row >= km.rows:
            problems.append(Problem(WRONG_MATRIX, f"{e.name()}: row {e.row} is outside {matrix}"))
        if e.col >= km.cols:
            problems.append(Problem(WRONG_MATRIX, f"{e.name()}: column {e.col} is outside {matrix}"))
        if e.width not in KEY_WIDTHS:
            problems.append(Problem(WRONG_WIDTH, f"{e.name()}: width {_show(e.width)} is no key width"))
    for i, gap in enumerate(km.block_gaps, start=1):
        widths = [e.width for e in km.keys if e.block_row == i]
        if not widths:
            problems.append(Problem(WRONG_WIDTH, f"block row {i} has no key"))
            continue
        total = sum(widths, gap)
        if total != km.block_units:
            problems.append(Problem(WRONG_WIDTH, f"block row {i}: the widths and the gap add up to "
                                                 f"{_show(total)}, not {_show(km.block_units)}"))
    return problems


def check_layout(km: KeyMap, legends: Dict[int, str], board: Dict[str, int]) -> List[Problem]:
    problems: List[Problem] = []
    for field, ours in (("rows", km.rows), ("cols", km.cols), ("lamp_col", km.lamp_col)):
        if board[field] != ours:
            problems.append(Problem(WRONG_MATRIX, f"{field}: the library's {km.layout} has {board[field]}, "
                                                  f"keys.yaml says {ours}"))
    mine = {e.key: e for e in km.keys}
    for key in sorted(set(legends) | set(mine)):
        if key not in mine:
            problems.append(Problem(MISSING_KEY, f"key {key} ('{legends[key]}'): in the library's layout, "
                                                 "missing from keys.yaml"))
        elif key not in legends:
            problems.append(Problem(MISSING_KEY, f"{mine[key].name()}: in keys.yaml, not in the library's layout"))
        elif legends[key] != mine[key].legend:
            problems.append(Problem(WRONG_LEGEND, f"key {key}: the library's legend is '{legends[key]}', "
                                                  f"keys.yaml says '{mine[key].legend}'"))
    return problems


def run(keys: str, layout: Optional[str]) -> Tuple[int, List[Problem]]:
    km = load_keys(keys)
    problems: List[Problem] = []
    if layout:
        with open(layout, encoding="utf-8") as fh:
            legends, board = parse_layout(fh.read(), km.layout)
        problems += check_layout(km, legends, board)
    problems += check_alone(km)
    code = min((p.code for p in problems), default=OK)
    return code, problems


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--keys", required=True, help="the board's spec/keys.yaml")
    ap.add_argument("--layout", help="path to RobCo-Core src/lib/kbd_terminal.c")
    args = ap.parse_args(argv)
    try:
        code, problems = run(args.keys, args.layout)
        count = len(load_keys(args.keys).keys)
    except (OSError, InputError, ValueError) as exc:
        print(f"check_keys: error: {exc}", file=sys.stderr)
        return USAGE
    for p in problems:
        print(f"check_keys: [{p.code}] {p.text}", file=sys.stderr)
    if code == OK:
        what = "no difference with the library's layout" if args.layout else "checked alone"
        print(f"check_keys: {args.keys}: {count} keys, {what}")
    return code


if __name__ == "__main__":
    sys.exit(main())
