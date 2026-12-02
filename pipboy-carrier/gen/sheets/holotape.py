"""Sheet 6: Hot-swappable holotape deck FFC link on native 4-bit USDHC1 behind a
TXS0108EPW bidirectional Ioff bus isolator, HOLO_CD/HOLO_WP ESD, and soft-start
P-MOSFET switched rail SD_3V3 (HOLO_PWR / HOLO_BUS / HOLO_CD / HOLO_WP).

The 12-pin vertical spring-loaded pogo-pin header (mating with pipboy-cartridge
ENIG gold pads), door-detect switch, 47 kOhm pull-ups, SD bus ESD, DRV8837 reel
motor driver, and optical LED live on the companion pipboy-holotape daughterboard,
linked via a short 18-pin 0.5 mm flat FFC ribbon cable (J7 -> pipboy-holotape J1).

Spec section 4.5.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import (
    C0603, C0805, FFC18, R0603, SOT23, SOT23_6, TSSOP20,
    cap, decoupling, note, res, sideways,
)


def _bus_isolator_and_ffc(s: Schematic) -> None:
    s.frame("Motorized Holotape deck 18-pin FFC link (J7) and TXS0108EPW bus isolator", (g(10), g(14)), (g(210), g(186)))

    u4 = s.symbol("Logic_LevelTranslator:TXS0108EPW", "U4", "TXS0108EPW", (g(68), g(66)),
                  footprint=TSSOP20, ref_at=(g(-10), g(-23)), value_at=(g(6), g(-23)),
                  description="8-bit bidirectional auto-direction translator with OE and Ioff partial "
                              "power-down isolation for 4-bit USDHC1 holotape FFC link, TSSOP-20.")
    s.power(u4, "2", "+3V3", stub=g(3))
    s.power(u4, "19", "SD_3V3", stub=g(3))
    s.power(u4, "11", "GND", stub=g(3))
    decoupling(s, "C50", "100n", (g(46), g(28)), "+3V3", fp=C0603, desc="U4 VCCA decoupling")
    decoupling(s, "C51", "100n", (g(90), g(28)), "SD_3V3", fp=C0603, desc="U4 VCCB decoupling")

    # OE (pin 10) <- HOLO_BUS with 10 kOhm pull-down R63
    s.global_label(u4, "10", "HOLO_BUS", shape="input", stub=g(10))
    r63 = res(s, "R63", "10k", (g(26), g(40)), desc="Pull-down keeping TXS0108E Hi-Z until HOLO_BUS is asserted")
    s.global_label(r63, "1", "HOLO_BUS", shape="input", stub=g(2))
    s.power(r63, "2", "GND", stub=g(1))

    # 6 active USDHC1 channels: A1..A6 <-> B1..B6
    channels = [
        ("1", "20", "SD1_CLK", "BUF_CLK", "input"),
        ("3", "18", "SD1_CMD", "SD_CMD", "bidirectional"),
        ("4", "17", "SD1_DATA0", "SD_DAT0", "bidirectional"),
        ("5", "16", "SD1_DATA1", "SD_DAT1", "bidirectional"),
        ("6", "15", "SD1_DATA2", "SD_DAT2", "bidirectional"),
        ("7", "14", "SD1_DATA3", "SD_DAT3", "bidirectional"),
    ]
    for pa, pb, som_net, card_net, shape in channels:
        s.global_label(u4, pa, som_net, shape=shape, stub=g(8))
        s.label(u4, pb, card_net, stub=g(6))

    # Unused channels A7/A8, B7/B8
    for pin in ("8", "9", "12", "13"):
        s.no_connect(u4, pin)

    # 22 Ohm series damping resistor on SD_CLK at main-board driver side
    r54 = res(s, "R54", "22R", (g(116), g(50)), horizontal=True, desc="22 Ohm series damping on SD_CLK")
    s.label(r54, "1", "BUF_CLK", stub=g(4))
    s.label(r54, "2", "SD_CLK", stub=g(4))

    # 18-pin 0.5 mm horizontal ZIF FFC socket J7 -> motorized pipboy-holotape deck J1
    # Pinout (1:1 Type-A FFC, <=80 mm, GND flanking SD_CLK and shielding VSYS motor rail):
    #   1-2 SD_3V3, 3 GND, 4 SD_CLK, 5 GND, 6 SD_CMD, 7 SD_DAT0, 8 SD_DAT1, 9 GND,
    #   10 SD_DAT2, 11 SD_DAT3, 12 HOLO_CD, 13 HOLO_WP, 14 GND,
    #   15 VSYS (reel motor VM/VCC), 16 HOLO_MOT_IN1, 17 HOLO_MOT_IN2, 18 HOLO_LED
    j7 = s.symbol("Connector:Conn_01x18_Socket", "J7", "Holotape FFC 18P", (g(168), g(74)),
                  footprint=FFC18, ref_at=(g(4), g(-24)), value_at=(g(4), g(-22)),
                  description="18-pin 0.5 mm ZIF FFC connector (Hirose FH12-18S-0.5SH) to motorized "
                              "pipboy-holotape SD + reel-motor deck daughterboard. Keep FFC <=80 mm.")
    ffc_map = {
        "1": ("power", "SD_3V3"),
        "2": ("power", "SD_3V3"),
        "3": ("power", "GND"),
        "4": ("label", "SD_CLK"),
        "5": ("power", "GND"),
        "6": ("label", "SD_CMD"),
        "7": ("label", "SD_DAT0"),
        "8": ("label", "SD_DAT1"),
        "9": ("power", "GND"),
        "10": ("label", "SD_DAT2"),
        "11": ("label", "SD_DAT3"),
        "12": ("global_out", "HOLO_CD"),
        "13": ("global_out", "HOLO_WP"),
        "14": ("power", "GND"),
        "15": ("power", "VSYS"),
        "16": ("global_in", "HOLO_MOT_IN1"),
        "17": ("global_in", "HOLO_MOT_IN2"),
        "18": ("global_in", "HOLO_LED"),
    }
    for pin, (kind, net) in ffc_map.items():
        if kind == "label":
            s.label(j7, pin, net, stub=g(6))
        elif kind == "global_out":
            s.global_label(j7, pin, net, shape="output", stub=g(10))
        elif kind == "global_in":
            s.global_label(j7, pin, net, shape="input", stub=g(10))
        else:
            sideways(s, j7, pin, net, stub=g(4))

    # Main-board +3V3 pull-ups on HOLO_CD and HOLO_WP (passive switches on daughterboard)
    for x, ref, net in ((g(44), "R58", "HOLO_CD"), (g(74), "R59", "HOLO_WP")):
        r = res(s, ref, "10k", (x, g(124)), desc=f"Pull-up on {net} to gated +3V3")
        s.power(r, "1", "+3V3", stub=g(1))
        s.global_label(r, "2", net, shape="passive", stub=g(2))

    # ESD protection on HOLO_CD and HOLO_WP referenced to +3V3 (zero back-feed to SD_3V3)
    # SD_CLK/CMD/DAT0..3 ESD + 47 kOhm pull-ups sit at the card mouth on pipboy-holotape.
    u10 = s.symbol("Power_Protection:USBLC6-2SC6", "U10", "USBLC6-2SC6", (g(132), g(134)),
                   footprint=SOT23_6, ref_at=(g(4), g(-6)), value_at=(g(4), g(-4)),
                   description="2-line ESD clamp on HOLO_CD and HOLO_WP at FFC entry, SOT-23-6.")
    s.power(u10, "5", "+3V3", stub=g(2))
    s.power(u10, "2", "GND", stub=g(2))
    s.global_label(u10, "1", "HOLO_CD", shape="passive", stub=g(6))
    s.global_label(u10, "3", "HOLO_WP", shape="passive", stub=g(6))
    s.no_connect(u10, "4")
    s.no_connect(u10, "6")

    note(s, "12-pin pogo header (J2), door switch (SW1), 47 kOhm pull-ups, and SD ESD live on pipboy-holotape.\n"
            "When HOLO_PWR=0 and HOLO_BUS=0, all SD pins on FFC J7 are unpowered (0 V) and Hi-Z.",
         (g(14), g(176)))


def _card_power_switch(s: Schematic) -> None:
    s.frame("Soft-start switched card rail SD_3V3 (HOLO_PWR)", (g(216), g(14)), (g(310), g(186)))
    y = g(52)
    q4 = s.symbol("RobCo:Q_PMOS_GSD_SOT23", "Q4", "AO3401A", (g(262), y), rot=90,
                  footprint=SOT23, ref_at=(g(0), g(-5)), value_at=(g(0), g(-7)),
                  description="High-side P-MOSFET switching +3V3 to SD_3V3 with Miller slow-start.")
    s.power(q4, "2", "+3V3", stub=g(4))
    s.wire(q4.pin("3"), (g(236), q4.pin("3")[1]))
    s.power_symbol("SD_3V3", (g(236), q4.pin("3")[1] - g(4)))
    s.wire((g(236), q4.pin("3")[1]), (g(236), q4.pin("3")[1] - g(4)))
    s.power_flag("SD_3V3", (g(236), g(34)))

    # R66 100 kOhm gate-to-source pull-up
    r66 = res(s, "R66", "100k", (g(282), g(66)), desc="Pull-up holding Q4 off when Q5 is off")
    s.power(r66, "1", "+3V3", stub=g(1))
    yg = g(76)
    s.wire(q4.pin("1"), (q4.pin("1")[0], yg), (g(282), yg), r66.pin("2"))

    # Miller slow-start capacitor C54 (22 nF) from gate to drain (SD_3V3)
    c54 = cap(s, "C54", "22n", (g(248), g(64)), desc="Miller slow-start capacitor (~1 ms ramp on SD_3V3)")
    s.wire((g(248), q4.pin("3")[1]), c54.pin("1"))
    s.junction((g(248), q4.pin("3")[1]))
    s.wire(c54.pin("2"), (g(248), yg), (q4.pin("1")[0], yg))
    s.junction((q4.pin("1")[0], yg))

    # R67 22 kOhm collector resistor to Q5 NPN
    r67 = res(s, "R67", "22k", (g(262), g(88)), desc="Sets Q4 gate drive and Miller ramp current")
    s.wire((q4.pin("1")[0], yg), r67.pin("1"))
    s.junction((q4.pin("1")[0], yg))

    q5 = s.symbol("Transistor_BJT:MMBT3904", "Q5", "MMBT3904", (g(260), g(108)),
                  footprint=SOT23, ref_at=(g(3), g(-2)), value_at=(g(3), g(0)),
                  description="NPN driver for Q4 card power switch, SOT-23.")
    s.wire(r67.pin("2"), q5.pin("3"))
    s.power(q5, "2", "GND", stub=g(2))

    # Base threshold divider R65 (22 kOhm) + R69 (10 kOhm) + R64 (10 kOhm pull-down on HOLO_PWR)
    r65 = res(s, "R65", "22k", (g(242), q5.pin("1")[1]), horizontal=True,
              desc="Series base resistor from HOLO_PWR (forms ~2.1 V threshold with R69)")
    s.wire(q5.pin("1"), r65.pin("2"))
    s.global_label(r65, "1", "HOLO_PWR", shape="input", stub=g(12))
    r69 = res(s, "R69", "10k", (g(250), g(120)), desc="Base-emitter threshold divider for Q5")
    s.wire((g(250), q5.pin("1")[1]), r69.pin("1"))
    s.junction((g(250), q5.pin("1")[1]))
    s.power(r69, "2", "GND", stub=g(1))
    r64 = res(s, "R64", "10k", (g(232), g(120)), desc="Pull-down keeping HOLO_PWR off in reset")
    s.wire((g(232), r65.pin("1")[1]), r64.pin("1"))
    s.junction((g(232), r65.pin("1")[1]))
    s.power(r64, "2", "GND", stub=g(1))

    # Bleed resistor R68 (1 kOhm) + SD_3V3 output decoupling
    r68 = res(s, "R68", "1k", (g(230), g(154)), desc="Discharges SD_3V3 below 0.3 V in ~36 ms when switched off")
    s.power(r68, "1", "SD_3V3", stub=g(1))
    s.power(r68, "2", "GND", stub=g(1))
    decoupling(s, "C57", "4u7", (g(254), g(154)), "SD_3V3", fp=C0805, desc="Card rail bulk decoupling")
    decoupling(s, "C53", "100n", (g(274), g(154)), "SD_3V3", fp=C0603, desc="Card rail HF decoupling")

    note(s, "Sequence: insert card (CD low) -> HOLO_PWR=1 (~1 ms ramp) ->\n"
            "HOLO_BUS=1 -> USDHC1 access. Reverse & wait 100 ms before eject.", (g(220), g(180)))


def draw(s: Schematic) -> None:
    _bus_isolator_and_ffc(s)
    _card_power_switch(s)
