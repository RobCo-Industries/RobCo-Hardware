#!/usr/bin/env python3
"""Check a board's header pins against its netlist and the software's pin table.

    check_pins.py --pins spec/pins.yaml [--netlist board.net] [--board-support BOARD_SUPPORT.md]

With `--netlist`, every header pin in `pins.yaml` must carry the same net in
the netlist, and every connected header pin in the netlist must be listed.

With `--board-support`, every GPIO that the software uses, as listed in the
"Pins" section of RobCo-Core `docs/spec/BOARD_SUPPORT.md`, must have the same
use in `pins.yaml`. The section holds these tables, each with a source name:
- the pin functions, source `Pins`. A row whose function reads
  `Label: item, item` has the label as its source, such as `Holotape slot`.
- the audio pins, `Audio channels`.
- the input example, `Input example`.
- the SPI display wiring, `SPI display`, uses named `TFT D/C`, `TFT RESET`
  and so on.
- the controls, `Pip-Boy controls`, with the header `Control | Signal | Pin`.
  A use reads `<Control> <Signal>`. A row on `Expander bit n` names a bit of
  the I2C expander. The checker refuses a table with half an encoder, a
  selector whose positions skip a number or a bit, a position or a pin named
  twice.
- the terminal knobs, `Terminal knobs`, with the header `Knob | Signal | Pin`.
  A use reads `<Knob> <Signal>`. The checker refuses a pin that is not
  `GPIO n`, a GPIO off the 40-pin header, a GPIO named twice by number and a
  knob with one of signals A and B.
`ignore_sources` in `pins.yaml` lists source tables to skip: a table name such
as `Input example` skips the whole table, and `Input example:GPIO16` skips that
table for GPIO 16 only. On a `pi40` header, every such GPIO and expander bit
must be present, and each pin name must match the Raspberry Pi pin at that
number. The section of the controls table names the expander's address, as in
"I2C address `0x20`". A board that takes the controls wiring must give its
expander that address. When BOARD_SUPPORT.md has both the input example and the Pip-Boy
controls, a board must ignore one of the two tables, or both.
A knob row is not an alternative to another use of its GPIO. When a board
ignores neither the knob row nor the other use, the check stops with an input
error. This covers each GPIO the map lists, and every GPIO on a pi40 header.

`pins.yaml` may describe one expander with three keys, all three or none:
`expander`, the chip's reference, `expander_address`, its 7-bit I2C address,
and `expander_pins`, a list of entries with `bit`, `net` and `use`. With
`--netlist`, each listed bit must carry its net on the chip, each connected
port pin must be listed, and the address pins A0 to A2 on GND or +3V3 must
give the low bits of the address. Each GPIO and expander line must have a net
of its own, and no expander line may sit on a rail. That check always runs.
With `--netlist` it compares the nets of the netlist. Without, an expander net
such as `SIG` meets a header net that ends in it, such as `/Controls/SIG`.

Exit codes. With several kinds of difference, the lowest code wins.
    0   no difference
    2   bad arguments or unreadable input, a board that takes both wirings, or
        a knob GPIO with another use that no ignore settles
    10  a header pin or expander line has another net in the netlist
    11  a header pin or expander line is in one of netlist or pins.yaml but
        not in the other, or the expander is not in the netlist
    12  pins.yaml gives a GPIO or expander bit another use than the software
    13  a GPIO or expander bit the software uses is missing from a pi40 pins.yaml
    14  a pin name does not match the Raspberry Pi pin at that number
    15  the expander's address pins do not give its address, or a board that
        takes the controls wiring puts its expander at another address than
        the software
    16  two lines share one net, or an expander line sits on a rail

Runs on Python 3.9 or later, with the standard library only.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import netlist as netlist_mod  # noqa: E402

OK = 0
USAGE = 2
WRONG_NET = 10
MISSING_PIN = 11
WRONG_USE = 12
MISSING_USE = 13
WRONG_NAME = 14
WRONG_ADDRESS = 15
SHARED_NET = 16

# Raspberry Pi 40-pin header: pin number to name.
PI40 = {
    1: "3V3", 2: "5V", 3: "GPIO2", 4: "5V", 5: "GPIO3", 6: "GND", 7: "GPIO4", 8: "GPIO14",
    9: "GND", 10: "GPIO15", 11: "GPIO17", 12: "GPIO18", 13: "GPIO27", 14: "GND", 15: "GPIO22",
    16: "GPIO23", 17: "3V3", 18: "GPIO24", 19: "GPIO10", 20: "GND", 21: "GPIO9", 22: "GPIO25",
    23: "GPIO11", 24: "GPIO8", 25: "GND", 26: "GPIO7", 27: "GPIO0", 28: "GPIO1", 29: "GPIO5",
    30: "GND", 31: "GPIO6", 32: "GPIO12", 33: "GPIO13", 34: "GND", 35: "GPIO19", 36: "GPIO16",
    37: "GPIO26", 38: "GPIO20", 39: "GND", 40: "GPIO21",
}
ALIASES = {"ID_SD": "GPIO0", "ID_SC": "GPIO1", "3.3V": "3V3", "+3V3": "3V3", "+5V": "5V"}
HEADER_GPIOS = range(0, 28)
"""GPIO 0 to 27 reach the 40-pin header. Higher numbers are internal."""

NC_NETS = {"", "NC", "none"}
RAILS = {"GND", "+3V3", "+5V", "NC"}

# Chip pin of each port bit, P0 to P7, on the 16-pin packages of the PCA9554
# and the TCA9554, which share one pin order. Pin 8 is ground between P3 and P4.
EXPANDER_PORT_PINS = ("4", "5", "6", "7", "9", "10", "11", "12")
# Chip pins of the address straps A0, A1 and A2 on the same packages.
EXPANDER_ADDRESS_PINS = ("1", "2", "3")
CONTROLS = "Pip-Boy controls"
KNOBS = "Terminal knobs"


class Problem:
    def __init__(self, code: int, text: str):
        self.code = code
        self.text = text

    def __repr__(self) -> str:
        return f"Problem({self.code}, {self.text!r})"


class InputError(Exception):
    pass


# ---------------------------------------------------------------------------
# pins.yaml: a small YAML subset, so the check needs no third-party module.


def _scalar(text: str):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [_scalar(x) for x in inner.split(",")] if inner else []
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    return text


def _strip_comment(line: str) -> str:
    if line.lstrip().startswith("#"):
        return ""
    return re.sub(r"\s+#.*$", "", line).rstrip()


def parse_pins_yaml(text: str) -> dict:
    """Parse the pins.yaml shape: top-level keys and a `pins:` list of maps."""
    data: dict = {}
    current: Optional[dict] = None
    in_list = False
    for n, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw)
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        body = line.strip()
        if indent == 0:
            key, sep, val = body.partition(":")
            if not sep:
                raise InputError(f"line {n}: expected 'key: value'")
            if val.strip():
                data[key.strip()] = _scalar(val)
                in_list = False
            else:
                data[key.strip()] = []
                in_list = True
            continue
        if not in_list:
            raise InputError(f"line {n}: unexpected indent")
        if body.startswith("- "):
            current = {}
            data[list(data)[-1]].append(current)
            body = body[2:]
        if current is None:
            raise InputError(f"line {n}: list item expected")
        key, sep, val = body.partition(":")
        if not sep:
            raise InputError(f"line {n}: expected 'key: value'")
        current[key.strip()] = _scalar(val)
    return data


class PinEntry:
    def __init__(self, pin: int, name: str, net: str, use: str, source: str):
        self.pin, self.name, self.net, self.use, self.source = pin, name, net, use, source

    @property
    def gpio(self) -> Optional[int]:
        m = re.fullmatch(r"GPIO(\d+)", ALIASES.get(self.name, self.name))
        return int(m.group(1)) if m else None


class ExpanderEntry:
    def __init__(self, bit: int, net: str, use: str, source: str):
        self.bit, self.net, self.use, self.source = bit, net, use, source


class PinMap:
    def __init__(self, board: str, connector: str, header: str, pins: List[PinEntry], ignore: List[str],
                 expander: Optional[str] = None, expander_address: Optional[int] = None,
                 expander_pins: Optional[List[ExpanderEntry]] = None):
        self.board, self.connector, self.header, self.pins, self.ignore = board, connector, header, pins, ignore
        self.expander = expander
        """The expander chip's reference, or None for a board without one."""
        self.expander_address = expander_address
        """The expander's 7-bit I2C address."""
        self.expander_pins: List[ExpanderEntry] = expander_pins or []


def load_pins(path: str) -> PinMap:
    with open(path, encoding="utf-8") as fh:
        data = parse_pins_yaml(fh.read())
    for key in ("board", "connector", "header", "pins"):
        if key not in data:
            raise InputError(f"{path}: missing '{key}'")
    if data["header"] not in ("pi40", "generic"):
        raise InputError(f"{path}: header must be pi40 or generic")
    entries = []
    seen = set()
    for item in data["pins"]:
        for key in ("pin", "name", "net", "use"):
            if key not in item:
                raise InputError(f"{path}: a pin entry has no '{key}'")
        if item["pin"] in seen:
            raise InputError(f"{path}: pin {item['pin']} is listed twice")
        seen.add(item["pin"])
        entries.append(PinEntry(int(item["pin"]), str(item["name"]), str(item["net"]),
                                str(item["use"]), str(item.get("source", ""))))
    ignore = data.get("ignore_sources", [])
    pm = PinMap(str(data["board"]), str(data["connector"]), str(data["header"]), entries, ignore)
    _load_expander(path, data, pm)
    return pm


def _load_expander(path: str, data: dict, pm: PinMap) -> None:
    parsed = parse_expander(path, data)
    if parsed:
        pm.expander, pm.expander_address, pm.expander_pins = parsed


def parse_expander(path: str, data: dict) -> Optional[Tuple[str, int, List[ExpanderEntry]]]:
    """The expander keys of a parsed pins.yaml: (reference, address, entries), or None.

    Raise InputError for bad keys, such as a bit out of 0 to 7.
    """
    keys = ("expander", "expander_address", "expander_pins")
    have = [k for k in keys if k in data]
    if not have:
        return None
    if len(have) != len(keys):
        missing = ", ".join(k for k in keys if k not in data)
        raise InputError(f"{path}: the expander needs all three keys, missing {missing}")
    ref = data["expander"]
    if not isinstance(ref, str) or not ref:
        raise InputError(f"{path}: 'expander' must name the chip's reference")
    m = re.fullmatch(r"0[xX]([0-9a-fA-F]{2})", str(data["expander_address"]))
    address = int(m.group(1), 16) if m else -1
    if not (0x20 <= address <= 0x27 or 0x38 <= address <= 0x3F):
        raise InputError(f"{path}: expander_address must be 0x20 to 0x27 or 0x38 to 0x3F, "
                         f"not '{data['expander_address']}'")
    if not isinstance(data["expander_pins"], list):
        raise InputError(f"{path}: 'expander_pins' must be a list")
    entries: List[ExpanderEntry] = []
    seen = set()
    for item in data["expander_pins"]:
        for key in ("bit", "net", "use"):
            if key not in item:
                raise InputError(f"{path}: an expander entry has no '{key}'")
        bit = item["bit"]
        if not isinstance(bit, int) or not 0 <= bit <= 7:
            raise InputError(f"{path}: expander bit '{bit}' is not 0 to 7")
        if bit in seen:
            raise InputError(f"{path}: expander bit {bit} is listed twice")
        seen.add(bit)
        entries.append(ExpanderEntry(bit, str(item["net"]), str(item["use"]), str(item.get("source", ""))))
    return ref, address, entries


# ---------------------------------------------------------------------------
# BOARD_SUPPORT.md: the tables in its "Pins" section.

SoftwareUse = Dict[int, List[Tuple[str, str]]]
"""{gpio: [(use, source table)]}"""

ExpanderUse = Dict[int, List[Tuple[str, str]]]
"""{bit: [(use, source table)]}"""


def _gpio_list(cell: str) -> List[int]:
    """'GPIO 7, 8, 9' or 'GPIO 34 to 39, 48 to 53' to a list of numbers."""
    m = re.match(r"^\s*GPIO\s+(.*)$", cell)
    if not m:
        return []
    text = re.sub(r"\s+at\s+ALT\d+.*$", "", m.group(1))
    out: List[int] = []
    for part in text.split(","):
        part = part.strip()
        rng = re.fullmatch(r"(\d+)\s+to\s+(\d+)", part)
        if rng:
            out.extend(range(int(rng.group(1)), int(rng.group(2)) + 1))
        elif re.fullmatch(r"\d+", part):
            out.append(int(part))
    return out


def _functions(cell: str, count: int) -> List[str]:
    """'PL011 TXD, RXD at ALT0' with 2 pins to ['PL011 TXD', 'PL011 RXD']."""
    text = cell.split(". ")[0].rstrip(".")
    text = re.sub(r"\s+at\s+ALT\d+$", "", text.strip())
    names = [x.strip() for x in text.split(",")]
    if len(names) != count:
        return [text] * count
    first = names[0].split()
    prefix = " ".join(first[:-1])
    return [names[0]] + [n if " " in n or not prefix else f"{prefix} {n}" for n in names[1:]]


def _labelled(cell: str, count: int) -> Optional[Tuple[str, List[str]]]:
    """'Holotape slot: CS, `HOLO_BUS`. A note.' to ('Holotape slot', ['CS', 'HOLO_BUS']).

    The label starts with a capital letter and holds no comma. With another
    number of items than pins, each pin gets the whole text after the colon.
    """
    text = cell.split(". ")[0].rstrip(".")
    m = re.fullmatch(r"([A-Z][^,:]*):\s+(.+)", text.strip())
    if not m:
        return None
    rest = m.group(2).strip()
    items = [x.strip().strip("`") for x in rest.split(",")]
    if len(items) != count:
        items = [rest] * count
    return m.group(1).strip(), items


def _tables(lines: List[str]) -> List[List[List[str]]]:
    tables: List[List[List[str]]] = []
    current: List[List[str]] = []
    for line in lines + [""]:
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                current.append(cells)
        elif current:
            tables.append(current)
            current = []
    return tables


def _pins_tables(text: str) -> List[List[List[str]]]:
    """The tables of the '## Pins' section, up to the next '## ' heading."""
    lines = text.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.strip() == "## Pins")
    except StopIteration:
        raise InputError("BOARD_SUPPORT.md has no '## Pins' section")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return _tables(lines[start:end])


def _controls(table: List[List[str]]) -> Tuple[List[Tuple[int, str]], Dict[int, str]]:
    """Read a 'Control | Signal | Pin' table: ([(gpio, use)], {bit: use}).

    Raise InputError for a table the software could not serve.
    """
    gpios: List[Tuple[int, str]] = []
    bits: Dict[int, str] = {}
    seen: Dict[str, str] = {}
    signals: Dict[str, List[str]] = {}
    positions: Dict[str, List[Tuple[int, Optional[int], str]]] = {}
    for row in table[1:]:
        row = (row + ["", "", ""])[:3]
        control, signal, pin = row
        where = f"{CONTROLS}: row '{' | '.join(row)}'"
        use = f"{control} {signal}" if signal else control
        g = re.fullmatch(r"GPIO (\d+)", pin)
        b = re.fullmatch(r"Expander bit ([0-7])", pin)
        if not g and not b:
            raise InputError(f"{where}: the pin is neither 'GPIO n' nor 'Expander bit n' with n from 0 to 7")
        if pin in seen:
            raise InputError(f"{where}: {pin} is named twice, also in the row of '{seen[pin]}'")
        seen[pin] = use
        if g:
            gpios.append((int(g.group(1)), use))
        else:
            bits[int(b.group(1))] = use
        signals.setdefault(control, []).append(signal)
        pos = re.fullmatch(r"Position (\d+)(,.*)?", signal)
        if pos:
            positions.setdefault(control, []).append((int(pos.group(1)), int(b.group(1)) if b else None,
                                                      where))
    for control, sigs in signals.items():
        if ("A" in sigs) != ("B" in sigs):
            have, lack = ("A", "B") if "A" in sigs else ("B", "A")
            raise InputError(f"{CONTROLS}: control '{control}' has signal {have} and no signal {lack}. "
                             "An encoder needs both.")
    for control, rows in positions.items():
        named: Dict[int, str] = {}
        for num, _, where in rows:
            if num in named:
                raise InputError(f"{where}: '{control}' names Position {num} twice")
            named[num] = where
        rows = sorted(rows, key=lambda r: r[0])
        first_bit = rows[0][1]
        for k, (num, bit, where) in enumerate(rows):
            if num != k:
                raise InputError(f"{where}: the positions of '{control}' do not run from 0 with no gap")
            if bit is None or first_bit is None or bit != first_bit + k:
                raise InputError(f"{where}: the positions of '{control}' do not sit on bits in a row")
    return gpios, bits


def _knobs(table: List[List[str]]) -> List[Tuple[int, str]]:
    """Read a 'Knob | Signal | Pin' table: [(gpio, use)].

    Raise InputError for a table the software could not serve: a pin that is
    not 'GPIO n', a GPIO off the 40-pin header, a GPIO named twice, a signal other than A and B,
    two rows of one signal, or a knob with one of A and B.
    """
    gpios: List[Tuple[int, str]] = []
    seen: Dict[int, str] = {}
    signals: Dict[str, List[str]] = {}
    for row in table[1:]:
        row = (row + ["", "", ""])[:3]
        knob, signal, pin = row
        where = f"{KNOBS}: row '{' | '.join(row)}'"
        use = f"{knob} {signal}" if signal else knob
        g = re.fullmatch(r"GPIO (\d+)", pin)
        if not g:
            raise InputError(f"{where}: the pin is not 'GPIO n'. An expander cannot read an encoder.")
        gpio = int(g.group(1))
        if gpio not in HEADER_GPIOS:
            raise InputError(f"{where}: {pin} is not on the 40-pin header, which has GPIO 0 to 27")
        if signal not in ("A", "B"):
            raise InputError(f"{where}: knob '{knob}' has signal {signal or 'none'}. "
                             "A knob has signals A and B only.")
        if signal in signals.get(knob, []):
            raise InputError(f"{where}: knob '{knob}' has two rows of signal {signal}")
        if gpio in seen:
            raise InputError(f"{where}: GPIO {gpio} is named twice, also in the row of '{seen[gpio]}'")
        seen[gpio] = use
        gpios.append((gpio, use))
        signals.setdefault(knob, []).append(signal)
    for knob, sigs in signals.items():
        if ("A" in sigs) != ("B" in sigs):
            have, lack = ("A", "B") if "A" in sigs else ("B", "A")
            raise InputError(f"{KNOBS}: knob '{knob}' has signal {have} and no signal {lack}. "
                             "An encoder needs both.")
    return gpios


def _is_knobs(head: List[str]) -> bool:
    return head[:3] == ["Knob", "Signal", "Pin"]


def _is_controls(head: List[str]) -> bool:
    return head[:3] == ["Control", "Signal", "Pin"]


def parse_expander_uses(text: str) -> ExpanderUse:
    """The expander bits that the 'Pip-Boy controls' table names."""
    out: ExpanderUse = {}
    for table in _pins_tables(text):
        if _is_controls(table[0]):
            for bit, use in sorted(_controls(table)[1].items()):
                out.setdefault(bit, [])
                if (use, CONTROLS) not in out[bit]:
                    out[bit].append((use, CONTROLS))
    return out


def parse_controls_address(text: str) -> Optional[int]:
    """The expander address of the controls section, or None without expander bits.

    The section runs from the heading above the controls table to the next
    heading. It names the address as 'I2C address `0x20`'.
    """
    lines = text.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.strip() == "## Pins")
    except StopIteration:
        raise InputError("BOARD_SUPPORT.md has no '## Pins' section")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    for i in range(start, end):
        if not lines[i].strip().startswith("|"):
            continue
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        if not _is_controls(cells):
            continue
        rows = _tables(lines[i:end])[0]
        if not _controls(rows)[1]:
            return None
        top = next(k for k in range(i, start - 1, -1) if lines[k].startswith("#"))
        bottom = next((k for k in range(i, end) if lines[k].startswith("#")), end)
        m = re.search(r"I2C address\s+`0[xX]([0-9a-fA-F]+)`", "\n".join(lines[top:bottom]))
        if not m:
            raise InputError(f"{CONTROLS}: the section has controls on expander bits "
                             "and no sentence with 'I2C address `0x..`'")
        return int(m.group(1), 16)
    return None


def parse_board_support(text: str) -> SoftwareUse:
    tables = _pins_tables(text)
    uses: SoftwareUse = {}

    def add(gpio: int, use: str, source: str) -> None:
        if gpio in HEADER_GPIOS:
            uses.setdefault(gpio, [])
            if (use, source) not in uses[gpio]:
                uses[gpio].append((use, source))

    for table in tables:
        head, rows = table[0], table[1:]
        if head[:2] == ["Pins", "Function"]:
            for row in rows:
                gpios = _gpio_list(row[0])
                labelled = _labelled(row[1], len(gpios))
                if labelled:
                    label, items = labelled
                    for g, f in zip(gpios, items):
                        add(g, f, label)
                    continue
                for g, f in zip(gpios, _functions(row[1], len(gpios))):
                    add(g, f, "Pins")
        elif head and head[0] == "Board":
            for row in rows:
                for col in range(1, len(head)):
                    for g in _gpio_list(row[col]):
                        add(g, head[col], "Audio channels")
        elif head[:1] == ["Panel pin"]:
            for row in rows:
                # 'GPIO 11, 10, 9: SPI0 at ALT0': the text after the colon is a note.
                gpios = _gpio_list(row[1].split(":")[0])
                names = [n.strip() for n in row[0].split(",")]
                if len(names) != len(gpios):
                    names = [row[0]] * len(gpios)
                for g, n in zip(gpios, names):
                    add(g, f"TFT {n}", "SPI display")
        elif head and head[0] == "Input":
            for row in rows:
                for col in range(0, len(row) - 1, 2):
                    if row[col]:
                        for g in _gpio_list(row[col + 1]):
                            add(g, row[col], "Input example")
        elif _is_controls(head):
            for g, use in _controls(table)[0]:
                add(g, use, CONTROLS)
        elif _is_knobs(head):
            for g, use in _knobs(table):
                add(g, use, KNOBS)
    if not uses:
        raise InputError("no GPIO found in the 'Pins' section")
    return uses


# ---------------------------------------------------------------------------
# Checks


def check_netlist(pm: PinMap, nl: netlist_mod.Netlist) -> List[Problem]:
    problems: List[Problem] = []
    ref = pm.connector
    if ref not in nl.components:
        return [Problem(MISSING_PIN, f"connector {ref} is not in the netlist")]
    pin_net = {pin: netlist_mod.short_net(net) for (r, pin), net in nl.pin_net().items() if r == ref}
    listed = {str(e.pin) for e in pm.pins}
    for e in pm.pins:
        got = pin_net.get(str(e.pin))
        if got is None:
            if e.net not in NC_NETS:
                problems.append(Problem(MISSING_PIN, f"{ref} pin {e.pin}: in pins.yaml but not in the netlist"))
            continue
        if got.startswith("unconnected-") and e.net in NC_NETS:
            continue
        if got != e.net:
            problems.append(Problem(WRONG_NET, f"{ref} pin {e.pin}: netlist has net '{got}', pins.yaml says '{e.net}'"))
    for pin in sorted(set(pin_net) - listed, key=lambda p: (len(p), p)):
        if not pin_net[pin].startswith("unconnected-"):
            problems.append(Problem(MISSING_PIN, f"{ref} pin {pin}: net '{pin_net[pin]}' in the netlist but not in pins.yaml"))
    if pm.expander:
        problems += _check_expander_netlist(pm, nl)
    return problems


def _leaf(net: str) -> str:
    """The net name after the last '/', so a local net of a sheet matches its label."""
    return net.rsplit("/", 1)[-1]


# Base I2C address of each known expander, by part name prefix. The A parts come first.
EXPANDER_BASES = (("PCA9554A", 0x38), ("TCA9554A", 0x38), ("PCA9554", 0x20), ("TCA9554", 0x20))


def _check_expander_netlist(pm: PinMap, nl: netlist_mod.Netlist) -> List[Problem]:
    ref = pm.expander
    if ref not in nl.components:
        return [Problem(MISSING_PIN, f"expander {ref} is not in the netlist")]
    problems: List[Problem] = []
    pin_net = {pin: net for (r, pin), net in nl.pin_net().items() if r == ref}
    listed = {e.bit: e for e in pm.expander_pins}
    for bit, pin in enumerate(EXPANDER_PORT_PINS):
        got = pin_net.get(pin)
        is_open = got is None or got.startswith("unconnected-")
        e = listed.get(bit)
        if e is None:
            if not is_open:
                problems.append(Problem(MISSING_PIN, f"{ref} bit {bit} (pin {pin}): net '{_leaf(got)}' in the netlist but not in pins.yaml"))
        elif is_open:
            problems.append(Problem(MISSING_PIN, f"{ref} bit {bit} (pin {pin}): in pins.yaml but open in the netlist"))
        elif _leaf(got) != e.net:
            problems.append(Problem(WRONG_NET, f"{ref} bit {bit} (pin {pin}): netlist has net '{_leaf(got)}', pins.yaml says '{e.net}'"))
    straps = 0
    for n, pin in enumerate(EXPANDER_ADDRESS_PINS):
        net = _leaf(pin_net.get(pin, ""))
        if net == "+3V3":
            straps |= 1 << n
        elif net != "GND":
            problems.append(Problem(WRONG_ADDRESS, f"{ref} pin {pin} (A{n}): on net '{net}', not on GND or +3V3"))
            return problems
    comp = nl.components[ref]
    names = [comp.value, comp.part.rsplit(":", 1)[-1]]
    base = next((b for n in names for prefix, b in EXPANDER_BASES if n.upper().startswith(prefix)), None)
    if base is None:
        problems.append(Problem(WRONG_ADDRESS, f"{ref}: part '{comp.value or comp.part}' has no known I2C address"))
        return problems
    address = pm.expander_address or 0
    if base | straps != address:
        problems.append(Problem(WRONG_ADDRESS, f"{ref}: address pins give 0x{base | straps:02X}, "
                                               f"pins.yaml says 0x{address:02X}"))
    return problems


def check_software(pm: PinMap, uses: SoftwareUse, expander_uses: Optional[ExpanderUse] = None) -> List[Problem]:
    problems: List[Problem] = []
    by_gpio: Dict[int, PinEntry] = {}
    for e in pm.pins:
        if e.gpio is not None:
            by_gpio[e.gpio] = e
        if pm.header == "pi40":
            want = PI40.get(e.pin)
            have = ALIASES.get(e.name, e.name)
            if want is None:
                problems.append(Problem(WRONG_NAME, f"pin {e.pin}: no such pin on a 40-pin header"))
            elif have != want:
                problems.append(Problem(WRONG_NAME, f"pin {e.pin}: named '{e.name}', the Pi has '{want}' there"))
    for gpio in sorted(uses):
        wanted = [(u, s) for u, s in uses[gpio] if s not in pm.ignore and f"{s}:GPIO{gpio}" not in pm.ignore]
        if not wanted:
            continue
        names = [u for u, _ in wanted]
        e = by_gpio.get(gpio)
        if e is None:
            if pm.header == "pi40":
                src = ", ".join(sorted({s for _, s in wanted}))
                problems.append(Problem(MISSING_USE, f"GPIO{gpio}: used by the software as {' or '.join(repr(n) for n in names)} ({src}), missing from pins.yaml"))
            continue
        if e.use not in names:
            problems.append(Problem(WRONG_USE, f"GPIO{gpio} (pin {e.pin}): the software uses it as {' or '.join(repr(n) for n in names)}, pins.yaml says '{e.use}'"))
    by_bit = {x.bit: x for x in pm.expander_pins}
    for bit in sorted(expander_uses or {}):
        wanted = [(u, s) for u, s in (expander_uses or {})[bit] if s not in pm.ignore]
        if not wanted:
            continue
        names = [u for u, _ in wanted]
        x = by_bit.get(bit)
        if x is None:
            if pm.header == "pi40":
                src = ", ".join(sorted({s for _, s in wanted}))
                problems.append(Problem(MISSING_USE, f"expander bit {bit}: used by the software as {' or '.join(repr(n) for n in names)} ({src}), missing from pins.yaml"))
            continue
        if x.use not in names:
            problems.append(Problem(WRONG_USE, f"{pm.expander} bit {bit}: the software uses it as {' or '.join(repr(n) for n in names)}, pins.yaml says '{x.use}'"))
    return problems


def check_controls_address(pm: PinMap, address: Optional[int]) -> List[Problem]:
    """A board that takes the controls wiring puts its expander at the software's address."""
    if address is None or not pm.expander or CONTROLS in pm.ignore or pm.expander_address == address:
        return []
    return [Problem(WRONG_ADDRESS, f"{pm.expander}: pins.yaml says 0x{pm.expander_address or 0:02X}, "
                                   f"the software ({CONTROLS}) uses 0x{address:02X}")]


def check_wiring_choice(pm: PinMap, uses: SoftwareUse) -> None:
    """Raise InputError when a board could mix the input example and the controls.

    The two tables give the same GPIOs two uses. A board carries one wiring, so
    it ignores the other table, or both.
    """
    sources = {s for v in uses.values() for _, s in v}
    pair = ("Input example", CONTROLS)
    if all(s in sources for s in pair) and not any(s in pm.ignore for s in pair):
        raise InputError(f"{pm.board}: BOARD_SUPPORT.md has both '{pair[0]}' and '{pair[1]}'. "
                         "A board carries one wiring: list the other in ignore_sources, or both.")


def check_knob_conflicts(pm: PinMap, uses: SoftwareUse) -> None:
    """Raise InputError when a knob line and another use share a GPIO that no ignore settles.

    A knob line is not an alternative: a board that takes a knob row names the
    knob's use there. Another table's use of that GPIO must then be ignored, or
    the knob row must. The check covers each GPIO that the map lists, and every
    GPIO on a pi40 header, where each one must be listed.
    """
    listed = {e.gpio for e in pm.pins if e.gpio is not None}
    for gpio in sorted(uses):
        wanted = [(u, s) for u, s in uses[gpio] if s not in pm.ignore and f"{s}:GPIO{gpio}" not in pm.ignore]
        knob = [u for u, s in wanted if s == KNOBS]
        others = sorted({s for _, s in wanted if s != KNOBS})
        if knob and others and (gpio in listed or pm.header == "pi40"):
            raise InputError(f"{pm.board}: GPIO{gpio} is '{knob[0]}' in '{KNOBS}' and has another use in "
                             f"{', '.join(repr(s) for s in others)}. A board takes one: list "
                             f"'{others[0]}:GPIO{gpio}' or '{KNOBS}:GPIO{gpio}' in ignore_sources.")


def check_shared_nets(pm: PinMap, nl: Optional[netlist_mod.Netlist] = None) -> List[Problem]:
    """Each header GPIO and each expander line has a net of its own.

    With a netlist, a line's net is the one the netlist gives its pin, so a
    header pin and an expander bit on one net meet whatever names pins.yaml
    uses. Without one, an expander line meets a header line whose net ends in
    its name, as the expander check reads a leaf name.
    """
    pin_net = nl.pin_net() if nl else {}
    problems: List[Problem] = []
    # (net, where, a header pin's net from pins.yaml, an expander bit's net from pins.yaml)
    places: List[Tuple[str, str, bool, bool]] = []
    for e in pm.pins:
        if e.gpio is not None and e.net not in NC_NETS:
            got = pin_net.get((pm.connector, str(e.pin)))
            places.append((netlist_mod.short_net(got) if got else e.net, f"GPIO{e.gpio} (pin {e.pin})",
                           got is None, False))
    for x in sorted(pm.expander_pins, key=lambda x: x.bit):
        if x.net in RAILS:
            problems.append(Problem(SHARED_NET, f"{pm.expander} bit {x.bit}: net '{x.net}' is a rail"))
            continue
        got = pin_net.get((pm.expander or "", EXPANDER_PORT_PINS[x.bit]))
        places.append((netlist_mod.short_net(got) if got else x.net, f"{pm.expander} bit {x.bit}", False, got is None))
    for k, (net, where, _, bit_guess) in enumerate(places):
        for other, first, header_guess, _ in places[:k]:
            # Without the netlist, an expander leaf name meets the header net that ends in it.
            guess = header_guess and bit_guess and _leaf(other) == net
            if other == net or guess:
                problems.append(Problem(SHARED_NET, f"net '{other}' is on {first} and on {where}"))
                break
    return problems


def run(pins: str, net: Optional[str], board_support: Optional[str]) -> Tuple[int, List[Problem]]:
    pm = load_pins(pins)
    nl = netlist_mod.load(net) if net else None
    problems: List[Problem] = check_shared_nets(pm, nl)
    if nl:
        problems += check_netlist(pm, nl)
    if board_support:
        with open(board_support, encoding="utf-8") as fh:
            text = fh.read()
        uses = parse_board_support(text)
        check_wiring_choice(pm, uses)
        check_knob_conflicts(pm, uses)
        problems += check_software(pm, uses, parse_expander_uses(text))
        problems += check_controls_address(pm, parse_controls_address(text))
    code = min((p.code for p in problems), default=OK)
    return code, problems


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pins", required=True, help="the board's spec/pins.yaml")
    ap.add_argument("--netlist", help="netlist from kicad-cli sch export netlist")
    ap.add_argument("--board-support", help="path to RobCo-Core docs/spec/BOARD_SUPPORT.md")
    args = ap.parse_args(argv)
    if not args.netlist and not args.board_support:
        ap.error("give --netlist, --board-support or both")
    try:
        code, problems = run(args.pins, args.netlist, args.board_support)
    except (OSError, InputError, ValueError) as exc:
        print(f"check_pins: error: {exc}", file=sys.stderr)
        return USAGE
    for p in problems:
        print(f"check_pins: [{p.code}] {p.text}", file=sys.stderr)
    if code == OK:
        checked = [x for x, on in (("netlist", args.netlist), ("software pin table", args.board_support)) if on]
        print(f"check_pins: {args.pins}: no difference with the {' and the '.join(checked)}")
    return code


if __name__ == "__main__":
    sys.exit(main())
