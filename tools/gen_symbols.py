#!/usr/bin/env python3
"""Write `lib/RobCo.kicad_sym`, the project's own symbols.

    gen_symbols.py [output file]

Each own symbol starts from a stock KiCad symbol of a close part and changes
only its name, fields and the pins that differ. The pinouts are proposals:
each symbol's description says which pins to check against the data sheet.

Needs the stock symbol folder: KICAD10_SYMBOL_DIR or a known install path.
Runs on Python 3.9 so KiCad's bundled Python can run it.
"""

from __future__ import annotations

import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sexp  # noqa: E402
from common import own_lib_dir, write_if_changed  # noqa: E402
from sch import SymbolLibs  # noqa: E402
from sexp import Sym  # noqa: E402

LIB_VERSION = 20251024
"""The `.kicad_sym` format version that KiCad 10.0.8 writes."""

PROPOSAL = "Proposal, pinout to verify against the data sheet of the part bought."

POWER = "Power rail symbol, own net name. Not a part."

# name: (stock lib, stock symbol, fields, {pin number: new pin name}[, options])
# Options: "numbers" {old pin number: new pin number}, for a package whose pads
# differ from the stock symbol; "pin_names": True shows pin names that the
# stock symbol hides; "body_right": the x of the right edge of the body, to
# widen it for the pin names; "status": the Status field, PROPOSAL when absent;
# "extra_pins": [(stock pin number to copy, new number, new name, (x, y, angle))],
# for a part with a pin the stock symbol lacks, such as a switch common.
SYMBOLS = {
    "PCA9554": (
        "Interface_Expansion", "TCA9554DW",
        {
            "Value": "PCA9554",
            "Footprint": "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
            "Datasheet": "",
            "Description": (
                "8-bit I2C I/O expander with interrupt, 100 kOhm pull-ups, SOIC-16 wide. "
                "Drawn from the stock TCA9554DW. Pinout from memory of the PCA9554 data sheet: "
                "1 A0, 2 A1, 3 A2, 4-7 P0-P3, 8 VSS, 9-12 P4-P7, 13 INT, 14 SCL, 15 SDA, 16 VDD. "
                "Same as the TCA9554DW except the name of pin 8. To check against the data sheet."
            ),
            "ki_keywords": "I2C expander GPIO PCA9554 PCA9554A",
            "ki_fp_filters": "SOIC*7.5x10.3mm*P1.27mm*",
        },
        {"8": "VSS"},
    ),
    "DS1338": (
        "Timer_RTC", "DS1307+",
        {
            "Value": "DS1338",
            "Footprint": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            "Datasheet": "",
            "Description": (
                "I2C real-time clock with battery input, 3.0 V or 3.3 V grade, SOIC-8, address 0x68. "
                "Drawn from the stock DS1307+. Pinout from memory of the DS1338 data sheet, "
                "same as the DS1307: 1 X1, 2 X2, 3 VBAT, 4 GND, 5 SDA, 6 SCL, 7 SQW/OUT, 8 VCC. "
                "To check against the data sheet."
            ),
            "ki_keywords": "RTC I2C clock DS1338",
            "ki_fp_filters": "SOIC*3.9x4.9mm*P1.27mm*",
        },
        {},
    ),
    "Q_PMOS_GDS": (
        "Device", "Q_PMOS",
        {
            "Value": "Q_PMOS_GDS",
            "Footprint": "Package_TO_SOT_THT:TO-220-3_Vertical",
            "Datasheet": "",
            "Description": (
                "P-channel MOSFET, TO-220, pads 1 gate, 2 drain, 3 source. Drawn from the stock "
                "Q_PMOS with its letter pins numbered for the TO-220 pad order that parts such as "
                "the IRF9540N use. Pin order assumed. To check against the data sheet of the part bought."
            ),
            "ki_keywords": "PMOS P-MOS P-MOSFET transistor TO-220",
            "ki_fp_filters": "TO?220*",
        },
        {},
        {"numbers": {"G": "1", "D": "2", "S": "3"}},
    ),
    "Q_PMOS_GSD_SOT23": (
        "Device", "Q_PMOS",
        {
            "Value": "Q_PMOS_GSD_SOT23",
            "Footprint": "Package_TO_SOT_SMD:SOT-23",
            "Datasheet": "",
            "Description": (
                "P-channel MOSFET, SOT-23, pads 1 gate, 2 source, 3 drain. Drawn from the stock "
                "Q_PMOS with its letter pins numbered for the SOT-23 pad order that parts such as "
                "the AO3401A and DMG2305UX use, from memory. Common, not universal: to verify "
                "against the data sheet of the part bought."
            ),
            "ki_keywords": "PMOS P-MOS P-MOSFET transistor SOT-23",
            "ki_fp_filters": "SOT?23*",
        },
        {},
        {"numbers": {"G": "1", "S": "2", "D": "3"}},
    ),
    "ILI9341_Socket_1x14": (
        "Connector_Generic", "Conn_01x14",
        {
            "Value": "ILI9341_Socket_1x14",
            "Footprint": "Connector_PinSocket_2.54mm:PinSocket_1x14_P2.54mm_Vertical",
            "Datasheet": "",
            "Description": (
                "Socket for a 2.8 inch ILI9341 SPI display module, one row of 14 on 2.54 mm: "
                "1 VCC, 2 GND, 3 CS, 4 RESET, 5 DC/RS, 6 SDI(MOSI), 7 SCK, 8 LED, 9 SDO(MISO), "
                "10 T_CLK, 11 T_CS, 12 T_DIN, 13 T_DO, 14 T_IRQ. Drawn from the stock Conn_01x14 "
                "with named pins. Order typical of MSP2807 class modules, from memory: "
                "to verify against the module bought."
            ),
            "ki_keywords": "ILI9341 TFT display module socket header",
        },
        {"1": "VCC", "2": "GND", "3": "CS", "4": "RESET", "5": "DC/RS", "6": "SDI(MOSI)", "7": "SCK",
         "8": "LED", "9": "SDO(MISO)", "10": "T_CLK", "11": "T_CS", "12": "T_DIN", "13": "T_DO", "14": "T_IRQ"},
        {"pin_names": True, "body_right": 13.97},
    ),
    "ILI9341_Module": (
        "Mechanical", "Housing",
        {
            "Reference": "DS",
            "Value": "ILI9341_Module",
            "Datasheet": "",
            "Description": (
                "2.8 inch ILI9341 SPI display module, 240 x 320, bought, not soldered. It plugs "
                "into its socket and has no pins of its own on the schematic. Drawn from the "
                "stock Housing symbol. Module size and pin order to verify against the module bought."
            ),
            "ki_keywords": "ILI9341 TFT display module",
            "ki_fp_filters": "",
        },
        {},
    ),
    "MAX98357A": (
        "Audio", "MAX98357A",
        {
            "Value": "MAX98357A",
            "Footprint": "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
            "Datasheet": "",
            "Description": (
                "Mono I2S class-D DAC and 3.2 W amplifier, 2.5-5.5 V, TQFN-16-EP. "
                "Drawn from the stock Audio:MAX98357A with thermal pad 17 changed from unspecified "
                "to passive so grounding EP is ERC-clean. To check against the data sheet."
            ),
            "ki_keywords": "I2S class-D audio amplifier MAX98357A",
            "ki_fp_filters": "TQFN*1EP*3x3mm*P0.5mm*",
        },
        {},
        {"pin_types": {"17": "passive"}},
    ),
    "SD_Card_Hirose_DM1AA": (
        "Connector", "SD_Card_Receptacle",
        {
            "Value": "SD_Card_Hirose_DM1AA",
            "Footprint": "Connector_Card:SD_Hirose_DM1AA_SF_PEJ82",
            "Datasheet": "",
            "Description": (
                "Full-size SD card socket, push-push, with card detect and write protect switches, "
                "Hirose DM1AA-SF-PEJ(82) class. Drawn from the stock SD_Card_Receptacle with pins "
                "named for SPI mode and numbered for the stock footprint pads: 1 DAT3/CS, 2 CMD/DI, "
                "3 VSS1, 4 VDD, 5 CLK, 6 VSS2, 7 DAT0/DO, 8 DAT1, 9 DAT2, CP card detect, WP write "
                "protect, SW the switch common, SH the shell. Which pad is the switch common and the "
                "switch polarity are from memory: to check against the data sheet."
            ),
            "ki_keywords": "SD card socket connector holotape",
            "ki_fp_filters": "SD*Hirose*DM1AA*",
        },
        {"1": "DAT3/CS", "2": "CMD/DI", "7": "DAT0/DO", "10": "CD", "11": "WP"},
        {"numbers": {"10": "CP", "11": "WP"}, "extra_pins": [("SH", "SW", "COM", (15.24, -15.24, 180))]},
    ),
    "D_TVS_Unidir": (
        "Diode", "SMAJ26A",
        {
            "Value": "D_TVS_Unidir",
            "Footprint": "Diode_THT:D_DO-15_P12.70mm_Horizontal",
            "Datasheet": "",
            "Description": (
                "Unidirectional TVS diode, 600 W class, DO-15, pad 1 cathode, pad 2 anode. "
                "Drawn from the stock SMAJ26A with a through-hole footprint. "
                "Standoff voltage and pad order to check against the data sheet of the part bought."
            ),
            "ki_keywords": "TVS unidirectional diode transient voltage suppressor DO-15",
            "ki_fp_filters": "D*DO?15*",
        },
        {"1": "K", "2": "A"},
    ),
    "PAM8302A_Module": (
        "Connector_Generic", "Conn_01x07",
        {
            "Reference": "M",
            "Value": "PAM8302A_Module",
            "Footprint": "",
            "Datasheet": "",
            "Description": (
                "PAM8302A mono class-D amplifier breakout module, seven pins: 1 VIN, 2 GND, 3 SD, "
                "4 A+, 5 A- on the input edge, 6 OUT+, 7 OUT- on the output edge. Drawn from the "
                "stock Conn_01x07 with named pins. Pin order assumed; take it from the module bought."
            ),
            "ki_keywords": "PAM8302 amplifier class-D module breakout",
        },
        {"1": "VIN", "2": "GND", "3": "SD", "4": "A+", "5": "A-", "6": "OUT+", "7": "OUT-"},
        {"pin_names": True, "body_right": 10.16},
    ),
    "V_PROT": (
        "power", "+5V",
        {"Value": "V_PROT", "Description": "Power symbol: the protected load supply V_PROT, after F1 and D1."},
        {},
        {"status": POWER},
    ),
    "V_SW": (
        "power", "+5V",
        {"Value": "V_SW", "Description": "Power symbol: the switched load rail V_SW, after the arm switch Q1."},
        {},
        {"status": POWER},
    ),
    "+V_S": (
        "power", "+5V",
        {"Value": "+V_S", "Description": "Power symbol: the sensor supply +V_S, V_PROT through F2."},
        {},
        {"status": POWER},
    ),
    "VBUS_5V": (
        "power", "+5V",
        {"Value": "VBUS_5V", "Description": "Power symbol: protected USB-C 5 V input VBUS_5V, after F1 and D1."},
        {},
        {"status": POWER},
    ),
    "VSYS": (
        "power", "+5V",
        {"Value": "VSYS", "Description": "Power symbol: BQ24075 power-path system rail VSYS (3.0 V to 5.5 V)."},
        {},
        {"status": POWER},
    ),
    "VBAT": (
        "power", "+5V",
        {"Value": "VBAT", "Description": "Power symbol: 1S LiPo battery terminal rail VBAT (3.0 V to 4.2 V)."},
        {},
        {"status": POWER},
    ),
    "VDD_BAT": (
        "power", "+3V3",
        {"Value": "VDD_BAT", "Description": "Power symbol: always-on SNVS RTC and ONOFF backup rail VDD_BAT, about 3.1 V after D3."},
        {},
        {"status": POWER},
    ),
    "SD_3V3": (
        "power", "+3V3",
        {"Value": "SD_3V3", "Description": "Power symbol: switched 3.3 V rail for the holotape SD card slot."},
        {},
        {"status": POWER},
    ),
}


def _field(name: str, value: str, like: list) -> list:
    node = copy.deepcopy(like)
    node[1] = name
    node[2] = value
    if sexp.child(node, "hide") is None:
        node.insert(4, [Sym("hide"), Sym("yes")])
    return node


def own_symbol(libs: SymbolLibs, name: str) -> list:
    lib, stock, fields, renames = SYMBOLS[name][:4]
    opts = SYMBOLS[name][4] if len(SYMBOLS[name]) > 4 else {}
    # get() merges a derived stock symbol into its parent and names it lib:stock.
    node = libs.get(f"{lib}:{stock}")
    node[1] = name
    props = {p[1]: p for p in sexp.children(node, "property")}
    for key, val in fields.items():
        if key in props:
            props[key][2] = val
        else:
            last = max(i for i, it in enumerate(node) if sexp.tag(it) == "property")
            props[key] = _field(key, val, props["Datasheet"])
            node.insert(last + 1, props[key])
    # A user field with the proposal note, where KiCad puts user fields.
    status = opts.get("status", PROPOSAL)
    node.insert(node.index(props["Description"]) + 1, _field("Status", status, props["Datasheet"]))
    if opts.get("pin_names"):
        names = sexp.child(node, "pin_names")
        if names is not None:
            node[node.index(names)] = [Sym("pin_names"), [Sym("offset"), 1.016]]
    numbers = opts.get("numbers", {})
    pin_types = opts.get("pin_types", {})
    if "body_right" in opts:
        body = sexp.children(sexp.children(node, "symbol")[0], "rectangle")[0]
        sexp.child(body, "end")[1] = opts["body_right"]
    for unit in sexp.children(node, "symbol"):
        unit[1] = name + unit[1][len(stock):]
        for like, num, pname, (x, y, ang) in opts.get("extra_pins", []):
            src = [p for p in sexp.children(unit, "pin") if sexp.value(p, "number") == like]
            if src:
                pin = copy.deepcopy(src[0])
                sexp.child(pin, "at")[1:4] = [Sym(str(v)) for v in (x, y, ang)]
                sexp.child(pin, "name")[1] = pname
                sexp.child(pin, "number")[1] = num
                unit.insert(unit.index(src[0]) + 1, pin)
        for pin in sexp.children(unit, "pin"):
            num = sexp.value(pin, "number")
            if num in pin_types:
                pin[1] = Sym(pin_types[num])
            if num in renames:
                sexp.child(pin, "name")[1] = renames[num]
            if num in numbers:
                sexp.child(pin, "number")[1] = numbers[num]
        if numbers:
            # KiCad keeps the pins of a unit in pin number order.
            pins = [i for i, it in enumerate(unit) if sexp.tag(it) == "pin"]
            ordered = sorted((unit[i] for i in pins), key=lambda p: _num_key(sexp.value(p, "number")))
            for i, p in zip(pins, ordered):
                unit[i] = p
    return node


def _num_key(num: str):
    return (0, int(num), "") if num.isdigit() else (1, 0, num)


# MYIR MYC-Y6ULX-V2 (i.MX 6ULL, 140 castellated pads, 1.0 mm pitch, 37 x 39 mm).
# Pad numbers and names from MYIR MYC-Y6ULX Pin List Ver 1.3 (2018-05-18).
# Split into four functional units so schematics stay legible on A3 sheets.
MYC_Y6ULX_UNITS = (
    (
        [
            ("37", "VDD_3V3", "power_in"),
            ("38", "VDD_3V3", "power_in"),
            ("39", "VDD_BAT", "power_in"),
            ("1", "ONOFF", "input"),
            ("2", "POR_B", "input"),
            ("3", "PMIC_ON_REQ", "output"),
            ("4", "BOOT_MODE0", "input"),
            ("5", "BOOT_MODE1", "input"),
            ("33", "CLK1_N", "bidirectional"),
            ("34", "CLK1_P", "bidirectional"),
            ("6", "GND", "power_in"),
            ("16", "GND", "power_in"),
            ("23", "GND", "power_in"),
            ("26", "GND", "power_in"),
            ("29", "GND", "power_in"),
            ("32", "GND", "power_in"),
            ("35", "GND", "power_in"),
            ("36", "GND", "power_in"),
        ],
        [
            ("7", "SNVS_TAMPER8", "bidirectional"),
            ("8", "SNVS_TAMPER7", "bidirectional"),
            ("9", "SNVS_TAMPER6", "bidirectional"),
            ("10", "SNVS_TAMPER5", "bidirectional"),
            ("11", "SNVS_TAMPER4", "bidirectional"),
            ("12", "SNVS_TAMPER3", "bidirectional"),
            ("13", "SNVS_TAMPER2", "bidirectional"),
            ("14", "SNVS_TAMPER1", "bidirectional"),
            ("15", "SNVS_TAMPER0", "bidirectional"),
            ("17", "JTAG_TCK", "bidirectional"),
            ("18", "JTAG_TDI", "bidirectional"),
            ("19", "JTAG_NTRST", "bidirectional"),
            ("20", "JTAG_TMS", "bidirectional"),
            ("21", "JTAG_TDO", "bidirectional"),
            ("22", "JTAG_MOD", "bidirectional"),
            ("25", "USB_OTG1_VBUS", "power_in"),
            ("30", "USB_OTG1_DN", "bidirectional"),
            ("31", "USB_OTG1_DP", "bidirectional"),
            ("24", "USB_OTG2_VBUS", "passive"),
            ("27", "USB_OTG2_DP", "bidirectional"),
            ("28", "USB_OTG2_DN", "bidirectional"),
        ],
    ),
    (
        [
            ("40", "GPIO1_IO00", "bidirectional"),
            ("41", "GPIO1_IO01", "bidirectional"),
            ("42", "GPIO1_IO02", "bidirectional"),
            ("43", "GPIO1_IO03", "bidirectional"),
            ("44", "GPIO1_IO04", "bidirectional"),
            ("45", "GPIO1_IO05", "bidirectional"),
            ("48", "GPIO1_IO08", "bidirectional"),
            ("49", "GPIO1_IO09", "bidirectional"),
            ("51", "UART1_TXD", "bidirectional"),
            ("52", "UART1_RXD", "bidirectional"),
            ("53", "UART1_RTS", "bidirectional"),
            ("54", "UART1_CTS", "bidirectional"),
            ("55", "UART2_TXD", "bidirectional"),
            ("56", "UART2_RXD", "bidirectional"),
            ("57", "UART2_RTS", "bidirectional"),
            ("58", "UART2_CTS", "bidirectional"),
            ("60", "UART3_TXD", "bidirectional"),
            ("61", "UART3_RXD", "bidirectional"),
            ("62", "UART3_RTS", "bidirectional"),
            ("63", "UART3_CTS", "bidirectional"),
            ("64", "UART4_TXD", "bidirectional"),
            ("65", "UART4_RXD", "bidirectional"),
            ("66", "UART5_TXD", "bidirectional"),
            ("67", "UART5_RXD", "bidirectional"),
        ],
        [
            ("78", "ENET2_TX_CLK", "bidirectional"),
            ("79", "ENET2_RXD0", "bidirectional"),
            ("80", "ENET2_CRS_DV", "bidirectional"),
            ("81", "ENET2_RXER", "bidirectional"),
            ("82", "ENET2_RXD1", "bidirectional"),
            ("83", "ENET2_TXEN", "bidirectional"),
            ("84", "ENET2_TXD1", "bidirectional"),
            ("85", "ENET2_TXD0", "bidirectional"),
            ("46", "MDIO", "bidirectional"),
            ("47", "MDC", "output"),
            ("69", "ETH1_LED1", "passive"),
            ("70", "ETH1_LED2", "passive"),
            ("72", "ETH1_TXN", "passive"),
            ("73", "ETH1_TXP", "passive"),
            ("75", "ETH1_RXN", "passive"),
            ("76", "ETH1_RXP", "passive"),
            ("50", "GND", "power_in"),
            ("59", "GND", "power_in"),
            ("68", "GND", "power_in"),
            ("71", "GND", "power_in"),
            ("74", "GND", "power_in"),
            ("77", "GND", "power_in"),
            ("86", "GND", "power_in"),
        ],
    ),
    (
        [
            ("87", "LCD_DATA0", "bidirectional"),
            ("88", "LCD_DATA1", "bidirectional"),
            ("89", "LCD_DATA2", "bidirectional"),
            ("90", "LCD_DATA3", "bidirectional"),
            ("91", "LCD_DATA4", "bidirectional"),
            ("92", "LCD_DATA5", "bidirectional"),
            ("93", "LCD_DATA6", "bidirectional"),
            ("94", "LCD_DATA7", "bidirectional"),
            ("96", "LCD_DATA8", "bidirectional"),
            ("97", "LCD_DATA9", "bidirectional"),
            ("98", "LCD_DATA10", "bidirectional"),
            ("99", "LCD_DATA11", "bidirectional"),
            ("100", "LCD_DATA12", "bidirectional"),
            ("101", "LCD_DATA13", "bidirectional"),
            ("102", "LCD_DATA14", "bidirectional"),
            ("103", "LCD_DATA15", "bidirectional"),
        ],
        [
            ("114", "LCD_RESET", "bidirectional"),
            ("115", "LCD_VSYNC", "bidirectional"),
            ("116", "LCD_HSYNC", "bidirectional"),
            ("117", "LCD_DE", "bidirectional"),
            ("118", "LCD_PCLK", "bidirectional"),
            ("105", "LCD_DATA16", "bidirectional"),
            ("106", "LCD_DATA17", "bidirectional"),
            ("107", "LCD_DATA18", "bidirectional"),
            ("108", "LCD_DATA19", "bidirectional"),
            ("109", "LCD_DATA20", "bidirectional"),
            ("110", "LCD_DATA21", "bidirectional"),
            ("111", "LCD_DATA22", "bidirectional"),
            ("112", "LCD_DATA23", "bidirectional"),
            ("95", "GND", "power_in"),
            ("104", "GND", "power_in"),
            ("113", "GND", "power_in"),
        ],
    ),
    (
        [
            ("122", "SD1_DATA3", "bidirectional"),
            ("123", "SD1_DATA2", "bidirectional"),
            ("124", "SD1_DATA1", "bidirectional"),
            ("125", "SD1_DATA0", "bidirectional"),
            ("126", "SD1_CMD", "bidirectional"),
            ("127", "SD1_CLK", "bidirectional"),
            ("119", "NAND_DQS", "bidirectional"),
            ("120", "NAND_CE1", "bidirectional"),
            ("121", "GND", "power_in"),
            ("128", "GND", "power_in"),
        ],
        [
            ("129", "CSI_DATA7", "bidirectional"),
            ("130", "CSI_DATA6", "bidirectional"),
            ("131", "CSI_DATA5", "bidirectional"),
            ("132", "CSI_DATA4", "bidirectional"),
            ("133", "CSI_DATA3", "bidirectional"),
            ("134", "CSI_DATA2", "bidirectional"),
            ("135", "CSI_DATA1", "bidirectional"),
            ("136", "CSI_DATA0", "bidirectional"),
            ("137", "CSI_VSYNC", "bidirectional"),
            ("138", "CSI_HSYNC", "bidirectional"),
            ("139", "CSI_PIXCLK", "bidirectional"),
            ("140", "CSI_MCLK", "bidirectional"),
        ],
    ),
)


def _sym_prop(name: str, value: str, x: float, y: float, hide: bool = False, justify: str = "") -> list:
    effects: list = [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]
    if justify:
        effects.append([Sym("justify"), Sym(justify)])
    node: list = [
        Sym("property"), name, value,
        [Sym("at"), x, y, 0],
        [Sym("show_name"), Sym("no")],
        [Sym("do_not_autoplace"), Sym("no")],
    ]
    if hide:
        node.append([Sym("hide"), Sym("yes")])
    node.append(effects)
    return node


def _sym_pin(num: str, name: str, ptype: str, x: float, y: float, angle: int) -> list:
    return [
        Sym("pin"), Sym(ptype), Sym("line"),
        [Sym("at"), round(x, 4), round(y, 4), angle],
        [Sym("length"), 2.54],
        [Sym("name"), name, [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]],
        [Sym("number"), num, [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]]]],
    ]


def myc_y6ulx_v2_symbol() -> list:
    """Build the 4-unit MYIR MYC-Y6ULX-V2 SOM symbol from MYC_Y6ULX_UNITS."""
    name = "MYC-Y6ULX-V2"
    half_w = 17.78
    pin_x = 20.32
    node: list = [
        Sym("symbol"), name,
        [Sym("pin_names"), [Sym("offset"), 1.016]],
        [Sym("exclude_from_sim"), Sym("no")],
        [Sym("in_bom"), Sym("yes")],
        [Sym("on_board"), Sym("yes")],
        [Sym("in_pos_files"), Sym("yes")],
        [Sym("duplicate_pin_numbers_are_jumpers"), Sym("no")],
        _sym_prop("Reference", "U", -half_w, 33.02, justify="left"),
        _sym_prop("Value", name, 0, 33.02, justify="left"),
        _sym_prop("Footprint", "RobCo:MYC-Y6ULX-V2_37x39mm_P1.0mm", -half_w, -33.02, hide=True, justify="left"),
        _sym_prop("Datasheet", "", 0, 0, hide=True),
        _sym_prop(
            "Description",
            "MYIR MYC-Y6ULX-V2 System-on-Module, NXP i.MX 6ULL Cortex-A7, 140 castellated pads on 1.0 mm "
            "pitch, 37 x 39 mm. 4 functional units (1: Power/SNVS/Boot/JTAG/USB, 2: GPIO1/UART/ENET, "
            "3: eLCDIF, 4: USDHC1/NAND/CSI). Pad numbers from MYIR MYC-Y6ULX Pin List Ver 1.3 (2018-05-18). "
            "To check against the data sheet and module schematic before ordering.",
            0, 0, hide=True,
        ),
        _sym_prop("Status", PROPOSAL, 0, 0, hide=True),
        _sym_prop("ki_keywords", "MYIR MYC-Y6ULX-V2 iMX6ULL SOM Cortex-A7", 0, 0, hide=True),
        _sym_prop("ki_fp_filters", "MYC-Y6ULX*", 0, 0, hide=True),
    ]
    for idx, (left_pins, right_pins) in enumerate(MYC_Y6ULX_UNITS, start=1):
        rows = max(len(left_pins), len(right_pins))
        top_y = round(((rows - 1) / 2.0) * 2.54, 4)
        if rows % 2 == 0:
            top_y = round(top_y + 1.27, 4)
        bot_y = round(top_y - (rows - 1) * 2.54, 4)
        rect_top = round(top_y + 2.54, 4)
        rect_bot = round(bot_y - 2.54, 4)
        unit: list = [
            Sym("symbol"), f"{name}_{idx}_1",
            [
                Sym("rectangle"),
                [Sym("start"), -half_w, rect_top],
                [Sym("end"), half_w, rect_bot],
                [Sym("stroke"), [Sym("width"), 0.254], [Sym("type"), Sym("default")]],
                [Sym("fill"), [Sym("type"), Sym("background")]],
            ],
        ]
        for row, (num, pname, ptype) in enumerate(left_pins):
            unit.append(_sym_pin(num, pname, ptype, -pin_x, top_y - row * 2.54, 0))
        for row, (num, pname, ptype) in enumerate(right_pins):
            unit.append(_sym_pin(num, pname, ptype, pin_x, top_y - row * 2.54, 180))
        node.append(unit)
    node.append([Sym("embedded_fonts"), Sym("no")])
    return node


def library(libs: SymbolLibs) -> list:
    syms = [(n, own_symbol(libs, n)) for n in SYMBOLS]
    syms.append(("MYC-Y6ULX-V2", myc_y6ulx_v2_symbol()))
    syms.sort(key=lambda item: item[0])
    return [
        Sym("kicad_symbol_lib"),
        [Sym("version"), LIB_VERSION],
        [Sym("generator"), "robco_gen"],
        [Sym("generator_version"), "10.0"],
    ] + [sym for _, sym in syms]


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(own_lib_dir(), "RobCo.kicad_sym")
    write_if_changed(out, sexp.dump_file(library(SymbolLibs())))


if __name__ == "__main__":
    main()
