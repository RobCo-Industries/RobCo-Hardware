"""Sheet 4: 40-pin 0.5 mm flat-ribbon FPC parallel RGB565 display connector
with 33 Ohm damping resistor arrays and TPS61165DBV PWM boost backlight driver.

Spec section 4.3.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import (
    C0603, C0805, FPC40, H_FIELDS, L_PWR, R0603, RPACK4, SOD123, SOT23_6,
    cap, decoupling, note, res, sideways,
)


def _rpack_block(s: Schematic, ref: str, at, pairs) -> None:
    """Place a 4x33 Ohm resistor array rotated 90 deg: pins 1..4 on left, 8..5 on right."""
    rn = s.symbol("Device:R_Pack04", ref, "33R", at, rot=90, footprint=RPACK4,
                  ref_at=(g(0), g(-7)), value_at=(g(0), g(-5)),
                  description="4 x 33 Ohm series damping resistor array for eLCDIF bus, 4x0603.")
    # With rot=90: pin 1..4 are on left (top to bottom) and 8..5 are on right (top to bottom)
    # Wait: let's pair (left_pin, right_pin) explicitly: (1,8), (2,7), (3,6), (4,5)
    for (p_in, p_out), (src_net, dst_net) in zip((("1", "8"), ("2", "7"), ("3", "6"), ("4", "5")), pairs):
        s.global_label(rn, p_in, src_net, shape="input", stub=g(4))
        s.label(rn, p_out, dst_net, stub=g(4))


def _fpc_connector(s: Schematic) -> None:
    s.frame("40-pin 0.5 mm ZIF FPC flat-ribbon display (16-bit RGB565)", (g(10), g(14)), (g(188), g(204)))

    # Five 4x33 Ohm series resistor arrays on the left
    _rpack_block(s, "RN1", (g(38), g(34)), [
        ("LCD_DATA0", "FPC_B3"), ("LCD_DATA1", "FPC_B4"), ("LCD_DATA2", "FPC_B5"), ("LCD_DATA3", "FPC_B6"),
    ])
    _rpack_block(s, "RN2", (g(38), g(64)), [
        ("LCD_DATA4", "FPC_B7"), ("LCD_DATA5", "FPC_G2"), ("LCD_DATA6", "FPC_G3"), ("LCD_DATA7", "FPC_G4"),
    ])
    _rpack_block(s, "RN3", (g(38), g(94)), [
        ("LCD_DATA8", "FPC_G5"), ("LCD_DATA9", "FPC_G6"), ("LCD_DATA10", "FPC_G7"), ("LCD_DATA11", "FPC_R3"),
    ])
    _rpack_block(s, "RN4", (g(38), g(124)), [
        ("LCD_DATA12", "FPC_R4"), ("LCD_DATA13", "FPC_R5"), ("LCD_DATA14", "FPC_R6"), ("LCD_DATA15", "FPC_R7"),
    ])
    _rpack_block(s, "RN5", (g(38), g(154)), [
        ("LCD_PCLK", "FPC_PCLK"), ("LCD_HSYNC", "FPC_HSYNC"), ("LCD_VSYNC", "FPC_VSYNC"), ("LCD_DE", "FPC_DE"),
    ])

    # LCD_RESET pull-down (holds panel in reset during SOM BT_CFG boot strapping)
    r26 = res(s, "R26", "10k", (g(38), g(184)),
              desc="Pull-down holding panel reset active while SOM samples LCD_DATA boot straps")
    s.global_label(r26, "1", "LCD_RESET", shape="input", stub=g(4))
    s.power(r26, "2", "GND", stub=g(1))

    # 40-pin 0.5 mm FPC socket J2 (Hirose FH12-40S-0.5SH)
    j2 = s.symbol("Connector:Conn_01x40_Socket", "J2", "FPC 40-pin RGB565", (g(132), g(104)),
                  footprint=FPC40, ref_at=(g(4), g(-54)), value_at=(g(4), g(-52)),
                  description="40-pin 0.5 mm pitch horizontal ZIF FPC flat-ribbon socket for 16-bit RGB565 "
                              "Pip-Boy display. Standard 40-pin TFT pinout; verify against panel datasheet.")
    # Standard 40-pin RGB TFT FPC pin map:
    # 1-2 LED-, 3-4 LED+, 5 GND, 6 VDD (+3V3),
    # 7-14 R0..R7 (R0..R2=GND, R3..R7=FPC_R3..R7),
    # 15-22 G0..G7 (G0..G1=GND, G2..G7=FPC_G2..G7),
    # 23-30 B0..B7 (B0..B2=GND, B3..B7=FPC_B3..B7),
    # 31 GND, 32 PCLK, 33 DISP/RESET, 34 HSYNC, 35 VSYNC, 36 DE, 37-40 touch/NC
    pin_map = {
        "1": ("label", "BL_LED_K"),
        "2": ("label", "BL_LED_K"),
        "3": ("label", "BL_LED_A"),
        "4": ("label", "BL_LED_A"),
        "5": ("power", "GND"),
        "6": ("power", "+3V3"),
        "7": ("power", "GND"),
        "8": ("power", "GND"),
        "9": ("power", "GND"),
        "10": ("label", "FPC_R3"),
        "11": ("label", "FPC_R4"),
        "12": ("label", "FPC_R5"),
        "13": ("label", "FPC_R6"),
        "14": ("label", "FPC_R7"),
        "15": ("power", "GND"),
        "16": ("power", "GND"),
        "17": ("label", "FPC_G2"),
        "18": ("label", "FPC_G3"),
        "19": ("label", "FPC_G4"),
        "20": ("label", "FPC_G5"),
        "21": ("label", "FPC_G6"),
        "22": ("label", "FPC_G7"),
        "23": ("power", "GND"),
        "24": ("power", "GND"),
        "25": ("power", "GND"),
        "26": ("label", "FPC_B3"),
        "27": ("label", "FPC_B4"),
        "28": ("label", "FPC_B5"),
        "29": ("label", "FPC_B6"),
        "30": ("label", "FPC_B7"),
        "31": ("power", "GND"),
        "32": ("label", "FPC_PCLK"),
        "33": ("global", "LCD_RESET"),
        "34": ("label", "FPC_HSYNC"),
        "35": ("label", "FPC_VSYNC"),
        "36": ("label", "FPC_DE"),
    }
    for pin, (kind, net) in pin_map.items():
        if kind == "label":
            s.label(j2, pin, net, stub=g(4))
        elif kind == "global":
            s.global_label(j2, pin, net, shape="input", stub=g(12))
        else:
            sideways(s, j2, pin, net, stub=g(4))
    for pin in ("37", "38", "39", "40"):
        s.no_connect(j2, pin)

    decoupling(s, "C25", "10u", (g(168), g(34)), "+3V3", fp=C0805, desc="LCD panel +3V3 bulk decoupling")
    decoupling(s, "C26", "100n", (g(180), g(34)), "+3V3", fp=C0603, desc="LCD panel +3V3 HF decoupling")


def _backlight_driver(s: Schematic) -> None:
    s.frame("PWM constant-current LED backlight boost (TPS61165DBV)", (g(196), g(14)), (g(310), g(130)))
    u6 = s.symbol("Driver_LED:TPS61165DBV", "U6", "TPS61165DBV", (g(248), g(66)),
                  footprint=SOT23_6, ref_at=(g(-5), g(-10)), value_at=(g(2), g(-10)),
                  description="Constant-current white LED boost driver with PWM dimming on CTRL, SOT-23-6.")
    sideways(s, u6, "1", "+3V3", stub=g(4))
    s.power(u6, "4", "GND", stub=g(3))
    decoupling(s, "C28", "4u7", (g(214), g(44)), "+3V3", fp=C0805, desc="TPS61165 VIN input decoupling")

    # CTRL (pin 2) <- LCD_BL_PWM with 10 kOhm pull-down R28 (off during boot)
    s.global_label(u6, "2", "LCD_BL_PWM", shape="input", stub=g(14))
    r28 = res(s, "R28", "10k", (g(232), g(82)), desc="Pull-down keeping backlight off during SOM reset")
    s.wire((g(232), u6.pin("2")[1]), r28.pin("1"))
    s.junction((g(232), u6.pin("2")[1]))
    s.power(r28, "2", "GND", stub=g(1))

    # COMP (pin 5) compensation capacitor C29 (220 nF to GND)
    c29 = cap(s, "C29", "220n", (g(218), g(82)), desc="TPS61165 COMP compensation capacitor")
    s.wire(u6.pin("5"), (g(218), u6.pin("5")[1]), c29.pin("1"))
    s.power(c29, "2", "GND", stub=g(1))

    # Boost stage: +3V3 -> L2 (10 uH) -> SW (pin 3) -> D4 Schottky -> BL_LED_A + C27 (1 uF 25 V)
    l2 = s.symbol("Device:L", "L2", "10uH", (g(266), g(42)), footprint=L_PWR,
                  ref_at=(g(2), g(-1)), value_at=(g(2), g(1)),
                  description="10 uH shielded boost inductor for LED backlight, >=1 A Isat.")
    s.power(l2, "1", "+3V3", stub=g(2))
    sw_y = u6.pin("3")[1]
    s.wire(l2.pin("2"), (g(266), sw_y), u6.pin("3"))
    d4 = s.symbol("Device:D_Schottky", "D4", "B140-13-F", (g(282), sw_y), rot=180, footprint=SOD123,
                  ref_at=(g(0), g(-4)), value_at=(g(0), g(4)),
                  description="40 V 1 A Schottky boost rectifier diode, SOD-123.")
    # D_Schottky pin 2 = Anode, pin 1 = Cathode. With rot=180: anode left, cathode right
    s.wire((g(266), sw_y), d4.pin("2"))
    s.junction((g(266), sw_y))
    s.label(d4, "1", "BL_LED_A", stub=g(14))

    c27 = cap(s, "C27", "1u/25V", (g(294), g(78)), fp=C0805,
              desc="Backlight boost output capacitor, >=25 V X7R, 0805.")
    s.wire((g(294), sw_y), c27.pin("1"))
    s.junction((g(294), sw_y))
    s.power(c27, "2", "GND", stub=g(1))

    # FB (pin 6) <- BL_LED_K + R27 (10 Ohm -> 20 mA LED current = 0.2 V / R27)
    s.label(u6, "6", "BL_LED_K", stub=g(16))
    r27 = res(s, "R27", "10R", (g(266), g(82)),
              desc="Backlight current sense: I_LED = 0.2 V / R27 (10 Ohm -> 20 mA default, tune per panel)")
    s.wire((g(266), u6.pin("6")[1]), r27.pin("1"))
    s.junction((g(266), u6.pin("6")[1]))
    s.power(r27, "2", "GND", stub=g(1))

    note(s, "Powered from gated +3V3: backlight is 0 mA in SNVS off.\n"
            "I_LED = 0.2 V / R27 (10 Ohm -> 20 mA); verify panel LED Vf & If.", (g(200), g(122)))


def draw(s: Schematic) -> None:
    _fpc_connector(s)
    _backlight_driver(s)
