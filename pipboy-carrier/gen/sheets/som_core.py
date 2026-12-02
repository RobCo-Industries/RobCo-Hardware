"""Sheet 2: MYIR MYC-Y6ULX-V2 SOM Unit 1 (Power, SNVS, Boot, USB) and
Unit 2 (GPIO1, UART1-5, Controls, ENET2).

Spec section 4.2.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import (
    C0603, C0805, H_FIELDS, SOM_FP, SW_DIP2, SW_TACT, decoupling, note, res,
    sideways, testpoint,
)

SOM_DESC = ("MYIR MYC-Y6ULX-V2 System-on-Module (i.MX 6ULL, 512 MB DDR3L, 4 GB eMMC, "
            "140 castellated pads, 1.0 mm pitch). Verify against MYIR schematic before ordering.")


def _unit1_core(s: Schematic) -> None:
    s.frame("U1A: SOM Power, SNVS, Boot Mode and USB OTG1 (pads 1-39)", (g(10), g(14)), (g(160), g(186)))
    u1a = s.symbol("RobCo:MYC-Y6ULX-V2", "U1", "MYC-Y6ULX-V2", (g(96), g(88)), unit=1,
                   footprint=SOM_FP, ref_at=(g(-14), g(-30)), value_at=(g(2), g(-30)),
                   description=SOM_DESC)

    # Power pins (left top)
    sideways(s, u1a, "37", "+3V3", stub=g(6))
    sideways(s, u1a, "38", "+3V3", stub=g(6))
    sideways(s, u1a, "39", "VDD_BAT", stub=g(6))

    # SNVS control & boot pins
    s.global_label(u1a, "1", "PWR_ONOFF", shape="input", stub=g(8))
    s.global_label(u1a, "2", "SOM_POR_B", shape="input", stub=g(8))
    s.global_label(u1a, "3", "PMIC_ON_REQ", shape="output", stub=g(8))
    s.global_label(u1a, "4", "BOOT_MODE0", shape="input", stub=g(8))
    s.global_label(u1a, "5", "BOOT_MODE1", shape="input", stub=g(8))

    # Unused clocks & SNVS tamper / JTAG / OTG2
    for pin in ("33", "34", "7", "8", "9", "10", "11", "12", "13", "14", "15",
                "17", "18", "19", "20", "21", "22", "24", "27", "28"):
        s.no_connect(u1a, pin)

    # Grounds (Unit 1)
    for pin in ("6", "16", "23", "26", "29", "32", "35", "36"):
        sideways(s, u1a, pin, "GND", stub=g(4))

    # USB OTG1 (VBUS + D-/D+ to USB-C)
    sideways(s, u1a, "25", "VBUS_5V", stub=g(6))
    s.global_label(u1a, "30", "USB_DN", shape="bidirectional", stub=g(6))
    s.global_label(u1a, "31", "USB_DP", shape="bidirectional", stub=g(6))

    # Local SOM decoupling
    decoupling(s, "C21", "22u", (g(22), g(28)), "+3V3", fp=C0805, desc="SOM VDD_3V3 bulk decoupling")
    decoupling(s, "C22", "100n", (g(36), g(28)), "+3V3", fp=C0603, desc="SOM VDD_3V3 pad 37 decoupling")
    decoupling(s, "C23", "100n", (g(50), g(28)), "+3V3", fp=C0603, desc="SOM VDD_3V3 pad 38 decoupling")
    decoupling(s, "C24", "100n", (g(64), g(28)), "VDD_BAT", fp=C0603, desc="SOM VDD_BAT pad 39 decoupling")

    # Reset button SW2 + C20 + TP11 on SOM_POR_B
    sw2 = s.symbol("Switch:SW_Push", "SW2", "RESET", (g(36), g(142)), footprint=SW_TACT,
                   ref_at=(g(-3), g(-4)), value_at=(g(-3), g(4)),
                   description="Hardware reset button pulling POR_B low.")
    s.global_label(sw2, "1", "SOM_POR_B", shape="passive", stub=g(4))
    s.power(sw2, "2", "GND", stub=g(3))
    c20 = s.symbol("Device:C", "C20", "100n", (g(22), g(150)), footprint=C0603,
                   ref_at=(g(2), g(-1)), value_at=(g(2), g(1)),
                   description="Debounce / ESD capacitor on POR_B.")
    s.global_label(c20, "1", "SOM_POR_B", shape="passive", stub=g(2))
    s.power(c20, "2", "GND", stub=g(1))
    tp11 = testpoint(s, "TP11", "SOM_POR_B", (g(54), g(140)), desc="Reset test point on POR_B")
    s.global_label(tp11, "1", "SOM_POR_B", shape="passive", stub=g(2))

    # 2-way Boot Mode DIP switch SW1 (1 kOhm pulldowns beating 10 kOhm SOM pull-ups)
    sw1 = s.symbol("Switch:SW_DIP_x02", "SW1", "BOOT_MODE", (g(112), g(156)), footprint=SW_DIP2,
                   ref_at=(g(-6), g(-6)), value_at=(g(-6), g(6)),
                   description="2-way boot mode DIP switch. Default eMMC boot (10): pos1 ON, pos2 OFF. "
                               "Serial downloader rescue (01): pos1 OFF, pos2 ON.")
    r20 = res(s, "R20", "1k", (g(94), sw1.pin("1")[1]), horizontal=True,
              desc="BOOT_MODE0 pulldown through SW1.1 (beats 10 kOhm SOM pull-up)")
    s.wire(sw1.pin("1"), r20.pin("2"))
    s.global_label(r20, "1", "BOOT_MODE0", shape="output", stub=g(4))
    s.power(sw1, "4", "GND", stub=g(4))

    r21 = res(s, "R21", "1k", (g(94), sw1.pin("2")[1] + g(7)), horizontal=True,
              desc="BOOT_MODE1 pulldown through SW1.2 (beats 10 kOhm SOM pull-up)")
    s.wire(sw1.pin("2"), (sw1.pin("2")[0] - g(2), sw1.pin("2")[1]),
           (sw1.pin("2")[0] - g(2), r21.pin("2")[1]), r21.pin("2"))
    s.global_label(r21, "1", "BOOT_MODE1", shape="output", stub=g(4))
    s.power(sw1, "3", "GND", stub=g(4))

    note(s, "BOOT_MODE[1:0] (10k pull-ups on SOM): SW1.1=ON, SW1.2=OFF -> 10 (eMMC internal boot).\n"
            "Rescue / USB SDP (P2): SW1.1=OFF, SW1.2=ON -> 01 (Serial Downloader on USB-C).",
         (g(14), g(180)))


def _unit2_gpio(s: Schematic) -> None:
    s.frame("U1B: SOM GPIO1, UART1-5, Controls and Holotape/Audio Control (pads 40-86)",
            (g(166), g(14)), (g(310), g(186)))
    u1b = s.symbol("RobCo:MYC-Y6ULX-V2", "U1", "MYC-Y6ULX-V2", (g(238), g(96)), unit=2,
                   footprint=SOM_FP, ref_at=(g(-14), g(-34)), value_at=(g(2), g(-34)),
                   description=SOM_DESC)

    left_nets = [
        ("40", "VBAT_ADC", "input"),
        ("41", "BAT_SENSE_EN", "output"),
        ("42", "I2C1_SCL", "bidirectional"),
        ("43", "I2C1_SDA", "bidirectional"),
        ("44", "CHG_STAT_N", "input"),
        ("45", "PG_STAT_N", "input"),
        ("48", "LCD_BL_PWM", "output"),
        ("49", "BTN_PWR_SENS", "input"),
        ("51", "UART_TX", "output"),
        ("52", "UART_RX", "input"),
        ("53", "LIST_A", "input"),
        ("54", "LIST_B", "input"),
        ("55", "LIST_PUSH", "input"),
        ("56", "SUB_A", "input"),
        ("57", "SUB_B", "input"),
        ("58", "TUNE_A", "input"),
        ("60", "TUNE_B", "input"),
        ("61", "VOL_A", "input"),
        ("62", "VOL_B", "input"),
        ("63", "MODE_0", "input"),
        ("64", "MODE_1", "input"),
        ("65", "MODE_2", "input"),
        ("66", "MODE_3", "input"),
        ("67", "MODE_4", "input"),
    ]
    for pin, net, shape in left_nets:
        s.global_label(u1b, pin, net, shape=shape, stub=g(8))

    right_nets = [
        ("78", "BTN_LIGHT", "input"),
        ("79", "HOLO_PWR", "output"),
        ("80", "HOLO_BUS", "output"),
        ("81", "HOLO_CD", "input"),
        ("82", "HOLO_WP", "input"),
        ("83", "AUDIO_SD", "output"),
    ]
    for pin, net, shape in right_nets:
        s.global_label(u1b, pin, net, shape=shape, stub=g(8))

    for pin in ("84", "85", "46", "47", "69", "70", "72", "73", "75", "76"):
        s.no_connect(u1b, pin)

    for pin in ("50", "59", "68", "71", "74", "77", "86"):
        sideways(s, u1b, pin, "GND", stub=g(4))

    note(s, "All 7 Pip-Boy controls sit on native SOM GPIOs (no I2C expander).\n"
            "On-SOM Ethernet PHY1 pads (69-76) and MDIO/MDC (46-47) are left unconnected.",
         (g(170), g(180)))


def draw(s: Schematic) -> None:
    _unit1_core(s)
    _unit2_gpio(s)
