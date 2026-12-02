"""Sheet 1: USB-C 5 V input, BQ24075RGT 1S LiPo charger/power-path,
always-on SNVS VDD_BAT supply (~3.1 V from 3.3 V LDO via D3), PMIC_ON_REQ-gated +3V3 buck-boost,
and high-side gated VBAT ADC divider.

Spec section 4.1.
"""

from __future__ import annotations

from common import g
from sch import Schematic

from sheets.parts import (
    C0603, C0805, CR1220, FUSE_SMD, H_FIELDS, JST_PH3, L_PWR, R0603, RIGHT,
    SMA, SOT23, SOT23_6, USBC_16P, VQFN16, VSON10, cap, decoupling, note, res,
    sideways,
)


def _usb_c_input(s: Schematic) -> None:
    s.frame("USB-C 5 V input and USB OTG1 ESD protection", (g(10), g(14)), (g(140), g(112)))
    j1 = s.symbol("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "USB-C 2.0 16P", (g(30), g(50)),
                  footprint=USBC_16P, ref_at=(g(-10), g(-20)), value_at=(g(-10), g(-18)),
                  description="USB-C 2.0 16-pin receptacle, UFP sink (5.1 kOhm CC1/CC2) + USB OTG1.")
    s.power(j1, "A1", "GND", stub=g(3))
    s.power(j1, "SH", "GND", stub=g(3))
    s.no_connect(j1, "A8")
    s.no_connect(j1, "B8")

    # VBUS -> F1 polyfuse -> VBUS_5V + D1 TVS
    vbus_y = j1.pin("A4")[1]
    f1 = s.symbol("Device:Polyfuse", "F1", "1.5A", (g(62), vbus_y), rot=90, footprint=FUSE_SMD,
                  description="SMD PTC polyfuse, 1.5 A hold, 6 V+, 1206.", **H_FIELDS)
    s.wire(j1.pin("A4"), f1.pin("1"))
    s.label_at("VBUS_RAW", (g(46), vbus_y))
    x_vbus = g(90)
    s.wire(f1.pin("2"), (x_vbus, vbus_y))
    s.power_symbol("VBUS_5V", (x_vbus, vbus_y - g(4)))
    s.wire((x_vbus, vbus_y), (x_vbus, vbus_y - g(4)))
    s.junction((x_vbus, vbus_y))
    d1 = s.symbol("RobCo:D_TVS_Unidir", "D1", "SMAJ5.0A", (x_vbus, vbus_y + g(8)), rot=270,
                  footprint=SMA, ref_at=(g(2), g(-1)), value_at=(g(2), g(1)),
                  description="Unidirectional 5 V TVS diode, SMA, short surge clamp on VBUS_5V.")
    s.wire((x_vbus, vbus_y), d1.pin("1"))
    s.power(d1, "2", "GND", stub=g(2))
    decoupling(s, "C1", "10u", (g(112), vbus_y + g(6)), "VBUS_5V", fp=C0805, desc="VBUS_5V bulk decoupling")

    # CC1 / CC2 5.1 kOhm pulldowns via net labels, so no wire crosses D+/D-
    s.label(j1, "A5", "USB_CC1", stub=g(4))
    s.label(j1, "B5", "USB_CC2", stub=g(4))
    r1 = res(s, "R1", "5k1", (g(64), g(90)), desc="USB-C CC1 5.1 kOhm pulldown (UFP sink)")
    s.label(r1, "1", "USB_CC1", stub=g(2))
    s.power(r1, "2", "GND", stub=g(1))
    r2 = res(s, "R2", "5k1", (g(80), g(90)), desc="USB-C CC2 5.1 kOhm pulldown (UFP sink)")
    s.label(r2, "1", "USB_CC2", stub=g(2))
    s.power(r2, "2", "GND", stub=g(1))

    # USB D+ / D- joined via labels (A6+B6 -> USB_DP_CON, A7+B7 -> USB_DN_CON) -> U9 USBLC6-2SC6
    s.label(j1, "A7", "USB_DN_CON", stub=g(4))
    s.label(j1, "B7", "USB_DN_CON", stub=g(4))
    s.label(j1, "A6", "USB_DP_CON", stub=g(4))
    s.label(j1, "B6", "USB_DP_CON", stub=g(4))

    u9 = s.symbol("Power_Protection:USBLC6-2SC6", "U9", "USBLC6-2SC6", (g(104), g(66)),
                  footprint=SOT23_6, ref_at=(g(-5), g(-8)), value_at=(g(2), g(-8)),
                  description="Low-capacitance USB 2.0 ESD protection array, SOT-23-6.")
    s.label(u9, "1", "USB_DP_CON", stub=g(4))
    s.label(u9, "3", "USB_DN_CON", stub=g(4))
    s.global_label(u9, "6", "USB_DP", shape="bidirectional", stub=g(4))
    s.global_label(u9, "4", "USB_DN", shape="bidirectional", stub=g(4))
    s.power(u9, "5", "VBUS_5V", stub=g(2))
    s.power(u9, "2", "GND", stub=g(2))

    s.power_flag("GND", (g(20), g(84)))
    s.power_flag("VBUS_5V", (g(36), g(84)))
    note(s, "USB-C UFP sink only (5.1 kOhm CC1/CC2).\nD+/D- route to SOM USB_OTG1 for SDP rescue.", (g(14), g(108)))


def _lipo_charger(s: Schematic) -> None:
    s.frame("1S LiPo charger and power-path (BQ24075RGT)", (g(148), g(14)), (g(310), g(112)))
    u2 = s.symbol("Battery_Management:BQ24075RGT", "U2", "BQ24075RGT", (g(214), g(54)),
                  footprint=VQFN16, ref_at=(g(-10), g(-16)), value_at=(g(2), g(-16)),
                  description="1S LiPo battery charger with dynamic power-path and NTC monitor, VQFN-16.")
    s.power(u2, "13", "VBUS_5V", stub=g(4))
    s.power(u2, "8", "GND", stub=g(4))

    # Left pins: SYSOFF(15)=GND, ~CE(4)=GND, TMR(14)->R6, EN1(6)=GND, EN2(5)=VBUS_5V, ILIM(12)->R5, ISET(16)->R4
    sideways(s, u2, "15", "GND", stub=g(4))
    sideways(s, u2, "4", "GND", stub=g(4))
    s.label(u2, "14", "CHG_TMR", stub=g(4))
    sideways(s, u2, "6", "GND", stub=g(4))
    sideways(s, u2, "5", "VBUS_5V", stub=g(4))
    s.label(u2, "12", "CHG_ILIM", stub=g(4))
    s.label(u2, "16", "CHG_ISET", stub=g(4))

    for ref, val, net, x, desc in (
        ("R6", "47k", "CHG_TMR", g(158), "BQ24075RGT TMR safety timer resistor"),
        ("R5", "1k18", "CHG_ILIM", g(172), "BQ24075RGT ILIM ~1.35 A USB input current limit"),
        ("R4", "1k1", "CHG_ISET", g(186), "BQ24075RGT ISET ~800 mA fast charge current"),
    ):
        r = res(s, ref, val, (x, g(88)), desc=desc)
        s.label(r, "1", net, stub=g(2))
        s.power(r, "2", "GND", stub=g(1))

    # Right pins: OUT(10/11)->VSYS, BAT(2/3)->VBAT, TS(1)->BAT_NTC, ~PGOOD(7), ~CHG(9)
    sideways(s, u2, "10", "VSYS", stub=g(6))
    sideways(s, u2, "2", "VBAT", stub=g(6))
    s.label(u2, "1", "BAT_NTC", stub=g(6))
    s.global_label(u2, "7", "PG_STAT_N", shape="output", stub=g(8))
    s.global_label(u2, "9", "CHG_STAT_N", shape="output", stub=g(8))

    # Open-drain status pull-ups go to gated +3V3 only, so no 5 V back-feeds the SOM
    r8 = res(s, "R8", "10k", (g(242), g(88)), desc="Pull-up on /PGOOD to gated +3V3")
    s.power(r8, "1", "+3V3", stub=g(1))
    s.global_label(r8, "2", "PG_STAT_N", shape="passive", stub=g(2))
    r7 = res(s, "R7", "10k", (g(262), g(88)), desc="Pull-up on /CHG to gated +3V3")
    s.power(r7, "1", "+3V3", stub=g(1))
    s.global_label(r7, "2", "CHG_STAT_N", shape="passive", stub=g(2))

    # Battery header J3 (3-pin JST-PH: 1 VBAT, 2 BAT_NTC, 3 GND) + optional bench NTC R3 (DNP)
    j3 = s.symbol("Connector_Generic:Conn_01x03", "J3", "1S LiPo + NTC", (g(284), g(48)), mirror="y",
                  footprint=JST_PH3, ref_at=(g(-4), g(-6)), value_at=(g(-6), g(8)),
                  description="3-pin JST-PH header for protected 1S LiPo pack with 10 kOhm NTC. "
                              "Pin 1 VBAT, pin 2 BAT_NTC, pin 3 GND.")
    sideways(s, j3, "1", "VBAT", stub=g(4))
    s.label(j3, "2", "BAT_NTC", stub=g(4))
    sideways(s, j3, "3", "GND", stub=g(4))

    r3 = res(s, "R3", "10k", (g(286), g(88)), dnp=True,
             desc="DNP with 3-wire NTC pack; fit 10 kOhm for bench bring-up without NTC cell")
    s.label(r3, "1", "BAT_NTC", stub=g(2))
    s.power(r3, "2", "GND", stub=g(1))

    decoupling(s, "C2", "4u7", (g(164), g(28)), "VBUS_5V", fp=C0805, desc="BQ24075 IN decoupling")
    decoupling(s, "C3", "10u", (g(254), g(28)), "VSYS", fp=C0805, desc="BQ24075 OUT bulk decoupling")
    decoupling(s, "C4", "100n", (g(268), g(28)), "VSYS", fp=C0603, desc="VSYS HF decoupling")
    decoupling(s, "C5", "10u", (g(282), g(28)), "VBAT", fp=C0805, desc="BQ24075 BAT decoupling")
    note(s, "Protected 1S LiPo pack with 10 kOhm NTC required for wearable thermal safety.\n"
            "/CHG and /PGOOD pull up to gated +3V3 only (no back-feed when SOM is off).", (g(152), g(106)))


def _snvs_rail(s: Schematic) -> None:
    s.frame("Always-on SNVS RTC / ONOFF rail (VDD_BAT, ~3.1 V after D3)", (g(10), g(120)), (g(140), g(204)))
    u3 = s.symbol("Regulator_Linear:MCP1700x-330xxTT", "U3", "MCP1700T-3302E/TT", (g(44), g(150)),
                  footprint=SOT23, ref_at=(g(-5), g(-7)), value_at=(g(-5), g(-5)),
                  description="Low-Iq (1.6 uA) 3.3 V LDO feeding SNVS VDD_BAT from VSYS, SOT-23.")
    sideways(s, u3, "3", "VSYS", stub=g(4))
    s.power(u3, "1", "GND", stub=g(3))
    decoupling(s, "C6", "1u", (g(24), g(168)), "VSYS", fp=C0603, desc="U3 input capacitor")

    d3 = s.symbol("Diode:BAT54C", "D3", "BAT54C", (g(86), g(150)),
                  footprint=SOT23, ref_at=(g(-3), g(-6)), value_at=(g(-3), g(-4)),
                  description="Dual common-cathode Schottky OR diode: SNVS_LDO + optional CR1220 -> VDD_BAT.")
    s.wire(u3.pin("2"), d3.pin("1"))
    s.label_at("SNVS_LDO", (g(62), g(150)))
    c7 = cap(s, "C7", "1u", (g(62), g(166)), desc="U3 output stability capacitor")
    s.wire((g(62), g(150)), c7.pin("1"))
    s.junction((g(62), g(150)))
    s.power(c7, "2", "GND", stub=g(1))

    bt1 = s.symbol("Device:Battery_Cell", "BT1", "CR1220", (g(118), g(164)),
                   footprint=CR1220, dnp=True, ref_at=(g(3), g(-2)), value_at=(g(3), g(1)),
                   description="Optional CR1220 3 V coin cell backup so SNVS RTC survives LiPo swap.")
    s.wire(d3.pin("2"), (g(118), g(150)), bt1.pin("1"))
    s.label_at("COIN_3V", (g(104), g(150)))
    s.power(bt1, "2", "GND", stub=g(2))

    s.wire(d3.pin("3"), (g(86), g(172)), (g(100), g(172)))
    s.power_symbol("VDD_BAT", (g(100), g(172)), rot=270, value_at=(g(3), 0))
    decoupling(s, "C8", "10u", (g(78), g(184)), "VDD_BAT", fp=C0805, desc="VDD_BAT bulk decoupling")
    decoupling(s, "C9", "100n", (g(94), g(184)), "VDD_BAT", fp=C0603, desc="VDD_BAT HF decoupling")
    s.power_flag("VDD_BAT", (g(112), g(188)))
    note(s, "Always-on SNVS domain (~3.05-3.15 V after D3 from 3.3 V LDO; ~30 uA SOM + 1.6 uA LDO).\n3.3 V beats a fresh 3.2 V CR1220 so BT1 only feeds SNVS during a LiPo swap.",
         (g(14), g(200)))


def _buck_boost_3v3(s: Schematic) -> None:
    s.frame("Main gated +3V3 buck-boost (TPS63001, enabled by PMIC_ON_REQ)", (g(148), g(120)), (g(246), g(186)))
    u5 = s.symbol("Regulator_Switching:TPS63001", "U5", "TPS63001", (g(196), g(146)),
                  footprint=VSON10, ref_at=(g(-8), g(-14)), value_at=(g(2), g(-14)),
                  description="Fixed 3.3 V synchronous buck-boost (1.8-5.5 V in, 1.2 A buck / 0.8 A boost), VSON-10.")
    # Tie VIN(5), VINA(8), PS/SYNC(7) to VSYS without crossing EN(6)
    sideways(s, u5, "5", "VSYS", stub=g(4))
    sideways(s, u5, "8", "VSYS", stub=g(4))
    sideways(s, u5, "7", "VSYS", stub=g(4))
    decoupling(s, "C10", "10u", (g(160), g(138)), "VSYS", fp=C0805, desc="TPS63001 VIN input capacitor")

    # EN(6) via net label BUCK_EN -> R10 1k from PMIC_ON_REQ + R11 1M to VDD_BAT
    s.label(u5, "6", "BUCK_EN", stub=g(12))
    r10 = res(s, "R10", "1k", (g(168), g(170)), horizontal=True,
              desc="Series resistor from SOM PMIC_ON_REQ to TPS63001 EN")
    s.global_label(r10, "1", "PMIC_ON_REQ", shape="input", stub=g(4))
    s.label(r10, "2", "BUCK_EN", stub=g(4))
    r11 = res(s, "R11", "1M", (g(206), g(172)),
              desc="1 MOhm pull-up on TPS63001 EN to VDD_BAT (~3.1 V after D3, ~3.1 uA off draw, safe on USB 5 V)")
    s.power(r11, "1", "VDD_BAT", stub=g(1))
    s.label(r11, "2", "BUCK_EN", stub=g(2))

    # L1 1.5 uH inductor across pins 4 (L1) and 2 (L2)
    l1 = s.symbol("Device:L", "L1", "1.5uH", (g(174), g(150)), footprint=L_PWR,
                  ref_at=(g(-7), g(-1)), value_at=(g(-7), g(1)),
                  description="1.5 uH shielded power inductor, >=2 A Isat, 1210/4020 class.")
    s.wire(u5.pin("4"), (g(174), u5.pin("4")[1]), l1.pin("1"))
    s.wire(u5.pin("2"), (g(174), u5.pin("2")[1]), l1.pin("2"))

    # GND(9) and PGND(3/11)
    s.power(u5, "9", "GND", stub=g(2))
    s.power(u5, "3", "GND", stub=g(2))

    # Output VOUT(1) and FB(10) -> +3V3 + 2 x 22 uF output caps
    sideways(s, u5, "1", "+3V3", stub=g(6))
    sideways(s, u5, "10", "+3V3", stub=g(6))
    decoupling(s, "C11", "22u", (g(224), g(152)), "+3V3", fp=C0805, desc="TPS63001 output capacitor 1")
    decoupling(s, "C12", "22u", (g(236), g(152)), "+3V3", fp=C0805, desc="TPS63001 output capacitor 2")
    note(s, "PMIC_ON_REQ low cuts +3V3 completely (SNVS true-off).\nAll SOM I/O peripherals run from gated +3V3.",
         (g(152), g(182)))


def _vbat_adc(s: Schematic) -> None:
    s.frame("Gated battery gauge divider (0 uA when off)", (g(252), g(120)), (g(310), g(186)))
    q6 = s.symbol("RobCo:Q_PMOS_GSD_SOT23", "Q6", "AO3401A", (g(282), g(134)), rot=90,
                  footprint=SOT23, ref_at=(g(0), g(-5)), value_at=(g(0), g(-7)),
                  description="High-side P-MOSFET gating the VBAT voltage divider so 0 uA leaks when off.")
    s.power(q6, "2", "VBAT", stub=g(3))
    s.label(q6, "1", "BAT_DIV_G", stub=g(2))

    q7 = s.symbol("Transistor_BJT:MMBT3904", "Q7", "MMBT3904", (g(298), g(162)),
                  footprint=SOT23, ref_at=(g(3), g(-2)), value_at=(g(3), g(0)),
                  description="NPN driver enabling Q6 when BAT_SENSE_EN is high.")
    s.label(q7, "3", "BAT_DIV_G", stub=g(2))
    s.power(q7, "2", "GND", stub=g(2))

    r16 = res(s, "R16", "100k", (g(302), g(142)), desc="Pull-up holding Q6 off when Q7 is off")
    s.power(r16, "1", "VBAT", stub=g(1))
    s.label(r16, "2", "BAT_DIV_G", stub=g(2))

    r14 = res(s, "R14", "10k", (g(286), q7.pin("1")[1]), horizontal=True,
              desc="Base resistor for Q7 from BAT_SENSE_EN")
    s.wire(q7.pin("1"), r14.pin("2"))
    s.global_label(r14, "1", "BAT_SENSE_EN", shape="input", stub=g(6))
    r15 = res(s, "R15", "100k", (g(280), g(174)), desc="Pull-down keeping BAT_SENSE_EN off in reset")
    s.wire((g(280), r14.pin("1")[1]), r15.pin("1"))
    s.junction((g(280), r14.pin("1")[1]))
    s.power(r15, "2", "GND", stub=g(1))

    # Divider R12 / R13 + C14 -> VBAT_ADC
    r12 = res(s, "R12", "100k", (g(260), g(146)), desc="Upper 1:1 battery divider resistor")
    s.wire(q6.pin("3"), (g(260), q6.pin("3")[1]), r12.pin("1"))
    r13 = res(s, "R13", "100k", (g(260), g(164)), desc="Lower 1:1 battery divider resistor")
    s.wire(r12.pin("2"), r13.pin("1"))
    s.power(r13, "2", "GND", stub=g(1))
    ymid = g(155)
    s.global_label_at("VBAT_ADC", (g(254), ymid), direction="left", shape="output")
    s.wire((g(254), ymid), (g(260), ymid))
    s.junction((g(260), ymid))
    c14 = cap(s, "C14", "100n", (g(270), g(161)), desc="ADC sample-and-hold filter cap on VBAT_ADC")
    s.wire((g(260), ymid), (g(270), ymid), c14.pin("1"))
    s.power(c14, "2", "GND", stub=g(1))


def draw(s: Schematic) -> None:
    _usb_c_input(s)
    _lipo_charger(s)
    _snvs_rail(s)
    _buck_boost_3v3(s)
    _vbat_adc(s)
