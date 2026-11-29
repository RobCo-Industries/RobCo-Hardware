"""Sheet: the controls. Four encoders and the list push on the Pi's own pins,
the mode selector and two buttons on the I2C port expander U6, and the headers
that the controls in the case plug into.

Spec sections 3 and 7.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import HDR, SIP9, SOIC16W, cap, decoupling, note, res, testpoint

# (Pi-side net, series resistor, capacitor, its value, fitted), in the order of
# the controls table. The switch-side net is the same name with _SW.
LINES = [
    ("LIST_A", "R40", "C40", "10n", True),
    ("LIST_B", "R41", "C41", "10n", True),
    ("SUB_A", "R42", "C42", "10n", True),
    ("SUB_B", "R43", "C43", "10n", True),
    ("TUNE_A", "R44", "C44", "10n", True),
    ("TUNE_B", "R45", "C45", "10n", True),
    ("VOL_A", "R46", "C46", "10n", True),
    ("VOL_B", "R47", "C47", "10n", True),
    ("LIST_PUSH", "R48", "C48", "100n", False),
]

# (reference, value, symbol, footprint size, y, {pin: net}, description). GND pins carry "GND".
HEADERS = [
    ("J5", "List knob", "Conn_01x05", "1x05", g(26),
     {1: "LIST_A_SW", 2: "GND", 3: "LIST_B_SW", 4: "LIST_PUSH_SW", 5: "GND"},
     "List knob header, 1x5, 2.54 mm: A, GND, B, push, GND"),
    ("J8", "Submenu wheel", "Conn_01x03", "1x03", g(46), {1: "SUB_A_SW", 2: "GND", 3: "SUB_B_SW"},
     "Submenu wheel header, 1x3, 2.54 mm: A, GND, B"),
    ("J9", "Radio tuner", "Conn_01x03", "1x03", g(60), {1: "TUNE_A_SW", 2: "GND", 3: "TUNE_B_SW"},
     "Radio tuner header, 1x3, 2.54 mm: A, GND, B"),
    ("J10", "Volume wheel", "Conn_01x03", "1x03", g(74), {1: "VOL_A_SW", 2: "GND", 3: "VOL_B_SW"},
     "Volume wheel header, 1x3, 2.54 mm: A, GND, B"),
    ("J11", "Mode selector", "Conn_01x06", "1x06", g(90),
     {1: "GND", 2: "MODE_0", 3: "MODE_1", 4: "MODE_2", 5: "MODE_3", 6: "MODE_4"},
     "Mode selector header, 1x6, 2.54 mm: pole to GND, then positions 0 to 4"),
    ("J12", "Buttons", "Conn_01x04", "1x04", g(110), {1: "BTN_LIGHT", 2: "GND", 3: "BTN_POWER", 4: "GND"},
     "Buttons header, 1x4, 2.54 mm: flashlight, GND, power, GND"),
]

# Ground bus of each header.
GND_BUS = {"J5": 0, "J8": 0, "J9": 1, "J10": 1, "J11": 2, "J12": 2}

# (U6 pin, expander bit, net, RN1 pin). Bits 0 to 3 on pins 4 to 7, bits 4 to 7 on pins 9 to 12.
EXPANDER = [
    ("4", 0, "MODE_0", "2"),
    ("5", 1, "MODE_1", "3"),
    ("6", 2, "MODE_2", "4"),
    ("7", 3, "MODE_3", "5"),
    ("9", 4, "MODE_4", "6"),
    ("10", 5, "BTN_LIGHT", "7"),
    ("11", 6, "BTN_POWER", "8"),
    ("12", 7, "XP7", "9"),
]


def lines(s: Schematic) -> None:
    s.frame("Encoders and list push, on the Pi's pins", (g(10), g(12)), (g(64), g(134)))

    def channel(i: int, at) -> None:
        x, y = at
        net, rs, cs, cval, fitted = LINES[i]
        s.global_label_at(net, (x, y), "left", shape="output", key=("line", i))
        r = res(s, rs, "1k", (x + g(18), y), horizontal=True, desc=f"{net}: series resistor, Pi side to header side")
        s.wire((x, y), r.pin("1"))
        xc = x + g(8)
        c = cap(s, cs, cval, (xc, y + g(4)), dnp=not fitted,
                desc=f"{net} to GND" + (", encoder filter" if fitted else ", not fitted"))
        s.wire((xc, y), c.pin("1"))
        s.junction((xc, y))
        s.power(c, "2", "GND", stub=g(1))
        s.wire(r.pin("2"), (x + g(24), y))
        s.label_at(f"{net}_SW", (x + g(24), y))

    s.repeat(len(LINES), (g(20), g(20)), (0, g(13)), channel)


def headers(s: Schematic) -> None:
    s.frame("Control headers: the controls sit in the case", (g(70), g(12)), (g(118), g(134)))
    # The GND pins of each group of headers share one ground bus on the left.
    xg = g(80)
    ends = {}
    for ref, value, sym, size, y, pins, desc in HEADERS:
        j = s.symbol(f"Connector_Generic:{sym}", ref, value, (g(100), y), footprint=HDR.format(size),
                     ref_at=(g(3), g(-1)), value_at=(g(3), g(1)), description=desc)
        for pin, net in pins.items():
            if net == "GND":
                at = j.pin(str(pin))
                s.wire(at, (xg, at[1]))
                ends.setdefault(GND_BUS[ref], []).append(at[1])
            else:
                s.label(j, str(pin), net, stub=g(3))
    for ys in ends.values():
        top, bottom = min(ys), max(ys) + g(2)
        s.wire((xg, top), (xg, bottom))
        for y in ys:
            if y != top:
                s.junction((xg, y))
        s.power_symbol("GND", (xg, bottom))


def expander(s: Schematic) -> None:
    s.frame("Port expander U6, address 0x20", (g(124), g(12)), (g(226), g(96)))
    x, y = g(166), g(50)
    u6 = s.symbol("Interface_Expansion:TCA9554DW", "U6", "TCA9554DWR", (x, y), footprint=SOIC16W,
                  ref_at=(g(2), g(-12)), value_at=(g(2), g(13)),
                  description="8-bit I2C port expander, SOIC-16 wide, 1.27 mm pitch, example TCA9554DWR. "
                              "Pin order as the stock symbol, to check against the data sheet.")
    s.global_label(u6, "15", "I2C_SDA", shape="bidirectional", stub=g(3))
    s.global_label(u6, "14", "I2C_SCL", shape="input", stub=g(3))
    s.label(u6, "13", "XINT", stub=g(3))
    # A0, A1, A2 to GND through one vertical wire: address 0x20.
    a0, a1, a2 = u6.pin("1"), u6.pin("2"), u6.pin("3")
    xa = a0[0] - g(3)
    s.wire(a0, (xa, a0[1]), (xa, a2[1] + g(3)))
    s.wire(a1, (xa, a1[1]))
    s.wire(a2, (xa, a2[1]))
    s.junction((xa, a1[1]))
    s.junction((xa, a2[1]))
    s.power_symbol("GND", (xa, a2[1] + g(3)))
    s.power(u6, "16", "+3V3", stub=g(2))
    s.power(u6, "8", "GND", stub=g(2))
    for pin, _, net, _ in EXPANDER:
        s.label(u6, pin, net, stub=g(3))
    decoupling(s, "C49", "100n", (g(136), g(30)), "+3V3", desc="U6 VDD decoupling, next to the pin")
    # RN1 turned so its eight resistor pins face right, one per expander line.
    rn1 = s.symbol("Device:R_Network08", "RN1", "10k x 8, bussed", (g(196), g(56)), rot=90, mirror="x",
                   footprint=SIP9, ref_at=(g(2), g(-13)), value_at=(g(8), g(-11)),
                   description="Pull-up on each expander line: 10 kOhm x 8 bussed, SIP-9, pin 1 common to +3V3")
    s.power(rn1, "1", "+3V3", stub=g(2))
    for _, _, net, rn in EXPANDER:
        s.label(rn1, rn, net, stub=g(2))
    r49 = res(s, "R49", "10k", (g(176), g(82)), dnp=True, desc="XINT pull-up, not fitted")
    s.power(r49, "1", "+3V3", stub=g(1))
    s.label(r49, "2", "XINT", stub=g(2))
    tp11 = testpoint(s, "TP11", "XINT", (g(192), g(80)))
    s.label(tp11, "1", "XINT", stub=g(2))
    tp12 = testpoint(s, "TP12", "XP7", (g(208), g(80)))
    s.label(tp12, "1", "XP7", stub=g(2))


def draw(s: Schematic) -> None:
    lines(s)
    headers(s)
    expander(s)
    note(s, "The Pi's own pull-ups hold the nine lines, about 50 kOhm, typical, check.\n"
            "R40 to R48 limit a fault on a header to 3.3 mA.\n"
            "C40 to C47 filter the encoders. A release rises in\n"
            "50 kOhm x 10 nF = 0.5 ms and a press falls in 10 us. C48 is not fitted.\n"
            "Each encoder holds about 12 detents per second at the 100 Hz sampling.\n"
            "Pulses must equal detents.", (g(12), g(150)))
    note(s, "RN1 holds each expander line at +3V3 through 10 kOhm.\n"
            "A closed contact carries 0.33 mA. U6 adds its own pull-ups,\n"
            "about 100 kOhm, typical, check.\n"
            "The mode selector has one line for each position, and its pole\n"
            "goes to GND. One line reads low in a position. Between two\n"
            "positions no line or two lines read low.", (g(126), g(112)))
    note(s, "XINT is open drain and reaches no Pi pin. Fit R49 to probe TP11.\n"
            "U6 answers at 0x20 with A0 to A2 on GND. A part with an A after\n"
            "the number answers at 0x38: do not fit one.\n"
            "U6 is the SOIC-16 wide part at 1.27 mm pitch, example TCA9554DWR.\n"
            "Pin order as the stock symbol, to check against the data sheet.", (g(126), g(128)))
